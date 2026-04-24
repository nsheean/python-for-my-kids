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
Title: Forecast Metrics Utilities (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/modeling/forecasting/metrics.py

Description:
    Provides functions to compute and log evaluation metrics for forecasts.
    Metrics include: MAE, RMSE, MSE, R², and drift diagnostics.
===============================================================================
""".format(version=__version__)

import os
import numpy as np
from datetime import datetime
from scipy.stats import wasserstein_distance
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from scripts.modeling.utils.logger import log, log_error

# ---------------------------------------------------------------------
# 1. Forecast Evaluation
# ---------------------------------------------------------------------
def evaluate_forecast(y_true, y_pred):
    """
    Compute core regression metrics for forecast evaluation.
    Returns:
        dict: {MAE, RMSE, MSE, R2}
    """
    try:
        y_true = np.asarray(y_true)
        y_pred = np.asarray(y_pred)

        return {
            "MAE": mean_absolute_error(y_true, y_pred),
            "RMSE": mean_squared_error(y_true, y_pred),
            "MSE": mean_squared_error(y_true, y_pred),
            "R2": r2_score(y_true, y_pred)
        }

    except Exception as e:
        log_error(f"[EVALUATION ERROR] Failed to compute metrics: {e}")
        return {
            "MAE": np.nan,
            "RMSE": np.nan,
            "MSE": np.nan,
            "R2": np.nan
        }

# ---------------------------------------------------------------------
# 2. Compute Forecast Metrics — For train_forecaster
# ---------------------------------------------------------------------
def compute_forecast_metrics(y_true, y_pred, sensor_type, timestamp_suffix, model_type="LSTM"):
    """
    Computes forecast evaluation metrics (MAE, RMSE, MSE, R²).
    Returns a dictionary of metrics with safe float casting and rounding.
    """
    r2 = round(float(r2_score(y_true, y_pred)), 4)
    mae = round(float(mean_absolute_error(y_true, y_pred)), 4)
    mse = round(float(mean_squared_error(y_true, y_pred)), 4)
    rmse = round(float(np.sqrt(mse)), 4)

    return {
        "sensor_type": sensor_type,
        "month": timestamp_suffix,
        "model_type": model_type,
        "r2": r2,
        "mae": mae,
        "rmse": rmse,
        "mse": mse,
    }

# ---------------------------------------------------------------------
# 3. CSV Logging Utility
# ---------------------------------------------------------------------
def log_metrics_to_csv(metrics_dict, sensor_type, model_name, output_folder):
    """
    Logs forecast metrics to forecast_metrics_log.csv.

    Parameters:
        metrics_dict (dict): Dictionary with keys ['MSE', 'MAE', 'RMSE', 'R2']
        sensor_type (str): Sensor type (e.g., "Amp_Load")
        model_name (str): Name of the model (e.g., "LSTM", "RandomForest")
        output_folder (str): Destination folder for metrics log CSV
    """
    try:
        import csv
        path = os.path.join(output_folder, "forecast_metrics_log.csv")
        timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        header = ["timestamp", "sensor_type", "model", "MSE", "MAE", "RMSE", "R2"]
        row = [
            timestamp_str,
            sensor_type,
            model_name,
            round(metrics_dict.get("MSE", np.nan), 4),
            round(metrics_dict.get("MAE", np.nan), 4),
            round(metrics_dict.get("RMSE", np.nan), 4),
            round(metrics_dict.get("R2", np.nan), 4)
        ]

        write_header = not os.path.exists(path)
        with open(path, "a", newline="") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(header)
            writer.writerow(row)

        log(f"[LOGGED] Metrics saved to {path}")

    except Exception as e:
        log_error(f"[LOG ERROR] Failed to log metrics: {e}")

# ---------------------------------------------------------------------
# 4. Forecast Drift Detection Utility
# ---------------------------------------------------------------------
def drift_score(previous_residuals: np.ndarray, current_residuals: np.ndarray, method: str = "wasserstein") -> float:
    """
    Computes statistical drift between two sets of forecast residuals.

    Parameters:
        previous_residuals (np.ndarray): Residuals from prior model run
        current_residuals (np.ndarray): Residuals from new model run
        method (str): Drift scoring method (default: "wasserstein")

    Returns:
        float: Drift score (higher = more drift)
    """
    try:
        previous = np.asarray(previous_residuals).flatten()
        current = np.asarray(current_residuals).flatten()

        if method == "wasserstein":
            return round(wasserstein_distance(previous, current), 5)

        raise ValueError(f"Unsupported drift method: {method}")

    except Exception as e:
        log_error(f"[DRIFT ERROR] Failed to compute drift score: {e}")
        return np.nan
