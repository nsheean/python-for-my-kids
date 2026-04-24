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
Title: IoT Sensor Load Plotting Utility (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Visualizes sensor time series data (amp load, temperature, kWh usage)
    for a selected panel or multiple panels. Helps facility managers
    explore operational trends over time from simulated or real sensor exports.

    Reads from a selected CSV (typically from Simulated_IoT_historical folder).

Version v1.3.0: Centralized logger integration using BIMv3 logging infrastructure.
              All print statements replaced with log().
              Improved error handling via log_error().
==================================================================================
""".format(version=__version__)

import os

import matplotlib.pyplot as plt
import pandas as pd

from scripts.modeling.utils.logger import log, log_error


# ---------------------- 1) Load Sensor Dataset -------------------------------
def load_sensor_csv(csv_path):
    """
    Loads a CSV sensor data file into a DataFrame.

    Parameters:
        csv_path (str): Path to the CSV file.

    Returns:
        pd.DataFrame: Loaded sensor dataset.
    """
    try:
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Sensor CSV not found: {csv_path}")
        df = pd.read_csv(csv_path, parse_dates=["timestamp"])
        log(f"Sensor CSV loaded successfully: {csv_path}")
        return df
    except Exception as e:
        log_error(f"Error loading sensor CSV: {e}")
        return pd.DataFrame()


# ---------------------- 2) Plot Metrics for Panel ----------------------------
def plot_sensor_trends(data, panel_id=None, output_path=None):
    """
    Plots amp load, temperature, and kWh usage trends for a panel.

    Parameters:
        data (pd.DataFrame): Sensor data DataFrame.
        panel_id (str, optional): Panel ID to filter the dataset.
        output_path (str, optional): If provided, saves the plot to this path.
    """
    try:
        if panel_id:
            data = data[data["panel_id"] == panel_id]

        if data.empty:
            log("No data found for specified panel. Plotting skipped.")
            return

        fig, axes = plt.subplots(nrows=3, ncols=1, figsize=(14, 10), sharex=True)

        axes[0].plot(data["timestamp"], data["amp_load"], label="Amp Load")
        axes[0].set_ylabel("Amps")
        axes[0].set_title(
            f"Amp Load Over Time ({panel_id if panel_id else 'All Panels'})"
        )

        if "temperature_value" in data.columns:
            axes[1].plot(
                data["timestamp"],
                data["temperature_value"],
                label="Temperature",
                color="orange",
            )
            axes[1].set_ylabel("°C")
            axes[1].set_title("Panel Temperature Over Time")

        if "kwh_usage" in data.columns:
            axes[2].plot(
                data["timestamp"], data["kwh_usage"], label="kWh Usage", color="green"
            )
            axes[2].set_ylabel("kWh")
            axes[2].set_title("Energy Usage Over Time")

        for ax in axes:
            ax.grid(True)
            ax.legend(loc="upper right")

        axes[-1].set_xlabel("Timestamp")

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Sensor trend plot saved to: {output_path}")
        else:
            plt.show()
            log("Sensor trend plot displayed successfully.")

    except Exception as e:
        log_error(f"Error occurred during sensor trend plotting: {e}")


# ---------------------- 3) Example Usage -------------------------------------
if __name__ == "__main__":
    try:
        sample_csv = os.path.join(
            "data", "Simulated_IoT_historical", "Sensor_Data_20250321_1830.csv"
        )  # Example path
        panel_to_plot = "PANEL_101"  # Replace with actual panel_id as needed

        df = load_sensor_csv(sample_csv)
        if not df.empty:
            plot_sensor_trends(df, panel_id=panel_to_plot)
    except Exception as e:
        log_error(f"Error in main execution block: {e}")
