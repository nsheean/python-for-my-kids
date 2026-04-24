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
Title: Enhanced Contextual State Vector Builder Utility (v{version})
Author: Nathanael Sheean
Date: 28 March 2025
Location: scripts/modeling/utils/state_vector_builder.py

Description:
    Constructs enriched contextual state vectors utilizing environmental,
    temporal, operational, and spatial features for forecasting and
    reinforcement learning (RL) pipelines.

    This module is intended to be imported by forecasting or RL scripts,
    providing a shared utility function: construct_state_vector().

    All processing is performed in-memory on a pandas DataFrame — no
    file paths are required. Fully compliant with BIMv3 v1.2.0 secure logging.
===============================================================================
""".format(version=__version__)

import numpy as np
import pandas as pd

from scripts.modeling.utils.logger import flush_logger, log_error, setup_logger

# Initialize dedicated logger
logger = setup_logger("state_vector_builder")


# ------------------------------------------------------------------------------
# 1) Core State Vector Construction Function
# ------------------------------------------------------------------------------
def construct_state_vector(data: pd.DataFrame, use_lstm: bool = True, preserve_all_fields: bool = False):
    """
    Builds contextual state vectors for forecasting or RL tasks by extracting
    relevant feature windows from sensor DataFrames.

    Parameters
    ----------
    data : pd.DataFrame
        Input DataFrame expected to include all engineered and geospatial features.

    use_lstm : bool, default=True
        If True, generates sequence windows (e.g., 10-step LSTM input).
        If False, returns single-step flat feature arrays.

    preserve_all_fields : bool, default=False
        If True, retains all available feature columns, including:
        - Latitude_y, Longitude_x, Elevation_z
        - PRCP, SNOW, HVAC_Status, Recovery_Memory
        - Z-scores, occupancy, time-of-day, etc.

    Returns
    -------
    Tuple[np.ndarray, np.ndarray]
        Feature matrix and target values, LSTM-shaped or flat depending on mode.
    """
    try:
        window = 10 if use_lstm else 1
        state_matrix = []
        target_vector = []

        data = data.copy()
        data.sort_values("timestamp", inplace=True)

        if "value" not in data.columns:
            raise ValueError("Missing 'value' column in input DataFrame.")

        # Derive basic time fields if not present
        if "timestamp" in data.columns:
            data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce")
            if "hour" not in data.columns:
                data["hour"] = data["timestamp"].dt.hour
            if "dayofweek" not in data.columns:
                data["dayofweek"] = data["timestamp"].dt.dayofweek

        # Orientation angle conversion
        if "orientation_deg" in data.columns:
            data["orientation_sin"] = np.sin(np.radians(data["orientation_deg"]))
            data["orientation_cos"] = np.cos(np.radians(data["orientation_deg"]))
        else:
            data["orientation_deg"] = 0
            data["orientation_sin"] = 0.0
            data["orientation_cos"] = 1.0

        # Define default core features (if not preserving all)
        base_features = [
            "value", "temperature", "humidity", "occupancy", "external_temp", "wind_speed",
            "hour", "dayofweek", "microclimate_index", "shadow_index",
            "orientation_sin", "orientation_cos"
        ]

        # Full field mode: use all except known non-feature columns
        if preserve_all_fields:
            exclude_cols = {"timestamp", "panel_id", "sensor_type", "model_type"}
            feature_cols = [col for col in data.columns if col not in exclude_cols and col != "value"]
        else:
            feature_cols = [col for col in base_features if col in data.columns]

        # Drop rows with NaNs in required features
        data.dropna(subset=feature_cols + ["value"], inplace=True)

        feature_values = data[feature_cols].values

        for i in range(len(feature_values) - window):
            state = feature_values[i:i + window].flatten() if use_lstm else feature_values[i]
            target = data["value"].iloc[i + window] if use_lstm else data["value"].iloc[i]
            state_matrix.append(state)
            target_vector.append(target)

        logger.info(
            f"[STATE VECTOR] Built {len(state_matrix)} entries | "
            f"Mode: {'LSTM' if use_lstm else 'Flat'} | "
            f"Fields: {len(feature_cols)} | preserve_all_fields={preserve_all_fields}"
        )

        return state_matrix, target_vector

    except Exception as e:
        log_error(f"[STATE VECTOR ERROR] {e}")
        return [], []
    finally:
        flush_logger()
