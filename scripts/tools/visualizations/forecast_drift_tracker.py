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
==================================================================================
Title: Forecast Drift Tracking Utility (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    This script visualizes forecast drift over time by comparing actual sensor
    readings to the model's predicted values.

    This is useful for:
    - Evaluating model performance over different time periods.
    - Identifying when models need retraining.
    - Providing interpretable insight for facility managers.

    Reads from both the simulated IoT sensor CSV and the forecasting results CSV.
==================================================================================
""".format(version=__version__)

import os

import matplotlib.pyplot as plt
import pandas as pd

from scripts.modeling.utils.logger import log, log_error


# ------------------------------------------------------------------------------
# 1) Load Forecast & Sensor Data
# ------------------------------------------------------------------------------
def load_data(actual_csv, forecast_csv):
    """
    Loads actual sensor data and forecasted values, ensuring timestamps are aligned.
    """
    try:
        if not os.path.exists(actual_csv):
            raise FileNotFoundError(f"Sensor CSV not found: {actual_csv}")
        if not os.path.exists(forecast_csv):
            raise FileNotFoundError(f"Forecast CSV not found: {forecast_csv}")

        actual_df = pd.read_csv(actual_csv, parse_dates=["timestamp"])
        forecast_df = pd.read_csv(forecast_csv, parse_dates=["timestamp"])

        log(f"[INFO] Loaded actual data: {actual_csv}")
        log(f"[INFO] Loaded forecast data: {forecast_csv}")
        return actual_df, forecast_df

    except Exception as e:
        log_error(f"[ERROR] Failed to load data: {e}")
        raise


# ------------------------------------------------------------------------------
# 2) Merge & Compute Forecast Error
# ------------------------------------------------------------------------------
def compute_forecast_drift(actual_df, forecast_df):
    """
    Joins actual sensor readings with forecasted values and computes absolute error.
    """
    try:
        merged = pd.merge(
            actual_df, forecast_df, on=["timestamp", "panel_id"], how="inner"
        )

        if "predictions" not in merged.columns or "value" not in merged.columns:
            raise KeyError(
                "Expected columns 'predictions' or 'value' missing in forecast results."
            )

        merged["error"] = merged["value"] - merged["predictions"]
        merged["abs_error"] = merged["error"].abs()

        log(f"[INFO] Merged forecast and actual data. Total records: {len(merged)}")
        return merged

    except Exception as e:
        log_error(f"[ERROR] Failed to compute forecast drift: {e}")
        raise


# ------------------------------------------------------------------------------
# 3) Plot Forecast Drift
# ------------------------------------------------------------------------------
def plot_forecast_drift(merged_df, panel_id=None, output_path=None):
    """
    Plots forecasted vs. actual values, highlighting prediction errors.
    """
    try:
        if panel_id:
            merged_df = merged_df[merged_df["panel_id"] == panel_id]
            log(f"[INFO] Filtered data for panel ID: {panel_id}")

        if merged_df.empty:
            log("[WARNING] No matching data found for specified panel.")
            return

        plt.figure(figsize=(14, 6))
        plt.plot(
            merged_df["timestamp"], merged_df["value"], label="Actual", color="blue"
        )
        plt.plot(
            merged_df["timestamp"],
            merged_df["predictions"],
            label="Forecast",
            color="red",
            linestyle="dashed",
        )
        plt.fill_between(
            merged_df["timestamp"],
            merged_df["value"],
            merged_df["predictions"],
            color="gray",
            alpha=0.3,
            label="Forecast Error",
        )

        plt.xlabel("Timestamp")
        plt.ylabel("Sensor Value")
        plt.title(
            f"Forecast vs. Actual for Panel {panel_id}"
            if panel_id
            else "Forecast Drift Over Time"
        )
        plt.legend()
        plt.grid(True)

        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            plt.savefig(output_path)
            log(f"[SUCCESS] Forecast drift plot saved to: {output_path}")
        else:
            plt.show()

    except Exception as e:
        log_error(f"[ERROR] Failed to generate forecast drift plot: {e}")


# ------------------------------------------------------------------------------
# 4) Example Usage
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        actual_csv = os.path.join(
            "data", "Simulated_IoT_historical", "Sensor_Data_20250321_1830.csv"
        )
        forecast_csv = os.path.join(
            "data", "Simulated_IoT_historical", "Forecast_Results_20250321_1830.csv"
        )

        df_actual, df_forecast = load_data(actual_csv, forecast_csv)
        df_merged = compute_forecast_drift(df_actual, df_forecast)

        plot_forecast_drift(
            df_merged, panel_id="PANEL_101"
        )  # Replace with valid panel ID

    except Exception as e:
        log_error(f"[ERROR] Forecast Drift Tracker script failed during execution: {e}")
