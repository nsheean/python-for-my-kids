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
Title: Simulation Diagnostics Plotter (for BIMv3 IoT Sim Output)
Author: Nathanael Sheean
Date: April 2025

Description:
    Visualization utility to verify simulation realism from BIMv3's simulated
    IoT sensor outputs. Includes amp load curves, temperature drift, and
    fault frequency by panel type, as well as deeper temporal fault analyses.

Usage:
    - Can be run as a script or imported as a module.
    - Requires simulation output file path and optional panel ID for detailed view.
=================================================================================
""".format(version=__version__)

import argparse
import os

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")  # Use non-interactive backend
import re
import time

import matplotlib.pyplot as plt

from scipy.stats import linregress, f
from scipy.optimize import curve_fit
from scipy import stats

from scripts.modeling.utils.logger import log, log_error

# ---------------------------------------------------------------------
# 0) .png Timestamp Suffix Extraction
# ---------------------------------------------------------------------
def extract_timestamp_suffix(csv_path):
    """Extracts a timestamp-like suffix from filename for tagging PNGs."""
    try:
        fname = os.path.basename(csv_path)
        match = re.search(r"(\d{8}_\d{4})", fname)
        return match.group(1) if match else "unknown"
    except Exception as e:
        log_error(f"Failed to extract timestamp from filename: {e}")
        return "unknown"


# ---------------------------------------------------------------------
# 1) Load Simulated Sensor Data
# ---------------------------------------------------------------------
def load_simulated_data(csv_path):
    try:
        if not os.path.isfile(csv_path):
            raise FileNotFoundError(f"Simulation output not found: {csv_path}")
        df = pd.read_csv(csv_path, parse_dates=["timestamp"], low_memory=False)
        log(f"Simulation data loaded successfully: {csv_path} with {len(df)} rows.")
        return df
    except Exception as e:
        log_error(f"Error loading simulation output: {e}")
        return pd.DataFrame()


# ---------------------------------------------------------------------
# 1a) Substation Fault Timeline Plot
# ---------------------------------------------------------------------
def plot_substation_faults(df, output_dir=None, suffix="", show=False):
    try:
        start = time.time()

        # Filter for Substation Feeder Room Panel and fault_active = True
        df_sub = df[(df["panel_type"] == "Substation Feeder Room Panel")].copy()

        if df_sub.empty:
            log("[SUB] No substation feeder data found.")
            return

        # Mark timestamps where fault is active
        df_sub["fault_marker"] = df_sub["fault_active"].astype(int)
        df_sub = df_sub.sort_values("timestamp")

        fig, ax = plt.subplots(figsize=(12, 2))
        ax.plot(
            df_sub["timestamp"],
            df_sub["fault_marker"],
            drawstyle="steps-post",
            linewidth=1.8,
            color="darkred",
            label="Substation Fault Active",
        )

        ax.set_title("Substation Feeder Faults Over Time")
        ax.set_xlabel("Time")
        ax.set_ylabel("Fault Active")
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["No", "Yes"])
        ax.tick_params(axis="x", rotation=30)
        ax.grid(True)
        ax.legend(loc="upper right", fontsize="small")

        if output_dir:
            fname = os.path.join(output_dir, f"substation_fault_timeline_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Substation fault timeline saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_substation_faults() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error in plot_substation_faults(): {e}")


# ---------------------------------------------------------------------
# 2) Plot Amp Load Time Series for Selected Panel
# ---------------------------------------------------------------------
def plot_amp_load(df, panel_id, output_dir=None, suffix="", show=False):
    try:
        start = time.time()
        df_panel = df.loc[df["panel_id"] == panel_id]

        if df_panel.empty:
            log(f"No data found for panel: {panel_id}")
            return

        log(f"Panel {panel_id} row count: {len(df_panel)}")

        fig, ax = plt.subplots(figsize=(12, 5))
        ax.plot(
            df_panel["timestamp"], df_panel["amp_load"], linewidth=1.5, color="navy"
        )
        ax.set_title(f"Amp Load Over Time — Panel {panel_id}")
        ax.set_xlabel("Time")
        ax.set_ylabel("Amp Load (A)")
        ax.tick_params(axis="x", rotation=30)
        ax.grid(True)

        if output_dir:
            fname = os.path.join(output_dir, f"{panel_id}_amp_load_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Amp load plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_amp_load() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error plotting amp load: {e}")


# ---------------------------------------------------------------------
# 3) Plot Temperature Over Time (Sinusoidal Regression)
# ---------------------------------------------------------------------
def plot_temperature(df, output_dir=None, suffix="", show=False):
    try:

        start = time.time()

        df = df[["timestamp", "temperature_value"]].dropna()
        df = df.sort_values("timestamp").copy()
        df["ts_numeric"] = df["timestamp"].view('int64') // 10**9  # UNIX seconds

        x = df["ts_numeric"]
        y = df["temperature_value"]

        # Define sinusoidal function for regression
        def sinusoidal(t, A, B, C, D):
            return A * np.sin(B * t + C) + D

        # Fit the sinusoidal model
        params, _ = curve_fit(
            sinusoidal, x, y, p0=[10, 2 * np.pi / (365 * 24 * 3600), 0, np.mean(y)]
        )
        A, B, C, D = params
        y_pred = sinusoidal(x, A, B, C, D)

        # Calculate R-squared
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot)

        # Calculate p-value for R-squared significance
        n = len(y)
        dof = n - 1  # Degrees of freedom
        f_stat = (r_squared / (1 - r_squared)) * (dof / (len(params) - 1))
        p_value_r_squared = 1 - stats.f.cdf(f_stat, len(params) - 1, dof)

        label_text = (
            f"Sinusoidal Fit\n(A={A:.2f}, B={B:.2e}, C={C:.2f}, D={D:.2f})\n"
            f"R²={r_squared:.3f}, P-value={p_value_r_squared:.3e}"
        )

        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(df["timestamp"], y, color="red", linewidth=1.2, label="Temperature")
        ax.plot(
            df["timestamp"],
            y_pred,
            color="blue",
            linestyle="--",
            linewidth=1.2,
            label=label_text,
        )

        ax.set_title("Outdoor Temperature Over Time (Sinusoidal Fit)")
        ax.set_xlabel("Time")
        ax.set_ylabel("Temperature (°C)")
        ax.tick_params(axis="x", rotation=30)
        ax.grid(True)
        ax.legend(loc="best", fontsize="medium", frameon=True)

        if output_dir:
            fname = os.path.join(output_dir, f"temperature_over_time_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Temperature plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_temperature() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error plotting temperature: {e}")

# ---------------------------------------------------------------------
# 4) Fault Frequency by Panel Type (Revised)
# ---------------------------------------------------------------------
def plot_fault_frequency(df, output_dir=None, suffix="", show=False):
    try:
        import scipy.stats as stats

        start = time.time()

        # Expected panel types for BIMv3
        expected_types = [
            "Substation Feeder Room Panel",
            "Stores Panel",
            "Shop Panel",
            "Server Room Panel",
            "Mechanical Room Panel",
            "HVAC Panel",
            "Furnace Room Panel",
            "Floor Distribution Panel",
            "FDNY Panel",
        ]

        # Calculate fault counts
        fault_counts = (
            df.groupby("panel_type")["fault_active"]
            .sum()
            .reindex(expected_types, fill_value=0)
            .astype(int)
        )

        # Check for missing panel types entirely
        actual_types_present = df["panel_type"].dropna().unique().tolist()
        missing_types = [pt for pt in expected_types if pt not in actual_types_present]
        if missing_types:
            log(f"[WARN] Missing panel types from dataset: {missing_types}")

        if fault_counts.sum() == 0:
            log("No fault data found for frequency plot.")
            return

        # Basic stats
        mean_faults = fault_counts.mean()
        std_faults = fault_counts.std()
        max_fault = fault_counts.max()
        min_fault = fault_counts.min()

        fig, ax = plt.subplots(figsize=(8, 4))
        bars = fault_counts.plot(kind="barh", color="firebrick", ax=ax)

        for i, val in enumerate(fault_counts):
            ax.text(val + 1, i, str(val), va="center", fontsize=8)

        ax.set_title("Fault Frequency by Panel Type")
        ax.set_xlabel("Number of Fault Events")
        ax.set_ylabel("Panel Type")
        ax.grid(True, axis="x")

        legend_text = (
            f"Mean = {mean_faults:.1f}  |  Std = {std_faults:.1f}\n"
            f"Max = {max_fault}  |  Min = {min_fault}"
        )
        ax.legend([legend_text], loc="lower right", fontsize="small", frameon=True)

        if output_dir:
            fname = os.path.join(output_dir, f"fault_frequency_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Fault frequency plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_fault_frequency() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error plotting fault frequency: {e}")


# ---------------------------------------------------------------------
# 5) Fault Events Overlaid on Temperature (with regression)
# ---------------------------------------------------------------------
def plot_faults_vs_temperature(df, output_dir=None, suffix="", show=False):
    try:

        start = time.time()

        df_temp_faults = df[["timestamp", "temperature_value", "fault_active"]].dropna()

        if df_temp_faults.empty:
            log("No valid temperature/fault data available for scatter plot.")
            return

        fig, ax = plt.subplots(figsize=(10, 4))

        # Plot: No Fault (gray) and Fault (red)
        colors = {False: "gray", True: "red"}
        labels_seen = set()
        for fault_status in [False, True]:
            subset = df_temp_faults[df_temp_faults["fault_active"] == fault_status]
            if not subset.empty:
                label = "Fault" if fault_status else "No Fault"
                ax.scatter(
                    subset["timestamp"],
                    subset["temperature_value"],
                    s=3,
                    alpha=0.4,
                    color=colors[fault_status],
                    label=label if label not in labels_seen else None,
                )
                labels_seen.add(label)

        # Regression line only on faults
        fault_points = df_temp_faults[df_temp_faults["fault_active"]]
        if not fault_points.empty:
            fault_points = fault_points.sort_values("timestamp").copy()
            fault_points["ts_numeric"] = fault_points["timestamp"].view('int64') // 10**9  # UNIX seconds

            x = fault_points["ts_numeric"]
            y = fault_points["temperature_value"]

            # Define sinusoidal function for regression
            def sinusoidal(t, A, B, C, D):
                return A * np.sin(B * t + C) + D

            # Fit the sinusoidal model
            params, _ = curve_fit(
                sinusoidal, x, y, p0=[10, 2 * np.pi / (365 * 24 * 3600), 0, np.mean(y)]
            )
            A, B, C, D = params
            y_pred = sinusoidal(x, A, B, C, D)

            # Calculate R-squared
            ss_res = np.sum((y - y_pred) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r_squared = 1 - (ss_res / ss_tot)

            # Calculate p-value for R-squared significance
            n = len(y)
            dof = n - 1  # Degrees of freedom
            f_stat = (r_squared / (1 - r_squared)) * (dof / (len(params) - 1))
            p_value_r_squared = 1 - stats.f.cdf(f_stat, len(params) - 1, dof)

            ax.plot(
                fault_points["timestamp"],
                y_pred,
                color="black",
                linestyle="--",
                linewidth=1.5,
                label=(
                    f"Fault Temp Trend (Sinusoidal Fit)\n"
                    f"(A={A:.2f}, B={B:.2e}, C={C:.2f}, D={D:.2f})\n"
                    f"R²={r_squared:.3f}, P-value={p_value_r_squared:.3e}"
                ),
            )

        ax.set_title("Fault Events Overlaid on Temperature")
        ax.set_xlabel("Time")
        ax.set_ylabel("Temperature (°C)")
        ax.tick_params(axis="x", rotation=30)
        ax.grid(True)
        ax.legend(loc="upper right", fontsize="small")

        if output_dir:
            fname = os.path.join(output_dir, f"faults_vs_temperature_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Faults vs. temperature plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_faults_vs_temperature() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error plotting faults vs. temperature: {e}")


# ---------------------------------------------------------------------
# 6) Fault Frequency by Year
# ---------------------------------------------------------------------
def plot_faults_by_year(df, output_dir=None, suffix="", show=False):
    try:
        start = time.time()

        # Filter for rows with faults
        df_faults = df[df["fault_active"] == True].copy()
        df_faults["year"] = df_faults["timestamp"].dt.year

        if df_faults.empty:
            log("No fault events found to plot yearly frequency.")
            return

        yearly_faults = df_faults.groupby("year").size().sort_index()

        fig, ax = plt.subplots(figsize=(8, 4))
        bars = ax.bar(
            yearly_faults.index.astype(str),
            yearly_faults.values,
            color="slateblue",
            label="Fault Events",
        )

        # Add numeric labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                height + 5,
                f"{int(height)}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        ax.set_title("Fault Frequency by Year")
        ax.set_ylabel("Number of Fault Events")
        ax.set_xlabel("Year")
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        ax.legend(loc="upper right", fontsize="small")

        if output_dir:
            fname = os.path.join(output_dir, f"faults_by_year_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Yearly faults plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_faults_by_year() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error plotting yearly faults: {e}")


# ---------------------------------------------------------------------
# 7) Mean Amp Load Over Time (Weekly, by Panel Type)
# ---------------------------------------------------------------------
def plot_mean_amp_over_time(df, output_dir=None, suffix="", show=False):
    try:
        start = time.time()

        df_numeric = df[["timestamp", "panel_id", "amp_load"]].dropna().copy()
        if df_numeric.empty:
            log("No amp load data found to plot.")
            return

        # Load panel types from panels.csv
        panels_df = pd.read_csv("data/UploadedCSVs/panels.csv")
        panels_df = panels_df[["panel_id", "panel_type"]].drop_duplicates()

        df_numeric["timestamp"] = pd.to_datetime(df_numeric["timestamp"])
        df_merged = pd.merge(df_numeric, panels_df, on="panel_id", how="left")

        # Check for unmatched panels
        unmatched = df_merged["panel_type"].isna().sum()
        if unmatched > 0:
            log(f"[WARN] {unmatched} records had unmatched panel_id to panel_type")

        df_merged = df_merged.dropna(subset=["panel_type"])

        # Weekly mean amp load by panel_type
        df_merged.set_index("timestamp", inplace=True)
        df_weekly = (
            df_merged.groupby("panel_type")
            .resample("W")["amp_load"]
            .mean()
            .reset_index()
        )

        fig, ax = plt.subplots(figsize=(14, 5))

        panel_types = df_weekly["panel_type"].unique()
        for panel in sorted(panel_types):
            panel_df = df_weekly[df_weekly["panel_type"] == panel]
            ax.plot(
                panel_df["timestamp"], panel_df["amp_load"], linewidth=1.3, label=panel
            )

        ax.set_title("Mean Amp Load Over Time (Weekly Average)")
        ax.set_xlabel("Time")
        ax.set_ylabel("Amp Load (A)")
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend(loc="upper left", fontsize="small")

        if output_dir:
            fname = os.path.join(output_dir, f"mean_amp_over_time_{suffix}.png")
            fig.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Mean amp load plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        log(f"plot_mean_amp_over_time() completed in {time.time() - start:.2f}s")

    except Exception as e:
        log_error(f"Error plotting mean amp load: {e}")


# ---------------------------------------------------------------------
# 8) CLI Interface
# ---------------------------------------------------------------------
def get_most_recent_csv(directory):
    """Finds the most recent CSV file in a directory."""
    try:
        files = [f for f in os.listdir(directory) if f.endswith(".csv")]
        if not files:
            raise FileNotFoundError("No CSV files found in directory.")
        latest_file = max(
            files, key=lambda f: os.path.getmtime(os.path.join(directory, f))
        )
        latest_path = os.path.join(directory, latest_file)
        log(f"Most recent CSV found: {latest_path}")
        return latest_path
    except Exception as e:
        log_error(f"Error retrieving latest CSV: {e}")
        return None


def run_cli():
    """Command-line interface for generating all diagnostic plots."""
    parser = argparse.ArgumentParser(description="BIMv3 Simulation Diagnostics Plotter")
    default_output = os.path.join("data", "processed", "simulation_diagnostics")
    parser.add_argument(
        "--csv",
        type=str,
        help="Path to simulation output CSV (optional if using most recent)",
    )
    parser.add_argument(
        "--panel_id", type=str, default=None, help="Optional: panel ID to zoom into"
    )
    parser.add_argument(
        "--output_dir", type=str, default=default_output, help="Output folder for plots"
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Display plots interactively (in addition to saving)",
    )

    args = parser.parse_args()
    os.makedirs(args.output_dir, exist_ok=True)

    if not args.csv:
        args.csv = get_most_recent_csv(os.path.join("data", "Simulated_IoT_historical"))
    if not args.csv:
        log_error("No valid CSV found or specified.")
        return

    df = load_simulated_data(args.csv)
    if df.empty:
        log("Simulation CSV could not be loaded or is empty.")
        return

    timestamp_suffix = extract_timestamp_suffix(args.csv)
    log(f"Timestamp suffix: {timestamp_suffix}")

    # Run plot functions
    if args.panel_id:
        log(f"Generating amp load plot for panel {args.panel_id}...")
        plot_amp_load(
            df,
            args.panel_id,
            output_dir=args.output_dir,
            suffix=timestamp_suffix,
            show=args.show,
        )

    log("Generating temperature plot...")
    plot_temperature(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )

    log("Generating fault frequency plot...")
    plot_fault_frequency(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )

    log("Generating faults vs. temperature plot...")
    plot_faults_vs_temperature(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )

    log("Generating yearly fault frequency plot...")
    plot_faults_by_year(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )

    log("Generating weekly mean amp load plot...")
    plot_mean_amp_over_time(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )

    log("Generating substation fault timeline plot...")
    plot_substation_faults(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )

    log("All plot functions completed.")


# ---------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------
if __name__ == "__main__":
    run_cli()
