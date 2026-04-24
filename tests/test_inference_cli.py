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
Title: Test — CLI Inference Script (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for the `inference.py` script in the BIMv3 system. Validates:
    - Argument error handling
    - Model loading via subprocess
    - Output CSV creation after prediction

    This test verifies CLI compliance and deployment readiness of the standalone
    forecasting inference utility.
===============================================================================
""".format(version=__version__)

import os
import shutil
import subprocess

import pytest

from config.env_config import FORECAST_OUTPUT_FOLDER

SCRIPT_PATH = os.path.join("scripts", "modeling", "forecasting", "inference.py")
MODEL_DIR = os.path.join(FORECAST_OUTPUT_FOLDER, "trained_forecast_model")
PREDICTIONS_CSV = "predictions.csv"


# -------------------------------------------------------------------------
# Fixture: Clean up predictions.csv after test
# -------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def cleanup_predictions_file():
    if os.path.exists(PREDICTIONS_CSV):
        os.remove(PREDICTIONS_CSV)
    yield
    if os.path.exists(PREDICTIONS_CSV):
        os.remove(PREDICTIONS_CSV)


# -------------------------------------------------------------------------
# Test 1: Missing argument exits with error
# -------------------------------------------------------------------------
def test_inference_missing_arg():
    result = subprocess.run(["python", SCRIPT_PATH], capture_output=True, text=True)
    assert result.returncode != 0
    assert "missing" in result.stdout.lower() or "error" in result.stdout.lower()


# -------------------------------------------------------------------------
# Test 2: Valid model path runs and outputs predictions.csv
# -------------------------------------------------------------------------
def test_inference_cli_output_generation():
    assert os.path.isdir(MODEL_DIR), f"Test requires model directory: {MODEL_DIR}"

    result = subprocess.run(
        ["python", SCRIPT_PATH, MODEL_DIR], capture_output=True, text=True
    )
    assert result.returncode == 0, f"Script failed: {result.stderr}"
    assert os.path.exists(PREDICTIONS_CSV), "Predictions CSV not created"
