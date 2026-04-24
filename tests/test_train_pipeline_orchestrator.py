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
Title: Test — BIMv3 Training Pipeline Orchestrator (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for the BIMv3 training pipeline orchestrator (`train_pipeline_orchestrator.py`).
    Mocks all external module calls to ensure control flow, logging, and exception handling
    are functioning correctly during staged pipeline execution.
===============================================================================
""".format(version=__version__)

from unittest.mock import MagicMock, patch

import pytest

from scripts.modeling.reinforcement_learning import train_pipeline_orchestrator


# ------------------------------------------------------------------------------
# 1. Test: Successful Full Pipeline Execution
# ------------------------------------------------------------------------------
@patch("scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log")
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.flush_logger"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_pipeline_run"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.run_post_training_diagnostics"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.train_dqn_main"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.train_forecaster.main"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.state_vector_preprocessing.main"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.eda_cleaning"
)
def test_full_pipeline_success(
    mock_eda,
    mock_state_vec,
    mock_forecast,
    mock_train_dqn,
    mock_diag,
    mock_pipeline_log,
    mock_flush,
    mock_log,
):
    # Mock return values from train_dqn.main()
    mock_train_dqn.return_value = (
        100,  # total_episodes
        [1.0] * 100,  # rewards_list
        [0.1] * 100,  # q_value_log
        0.05,  # final_epsilon
        600,  # training_duration (10 min)
        [1, 0, 1, 1],  # true_labels
        [1, 1, 1, 0],  # predicted_labels
    )

    # Run the full pipeline (all mocked)
    train_pipeline_orchestrator.run_pipeline()

    # Ensure all pipeline stages were attempted
    assert mock_eda.called
    assert mock_state_vec.called
    assert mock_forecast.called
    assert mock_train_dqn.called
    assert mock_diag.called
    assert mock_pipeline_log.call_count >= 5  # One per stage
    assert mock_flush.called
    assert mock_log.call_count > 0


# ------------------------------------------------------------------------------
# 2. Test: Handles EDA Cleaning Failure Gracefully
# ------------------------------------------------------------------------------
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_pipeline_run"
)
@patch("scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_error")
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.eda_cleaning",
    side_effect=Exception("EDA failed"),
)
def test_pipeline_handles_eda_failure(mock_eda, mock_log_error, mock_pipeline_log):
    train_pipeline_orchestrator.run_pipeline()
    mock_log_error.assert_called()
    mock_pipeline_log.assert_any_call("EDA Cleaning", "Failed", "EDA failed")


# ------------------------------------------------------------------------------
# 3. Test: Handles Forecast Training Failure Gracefully
# ------------------------------------------------------------------------------
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_pipeline_run"
)
@patch("scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_error")
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.state_vector_preprocessing.main"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.eda_cleaning"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.train_forecaster.main",
    side_effect=Exception("Forecast crash"),
)
def test_pipeline_handles_forecast_failure(
    mock_forecast, mock_eda, mock_statevec, mock_log_error, mock_pipeline_log
):
    train_pipeline_orchestrator.run_pipeline()
    mock_log_error.assert_called()
    mock_pipeline_log.assert_any_call("Forecast Training", "Failed", "Forecast crash")


# ------------------------------------------------------------------------------
# 4. Test: Handles DQN Training Return Mismatch
# ------------------------------------------------------------------------------
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_pipeline_run"
)
@patch("scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.log_error")
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.train_dqn_main",
    return_value=[1, 2],
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.state_vector_preprocessing.main"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.eda_cleaning"
)
@patch(
    "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator.train_forecaster.main"
)
def test_pipeline_dqn_return_format_mismatch(
    mock_forecast,
    mock_eda,
    mock_statevec,
    mock_train_dqn,
    mock_log_error,
    mock_pipeline_log,
):
    train_pipeline_orchestrator.run_pipeline()
    mock_log_error.assert_called()
    mock_pipeline_log.assert_any_call(
        "Double DQN Training",
        "Failed",
        "Unexpected output from train_dqn.main(). Expected 7 values.",
    )
