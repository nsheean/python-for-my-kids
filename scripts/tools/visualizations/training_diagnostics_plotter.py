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
Title: RL Training Diagnostics Plotter (with CLI Interface)  (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Visualization utility to analyze reinforcement learning (Double DQN)
    training behavior. Plots reward curves, epsilon decay, and early stopping
    trigger points. Now supports CLI usage with a --plot-only mode for fast review.

Version v1.3.0: Integrated centralized logger (log, log_error).
              Replaced print statements with log().
              Improved error handling across CLI and plot functions.
=================================================================================
""".format(version=__version__)

import argparse
import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from scripts.modeling.utils.logger import log, log_error


# ---------------------------------------------------------------------
# 1) Load Training Log CSV
# ---------------------------------------------------------------------
def load_training_log(log_csv_path):
    try:
        if not os.path.exists(log_csv_path):
            raise FileNotFoundError(f"Training log not found: {log_csv_path}")
        df = pd.read_csv(log_csv_path)
        if "episode" not in df.columns or "total_reward" not in df.columns:
            raise ValueError("Log must contain 'episode' and 'total_reward' columns.")
        log(f"Training log loaded successfully: {log_csv_path}")
        return df
    except Exception as e:
        log_error(f"Error loading training log: {e}")
        return pd.DataFrame()


# ---------------------------------------------------------------------
# 2) Plot Episode Reward Progression
# ---------------------------------------------------------------------
def plot_reward_progression(df, output_dir=None):
    try:
        plt.figure(figsize=(10, 5))
        sns.lineplot(
            x="episode", y="total_reward", data=df, label="Total Reward", linewidth=2
        )

        if "early_stop_flag" in df.columns and df["early_stop_flag"].any():
            early_stop_episode = df[df["early_stop_flag"] == 1]["episode"].min()
            plt.axvline(
                early_stop_episode,
                linestyle="--",
                color="red",
                label="Early Stop Trigger",
            )

        plt.xlabel("Episode")
        plt.ylabel("Total Reward")
        plt.title("RL Episode Reward Progression")
        plt.grid(True)
        plt.legend()

        if output_dir:
            fname = os.path.join(output_dir, "reward_progression.png")
            plt.savefig(fname, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Reward progression plot saved to: {fname}")
        else:
            plt.show()
            log("Reward progression plot displayed successfully.")
    except Exception as e:
        log_error(f"Error plotting reward progression: {e}")


# ---------------------------------------------------------------------
# 3) Plot Epsilon Decay Curve
# ---------------------------------------------------------------------
def plot_epsilon_decay(df, output_dir=None):
    try:
        if "epsilon" not in df.columns:
            log("No epsilon values in log. Skipping epsilon plot.")
            return

        plt.figure(figsize=(10, 4))
        sns.lineplot(x="episode", y="epsilon", data=df, color="orange", linewidth=2)
        plt.xlabel("Episode")
        plt.ylabel("Epsilon (Exploration Rate)")
        plt.title("Epsilon Decay Across Training")
        plt.grid(True)

        if output_dir:
            fname = os.path.join(output_dir, "epsilon_decay.png")
            plt.savefig(fname, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Epsilon decay plot saved to: {fname}")
        else:
            plt.show()
            log("Epsilon decay plot displayed successfully.")
    except Exception as e:
        log_error(f"Error plotting epsilon decay: {e}")


# ---------------------------------------------------------------------
# 4) Cumulative Reward Distribution
# ---------------------------------------------------------------------
def plot_reward_distribution(df, output_dir=None):
    try:
        plt.figure(figsize=(8, 4))
        sns.histplot(df["total_reward"], bins=30, kde=True, color="seagreen")
        plt.title("Distribution of Total Episode Rewards")
        plt.xlabel("Reward")
        plt.ylabel("Frequency")

        if output_dir:
            fname = os.path.join(output_dir, "reward_distribution.png")
            plt.savefig(fname, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Reward distribution plot saved to: {fname}")
        else:
            plt.show()
            log("Reward distribution plot displayed successfully.")
    except Exception as e:
        log_error(f"Error plotting reward distribution: {e}")


# ---------------------------------------------------------------------
# 5) Command Line Interface
# ---------------------------------------------------------------------
def run_cli():
    try:
        parser = argparse.ArgumentParser(
            description="Plot diagnostics from RL training log CSV (Double DQN)"
        )
        parser.add_argument(
            "--log_csv",
            type=str,
            required=True,
            help="Path to training_results.csv file",
        )
        parser.add_argument(
            "--output_dir",
            type=str,
            default=None,
            help="Optional folder to save plots as PNG files",
        )
        parser.add_argument(
            "--plot_only",
            action="store_true",
            help="Enable CLI-based plotting mode (default is interactive mode)",
        )

        args = parser.parse_args()

        df = load_training_log(args.log_csv)
        if df.empty:
            log("Empty or invalid training log. Aborting plot generation.")
            return

        plot_reward_progression(
            df, output_dir=args.output_dir if args.plot_only else None
        )
        plot_epsilon_decay(df, output_dir=args.output_dir if args.plot_only else None)
        plot_reward_distribution(
            df, output_dir=args.output_dir if args.plot_only else None
        )

    except Exception as e:
        log_error(f"Error occurred in CLI execution: {e}")


# ---------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------
if __name__ == "__main__":
    run_cli()
