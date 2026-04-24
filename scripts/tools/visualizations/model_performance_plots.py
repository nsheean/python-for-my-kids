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
=================================================================================
Title: Enhanced Model Performance Visualization Toolkit (v{version})
Author: Nathanael Sheean
Date: April 2025

Description:
    Provides advanced statistical visualizations and diagnostics for ML models.
    Enhancements include:
    - Residual trend analysis
    - Confidence intervals for predictions
    - CLI support for batch runs
    - Aggregated model comparison metrics

    Supports flexible BIMv3 naming:
    - `forecast_Amp_Load_<yyyymm>.csv` for forecast
    - `inference_Amp_Load_<yyyymm>.csv` for actual
=================================================================================
""".format(version=__version__)

import os
import argparse
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from scripts.modeling.utils.logger import log, log_error

# ----------------------------------------------------------------------
# 1) Merge Forecast + Actual CSVs
# ----------------------------------------------------------------------
def load_results(actual_csv, forecast_csv):
    """
    Loads and merges CSVs containing 'timestamp', 'panel_id', 'value', 'predictions'.
    Computes residual columns ('error', 'abs_error').
    """
    try:
        df_actual = pd.read_csv(actual_csv, parse_dates=["timestamp"])
        df_forecast = pd.read_csv(forecast_csv, parse_dates=["timestamp"])
        df = pd.merge(df_actual, df_forecast, on=["timestamp", "panel_id"], how="inner")

        # Calculate residual and absolute error
        df["error"] = df["value"] - df["predictions"]
        df["abs_error"] = df["error"].abs()
        return df

    except Exception as e:
        log_error(f"[ERROR] Failed to load or merge CSVs: {e}")
        raise

# ----------------------------------------------------------------------
# 2) Residual Trend Over Time
# ----------------------------------------------------------------------
def plot_residual_trend(df, output_path=None):
    """
    Plots residual errors over time with a dashed regression line to visualize any trend.
    """
    try:
        plt.figure(figsize=(12, 4))
        sns.lineplot(data=df, x="timestamp", y="error", label="Residuals", color="orange")

        sns.regplot(
            x=pd.to_numeric(df["timestamp"]),
            y=df["error"],
            scatter=False,
            color="blue",
            label="Trend",
            line_kws={"linestyle": "dashed"}
        )

        plt.title("Residual Trend Over Time")
        plt.xlabel("Timestamp")
        plt.ylabel("Residual (Actual - Predicted)")
        plt.legend()
        plt.grid(True)

        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            plt.savefig(output_path)
            log(f"[PLOT] Residual trend saved to: {output_path}")
        else:
            plt.show()
    except Exception as e:
        log_error(f"[ERROR] Failed to plot residual trend: {e}")

# ----------------------------------------------------------------------
# 3) Confidence Interval Visualization
# ----------------------------------------------------------------------
def plot_confidence_intervals(df, output_path=None):
    """
    Plots predictions with a 95% confidence interval estimated from the residual std dev.
    """
    try:
        std_err = df["error"].std()  # Standard deviation of residuals
        mean_pred = df["predictions"]

        # 1.96 ≈ 95% CI from a normal distribution assumption
        ci_upper = mean_pred + 1.96 * std_err
        ci_lower = mean_pred - 1.96 * std_err

        plt.figure(figsize=(12, 5))
        plt.plot(df["timestamp"], df["value"], label="Actual", color="black", linewidth=1.2)
        plt.plot(df["timestamp"], df["predictions"], label="Predicted", color="green", linewidth=1.2)
        plt.fill_between(
            df["timestamp"],
            ci_lower,
            ci_upper,
            color="green",
            alpha=0.2,
            label="95% CI"
        )

        plt.title("Predictions with 95% Confidence Interval")
        plt.xlabel("Timestamp")
        plt.ylabel("Sensor Value")
        plt.legend()
        plt.grid(True)

        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            plt.savefig(output_path)
            log(f"[PLOT] Confidence interval plot saved to: {output_path}")
        else:
            plt.show()
    except Exception as e:
        log_error(f"[ERROR] Failed to plot confidence intervals: {e}")

# ----------------------------------------------------------------------
# 4) Summary Metric Printer
# ----------------------------------------------------------------------
def print_summary(df):
    """
    Prints aggregated MSE, MAE, and R² from the final merged dataframe.
    """
    try:
        mse = mean_squared_error(df["value"], df["predictions"])
        mae = mean_absolute_error(df["value"], df["predictions"])
        r2 = r2_score(df["value"], df["predictions"])

        log("=== Aggregated Model Evaluation ===")
        log(f" - Mean Squared Error (MSE):     {mse:.2f}")
        log(f" - Mean Absolute Error (MAE):    {mae:.2f}")
        log(f" - Coefficient of Determination (R²): {r2:.4f}")
    except Exception as e:
        log_error(f"[ERROR] Failed to compute summary statistics: {e}")

# ----------------------------------------------------------------------
# 5) Batch Aggregation Mode (Flexible BIMv3 Naming Support)
# ----------------------------------------------------------------------
def batch_aggregate(folder):
    """
    Scans the specified folder for forecast_Amp_Load_*.csv and inference_Amp_Load_*.csv
    and merges them as (inference_file, actual_file) pairs for aggregated analysis.
    """
    df_all = []

    # Find all forecast files matching 'forecast_Amp_Load_*.csv'
    inference_files = sorted([
        f for f in os.listdir(folder)
        if f.startswith("inference_Amp_Load_") and f.endswith(".csv")
    ])

    for inference_file in inference_files:
        suffix = inference_file.replace("inference_", "")
        actual_file = f"forecast_{suffix}"

        forecast_path = os.path.join(folder, inference_file)
        actual_path = os.path.join(folder, actual_file)

        if os.path.exists(actual_path):
            try:
                df = load_results(actual_path, forecast_path)
                df_all.append(df)
                log(f"[PAIR] {actual_file} + {inference_file} loaded successfully.")
            except Exception as e:
                log_error(f"[SKIP] Failed to process pair: {actual_file}, {inference_file} | {e}")
        else:
            log_error(f"[MISSING] Actual file not found for forecast: {inference_file}")

    if df_all:
        return pd.concat(df_all, ignore_index=True)
    else:
        log_error("[ERROR] No valid forecast/inference pairs found in folder.")
        return None

# ----------------------------------------------------------------------
# 6) CLI Entrypoint
# ----------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Model Performance Visualizer")
    parser.add_argument("--batch", help="Directory with forecast_Amp_Load_*.csv and inference_Amp_Load_*.csv")
    parser.add_argument("--actual", help="Path to a single 'inference_Amp_Load_*.csv'")
    parser.add_argument("--forecast", help="Path to a single 'forecast_Amp_Load_*.csv'")
    parser.add_argument("--output", help="Directory for output plots", default="data/plots")

    args = parser.parse_args()
    output_folder = os.path.abspath(args.output)

    if args.batch:
        df = batch_aggregate(args.batch)
    elif args.actual and args.forecast:
        df = load_results(args.actual, args.forecast)
    else:
        log_error("Provide either --batch directory or both --actual and --forecast paths.")
        exit(1)

    if df is not None and not df.empty:
        print_summary(df)
        plot_residual_trend(df, os.path.join(output_folder, "residual_trend.png"))
        plot_confidence_intervals(df, os.path.join(output_folder, "confidence_interval.png"))
    else:
        log_error("No data was successfully loaded or all CSVs were empty.")
