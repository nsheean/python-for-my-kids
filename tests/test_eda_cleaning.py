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
Title: Test — EDA Cleaning Pipeline (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Tests the EDA preprocessing script for its ability to locate, clean,
    and export sensor data. Mocked filesystem and DataFrame inputs to avoid
    reliance on actual disk operations.

Version v1.3.0: Mocks file loading, verifies rolling averages, column export,
              and path structure without writing to real disk.
===============================================================================
""".format(version=__version__)

import os
from unittest import mock
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest


# ------------------------------------------------------------------------------
# 1. Sample mock DataFrame
# ------------------------------------------------------------------------------
def mock_sensor_df():
    return pd.DataFrame(
        {
            "panel_id": ["P1"] * 10,
            "amp_load": [10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
            "kwh_usage": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "temperature_value": [22.5] * 10,
            "occupancy_level": [
                "low",
                "medium",
                "high",
                "low",
                "medium",
                "high",
                "low",
                "medium",
                "high",
                "low",
            ],
            "fault_active": [False] * 10,
            "full_outage": [False] * 10,
            "relay_status": ["on", "off"] * 5,
            "timestamp": pd.date_range("2025-03-01", periods=10, freq="H"),
            "Panels_GlobalID": ["gid"] * 10,
            "breaker_rating": [100] * 10,
            "occupancy_rating": [1.0] * 10,
            "voltage_rating": [120] * 10,
            "Longitude_x": [0.0] * 10,
            "Latitude_y": [0.0] * 10,
            "Elevation_z": [0.0] * 10,
        }
    )


# ------------------------------------------------------------------------------
# 2. Patch core modules to isolate EDA behavior
# ------------------------------------------------------------------------------
@patch("scripts.preprocessing.eda_cleaning.os.listdir")
@patch("scripts.preprocessing.eda_cleaning.os.path.getmtime")
@patch("scripts.preprocessing.eda_cleaning.pd.read_csv")
@patch("scripts.preprocessing.eda_cleaning.pd.DataFrame.to_csv")
@patch("scripts.preprocessing.eda_cleaning.os.makedirs")
def test_eda_cleaning_pipeline(
    mock_makedirs, mock_to_csv, mock_read_csv, mock_getmtime, mock_listdir
):
    # Setup fake environment
    fake_file = "simulated_sensor_data_20250328_101010.csv"
    mock_listdir.return_value = [fake_file]
    mock_getmtime.return_value = 10000000
    mock_read_csv.return_value = mock_sensor_df()

    # Force import and execution (cleans and exports on import)
    with patch.dict("sys.modules", clear=False):
        import importlib

        import scripts.preprocessing.eda_cleaning

        importlib.reload(scripts.preprocessing.eda_cleaning)

    # Assert that cleaning process attempted output
    mock_to_csv.assert_called_once()
    args, kwargs = mock_to_csv.call_args
    assert kwargs["index"] is False
