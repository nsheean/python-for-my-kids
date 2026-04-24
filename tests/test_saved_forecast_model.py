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
Title: Test — BIMv3 Saved Forecast Model Inference (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    This test suite validates the TensorFlow SavedModel exported by BIMv3’s
    forecasting pipeline. It ensures:
      - Model loads successfully from disk.
      - Inference runs correctly on dummy inputs.
      - Predictions are numerically valid.
      - Output directory and files exist.
===============================================================================
""".format(version=__version__)

import os

import numpy as np
import pytest
import tensorflow as tf

from config.env_config import DQN_OUTPUT_FOLDER
from scripts.modeling.utils.logger import log_error, setup_logger

# Initialize test logger
logger = setup_logger("test_saved_forecast_model")

# ------------------------------------------------------------------------------
# 1. Constants
# ------------------------------------------------------------------------------
MODEL_PATH = os.path.join(DQN_OUTPUT_FOLDER, "models", "trained_forecast_model")


# ------------------------------------------------------------------------------
# 2. Helper: Generate Dummy Input
# ------------------------------------------------------------------------------
def generate_dummy_input(n_samples=5, n_features=5):
    return np.random.rand(n_samples, n_features).astype(np.float32)


# ------------------------------------------------------------------------------
# 3. Test: Model Load
# ------------------------------------------------------------------------------
def test_model_load():
    try:
        assert os.path.exists(
            MODEL_PATH
        ), f"SavedModel path does not exist: {MODEL_PATH}"
        model = tf.keras.models.load_model(MODEL_PATH)
        assert isinstance(model, tf.keras.Model)
        logger.info("[PASS] Forecast model loaded successfully.")
    except Exception as e:
        log_error(str(e), "Model load test failed")
        assert False, f"Model load test failed: {e}"


# ------------------------------------------------------------------------------
# 4. Test: Inference Validity
# ------------------------------------------------------------------------------
def test_model_inference():
    try:
        model = tf.keras.models.load_model(MODEL_PATH)
        dummy_input = generate_dummy_input()
        predictions = model.predict(dummy_input)
        assert isinstance(predictions, np.ndarray)
        assert predictions.shape[0] == dummy_input.shape[0]
        assert np.isfinite(predictions).all(), "Predictions contain NaN or inf"
        logger.info(f"[PASS] Inference completed with shape {predictions.shape}")
    except Exception as e:
        log_error(str(e), "Model inference test failed")
        assert False, f"Model inference test failed: {e}"


# ------------------------------------------------------------------------------
# 5. Test: Output Folder Exists
# ------------------------------------------------------------------------------
def test_output_model_folder_exists():
    try:
        assert os.path.isdir(MODEL_PATH), f"SavedModel folder is missing: {MODEL_PATH}"
        logger.info(f"[PASS] Model directory verified: {MODEL_PATH}")
    except Exception as e:
        log_error(str(e), "Model output folder verification failed")
        assert False, f"Model output folder verification failed: {e}"


# ------------------------------------------------------------------------------
# Entry point for manual runs
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    pytest.main()
