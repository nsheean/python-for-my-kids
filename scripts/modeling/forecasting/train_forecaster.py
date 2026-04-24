#!/usr/bin/env python
# -*- coding: utf-8 -*-
# === Load Version Dynamically ===
import os
from pathlib import Path

VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION.txt"
try:
    with open(VERSION_FILE, "r") as vf:
        __version__ = vf.read().strip()
except FileNotFoundError:
    __version__ = "0.0.0"  # fallback if file is missing


"""
===============================================================================
Title: Forecast Training Orchestrator (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/modeling/train_forecaster.py

Description:
    Executes monthly forecast training for sensor-level predictions using
    contextual BIMv3 state vectors. This script supports both LSTM-based
    forecasts (for temporal sensor types such as Amp_Load and Temperature)
    and Random Forest-based models (for single-step legacy types).

    The target variable (e.g., Amp_Load) is excluded from the input feature
    set and predicted using a fixed 17-feature contextual window that
    includes occupancy, weather (TMAX, PRCP, SNOW), geospatial attributes,
    and engineered predictors such as z-scores and recovery memory.

    Forecasted outputs are saved per sensor type and month for use in:
      - Reinforcement learning state construction
      - Forecast drift diagnostics
      - Anomaly detection and performance tracking

    The pipeline supports batch or single-file execution and dynamically
    resolves the appropriate model architecture and storage logic. Residual
    drift metrics are computed relative to the prior forecast to assess
    sensor prediction stability over time.
===============================================================================
""".format(version=__version__)


import os
import re
import joblib
import pandas as pd
import numpy as np
from pathlib import Path

from config.env_config import DQN_STATE_VECTOR_FOLDER, FORECAST_OUTPUT_FOLDER, FORECAST_DRIFT_FOLDER
from scripts.modeling.utils.logger import setup_logger, flush_logger
from scripts.modeling.forecasting.forecasting_module import run_forecast
from scripts.modeling.forecasting.metrics import compute_forecast_metrics, drift_score

# --------------------------------------------------------------------------
# 0. BIMv3 Standard Forecast Feature and Target Set
# --------------------------------------------------------------------------
from config.env_config import FORECAST_FEATURES, FORECAST_TARGET

def is_lstm_target(sensor_type: str) -> bool:
    return sensor_type.lower() in {"amp_load", "temperature_value"}

# ----------------------------------------------------------------------------
# 1. Configuration / Helper Functions
# ----------------------------------------------------------------------------

logger = setup_logger("train_forecaster")
MONTHLY_PATTERN = re.compile(r"state_vector_(\d{6})\.csv", re.IGNORECASE)

def get_monthly_state_vector_files():
    return [
        os.path.join(DQN_STATE_VECTOR_FOLDER, f)
        for f in sorted(os.listdir(DQN_STATE_VECTOR_FOLDER))
        if MONTHLY_PATTERN.match(f)
    ]

def parse_sensor_types(df):
    if "sensor_type" not in df.columns:
        logger.warning("[WARN] Missing sensor_type column. Skipping file.")
        return {}
    return {stype: group for stype, group in df.groupby("sensor_type")}

def get_previous_forecast_residuals(sensor_type, current_suffix):
    """
    Attempt to load the previous month's forecast to compute residual drift.
    """
    try:
        all_files = sorted([
            f for f in os.listdir(FORECAST_OUTPUT_FOLDER)
            if f.startswith(f"forecast_{sensor_type}_") and f.endswith(".csv")
        ])
        prior_file = None
        for f in all_files:
            if current_suffix in f:
                break
            prior_file = f

        if not prior_file:
            return None

        prior_df = pd.read_csv(os.path.join(FORECAST_OUTPUT_FOLDER, prior_file))
        prior_col = f"{sensor_type}_residual"
        if prior_col not in prior_df.columns:
            return None

        return prior_df[prior_col].dropna().values

    except Exception as e:
        logger.warning(f"[DRIFT] Could not retrieve prior residuals: {e}")
        return None

# ----------------------------------------------------------------------------
# 2. Forecast Training Per File (Fully Patched for Contextual Forecast Features)
# ----------------------------------------------------------------------------
def train_forecast_for_file(file_path, sensor_type_filter=None):
    logger.info(f"[TRAIN] Processing: {file_path}")
    try:
        df = pd.read_csv(file_path, low_memory=False)
        if df.empty:
            logger.warning(f"[SKIP] Empty file: {file_path}")
            return

        # Ensure panel_id is present at top-level (from Panels_GlobalID if needed)
        if "panel_id" not in df.columns:
            if "Panels_GlobalID" in df.columns:
                df["panel_id"] = df["Panels_GlobalID"]
            else:
                raise ValueError(f"[ERROR] panel_id missing from dataset: {file_path}")

    except Exception as e:
        logger.error(f"[LOAD ERROR] Failed to load {file_path}: {e}")
        return

    sensor_groups = parse_sensor_types(df)
    if not sensor_groups:
        logger.warning(f"[SKIP] No sensor types in {file_path}")
        return

    timestamp_match = MONTHLY_PATTERN.search(Path(file_path).name)
    timestamp_suffix = timestamp_match.group(1) if timestamp_match else "unknown"

    for sensor_type, sub_df in sensor_groups.items():
        if sensor_type_filter and sensor_type != sensor_type_filter:
            continue

        if len(sub_df) < 24:
            logger.warning(f"[SKIP] Too few records for {sensor_type} in {file_path}")
            continue

        logger.info(f"[FORECAST] Running forecast for {sensor_type} ({len(sub_df)} records)")
        try:
            missing = [f for f in FORECAST_FEATURES if f not in sub_df.columns]
            if missing:
                logger.warning(f"[SKIP] Missing required features for {sensor_type}: {missing}")
                continue

            target_variable = sensor_type_filter or FORECAST_TARGET
            result = run_forecast(sub_df.copy(), target_variable, features=FORECAST_FEATURES)

            if result is None or len(result) != 4:
                logger.warning(f"[SKIP] No predictions returned for {target_variable}.")
                continue

            model, predictions, y_true, y_pred = result

            # Forecast result columns
            true_col = f"{target_variable}_true"
            pred_col = f"{target_variable}_pred"
            residual_col = f"{target_variable}_residual"
            predictions[true_col] = y_true
            predictions[pred_col] = y_pred
            predictions[residual_col] = y_pred - y_true

            predictions["timestamp"] = pd.to_datetime(predictions["timestamp"], errors="coerce")
            sub_df["timestamp"] = pd.to_datetime(sub_df["timestamp"], errors="coerce")

            # Defensive panel_id fallback within sub_df
            if "panel_id" not in sub_df.columns:
                if "Panels_GlobalID" in sub_df.columns:
                    sub_df["panel_id"] = sub_df["Panels_GlobalID"]
                else:
                    sub_df["panel_id"] = "unknown"

            if len(sub_df) >= len(predictions):
                predictions["panel_id"] = sub_df["panel_id"].values[:len(predictions)]
            else:
                logger.warning(f"[WARN] Length mismatch between sub_df ({len(sub_df)}) and predictions ({len(predictions)}).")
                predictions["panel_id"] = "unknown"

            merge_keys = ["timestamp", "panel_id"]
            predictions["sensor_type"] = target_variable
            model_type = "LSTM" if is_lstm_target(target_variable) else "RF"
            predictions["model_type"] = model_type

            merged = pd.merge(predictions, sub_df, on=merge_keys, how="left")

            if "sensor_type_x" in merged.columns:
                merged.rename(columns={"sensor_type_x": "sensor_type"}, inplace=True)
            if "sensor_type_y" in merged.columns:
                merged.drop(columns=["sensor_type_y"], inplace=True)

            forecast_cols = [
                "timestamp", "panel_id", "sensor_type", "model_type",
                true_col, pred_col, residual_col
            ]
            other_cols = [col for col in merged.columns if col not in forecast_cols]
            merged = merged[forecast_cols + other_cols]

            output_file = f"forecast_{target_variable}_{timestamp_suffix}.csv"
            output_path = os.path.join(FORECAST_OUTPUT_FOLDER, output_file)
            merged.to_csv(output_path, index=False)
            logger.info(f"[SAVE] Forecast saved to: {output_file}")

            if model_type == "LSTM":
                model._feature_names = FORECAST_FEATURES
                model_file = f"model_{target_variable}_{timestamp_suffix}.keras"
                model.save(os.path.join(FORECAST_OUTPUT_FOLDER, model_file))
            else:
                model_file = f"model_{target_variable}_{timestamp_suffix}.joblib"
                model_bundle = {
                    "model": model,
                    "features": FORECAST_FEATURES,
                    "target": target_variable,
                    "model_type": model_type
                }
                joblib.dump(model_bundle, os.path.join(FORECAST_OUTPUT_FOLDER, model_file))

            metrics = compute_forecast_metrics(
                y_true=y_true,
                y_pred=y_pred,
                sensor_type=target_variable,
                timestamp_suffix=timestamp_suffix,
                model_type=model_type
            )
            logger.info(f"[METRICS] {metrics}")
            metrics_log = os.path.join(FORECAST_OUTPUT_FOLDER, "forecast_metrics_log.csv")
            pd.DataFrame([metrics]).to_csv(
                metrics_log, mode="a", index=False, header=not os.path.exists(metrics_log)
            )

            previous_resid = get_previous_forecast_residuals(target_variable, timestamp_suffix)
            if previous_resid is not None:
                drift = drift_score(previous_resid, merged[residual_col].values)
                drift_log = os.path.join(FORECAST_DRIFT_FOLDER, "forecast_drift_log.csv")
                drift_entry = pd.DataFrame([{
                    "sensor_type": target_variable,
                    "month": timestamp_suffix,
                    "drift_score": drift
                }])
                drift_entry.to_csv(drift_log, mode="a", index=False, header=not os.path.exists(drift_log))
                logger.info(f"[DRIFT] Drift score = {drift:.5f} → saved to drift log.")

        except Exception as e:
            logger.error(f"[FORECAST ERROR] {target_variable} failed in {file_path}: {e}")

# ----------------------------------------------------------------------------
# 3. CLI Entrypoint
# ----------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="BIMv3 Forecast Training Orchestrator (v1.3.3)",
        epilog=(
            "Examples:\n"
            "  Single: python train_forecaster.py --input state_vector_202007.csv --sensor-type Amp_Load\n"
            "  Batch:  python train_forecaster.py --batch --sensor-type Occupancy"
        ),
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--input", "-i", type=str, help="Path to a single state vector file")
    parser.add_argument("--batch", "-b", action="store_true", help="Run forecast training on all state_vector files")
    parser.add_argument("--sensor-type", "-s", type=str, help="Only forecast this sensor type (e.g., Amp_Load)")

    args = parser.parse_args()

    logger.info("[START] Forecasting pipeline execution.")
    try:
        if args.batch:
            files = get_monthly_state_vector_files()
            logger.info(f"[DEBUG] Found {len(files)} state vector file(s).")
            for file_path in files:
                train_forecast_for_file(file_path, sensor_type_filter=args.sensor_type)
        elif args.input:
            train_forecast_for_file(args.input, sensor_type_filter=args.sensor_type)
        else:
            raise ValueError("You must provide either --input or --batch.")
    except Exception as e:
        logger.error(f"[CLI ERROR] {e}")
    finally:
        flush_logger()
