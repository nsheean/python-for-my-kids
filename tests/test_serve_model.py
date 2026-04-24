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
Title: Test — BIMv3 Model Serving API (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for the BIMv3 Flask API (serve_model.py) using test_client.
    Tests cover /, /predict, /validate-csv, and /model-metrics routes with
    mock input to ensure response structure and robustness.

Version v1.3.0: Initial API route test suite using app.test_client().
===============================================================================
""".format(version=__version__)

import json
import os
import tempfile
from io import BytesIO

import numpy as np
import pandas as pd
import pytest

from scripts.api import serve_model

app = serve_model.app  # Access Flask app object


# -------------------------------------------------------------------------------
# 1. Home Route
# -------------------------------------------------------------------------------
def test_home_route():
    with app.test_client() as client:
        response = client.get("/")
        assert response.status_code == 200
        data = response.get_json()
        assert "message" in data
        assert "API" in data["message"]


# -------------------------------------------------------------------------------
# 2. Predict Route
# -------------------------------------------------------------------------------
def test_predict_route():
    with app.test_client() as client:
        dummy_input = {"inputs": [[1.0, 0.0, 3, 1, 0, 22.5, 0.8]]}
        response = client.post("/predict", json=dummy_input)
        assert response.status_code == 200
        data = response.get_json()
        assert "predictions" in data
        assert isinstance(data["predictions"], list)


# -------------------------------------------------------------------------------
# 3a. Validate CSV — Valid
# -------------------------------------------------------------------------------
def test_validate_csv_route_valid():
    valid_data = {
        "sensor_id": ["abc123"],
        "occupancy_level": [2],
        "fault_active": [False],
        "relay_status": ["on"],
        "full_outage": [False],
        "current_amp": [15.2],
        "temp_c": [21.4],
    }
    df = pd.DataFrame(valid_data)
    csv_bytes = BytesIO()
    df.to_csv(csv_bytes, index=False)
    csv_bytes.seek(0)

    with app.test_client() as client:
        data = {"file": (csv_bytes, "valid.csv")}
        response = client.post(
            "/validate-csv", content_type="multipart/form-data", data=data
        )
        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data.get("success") is True


# -------------------------------------------------------------------------------
# 3b. Validate CSV — Invalid
# -------------------------------------------------------------------------------
def test_validate_csv_route_invalid():
    bad_data = {"sensor_id": ["abc123"], "current_amp": ["high"]}
    df = pd.DataFrame(bad_data)
    csv_bytes = BytesIO()
    df.to_csv(csv_bytes, index=False)
    csv_bytes.seek(0)

    with app.test_client() as client:
        data = {"file": (csv_bytes, "invalid.csv")}
        response = client.post(
            "/validate-csv", content_type="multipart/form-data", data=data
        )
        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data.get("success") is False
        assert "missing_fields" in json_data


# -------------------------------------------------------------------------------
# 4. Model Metrics Route
# -------------------------------------------------------------------------------
def test_model_metrics_route():
    with app.test_client() as client:
        response = client.get("/model-metrics")
        assert response.status_code == 200
        data = response.get_json()
        assert "model_name" in data
        assert "reward" in data


# -------------------------------------------------------------------------------
# 5. Run Training Trigger — Skipped in Unit Context
# -------------------------------------------------------------------------------
@pytest.mark.skip(reason="Run-training triggers full pipeline; skip in unit tests.")
def test_run_training_trigger():
    with app.test_client() as client:
        response = client.post("/run-training")
        assert response.status_code in [200, 500]
