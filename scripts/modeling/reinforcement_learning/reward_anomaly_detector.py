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
Title: Reward Anomaly Detector (v{version})
Author: Nathanael Sheean
Date: 28 March 2025
Location: scripts/modeling/reinforcement_learning/reward_anomaly_detector.py

Description:
    Detects anomalous reward episodes using rolling z-score thresholding.
    Highlights episodes where reward deviates significantly from the rolling
    mean, aiding diagnostics in reinforcement learning pipelines.

    CLI-compatible and callable from orchestrator scripts. Exports include
    anomaly overlay plots and CSV reports.
===============================================================================
""".format(version=__version__)

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from scripts.modeling.utils.logger import flush_logger, log, log_error


# ------------------------------------------------------------------------------
# 1) Anomaly Detection Logic
# ------------------------------------------------------------------------------
def detect_reward_anomalies(reward_series, window=10, z_thresh=2.5):
    """
    Detects anomalies using rolling z-score thresholding.

    Parameters:
        reward_series (list or np.array): Reward values per episode
        window (int): Rolling window size
        z_thresh (float): Z-score threshold

    Returns:
        pd.DataFrame with episode, reward, z_score, is_anomaly
    """
    try:
        df = pd.DataFrame(
            {"episode": np.arange(len(reward_series)), "reward": reward_series}
        )
        df["rolling_mean"] = df["reward"].rolling(window=window).mean()
        df["rolling_std"] = df["reward"].rolling(window=window).std()
        df["z_score"] = (df["reward"] - df["rolling_mean"]) / df["rolling_std"]
        df["is_anomaly"] = df["z_score"].abs() > z_thresh

        log(
            f"[Anomaly Detector] Detected anomalies in {len(df)} episodes (window={window}, z_thresh={z_thresh})"
        )
        return df
    except Exception as e:
        log_error(f"[Anomaly Detector] Error in detect_reward_anomalies: {e}")
        return pd.DataFrame()


# ------------------------------------------------------------------------------
# 2) Plot Reward Anomalies
# ------------------------------------------------------------------------------
def plot_reward_anomalies(df, output_path=None):
    """
    Plots reward trajectory and overlays anomalies.

    Parameters:
        df (pd.DataFrame): DataFrame from detect_reward_anomalies()
        output_path (str): Path to save the plot
    """
    try:
        plt.figure(figsize=(12, 6))
        plt.plot(df["episode"], df["reward"], label="Reward", linestyle="--", alpha=0.7)
        plt.plot(df["episode"], df["rolling_mean"], label="Rolling Mean", linewidth=2)

        anomalies = df[df["is_anomaly"]]
        if not anomalies.empty:
            plt.scatter(
                anomalies["episode"],
                anomalies["reward"],
                color="red",
                label="Anomalies",
                zorder=5,
            )

        plt.xlabel("Episode")
        plt.ylabel("Reward")
        plt.title("Reward Anomaly Detection (Z-Score Overlay)")
        plt.grid(True)
        plt.legend()

        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"[Anomaly Detector] Plot saved to: {output_path}")
        else:
            plt.show()
            log("[Anomaly Detector] Plot displayed interactively.")
    except Exception as e:
        log_error(f"[Anomaly Detector] Error in plot_reward_anomalies: {e}")


# ------------------------------------------------------------------------------
# 3) Save Anomaly Report to CSV
# ------------------------------------------------------------------------------
def save_anomaly_report(df, output_path):
    """
    Saves the anomaly detection DataFrame to a CSV file.

    Parameters:
        df (pd.DataFrame): Output from detect_reward_anomalies()
        output_path (str): Path to write the CSV
    """
    try:
        df.to_csv(output_path, index=False)
        log(f"[Anomaly Detector] Anomaly report saved to: {output_path}")
    except Exception as e:
        log_error(f"[Anomaly Detector] Error saving anomaly CSV: {e}")


# ------------------------------------------------------------------------------
# 4) Optional CLI Execution
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Reward Anomaly Detector CLI")
    parser.add_argument(
        "--csv_path", type=str, required=True, help="Path to training_results.csv"
    )
    parser.add_argument(
        "--output_plot",
        type=str,
        default=None,
        help="Output path for anomaly plot (optional)",
    )
    parser.add_argument(
        "--output_csv",
        type=str,
        default=None,
        help="Output path for anomaly CSV (optional)",
    )
    parser.add_argument(
        "--window", type=int, default=10, help="Rolling mean window size"
    )
    parser.add_argument(
        "--z_thresh", type=float, default=2.5, help="Z-score threshold for anomalies"
    )

    args = parser.parse_args()

    try:
        df_input = pd.read_csv(args.csv_path)
        if "total_reward" not in df_input.columns:
            raise ValueError("CSV file must contain 'total_reward' column.")

        result_df = detect_reward_anomalies(
            reward_series=df_input["total_reward"].values,
            window=args.window,
            z_thresh=args.z_thresh,
        )

        if args.output_plot:
            plot_reward_anomalies(result_df, output_path=args.output_plot)

        if args.output_csv:
            save_anomaly_report(result_df, output_path=args.output_csv)

    except Exception as e:
        log_error(f"[Anomaly Detector] CLI execution error: {e}")

    flush_logger()
