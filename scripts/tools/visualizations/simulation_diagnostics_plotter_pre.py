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
    fault frequency by panel type.

Usage:
    - Can be run as a script or imported as a module.
    - Requires simulation output file path and optional panel ID for detailed view.

=================================================================================
""".format(version=__version__)

import argparse
import os
import re

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from scripts.modeling.utils.logger import log, log_error


# ---------------------------------------------------------------------
# 0) .png Timestamp Suffix Extraction
# ---------------------------------------------------------------------
def extract_timestamp_suffix(csv_path):
    """Extracts a timestamp-like suffix from filename for tagging PNGs."""
    try:
        fname = os.path.basename(csv_path)
        match = re.search(r"(\d{8}_\d{4})", fname)
        if match:
            return match.group(1)
    except Exception as e:
        log_error(f"Failed to extract timestamp from filename: {e}")
    return "unknown"


# ---------------------------------------------------------------------
# 1) Load Simulated Sensor Data
# ---------------------------------------------------------------------
def load_simulated_data(csv_path):
    try:
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Simulation output not found: {csv_path}")
        df = pd.read_csv(csv_path, parse_dates=["timestamp"])
        log(f"Simulation data loaded successfully: {csv_path}")
        return df
    except Exception as e:
        log_error(f"Error loading simulation output: {e}")
        return pd.DataFrame()


# ---------------------------------------------------------------------
# 2) Plot Amp Load Time Series for Selected Panel
# ---------------------------------------------------------------------
def plot_amp_load(df, panel_id, output_dir=None, suffix="", show=False):
    try:
        df_panel = df[df["panel_id"] == panel_id]
        if df_panel.empty:
            log(f"No data found for panel: {panel_id}")
            return
        plt.figure(figsize=(12, 5))
        sns.lineplot(data=df_panel, x="timestamp", y="amp_load", linewidth=1.5)
        plt.title(f"Amp Load Over Time — Panel {panel_id}")
        plt.xlabel("Time")
        plt.ylabel("Amp Load (A)")
        plt.xticks(rotation=30)
        plt.grid(True)

        if output_dir:
            fname = os.path.join(output_dir, f"{panel_id}_amp_load_{suffix}.png")
            log(f"Saving amp load plot to {fname}")
            plt.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Amp load plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close()
    except Exception as e:
        log_error(f"Error plotting amp load: {e}")


# ---------------------------------------------------------------------
# 3) Plot Temperature Over Time
# ---------------------------------------------------------------------
def plot_temperature(df, output_dir=None, suffix="", show=False):
    try:
        plt.figure(figsize=(12, 4))
        sns.lineplot(
            data=df, x="timestamp", y="temperature_value", linewidth=1.2, color="red"
        )
        plt.title("Outdoor Temperature Over Time")
        plt.xlabel("Time")
        plt.ylabel("Temperature (°C)")
        plt.xticks(rotation=30)
        plt.grid(True)

        if output_dir:
            fname = os.path.join(output_dir, f"temperature_over_time_{suffix}.png")
            log(f"Saving temperature plot to {fname}")
            plt.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Temperature plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close()
    except Exception as e:
        log_error(f"Error plotting temperature: {e}")


# ---------------------------------------------------------------------
# 4) Fault Frequency by Panel Type
# ---------------------------------------------------------------------
def plot_fault_frequency(df, output_dir=None, suffix="", show=False):
    try:
        fault_counts = (
            df[df["fault_active"] == True].groupby("panel_type").size().sort_values()
        )
        plt.figure(figsize=(8, 4))
        fault_counts.plot(kind="barh", color="firebrick")
        plt.title("Fault Frequency by Panel Type")
        plt.xlabel("Number of Fault Events")
        plt.grid(True, axis="x")

        if output_dir:
            fname = os.path.join(output_dir, f"fault_frequency_{suffix}.png")
            log(f"Saving fault frequency plot to {fname}")
            plt.savefig(fname, dpi=300, bbox_inches="tight")
            log(f"Fault frequency plot saved to: {fname}")

        if show:
            plt.show()
        else:
            plt.close()
    except Exception as e:
        log_error(f"Error plotting fault frequency: {e}")


# ---------------------------------------------------------------------
# 5) CLI Interface
# ---------------------------------------------------------------------
def get_most_recent_csv(directory):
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
        log("Simulation CSV could not be loaded.")
        return

    timestamp_suffix = extract_timestamp_suffix(args.csv)

    if args.panel_id:
        plot_amp_load(
            df,
            args.panel_id,
            output_dir=args.output_dir,
            suffix=timestamp_suffix,
            show=args.show,
        )
    plot_temperature(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )
    plot_fault_frequency(
        df, output_dir=args.output_dir, suffix=timestamp_suffix, show=args.show
    )


# ---------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------
if __name__ == "__main__":
    run_cli()
