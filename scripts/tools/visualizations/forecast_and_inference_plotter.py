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
Title       : Forecast and Inference Plotter (v{version})
Author      : Nathanael Sheean
Date        : 20 April 2025

Description:
    Visual diagnostics and statistical evaluation for Amp_Load LSTM models.
    ▸ Pipeline A: Forecast Evaluation – Accuracy & residuals grouped by temperature
    ▸ Pipeline B: Inference Diagnostics – LSTM inference by spatial, z-score, and fault indicators
    ▸ Outputs include CI bounds, KDE overlays, outlier flags, and statistical plots to PLOTS_FOLDER.
===============================================================================
""".format(version=__version__)

# ========================
# Section 0 – Imports
# ========================

import os
import sys
import yaml
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats
from scipy.stats import gaussian_kde
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

sys.path.append(str(Path(__file__).resolve().parents[3]))

from scripts.modeling.utils.logger import setup_logger

from config.env_config import (
    FORECAST_OUTPUT_FOLDER,
    FORECAST_RESULT_FOLDER,
    PLOTS_FOLDER,
    FORECAST_DRIFT_FOLDER,
    STATE_VECTOR_CONFIG
)

# Load state_vector_config.yaml from env_config path
with open(STATE_VECTOR_CONFIG, "r") as f:
    YAML_CONFIG = yaml.safe_load(f)

FORECAST_REQUIRED_FIELDS = set(YAML_CONFIG.get("forecast_features", []))
INFERENCE_REQUIRED_FIELDS = set(YAML_CONFIG.get("inference_features", []))

logger = setup_logger("forecast_plotter")

# -----------------------------------------------------------------------
# 1) Initial Data Loaders – Forecast (Pipeline A) and Inference (Pipeline B)
# -----------------------------------------------------------------------

def load_forecast_data():
    """
    Loads all forecast_Amp_Load_*.csv files for LSTM model training evaluation.
    Validates against forecast_features schema from state_vector_config.yaml.
    """
    forecast_files = sorted([
        f for f in FORECAST_OUTPUT_FOLDER.glob("forecast_Amp_Load_*.csv")
        if "merged_latest" not in f.name.lower()
    ])
    logger.info(f"[LOAD] Forecast files loaded: {[f.name for f in forecast_files]}")
    if not forecast_files:
        logger.error("[LOAD] No forecast CSV files found in Forecasts/.")
        return pd.DataFrame()

    all_dfs = []
    for f in forecast_files:
        try:
            df = pd.read_csv(f, parse_dates=["timestamp"])
            missing = FORECAST_REQUIRED_FIELDS - set(df.columns)
            if missing:
                logger.warning(f"[LOAD] Missing forecast fields in {f.name}: {sorted(missing)}. Skipping.")
                continue
            all_dfs.append(df)
        except Exception as e:
            logger.error(f"[LOAD] Failed to read forecast file {f.name}: {e}")

    if not all_dfs:
        logger.error("[LOAD] No valid forecast files loaded.")
        return pd.DataFrame()

    merged_df = pd.concat(all_dfs, ignore_index=True)
    logger.info(f"[LOAD] Loaded {len(merged_df)} rows from {len(all_dfs)} forecast files.")
    return merged_df


def load_inference_data():
    """
    Loads all inference_Amp_Load_*.csv files for post-training validation analysis.
    Validates against inference_features schema from state_vector_config.yaml.
    """
    inference_files = sorted([
        f for f in FORECAST_RESULT_FOLDER.glob("inference_Amp_Load_*.csv")
        if "merged_latest" not in f.name.lower()
    ])
    logger.info(f"[LOAD] Inference files loaded: {[f.name for f in inference_files]}")

    if not inference_files:
        logger.error("[LOAD] No inference CSV files found in ForecastResults/.")
        return pd.DataFrame()

    all_dfs = []
    for f in inference_files:
        try:
            df = pd.read_csv(f, parse_dates=["timestamp"])
            missing = INFERENCE_REQUIRED_FIELDS - set(df.columns)
            if missing:
                logger.warning(f"[LOAD] Missing inference fields in {f.name}: {sorted(missing)}. Skipping.")
                continue
            all_dfs.append(df)
        except Exception as e:
            logger.error(f"[LOAD] Failed to read inference file {f.name}: {e}")

    if not all_dfs:
        logger.error("[LOAD] No valid inference files loaded.")
        return pd.DataFrame()

    merged_df = pd.concat(all_dfs, ignore_index=True)
    logger.info(f"[LOAD] Loaded {len(merged_df)} rows from {len(all_dfs)} inference files.")
    return merged_df

# -----------------------------------------------------------------------
# 2a) Time Series Plot with CI (Forecast)
# -----------------------------------------------------------------------

def plot_forecast_timeseries(df_panel, panel_id):
    """
    Time series plot of Amp_Load_true vs Amp_Load_pred with 95% confidence interval (CI).
    """
    df_panel = df_panel.sort_values("timestamp").copy()
    df_panel["residual"] = df_panel["Amp_Load_true"] - df_panel["Amp_Load_pred"]
    rolling_std = df_panel["residual"].rolling(window=24, min_periods=1).std()
    df_panel["CI_upper"] = df_panel["Amp_Load_pred"] + 1.96 * rolling_std
    df_panel["CI_lower"] = df_panel["Amp_Load_pred"] - 1.96 * rolling_std

    plt.figure(figsize=(14, 6))
    plt.plot(df_panel["timestamp"], df_panel["Amp_Load_true"], label="Ground Truth", color="black")
    plt.plot(df_panel["timestamp"], df_panel["Amp_Load_pred"], label="Forecast", color="blue")
    plt.fill_between(df_panel["timestamp"], df_panel["CI_lower"], df_panel["CI_upper"],
                     color="blue", alpha=0.2, label="95% CI")
    plt.xlabel("Timestamp")
    plt.ylabel("Amp_Load (Amps)")
    plt.title(f"Forecast CI Envelope — Panel {panel_id}")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()

    out_path = PLOTS_FOLDER / f"forecast_ci_timeseries_panel_{panel_id}.png"
    plt.savefig(out_path)
    plt.close()
    logger.info(f"[PLOT] Forecast CI Time Series Saved: {out_path}")


# -----------------------------------------------------------------------
# 2b) Residual Time Series (Forecast)
# -----------------------------------------------------------------------

def plot_residual_timeseries(df_panel, panel_id):
    """
    Line plot of forecast residuals over time (True - Forecast).
    """
    df_panel["residual"] = df_panel["Amp_Load_true"] - df_panel["Amp_Load_pred"]

    plt.figure(figsize=(14, 4))
    plt.plot(df_panel["timestamp"], df_panel["residual"], color="crimson", label="Residual")
    plt.axhline(0, color="black", linestyle="--", linewidth=1)
    plt.title(f"Forecast Residuals Over Time — Panel {panel_id}")
    plt.xlabel("Timestamp")
    plt.ylabel("Residual (True - Forecast)")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()

    out_path = PLOTS_FOLDER / f"forecast_residual_timeseries_panel_{panel_id}.png"
    plt.savefig(out_path)
    plt.close()
    logger.info(f"[PLOT] Residual time series saved: {out_path}")


# -----------------------------------------------------------------------
# 2c) Histogram + KDE of Forecast Residuals
# -----------------------------------------------------------------------

def plot_residual_histogram_kde(df_panel, panel_id):
    """
    Enhanced histogram showing residual distribution with KDE overlay.
    """
    df_panel["residual"] = df_panel["Amp_Load_true"] - df_panel["Amp_Load_pred"]
    residuals = df_panel["residual"].dropna()

    if residuals.empty:
        logger.warning(f"[HIST] No residuals for Panel {panel_id}. Skipping.")
        return

    plt.figure(figsize=(12, 5))
    sns.histplot(residuals, bins=50, kde=True, color="purple", alpha=0.6, edgecolor='black')
    plt.axvline(residuals.mean(), color="black", linestyle="--", label=f"Mean: {residuals.mean():.2f}")
    plt.axvline(residuals.median(), color="gray", linestyle=":", label=f"Median: {residuals.median():.2f}")
    plt.title(f"Forecast Residual Histogram + KDE — Panel {panel_id}")
    plt.xlabel("Residual (True - Predicted)")
    plt.ylabel("Density")
    plt.legend()
    plt.tight_layout()

    out_path = PLOTS_FOLDER / f"forecast_residual_histogram_kde_panel_{panel_id}.png"
    plt.savefig(out_path)
    plt.close()
    logger.info(f"[PLOT] Residual KDE saved: {out_path}")


# -----------------------------------------------------------------------
# 2d) Q-Q Plot (Forecast Residuals)
# -----------------------------------------------------------------------

def plot_qq_residual(df_panel, panel_id):
    """
    Q-Q plot to assess normality of forecast residuals.
    """
    df_panel["residual"] = df_panel["Amp_Load_true"] - df_panel["Amp_Load_pred"]
    residuals = df_panel["residual"].dropna()

    if residuals.empty:
        logger.warning(f"[Q-Q] Skipping Q-Q plot for {panel_id} (no residuals).")
        return

    plt.figure(figsize=(6, 6))
    stats.probplot(residuals, dist="norm", plot=plt)
    plt.title(f"Q-Q Plot — Forecast Residuals (Panel {panel_id})")
    plt.xlabel("Theoretical Quantiles")
    plt.ylabel("Observed Residuals")
    plt.tight_layout()

    out_path = PLOTS_FOLDER / f"forecast_qqplot_residuals_panel_{panel_id}.png"
    plt.savefig(out_path)
    plt.close()
    logger.info(f"[PLOT] Q-Q plot saved: {out_path}")


# -----------------------------------------------------------------------
# 2e) Boxplots by Category (Panel Type / Floor Level)
# -----------------------------------------------------------------------

def plot_residual_boxplot_by_category(df, category):
    """
    Boxplot of residuals by specified category (e.g., panel_type or floor_level).
    """
    if category not in df.columns:
        logger.warning(f"[BOXPLOT] Missing category column: {category}")
        return

    df = df.copy()
    df["residual"] = df["Amp_Load_true"] - df["Amp_Load_pred"]

    plt.figure(figsize=(14, 6))
    sns.boxplot(data=df, x=category, y="residual", palette="Set2", showfliers=True)
    plt.xticks(rotation=45, ha="right")
    plt.xlabel(category.replace("_", " ").title())
    plt.ylabel("Forecast Residual (True - Predicted)")
    plt.title(f"Residual Spread by {category.replace('_', ' ').title()}")
    plt.tight_layout()

    out_path = PLOTS_FOLDER / f"forecast_boxplot_residuals_by_{category}.png"
    plt.savefig(out_path)
    plt.close()
    logger.info(f"[PLOT] Boxplot by {category} saved: {out_path}")


# -----------------------------------------------------------------------
# 2f) CI Bound Export + Outlier Flag (Forecast)
# -----------------------------------------------------------------------

def export_ci_and_outliers(df_panel, panel_id):
    """
    Exports confidence bounds and outlier flags using rolling 95% CI on residuals.
    """
    df_panel = df_panel.sort_values("timestamp").copy()
    df_panel["residual"] = df_panel["Amp_Load_true"] - df_panel["Amp_Load_pred"]
    rolling_std = df_panel["residual"].rolling(window=24, min_periods=1).std()

    df_panel["CI_upper"] = df_panel["Amp_Load_pred"] + 1.96 * rolling_std
    df_panel["CI_lower"] = df_panel["Amp_Load_pred"] - 1.96 * rolling_std
    df_panel["is_outlier"] = ((df_panel["Amp_Load_true"] > df_panel["CI_upper"]) |
                               (df_panel["Amp_Load_true"] < df_panel["CI_lower"])).astype(int)

    export_cols = ["timestamp", "Amp_Load_true", "Amp_Load_pred", "residual", "CI_lower", "CI_upper", "is_outlier"]
    out_path = PLOTS_FOLDER / f"forecast_ci_and_outliers_panel_{panel_id}.csv"
    df_panel[export_cols].to_csv(out_path, index=False)
    logger.info(f"[EXPORT] CI bounds + outlier flags saved: {out_path}")

# -----------------------------------------------------------------------
# 3a) Metrics Calculator per Temp Bin (MAE, RMSE, R²)
# -----------------------------------------------------------------------

def calculate_forecast_metrics(df_bin, bin_label):
    """
    Calculates and logs MAE, RMSE, and R² for a given temperature bin.
    """
    try:
        y_true = df_bin["Amp_Load_true"]
        y_pred = df_bin["Amp_Load_pred"]

        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        r2 = float(r2_score(y_true, y_pred))

        metrics_df = pd.DataFrame({
            "Temperature_Bin": [bin_label],
            "MAE": [round(mae, 3)],
            "RMSE": [round(rmse, 3)],
            "R_squared": [round(r2, 3)]
        })

        path = PLOTS_FOLDER / f"forecast_metrics_tempbin_{bin_label}.csv"
        metrics_df.to_csv(path, index=False)
        logger.info(f"[METRICS] Forecast metrics saved for bin '{bin_label}': {path}")
        return metrics_df

    except Exception as e:
        logger.warning(f"[METRICS ERROR] Failed for bin '{bin_label}': {e}")
        return pd.DataFrame()

# -----------------------------------------------------------------------
# 3b) Combined Export of All Forecast Metrics
# -----------------------------------------------------------------------

def export_all_forecast_metrics(metrics_list):
    """
    Merges all per-bin metric DataFrames and writes to summary CSV.
    """
    if not metrics_list:
        logger.warning("[EXPORT] No forecast metrics to export.")
        return pd.DataFrame()

    combined = pd.concat(metrics_list, ignore_index=True)
    out_path = PLOTS_FOLDER / "forecast_metrics_all_bins.csv"
    combined.to_csv(out_path, index=False)
    logger.info(f"[EXPORT] All forecast metrics exported: {out_path}")
    return combined


# -----------------------------------------------------------------------
# 3c) Scalar MAE Bar Chart by Temperature Bin
# -----------------------------------------------------------------------

def plot_forecast_mae_by_bin(metrics_df):
    """
    Horizontal bar plot of MAE across forecast temperature bins.
    """
    if metrics_df.empty or "MAE" not in metrics_df.columns or "Temperature_Bin" not in metrics_df.columns:
        logger.warning("[PLOT] Forecast MAE bar chart skipped due to missing fields.")
        return

    df = metrics_df.sort_values("MAE", ascending=True)

    plt.figure(figsize=(9, 5))
    sns.barplot(data=df, x="MAE", y="Temperature_Bin", palette="Blues_r")
    plt.xlabel("Mean Absolute Error (MAE)")
    plt.ylabel("Temperature Bin")
    plt.title("Forecast MAE by Temperature Bin")
    plt.grid(True, axis='x', linestyle='--', alpha=0.4)
    plt.tight_layout()

    out_path = PLOTS_FOLDER / "forecast_mae_by_temperature_bin.png"
    plt.savefig(out_path)
    plt.close()
    logger.info(f"[PLOT] Forecast MAE plot saved: {out_path}")

# -----------------------------------------------------------------------
# 3d) Export Residual Diagnostics – CI Bounds, KDE Samples, Outliers
# -----------------------------------------------------------------------

def export_residual_diagnostics(df_panel, panel_id):
    """
    Exports residual diagnostics:
    - Rolling CI bounds (95%)
    - KDE distribution (CSV)
    - IQR-based outlier flags (CSV)
    """
    df = df_panel.copy()
    df["residual"] = df["Amp_Load_true"] - df["Amp_Load_pred"]

    # CI bounds
    rolling_std = df["residual"].rolling(window=24, min_periods=1).std()
    df["CI_upper"] = df["Amp_Load_pred"] + 1.96 * rolling_std
    df["CI_lower"] = df["Amp_Load_pred"] - 1.96 * rolling_std

    # IQR-based outlier detection
    q1 = df["residual"].quantile(0.25)
    q3 = df["residual"].quantile(0.75)
    iqr = q3 - q1
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr
    df["is_outlier"] = ((df["residual"] < lower_fence) | (df["residual"] > upper_fence)).astype(int)

    # KDE export
    try:
        kde = gaussian_kde(df["residual"].dropna())
        kde_x = np.linspace(df["residual"].min(), df["residual"].max(), 200)
        kde_y = kde(kde_x)
        kde_df = pd.DataFrame({"kde_x": kde_x, "kde_density": kde_y})
        kde_path = PLOTS_FOLDER / f"kde_residual_shape_panel_{panel_id}.csv"
        kde_df.to_csv(kde_path, index=False)
        logger.info(f"[EXPORT] Saved KDE density for {panel_id}: {kde_path}")
    except Exception as e:
        logger.warning(f"[EXPORT] KDE export failed for {panel_id}: {e}")

    # Full diagnostic export
    diag_path = PLOTS_FOLDER / f"residual_diagnostics_panel_{panel_id}.csv"
    df[["timestamp", "Amp_Load_true", "Amp_Load_pred", "residual", "CI_lower", "CI_upper", "is_outlier"]].to_csv(diag_path, index=False)
    logger.info(f"[EXPORT] Residual diagnostics saved: {diag_path}")

# -----------------------------------------------------------------------
# 4a) Run Forecast Evaluation Pipeline (Grouped by Temperature Bin)
# -----------------------------------------------------------------------

def run_forecast_evaluation_pipeline():
    """
    Full Pipeline A: Forecast Evaluation grouped by temperature bins.
    Outputs diagnostic plots, metrics, and residuals per bin.
    """
    df_forecast = load_forecast_data()
    if df_forecast.empty:
        logger.error("[PIPELINE A] Forecast data load failed. Skipping.")
        return

    if not {"Amp_Load_true", "Amp_Load_pred", "temperature_value"}.issubset(df_forecast.columns):
        logger.error("[PIPELINE A] Required columns missing in forecast data.")
        return

    # Create residual field
    df_forecast["Amp_Load_residual"] = df_forecast["Amp_Load_true"] - df_forecast["Amp_Load_pred"]

    # Bin temperature ranges
    bins = [-np.inf, 0, 10, 20, 30, np.inf]
    labels = ['Freezing', 'Cold', 'Mild', 'Warm', 'Hot']
    df_forecast["temp_bin"] = pd.cut(df_forecast["temperature_value"], bins=bins, labels=labels)

    metrics_all = []
    for bin_label in df_forecast["temp_bin"].dropna().unique():
        df_bin = df_forecast[df_forecast["temp_bin"] == bin_label].copy()

        # Residual Hist + KDE + Q-Q
        plot_residual_histogram_kde(df_bin, panel_id=f"tempbin_{bin_label}")
        plot_qq_residual(df_bin, panel_id=f"tempbin_{bin_label}")

        # Residual CI & Outlier Export
        export_ci_and_outliers(df_bin, panel_id=f"tempbin_{bin_label}")
        export_residual_diagnostics(df_bin, panel_id=f"tempbin_{bin_label}")

        # Metrics
        mdf = calculate_forecast_metrics(df_bin, bin_label)
        if not mdf.empty:
            metrics_all.append(mdf)

    # Merge metrics and plot summary
    if metrics_all:
        combined_metrics = export_all_forecast_metrics(metrics_all)
        plot_forecast_mae_by_bin(combined_metrics)

    # Additional boxplots by structural category
    if "panel_type" in df_forecast.columns:
        plot_residual_boxplot_by_category(df_forecast, category="panel_type")
    if "floor_level" in df_forecast.columns:
        plot_residual_boxplot_by_category(df_forecast, category="floor_level")

    # Residual heatmap by hour × panel_type
    if {"hour", "panel_type"}.issubset(df_forecast.columns):
        plot_heatmap_hourly_residual(df_forecast)

    logger.info("[PIPELINE A] Forecast diagnostics completed.")

# -----------------------------------------------------------------------
# 4b) Combined Evaluation Metrics Export (All Panels)
# -----------------------------------------------------------------------

def export_metrics_all(metrics_list):
    """
    Concatenates and saves all per-temperature-bin metrics to a summary CSV.
    Used for project-level evaluation and integration with thesis tables.
    """
    if not metrics_list:
        logger.warning("[EXPORT] Metrics list is empty. Skipping summary export.")
        return pd.DataFrame()

    metrics_df = pd.concat(metrics_list, ignore_index=True)

    # Ensure rounding for consistency
    for col in ["MAE", "RMSE", "R_squared"]:
        if col in metrics_df.columns:
            metrics_df[col] = metrics_df[col].apply(lambda x: round(x, 3))


    summary_path = PLOTS_FOLDER / "forecast_tempbin_metrics_summary.csv"
    metrics_df.to_csv(summary_path, index=False)

    logger.info(f"[EXPORT] Saved full temperature-bin metrics summary to: {summary_path}")
    return metrics_df

# -----------------------------------------------------------------------
# 4c) Residual Heatmap by Hour × Panel Type (Forecast)
# -----------------------------------------------------------------------

def plot_heatmap_hourly_residual(df):
    """
    Generates a heatmap of average absolute residuals grouped by hour of day and panel type.

    Reveals whether forecast error varies systematically across daily cycles and panel categories.

    Requirements:
        - 'hour', 'panel_type', 'Amp_Load_true', 'Amp_Load_pred' must exist in df.
    """
    required_cols = {"hour", "panel_type", "Amp_Load_true", "Amp_Load_pred"}
    if not required_cols.issubset(df.columns):
        logger.warning(f"[HEATMAP] Missing columns for hourly residual heatmap: {required_cols - set(df.columns)}")
        return

    df = df.copy()
    df["residual_abs"] = np.abs(df["Amp_Load_true"] - df["Amp_Load_pred"])

    pivot_table = df.pivot_table(
        index="hour",
        columns="panel_type",
        values="residual_abs",
        aggfunc="mean"
    )

    plt.figure(figsize=(14, 6))
    sns.heatmap(
        pivot_table,
        cmap="coolwarm",
        annot=False,
        linewidths=0.5,
        linecolor="gray",
        cbar_kws={"label": "Mean Absolute Residual (Amps)"},
        mask=pivot_table.isnull()
    )

    plt.title("Forecast Residual Heatmap: Hour × Panel Type")
    plt.xlabel("Panel Type")
    plt.ylabel("Hour of Day")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()

    plot_path = PLOTS_FOLDER / "forecast_residual_heatmap_hour_by_panel_type.png"
    plt.savefig(plot_path)
    plt.close()
    logger.info(f"[PLOT] Hourly residual heatmap saved: {plot_path}")

# -----------------------------------------------------------------------
# 5) Forecast Drift Analysis – Monthly Patterns and Sensor Variance
# -----------------------------------------------------------------------

def run_forecast_drift_visuals():
    """
    Loads and visualizes monthly drift scores for Amp_Load forecasts.
    Drift is computed outside this script and logged in forecast_drift_log.csv.
    Visual outputs include:
        ▸ Line plot of monthly drift scores (Amp_Load)
        ▸ Boxplot of drift variance by sensor_type
    """
    drift_path = FORECAST_DRIFT_FOLDER / "forecast_drift_log.csv"

    if not drift_path.exists():
        logger.warning(f"[DRIFT] Forecast drift log not found: {drift_path}")
        return

    try:
        df_drift = pd.read_csv(drift_path)
    except Exception as e:
        logger.error(f"[DRIFT] Failed to load drift CSV: {e}")
        return

    required = {"sensor_type", "month", "drift_score"}
    if not required.issubset(df_drift.columns):
        logger.error(f"[DRIFT] Required columns missing from forecast_drift_log.csv: {required - set(df_drift.columns)}")
        return

    # Attempt month parsing
    try:
        df_drift["month"] = pd.to_datetime(df_drift["month"], format="%Y-%m")
    except Exception:
        logger.warning("[DRIFT] Could not convert 'month' column to datetime.")

    # Filter to Amp_Load only
    df_amp = df_drift[df_drift["sensor_type"] == "Amp_Load"].copy()
    if df_amp.empty:
        logger.warning("[DRIFT] No Amp_Load rows found in drift log.")
        return

    # Line plot of drift score over time
    plt.figure(figsize=(12, 5))
    plt.plot(df_amp["month"], df_amp["drift_score"], marker="o", linestyle="-", color="darkblue", label="Amp_Load Drift")
    plt.title("Monthly Forecast Drift Score — Amp_Load")
    plt.xlabel("Month")
    plt.ylabel("Drift Score")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    drift_ts_path = PLOTS_FOLDER / "forecast_drift_score_amp_load.png"
    plt.savefig(drift_ts_path)
    plt.close()
    logger.info(f"[DRIFT] Saved Amp_Load drift time series: {drift_ts_path}")

    # Boxplot of drift by sensor type
    plt.figure(figsize=(10, 5))
    sns.boxplot(data=df_drift, x="sensor_type", y="drift_score", palette="Set2")
    plt.title("Forecast Drift Score Distribution by Sensor Type")
    plt.xlabel("Sensor Type")
    plt.ylabel("Drift Score")
    plt.grid(True, axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    drift_box_path = PLOTS_FOLDER / "forecast_drift_by_sensor_type.png"
    plt.savefig(drift_box_path)
    plt.close()
    logger.info(f"[DRIFT] Saved sensor-type drift boxplot: {drift_box_path}")

# -----------------------------------------------------------------------
# 6) Inference Diagnostics – Temperature-Binned LSTM Inference Evaluation
# -----------------------------------------------------------------------

def run_inference_diagnostics(df_infer):
    """
    Executes Pipeline B: Standard Inference Diagnostics using LSTM inference outputs.
    Groups predictions by temperature bins and generates:
        ▸ Time series plots
        ▸ KDE histograms
        ▸ Q-Q plots
        ▸ Hourly scatter plots
    """
    if df_infer.empty:
        logger.warning("[PIPELINE B] Empty inference DataFrame received.")
        return

    if not {"Amp_Load_pred", "temperature"}.issubset(df_infer.columns):
        logger.error("[PIPELINE B] Required columns missing in inference data.")
        return

    # Bin temperature values
    bins = [-np.inf, 32, 50, 65, 80, np.inf]
    labels = ["Freezing", "Cold", "Mild", "Warm", "Hot"]
    df_infer["temp_bin"] = pd.cut(df_infer["temperature"], bins=bins, labels=labels)

    for bin_label in df_infer["temp_bin"].dropna().unique():
        df_bin = df_infer[df_infer["temp_bin"] == bin_label].copy()

        # Time Series Plot
        plt.figure(figsize=(12, 4))
        plt.plot(df_bin["timestamp"], df_bin["Amp_Load_pred"], color="darkorange", label="Amp_Load_pred")
        plt.title(f"Inference Time Series – Temp Bin: {bin_label}")
        plt.xlabel("Timestamp")
        plt.ylabel("Amp_Load (Predicted)")
        plt.xticks(rotation=45)
        plt.tight_layout()
        ts_path = PLOTS_FOLDER / f"inference_timeseries_tempbin_{bin_label}.png"
        plt.savefig(ts_path)
        plt.close()
        logger.info(f"[PIPELINE B] Saved time series: {ts_path}")

        # Scatter vs Hour
        if "hour" in df_bin.columns:
            plt.figure(figsize=(10, 4))
            plt.scatter(df_bin["hour"], df_bin["Amp_Load_pred"], alpha=0.5, s=12, color="steelblue")
            plt.title(f"Amp_Load_pred vs Hour – Temp Bin: {bin_label}")
            plt.xlabel("Hour of Day")
            plt.ylabel("Amp_Load (Predicted)")
            plt.tight_layout()
            scatter_path = PLOTS_FOLDER / f"inference_scatter_hour_tempbin_{bin_label}.png"
            plt.savefig(scatter_path)
            plt.close()
            logger.info(f"[PIPELINE B] Saved hourly scatter: {scatter_path}")

        # KDE Histogram
        if not df_bin["Amp_Load_pred"].dropna().empty:
            plt.figure(figsize=(10, 4))
            kde = gaussian_kde(df_bin["Amp_Load_pred"].dropna())
            values = np.linspace(df_bin["Amp_Load_pred"].min(), df_bin["Amp_Load_pred"].max(), 200)
            plt.hist(df_bin["Amp_Load_pred"], bins=40, alpha=0.5, color="green", label="Histogram", density=True)
            plt.plot(values, kde(values), color="black", linewidth=2, label="KDE")
            plt.title(f"Amp_Load_pred Distribution – Temp Bin: {bin_label}")
            plt.xlabel("Amp_Load (Predicted)")
            plt.ylabel("Density")
            plt.legend()
            plt.tight_layout()
            kde_path = PLOTS_FOLDER / f"inference_kde_tempbin_{bin_label}.png"
            plt.savefig(kde_path)
            plt.close()
            logger.info(f"[PIPELINE B] Saved KDE histogram: {kde_path}")

        # Q-Q Plot
        try:
            plt.figure(figsize=(6, 6))
            stats.probplot(df_bin["Amp_Load_pred"].dropna(), dist="norm", plot=plt)
            plt.title(f"Q-Q Plot: Inference Predictions (Temp Bin: {bin_label})")
            plt.tight_layout()
            qq_path = PLOTS_FOLDER / f"inference_qqplot_tempbin_{bin_label}.png"
            plt.savefig(qq_path)
            plt.close()
            logger.info(f"[PIPELINE B] Saved Q-Q plot: {qq_path}")
        except Exception as e:
            logger.warning(f"[PIPELINE B] Q-Q plot failed for {bin_label}: {e}")

    logger.info("[PIPELINE B] Temperature-binned inference diagnostics completed.")

# -----------------------------------------------------------------------
# 7) Enhanced Inference Diagnostics – Z-Scores, Faults, HVAC, and Spatial Trends
# -----------------------------------------------------------------------

def run_enhanced_inference_diagnostics(df_infer):
    """
    Executes Pipeline B+:
    Enhanced Inference Diagnostics using fields from inference_features.
    Includes visualizations by:
        ▸ Z-scores (Amp_Zscore, Temp_Zscore)
        ▸ Fault states (fault_active)
        ▸ HVAC flags (temp_warning_status)
        ▸ Spatial dimensions (Elevation_z, Latitude_y, floor_level)
    """
    if df_infer.empty:
        logger.warning("[PIPELINE B+] Empty inference DataFrame received.")
        return

    # 1. Amp_Zscore vs Amp_Load_pred
    if "Amp_Zscore" in df_infer.columns:
        plt.figure(figsize=(10, 5))
        sns.scatterplot(data=df_infer, x="Amp_Zscore", y="Amp_Load_pred", hue="Amp_Zscore", palette="coolwarm", legend=False)
        plt.axhline(0, linestyle="--", color="gray", alpha=0.6)
        plt.title("Amp_Load_pred vs Amp_Zscore")
        plt.xlabel("Amp Z-Score")
        plt.ylabel("Predicted Amp_Load")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_amp_zscore.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved Amp_Zscore scatter: {path}")

    # 2. Temp_Zscore vs Amp_Load_pred
    if "Temp_Zscore" in df_infer.columns:
        plt.figure(figsize=(10, 5))
        sns.scatterplot(data=df_infer, x="Temp_Zscore", y="Amp_Load_pred", hue="Temp_Zscore", palette="Spectral", legend=False)
        plt.axhline(0, linestyle="--", color="gray", alpha=0.6)
        plt.title("Amp_Load_pred vs Temp_Zscore")
        plt.xlabel("Temperature Z-Score")
        plt.ylabel("Predicted Amp_Load")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_temp_zscore.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved Temp_Zscore scatter: {path}")

    # 3. fault_active boxplot
    if "fault_active" in df_infer.columns:
        plt.figure(figsize=(9, 5))
        sns.boxplot(data=df_infer, x="fault_active", y="Amp_Load_pred", palette="muted")
        plt.title("Amp_Load Predictions by Fault State")
        plt.xlabel("Fault Active (0 = No, 1 = Yes)")
        plt.ylabel("Predicted Amp_Load")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_fault_active.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved fault_active boxplot: {path}")

    # 4. temp_warning_status boxplot
    if "temp_warning_status" in df_infer.columns:
        plt.figure(figsize=(9, 5))
        sns.boxplot(data=df_infer, x="temp_warning_status", y="Amp_Load_pred", palette="cool")
        plt.title("Predictions Under Temperature Warning Conditions")
        plt.xlabel("Temperature Warning Flag")
        plt.ylabel("Predicted Amp_Load")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_temp_warning.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved temp_warning_status boxplot: {path}")

    # 5. Elevation_z scatter
    if "Elevation_z" in df_infer.columns:
        plt.figure(figsize=(10, 5))
        sns.scatterplot(data=df_infer, x="Elevation_z", y="Amp_Load_pred", hue="Amp_Load_pred", palette="viridis", legend=False)
        plt.title("Inference Predictions by Elevation")
        plt.xlabel("Elevation (meters)")
        plt.ylabel("Amp_Load Predicted")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_elevation.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved Elevation_z scatter: {path}")

    # 6. Latitude_y scatter
    if "Latitude_y" in df_infer.columns:
        plt.figure(figsize=(10, 5))
        sns.scatterplot(data=df_infer, x="Latitude_y", y="Amp_Load_pred", hue="Amp_Load_pred", palette="plasma", legend=False)
        plt.title("Inference Predictions by Latitude")
        plt.xlabel("Latitude")
        plt.ylabel("Amp_Load Predicted")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_latitude.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved Latitude_y scatter: {path}")

    # 7. floor_level boxplot
    if "floor_level" in df_infer.columns:
        plt.figure(figsize=(10, 6))
        sns.boxplot(data=df_infer, x="floor_level", y="Amp_Load_pred", palette="Set3")
        plt.title("Inference Predictions by Floor Level")
        plt.xlabel("Floor Level")
        plt.ylabel("Amp_Load Predicted")
        plt.tight_layout()
        path = PLOTS_FOLDER / "inference_amp_pred_by_floor.png"
        plt.savefig(path)
        plt.close()
        logger.info(f"[PIPELINE B+] Saved floor_level boxplot: {path}")

    logger.info("[PIPELINE B+] Enhanced inference diagnostics completed.")

# -----------------------------------------------------------------------
# 8a) Temperature-Binned Forecast Residual and MAE Charts
# -----------------------------------------------------------------------

def run_temperature_grouped_forecast_charts(df_forecast):
    """
    Creates boxplots and bar charts of Amp_Load residuals grouped by temperature bins.
    Focuses on evaluating forecast error patterns across temperature gradients.
    """
    if 'temperature_value' not in df_forecast.columns or 'Amp_Load_residual' not in df_forecast.columns:
        logger.warning("[TEMP] Missing temperature_value or Amp_Load_residual columns.")
        return

    # Define temperature bins
    bins = [-np.inf, 0, 10, 20, 30, np.inf]
    labels = ['Freezing', 'Cold', 'Mild', 'Warm', 'Hot']
    df_forecast['Temp_Bin'] = pd.cut(df_forecast['temperature_value'], bins=bins, labels=labels)

    # Boxplot of residuals by temp bin
    plt.figure(figsize=(10, 6))
    sns.boxplot(data=df_forecast, x='Temp_Bin', y='Amp_Load_residual', palette='coolwarm')
    plt.axhline(0, linestyle='--', color='gray', alpha=0.6)
    plt.title("Forecast Residuals by Temperature Bin")
    plt.xlabel("Temperature Bin")
    plt.ylabel("Amp_Load Residual")
    plt.grid(True, axis='y', linestyle='--', alpha=0.4)
    plt.tight_layout()
    path_box = PLOTS_FOLDER / "forecast_residuals_by_temperature_bin.png"
    plt.savefig(path_box)
    plt.close()
    logger.info(f"[PLOT] Temperature-binned residual boxplot saved: {path_box}")

    # MAE barplot by temp bin
    mae_by_bin = df_forecast.groupby('Temp_Bin')["Amp_Load_residual"].apply(lambda r: np.mean(np.abs(r))).reset_index()
    mae_by_bin.rename(columns={"Amp_Load_residual": "MAE"}, inplace=True)

    plt.figure(figsize=(9, 5))
    sns.barplot(data=mae_by_bin, x='Temp_Bin', y='MAE', palette='RdBu')
    plt.title("Mean Absolute Error by Temperature Bin")
    plt.xlabel("Temperature Bin")
    plt.ylabel("MAE (Amps)")
    plt.grid(True, axis='y', linestyle='--', alpha=0.5)
    plt.tight_layout()
    path_mae = PLOTS_FOLDER / "forecast_mae_by_temperature_bin.png"
    plt.savefig(path_mae)
    plt.close()
    logger.info(f"[PLOT] Temperature-binned MAE barplot saved: {path_mae}")

# -----------------------------------------------------------------------
# 8b) Geospatial Forecast Residual Plots (Lat/Lon + Elevation)
# -----------------------------------------------------------------------

def run_geospatial_forecast_plots(df_forecast):
    """
    Visualizes residuals spatially using:
        - Latitude and Longitude
        - Elevation
    """
    required = {'Amp_Load_residual', 'Latitude_y', 'Longitude_x', 'Elevation_z'}
    if not required.issubset(df_forecast.columns):
        logger.warning(f"[GEO] Missing spatial fields: {required - set(df_forecast.columns)}")
        return

    # Lat/Lon Scatter
    plt.figure(figsize=(10, 6))
    scatter = plt.scatter(
        df_forecast["Longitude_x"], df_forecast["Latitude_y"],
        c=df_forecast["Amp_Load_residual"], cmap="coolwarm", edgecolor="k", s=60
    )
    plt.colorbar(scatter, label="Amp_Load Residual")
    plt.title("Forecast Residuals by Latitude/Longitude")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    path_latlon = PLOTS_FOLDER / "forecast_residuals_geospatial_latlon.png"
    plt.savefig(path_latlon)
    plt.close()
    logger.info(f"[PLOT] Geospatial Lat/Lon plot saved: {path_latlon}")

    # Elevation Scatter
    plt.figure(figsize=(10, 5))
    sns.scatterplot(
        data=df_forecast,
        x='Elevation_z', y='Amp_Load_residual',
        hue='Amp_Load_residual', palette='coolwarm', legend=False
    )
    plt.axhline(0, linestyle='--', color='gray', alpha=0.6)
    plt.title("Forecast Residuals by Elevation")
    plt.xlabel("Elevation (meters)")
    plt.ylabel("Amp_Load Residual")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    path_elev = PLOTS_FOLDER / "forecast_residuals_by_elevation.png"
    plt.savefig(path_elev)
    plt.close()
    logger.info(f"[PLOT] Elevation-residual plot saved: {path_elev}")

# -----------------------------------------------------------------------
# 8c) Comparative Summary – Forecast vs Inference Distributions
# -----------------------------------------------------------------------

def run_comparative_summary(df_forecast, df_infer):
    """
    Compares prediction distributions between forecast and inference pipelines.
    Produces KDE overlays and side-by-side boxplots.
    """
    if 'Amp_Load_pred' not in df_forecast.columns or 'Amp_Load_pred' not in df_infer.columns:
        logger.warning("[SUMMARY] Missing prediction columns. Skipping comparative summary.")
        return

    # Reset index to avoid reindexing errors
    df_forecast = df_forecast.reset_index(drop=True)
    df_infer = df_infer.reset_index(drop=True)

    # KDE Overlay
    plt.figure(figsize=(10, 6))
    sns.kdeplot(df_forecast["Amp_Load_pred"], label="Forecast", linewidth=2)
    sns.kdeplot(df_infer["Amp_Load_pred"], label="Inference", linewidth=2)
    plt.title("KDE: Forecast vs Inference Predictions")
    plt.xlabel("Amp_Load Predicted")
    plt.ylabel("Density")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    kde_path = PLOTS_FOLDER / "comparative_kde_forecast_vs_inference.png"
    plt.savefig(kde_path)
    plt.close()
    logger.info(f"[PLOT] Comparative KDE saved: {kde_path}")

    # Boxplot
    df_forecast["source"] = "Forecast"
    df_infer["source"] = "Inference"
    combined = pd.concat([
        df_forecast[["Amp_Load_pred", "source"]],
        df_infer[["Amp_Load_pred", "source"]]
    ], ignore_index=True)

    plt.figure(figsize=(9, 5))
    sns.boxplot(data=combined, x="source", y="Amp_Load_pred", palette="pastel")
    plt.title("Prediction Spread – Forecast vs Inference")
    plt.xlabel("Pipeline Stage")
    plt.ylabel("Amp_Load Predicted")
    plt.grid(True, axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    box_path = PLOTS_FOLDER / "comparative_boxplot_forecast_vs_inference.png"
    plt.savefig(box_path)
    plt.close()
    logger.info(f"[PLOT] Comparative boxplot saved: {box_path}")

# -----------------------------------------------------------------------
# 9) Main Controller – Forecast + Inference Diagnostic Entrypoint
# -----------------------------------------------------------------------

def main():
    """
    Executes all forecast and inference diagnostics:
        ▸ Forecast Evaluation by Temperature Bin
        ▸ Forecast Drift Analysis
        ▸ Inference Diagnostics (Standard + Enhanced)
        ▸ Comparative Forecast-Inference Summary
    """
    logger.info("==============================================================")
    logger.info("[MAIN] Executing BIMv3 Forecast + Inference Diagnostics")
    logger.info("--------------------------------------------------------------")

    df_forecast = pd.DataFrame()
    df_infer = pd.DataFrame()

    try:
        logger.info("[MAIN] Pipeline A – Forecast Evaluation...")
        df_forecast = load_forecast_data()
        if not df_forecast.empty:
            run_forecast_evaluation_pipeline()
            run_temperature_grouped_forecast_charts(df_forecast)
            run_geospatial_forecast_plots(df_forecast)
        logger.info("[MAIN] Forecast Evaluation Complete.")
    except Exception as e:
        logger.error(f"[MAIN ERROR] Forecast Evaluation failed: {e}")

    try:
        logger.info("[MAIN] Forecast Drift Analysis...")
        run_forecast_drift_visuals()
    except Exception as e:
        logger.error(f"[MAIN ERROR] Forecast Drift Analysis failed: {e}")

    try:
        logger.info("[MAIN] Pipeline B – Inference Diagnostics...")
        df_infer = load_inference_data()
        if not df_infer.empty:
            run_inference_diagnostics(df_infer)
            run_enhanced_inference_diagnostics(df_infer)
        logger.info("[MAIN] Inference Diagnostics Complete.")
    except Exception as e:
        logger.error(f"[MAIN ERROR] Inference Diagnostics failed: {e}")

    try:
        logger.info("[MAIN] Comparative Summary...")
        if not df_forecast.empty and not df_infer.empty:
            run_comparative_summary(df_forecast, df_infer)
        logger.info("[MAIN] Summary Comparison Complete.")
    except Exception as e:
        logger.error(f"[MAIN ERROR] Comparative Summary failed: {e}")

    logger.info("--------------------------------------------------------------")
    logger.info("[MAIN] All diagnostics and visualizations completed.")
    logger.info("==============================================================")


if __name__ == "__main__":
    main()
