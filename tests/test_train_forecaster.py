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
Title: Test — Multi-Sensor Forecasting Pipeline Orchestrator (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for `train_forecaster.py`, mocking the forecasting loop
    and validating core execution stages: file discovery, forecast call,
    result export, metric logging, and model saving safety.

    Complies with BIMv3 v1.2.0 pipeline standards and mocks I/O behavior.
===============================================================================
""".format(version=__version__)

import os
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

from scripts.modeling.forecasting import train_forecaster


# ------------------------------------------------------------------------------
# 1. Mock: Latest Enhanced Sensor CSV
# ------------------------------------------------------------------------------
@pytest.fixture
def mock_enhanced_csv(tmp_path):
    test_csv = tmp_path / "Enhanced_Sensor_Data_20250328_010101.csv"
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-03-28", periods=15, freq="H"),
            "value": np.random.rand(15),
            "temperature": np.random.rand(15),
            "humidity": np.random.rand(15),
            "occupancy": np.random.randint(0, 3, size=15),
            "external_temp": np.random.rand(15),
            "wind_speed": np.random.rand(15),
            "hour": np.random.randint(0, 24, size=15),
            "dayofweek": np.random.randint(0, 7, size=15),
            "microclimate_index": np.random.rand(15),
            "shadow_index": np.random.rand(15),
            "orientation_deg": np.random.randint(0, 360, size=15),
        }
    )
    df.to_csv(test_csv, index=False)
    return str(test_csv)


# ------------------------------------------------------------------------------
# 2. Patch: run_forecast and logger-dependent functions
# ------------------------------------------------------------------------------
@pytest.fixture
def patch_forecast_pipeline(tmp_path, mock_enhanced_csv):
    with patch(
        "scripts.modeling.forecasting.train_forecaster.get_latest_enhanced_csv"
    ) as mock_get_csv, patch(
        "scripts.modeling.forecasting.train_forecaster.run_forecast"
    ) as mock_forecast, patch(
        "scripts.modeling.forecasting.train_forecaster.export_forecast_results"
    ) as mock_export, patch(
        "scripts.modeling.forecasting.train_forecaster.save_model_as_savedmodel"
    ) as mock_save_model, patch(
        "scripts.modeling.forecasting.train_forecaster.evaluate_forecast"
    ) as mock_eval, patch(
        "scripts.modeling.forecasting.train_forecaster.log_metrics_to_csv"
    ) as mock_log_metrics:

        mock_get_csv.return_value = mock_enhanced_csv

        mock_forecast.return_value = {
            "model": "LSTM-Contextual",
            "sensor_type": "electrical",
            "predictions": list(np.random.rand(10)),
            "actuals": list(np.random.rand(10)),
            "state_vectors": [list(np.random.rand(50)) for _ in range(10)],
        }

        mock_eval.return_value = {"MSE": 0.02, "MAE": 0.1, "RMSE": 0.14, "R2": 0.95}

        yield {
            "mock_forecast": mock_forecast,
            "mock_export": mock_export,
            "mock_eval": mock_eval,
            "mock_log_metrics": mock_log_metrics,
            "mock_save_model": mock_save_model,
        }


# ------------------------------------------------------------------------------
# 3. Test: Full Forecasting Pipeline Execution
# ------------------------------------------------------------------------------
def test_train_forecaster_main_executes(patch_forecast_pipeline):
    try:
        train_forecaster.main()

        # Confirm run_forecast called
        patch_forecast_pipeline["mock_forecast"].assert_called_once()

        # Confirm export and metrics were attempted
        patch_forecast_pipeline["mock_export"].assert_called_once()
        patch_forecast_pipeline["mock_eval"].assert_called_once()
        patch_forecast_pipeline["mock_log_metrics"].assert_called_once()

    except Exception as e:
        pytest.fail(f"train_forecaster.main() failed: {str(e)}")
