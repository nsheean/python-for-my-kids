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
Title: Reward Distribution Plotter (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Visualizes the distribution of reward scores per episode from Double DQN
    training using histogram, KDE overlay, and optional boxplot view.

    This module supports model diagnostics by revealing reward spread,
    skewness, kurtosis, and potential outliers across learning episodes.

Version v1.3.0: Upgraded to centralized logging infrastructure via BIMv3 logger.
              All print statements replaced with log() calls.
              Enhanced exception handling using log_error().
===============================================================================
""".format(version=__version__)

import os

import matplotlib.pyplot as plt
import pandas as pd

from scripts.modeling.utils.logger import log, log_error


def plot_reward_distribution(csv_path, plot_only=True, save_path=None):
    """
    Visualizes reward distribution from a training summary CSV.

    Parameters:
        csv_path (str): Path to training_results.csv containing a 'Total_Reward' column.
        plot_only (bool): If True, shows plot without saving. If False, saves to `save_path`.
        save_path (str): Optional output path to save figure (used only if plot_only=False).
    """
    try:
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"File not found: {csv_path}")

        df = pd.read_csv(csv_path)
        if "Total_Reward" not in df.columns:
            raise ValueError("'Total_Reward' column is missing in CSV.")

        rewards = df["Total_Reward"].dropna()

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.hist(
            rewards, bins=30, alpha=0.7, edgecolor="black", label="Reward Histogram"
        )
        rewards.plot(kind="kde", ax=ax, linewidth=2, color="darkred", label="KDE Curve")

        ax.set_title("Reward Distribution Across Episodes")
        ax.set_xlabel("Total Reward")
        ax.set_ylabel("Frequency / Density")
        ax.grid(True)
        ax.legend()

        if plot_only:
            plt.show()
            log("Reward distribution plot displayed successfully.")
        else:
            if not save_path:
                save_path = os.path.join(
                    os.path.dirname(csv_path), "reward_distribution_plot.png"
                )
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Reward distribution plot saved to: {save_path}")

    except Exception as e:
        log_error(f"Error occurred while plotting reward distribution: {e}")


# Example usage:
# plot_reward_distribution("logs/training_results.csv", plot_only=True)
