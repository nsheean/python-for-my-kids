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
Title: Confusion Matrix Overlay Plotter (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    This module generates a visual overlay of the confusion matrix between
    predicted and actual classification outcomes. Although current Double DQN
    models are regression-oriented, this tool is future-proofed for classification
    expansion (e.g., fault prediction, occupancy detection, relay status switching).

    When applied, it supports interpretability for non-expert facility managers.

Version v1.3.0: Centralized logger integration via BIMv3 logger.
              Replaced all print statements with log().
              Enhanced error handling via log_error().
===============================================================================
""".format(version=__version__)

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay, confusion_matrix

from scripts.modeling.utils.logger import log, log_error


def plot_confusion_matrix(
    predictions,
    actuals,
    class_labels=None,
    title="Confusion Matrix",
    plot_only=True,
    save_path=None,
):
    """
    Plots a confusion matrix overlay between predicted and actual labels.

    Parameters:
        predictions (list or np.array): Model-predicted class labels.
        actuals (list or np.array): Ground truth class labels.
        class_labels (list of str): Optional list of class labels for axis naming.
        title (str): Title of the plot.
        plot_only (bool): If True, shows the plot; if False, saves it.
        save_path (str): Path to save image if plot_only is False.
    """
    try:
        if len(predictions) != len(actuals):
            raise ValueError("Prediction and actual arrays must be the same length.")

        cm = confusion_matrix(
            actuals, predictions, labels=class_labels if class_labels else None
        )
        disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=class_labels)

        fig, ax = plt.subplots(figsize=(8, 6))
        disp.plot(ax=ax, cmap="Blues", colorbar=True)
        ax.set_title(title)
        plt.grid(False)

        if plot_only:
            plt.show()
            log("Confusion matrix plot displayed successfully.")
        else:
            if not save_path:
                save_path = "confusion_matrix_plot.png"
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            plt.close()
            log(f"Confusion matrix plot saved to: {save_path}")

    except Exception as e:
        log_error(f"Error occurred while plotting confusion matrix: {e}")


# Example usage:
# preds = [0, 1, 0, 1, 1]
# actuals = [0, 1, 1, 0, 1]
# plot_confusion_matrix(preds, actuals, class_labels=["OFF", "ON"], plot_only=True)
