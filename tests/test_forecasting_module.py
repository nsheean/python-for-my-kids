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
Title: Test — Forecasting Module (LSTM & RF) (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for BIMv3 forecasting_module.py, validating dispatch,
    LSTM, and Random Forest forecast logic with full mocking to ensure
    speed and modularity without invoking real training loops.
===============================================================================
""".format(version=__version__)

from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

from scripts.modeling.forecasting.forecasting_module import run_forecast


# ------------------------------------------------------------------------------
# 1. Sample Mock DataFrame for Tests
# ------------------------------------------------------------------------------
def sample_data():
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=20, freq="H"),
            "value": np.linspace(10, 30, 20),
        }
    )


# ------------------------------------------------------------------------------
# 2. Patch construct_state_vector globally
# ------------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def patch_state_vector():
    with patch(
        "scripts.modeling.utils.state_vector_builder.construct_state_vector"
    ) as mock_construct:
        mock_states = np.random.rand(20, 10 * 5).tolist()  # 10-step, 5 features
        mock_targets = np.random.rand(20).tolist()
        mock_construct.return_value = (mock_states, mock_targets)
        yield


# ------------------------------------------------------------------------------
# 3. Patch TensorFlow LSTM and RF internals
# ------------------------------------------------------------------------------
@pytest.fixture
def patch_lstm():
    with patch(
        "scripts.modeling.forecasting.forecasting_module.Sequential"
    ) as mock_seq:
        model = MagicMock()
        model.predict.return_value = np.random.rand(4, 1)
        mock_seq.return_value = model
        yield


@pytest.fixture
def patch_rf():
    with patch(
        "scripts.modeling.forecasting.forecasting_module.RandomForestRegressor"
    ) as mock_rf:
        model = MagicMock()
        model.predict.return_value = np.random.rand(4)
        mock_rf.return_value = model
        yield


# ------------------------------------------------------------------------------
# 4. Test: LSTM Dispatch + Output Format
# ------------------------------------------------------------------------------
def test_lstm_forecast_dispatch(patch_lstm):
    df = sample_data()
    result = run_forecast(df, sensor_type="electrical")

    assert isinstance(result, dict)
    assert result["model"] == "LSTM-Contextual"
    assert "predictions" in result
    assert isinstance(result["predictions"], list)
    assert len(result["predictions"]) > 0


# ------------------------------------------------------------------------------
# 5. Test: RF Fallback Dispatch
# ------------------------------------------------------------------------------
def test_rf_forecast_dispatch(patch_rf):
    df = sample_data()
    result = run_forecast(df, sensor_type="gas")

    assert isinstance(result, dict)
    assert result["model"] == "RandomForest-Contextual"
    assert "predictions" in result
    assert isinstance(result["predictions"], list)
    assert len(result["predictions"]) > 0


# ------------------------------------------------------------------------------
# 6. Test: Empty DataFrame
# ------------------------------------------------------------------------------
def test_forecast_empty_input():
    result = run_forecast(pd.DataFrame(), sensor_type="electrical")
    assert result == {}


# ------------------------------------------------------------------------------
# 7. Test: Missing 'value' Column
# ------------------------------------------------------------------------------
def test_forecast_missing_value_column():
    df = pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=10, freq="H")})
    result = run_forecast(df, sensor_type="electrical")
    assert result == {}
