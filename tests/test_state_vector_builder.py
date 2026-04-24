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
Title: Test — Contextual State Vector Builder (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for the construct_state_vector() utility in state_vector_builder.
    Validates windowing behavior, temporal feature derivation, and
    robustness to missing columns.

Version v1.3.0: Test LSTM and flat mode, timestamp parsing, default fill behavior.
===============================================================================
""".format(version=__version__)

import numpy as np
import pandas as pd
import pytest

from scripts.modeling.utils.state_vector_builder import construct_state_vector

# ------------------------------------------------------------------------------
# 1. Sample Input Data (Minimal)
# ------------------------------------------------------------------------------


def generate_mock_data(n_rows=20, include_timestamp=True, drop_cols=None):
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-03-01", periods=n_rows, freq="H"),
            "value": np.random.uniform(0, 1, size=n_rows),
            "temperature": np.random.uniform(20, 25, size=n_rows),
            "humidity": np.random.uniform(30, 50, size=n_rows),
            "occupancy": np.random.randint(0, 5, size=n_rows),
            "external_temp": np.random.uniform(15, 30, size=n_rows),
            "wind_speed": np.random.uniform(0, 10, size=n_rows),
            "microclimate_index": np.random.uniform(0, 1, size=n_rows),
            "shadow_index": np.random.uniform(0, 1, size=n_rows),
            "orientation_deg": np.random.choice([0, 90, 180, 270], size=n_rows),
        }
    )

    if not include_timestamp:
        df.drop(columns=["timestamp"], inplace=True)
    if drop_cols:
        df.drop(columns=drop_cols, inplace=True)

    return df


# ------------------------------------------------------------------------------
# 2. Test: LSTM windowing produces expected shape
# ------------------------------------------------------------------------------
def test_construct_state_vector_lstm():
    df = generate_mock_data(n_rows=20)
    state_matrix, target_vector = construct_state_vector(df, use_lstm=True)

    assert len(state_matrix) == 10
    assert len(target_vector) == 10
    assert all(
        isinstance(x, np.ndarray) or isinstance(x, (list, np.generic))
        for x in state_matrix
    )


# ------------------------------------------------------------------------------
# 3. Test: Flat mode returns 1-step state vectors
# ------------------------------------------------------------------------------
def test_construct_state_vector_flat():
    df = generate_mock_data(n_rows=20)
    state_matrix, target_vector = construct_state_vector(df, use_lstm=False)

    assert len(state_matrix) == 19
    assert len(target_vector) == 19
    assert isinstance(state_matrix[0], (np.ndarray, list))


# ------------------------------------------------------------------------------
# 4. Test: Handles missing columns (fills with 0)
# ------------------------------------------------------------------------------
def test_missing_columns_filled():
    df = generate_mock_data(n_rows=20, drop_cols=["humidity", "orientation_deg"])
    state_matrix, target_vector = construct_state_vector(df, use_lstm=False)

    assert len(state_matrix) == 19
    assert isinstance(state_matrix[0], (np.ndarray, list))


# ------------------------------------------------------------------------------
# 5. Test: Derives hour and dayofweek from timestamp
# ------------------------------------------------------------------------------
def test_derived_temporal_features():
    df = generate_mock_data(n_rows=20)
    df.drop(columns=["hour", "dayofweek"], errors="ignore", inplace=True)
    state_matrix, target_vector = construct_state_vector(df, use_lstm=False)

    assert "hour" in df.columns
    assert "dayofweek" in df.columns
