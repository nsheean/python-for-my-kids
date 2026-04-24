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
Title: Forecast Model Inference Module (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/modeling/forecasting/inference.py

Description:
    Runs post-training inference using saved LSTM or RF models.
    Applies prediction logic to forecast output files and appends
    new predicted fields while preserving spatial and contextual metadata.

    Output is written to ForecastResults for reinforcement learning ingestion.
===============================================================================
""".format(version=__version__)

import sys
import glob
import argparse
import joblib
import numpy as np
import pandas as pd
import tensorflow as tf
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from config.env_config import (
    FORECAST_OUTPUT_FOLDER,
    FORECAST_RESULT_FOLDER,
    FORECAST_FEATURES,
    FORECAST_TARGET
)
from scripts.modeling.utils.logger import setup_logger, log_error, flush_logger

# ------------------------------------------------------------------------------
# 0) Setup
# ------------------------------------------------------------------------------
load_dotenv()
logger = setup_logger("inference_module")

# ------------------------------------------------------------------------------
# 1) Model Loader
# ------------------------------------------------------------------------------
def load_model(model_path: str):
    """
    Loads a model bundle (with model + metadata) from .joblib or .keras/.h5.
    """
    try:
        if str(model_path).endswith((".h5", ".keras")):
            model = tf.keras.models.load_model(model_path)
            # Try to get embedded feature list (custom attribute)
            feature_list = getattr(model, "_feature_names", None)
        else:
            bundle = joblib.load(model_path)
            if isinstance(bundle, dict) and "model" in bundle:
                model = bundle["model"]
                feature_list = bundle.get("features", None)
            else:
                model = bundle
                feature_list = None
        logger.info(f"[LOAD] Model loaded from: {model_path}")
        return model, feature_list
    except Exception as e:
        log_error(str(e), f"Failed to load model: {model_path}")
        raise

# ------------------------------------------------------------------------------
# 2) Inference Runner
# ------------------------------------------------------------------------------
def run_inference(model, df_input: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    try:
        df_input = df_input.copy()
        if "timestamp" not in df_input.columns:
            raise ValueError("Missing 'timestamp' column required for rolling inference.")

        df_input["timestamp"] = pd.to_datetime(df_input["timestamp"], errors="coerce")
        df_input.sort_values("timestamp", inplace=True)
        df_input.reset_index(drop=True, inplace=True)

        # Derived features if missing
        if "dayofweek" not in df_input.columns:
            df_input["dayofweek"] = df_input["timestamp"].dt.dayofweek
        if "hour" not in df_input.columns:
            df_input["hour"] = df_input["timestamp"].dt.hour

        # Align input to expected features
        actual_cols = set(df_input.columns)
        expected_cols = set(features)

        extra_cols = actual_cols - expected_cols
        missing_cols = expected_cols - actual_cols

        if extra_cols:
            logger.warning(f"[EXTRA COLS] Dropping unused columns: {sorted(extra_cols)}")
        if missing_cols:
            logger.warning(f"[MISSING COLS] Adding placeholder columns: {sorted(missing_cols)}")
            for col in missing_cols:
                df_input[col] = 0.0  # safe default

        # Enforce exact feature set — drop all others
        input_data = df_input[[f for f in features if f in df_input.columns]].copy()

        # Final safety check
        if input_data.shape[1] != len(features):
            raise ValueError(f"[SHAPE ERROR] Mismatch in feature count: expected {len(features)}, got {input_data.shape[1]}")

        # Rolling 10-hour window
        X = []
        indices = []
        for i in range(len(input_data) - 10 + 1):
            window = input_data.iloc[i:i + 10].values.astype(np.float32)
            if window.shape == (10, len(features)):
                X.append(window)
                indices.append(i + 9)

        if not X:
            raise ValueError("No valid rolling windows constructed for inference.")

        X = np.array(X)
        logger.debug(f"[INFERENCE] Input shape: {X.shape}")

        logger.info(f"[CHECK] Model expects shape (None, 10, {len(features)}), using shape {X.shape}")

        # Check and enforce correct input feature shape
        model_input_shape = model.input_shape  # e.g., (None, 10, N)
        expected_feature_count = model_input_shape[-1]

        if input_data.shape[1] != expected_feature_count:
            logger.warning(
                f"[SHAPE FIX] Input feature mismatch. Trimming from {input_data.shape[1]} to expected {expected_feature_count}"
            )
            input_data = input_data.iloc[:, :expected_feature_count]

        predictions = model.predict(X)
        logger.info(f"[INFERENCE] {len(predictions)} predictions completed.")

        df_out = df_input.iloc[indices].copy()
        df_out[f"{FORECAST_TARGET}_pred"] = predictions.flatten()
        
        return df_out

    except Exception as e:
        log_error(str(e), "Inference failed")
        raise

# ------------------------------------------------------------------------------  
# 3a) Feature Validation and Alignment Helper  
# ------------------------------------------------------------------------------  
def validate_and_trim_features(df: pd.DataFrame, required_features: list[str], source: str) -> tuple[pd.DataFrame, list[str]]:
    """
    Ensures the DataFrame contains the required features and trims any extras.
    Adds placeholder columns for missing fields (e.g., if training used 13 but data has 14).

    Args:
        df (pd.DataFrame): Input dataframe.
        required_features (list[str]): Expected model input features.
        source (str): Context label for logging.

    Returns:
        tuple: (Trimmed dataframe with enforced feature order, list of features used)
    """
    df = df.copy()
    actual_cols = set(df.columns)
    expected_cols = set(required_features)

    extra_cols = actual_cols - expected_cols - {"timestamp"}
    missing_cols = expected_cols - actual_cols

    if extra_cols:
        logger.warning(f"[EXTRA] Dropping unused columns in {source}: {sorted(extra_cols)}")

    if missing_cols:
        logger.warning(f"[MISSING] Adding placeholder columns in {source}: {sorted(missing_cols)}")
        for col in missing_cols:
            df[col] = 0.0

    keep_cols = [f for f in required_features if f in df.columns] + list(missing_cols)
    keep_cols = [f for f in required_features]  # Ensure order matches training

    return df[keep_cols + (["timestamp"] if "timestamp" in df.columns else [])], keep_cols

# ------------------------------------------------------------------------------  
# 3b) CLI Entrypoint  
# ------------------------------------------------------------------------------  
def main():
    parser = argparse.ArgumentParser(
        description="BIMv3 Forecast Model Inference Runner",
        epilog=(
            "Examples:\n"
            "  Single: python inference.py --model model_Amp_Load_201501.joblib --input forecast_Amp_Load_201501.csv\n"
            "  Batch:  python inference.py --batch"
        ),
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--model", type=str, help="Path to model (.keras or .joblib)")
    parser.add_argument("--input", type=str, help="Path to forecast CSV file")
    parser.add_argument("--batch", action="store_true", help="Run inference for all forecasts in batch")

    args = parser.parse_args()

    try:
        if args.batch:
            forecast_files = sorted(glob.glob(str(FORECAST_OUTPUT_FOLDER / "forecast_*.csv")))
            for fpath in forecast_files:
                try:
                    df = pd.read_csv(fpath)
                    if "sensor_type" not in df.columns:
                        raise ValueError("Missing sensor_type column in forecast CSV.")

                    sensor_type = df["sensor_type"].iloc[0]
                    timestamp_suffix = Path(fpath).stem.split("_")[-1]
                    model_filename = f"model_{sensor_type}_{timestamp_suffix}"
                    model_path_keras = FORECAST_OUTPUT_FOLDER / f"{model_filename}.keras"
                    model_path_joblib = FORECAST_OUTPUT_FOLDER / f"{model_filename}.joblib"

                    if model_path_keras.exists():
                        model_path = model_path_keras
                    elif model_path_joblib.exists():
                        model_path = model_path_joblib
                    else:
                        logger.error(f"[MISSING] Model file not found: {model_path_keras} or {model_path_joblib}")
                        continue

                    if not model_path.exists():
                        logger.error(f"[MISSING] Model file not found: {model_path}")
                        continue

                    model, expected_features = load_model(model_path)
                    features_to_use = expected_features or FORECAST_FEATURES

                    df_aligned, features_final = validate_and_trim_features(df, features_to_use, fpath)
                    df_out = run_inference(model, df_aligned, features_final)

                    out_name = Path(fpath).name.replace("forecast_", "inference_")
                    out_path = FORECAST_RESULT_FOLDER / out_name
                    df_out.to_csv(out_path, index=False)
                    logger.info(f"[BATCH COMPLETE] Saved: {out_path}")

                except Exception as inner_e:
                    log_error(str(inner_e), f"[BATCH ERROR] Failed inference on: {fpath}")
                    continue

        else:
            if not args.model or not args.input:
                logger.error("Both --model and --input must be specified.")
                sys.exit(1)

            df = pd.read_csv(args.input)
            model, expected_features = load_model(args.model)
            features_to_use = expected_features or FORECAST_FEATURES

            df_aligned, features_final = validate_and_trim_features(df, features_to_use, args.input)
            df_out = run_inference(model, df_aligned, features_final)

            out_name = Path(args.input).name.replace("forecast_", "inference_")
            out_path = FORECAST_RESULT_FOLDER / out_name
            df_out.to_csv(out_path, index=False)
            logger.info(f"[SINGLE COMPLETE] Output saved: {out_path}")

    except Exception as e:
        log_error(str(e), "Fatal inference pipeline error.")
        sys.exit(1)
    finally:
        flush_logger()

# ------------------------------------------------------------------------------
# 4) Entrypoint
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    main()
