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
Title: Reward Trend Change Detector (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    This tool plots episode-level reward progression and highlights significant
    inflection points (trend shifts) using rolling averages and simple delta change
    detection. Designed to support RL model diagnostics and enable facility managers
    to interpret performance trends over time.

    Detecting upward or downward trend shifts can inform retraining triggers,
    sensor deployment adjustments, or policy redesign in digital twin systems.

Version v1.3.0: Centralized logging integration via BIMv3 logger module.
              Replaced print statements with log().
              Added robust exception handling via log_error().
===============================================================================
""".format(version=__version__)

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from scripts.modeling.utils.logger import log, log_error


def detect_reward_trends(
    reward_series, window=10, min_delta=5.0, plot_only=True, save_path=None
):
    """
    Plots the reward history with detected trend shifts over training episodes.

    Parameters:
        reward_series (list or np.array): Episode-wise reward history.
        window (int): Size of the rolling average window.
        min_delta (float): Minimum change to flag a significant trend shift.
        plot_only (bool): If True, shows the plot. If False, saves to file.
        save_path (str): Save path if plot_only is False.
    """
    try:
        if len(reward_series) < window:
            raise ValueError("Not enough data points to compute rolling window.")

        rewards = pd.Series(reward_series)
        rolling_avg = rewards.rolling(window=window).mean()

        # Detect trend shifts: Delta between successive rolling averages
        delta = rolling_avg.diff().fillna(0)
        trend_changes = np.where(abs(delta) > min_delta)[0]

        # Plotting
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(rewards, label="Episode Rewards", linestyle="--", alpha=0.6)
        ax.plot(rolling_avg, label=f"Rolling Mean (window={window})", linewidth=2)

        for idx in trend_changes:
            ax.axvline(x=idx, color="red", linestyle=":", alpha=0.5)
            ax.text(
                idx,
                rolling_avg.iloc[idx],
                f"Δ={delta.iloc[idx]:.1f}",
                rotation=90,
                va="bottom",
                fontsize=8,
            )

        ax.set_title("Reward Trend Change Detection")
        ax.set_xlabel("Episode")
        ax.set_ylabel("Total Reward")
        ax.legend()
        ax.grid(True)

        if plot_only:
            plt.show()
            log("Reward trend change detection plot displayed successfully.")
        else:
            if not save_path:
                save_path = "reward_trend_change_detection.png"
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Reward trend change plot saved to: {save_path}")

    except Exception as e:
        log_error(f"Error occurred in detect_reward_trends(): {e}")


# Example usage:
# dummy_rewards = np.cumsum(np.random.randn(100)) + 50
# detect_reward_trends(dummy_rewards, window=10, min_delta=4.5, plot_only=True)
