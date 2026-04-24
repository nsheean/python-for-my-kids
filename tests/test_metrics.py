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
Title: Test — Forecast Evaluation Metrics Utility (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Tests forecast evaluation and logging functions from metrics.py.

    Validates metric correctness using known values and mocks CSV file writes
    to verify structured output without touching disk. Aligned with BIMv3
    secure logging, reproducibility, and audit tracking standards.
===============================================================================
""".format(version=__version__)

import os
from unittest.mock import MagicMock, mock_open, patch

import pytest

from scripts.modeling.utils.metrics import (evaluate_forecast,
                                            log_metrics_to_csv)


# ------------------------------------------------------------------------------
# 1. Test: Metric Evaluation (Numerical)
# ------------------------------------------------------------------------------
def test_evaluate_forecast_correctness():
    predictions = [2.5, 0.0, 2.0, 8.0]
    actuals = [3.0, -0.5, 2.0, 7.0]

    result = evaluate_forecast(predictions, actuals)

    # Expected values from sklearn
    assert isinstance(result, dict)
    assert round(result["MSE"], 4) == 0.375
    assert round(result["MAE"], 4) == 0.5
    assert round(result["RMSE"], 4) == 0.6124
    assert round(result["R2"], 4) == 0.9486


# ------------------------------------------------------------------------------
# 2. Test: Evaluation Error Handling
# ------------------------------------------------------------------------------
def test_evaluate_forecast_with_mismatch():
    preds = [1, 2]
    trues = [1]  # Mismatch length
    result = evaluate_forecast(preds, trues)
    assert isinstance(result, dict)
    assert result == {}  # Should safely return empty dict


# ------------------------------------------------------------------------------
# 3. Test: Forecast Metrics Logging to CSV (Mocked)
# ------------------------------------------------------------------------------
@patch("scripts.modeling.utils.metrics.open", new_callable=mock_open)
@patch("scripts.modeling.utils.metrics.os.path.exists")
@patch("csv.writer")
def test_log_metrics_to_csv(mock_csv_writer, mock_exists, mock_file):
    metrics = {"MSE": 0.123, "MAE": 0.111, "RMSE": 0.351, "R2": 0.992}
    mock_exists.return_value = False  # simulate fresh file

    log_metrics_to_csv(
        metrics_dict=metrics,
        sensor_type="electrical",
        model_name="LSTM-Contextual",
        output_folder="mock_output",
    )

    mock_file.assert_called_once()
    mock_csv_writer.assert_called_once()
    writer_instance = mock_csv_writer.return_value
    writer_instance.writerow.assert_any_call(
        ["timestamp", "sensor_type", "model", "MSE", "MAE", "RMSE", "R2"]
    )
    writer_instance.writerow.assert_any_call(
        pytest.approx(
            [  # timestamp is dynamic; skip exact match
                pytest.matchers.any(str),
                "electrical",
                "LSTM-Contextual",
                0.123,
                0.111,
                0.351,
                0.992,
            ]
        )
    )
