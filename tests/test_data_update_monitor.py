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
Title: Test — IoT Sensor Data Update Monitor (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for `data_update_monitor.py`. These tests validate correct
    file I/O logic, update detection behavior, and logger integration.

    Arcpy calls are mocked to ensure testing without Esri runtime.
===============================================================================
""".format(version=__version__)

import os
from unittest.mock import mock_open, patch

import pytest

from scripts.modeling.reinforcement_learning import \
    data_update_monitor as monitor


# -------------------------------------------------------------------------
# 1. Fixture: Temp tracking file context
# -------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def cleanup_tracking_file():
    if os.path.exists(monitor.TRACKING_FILE):
        os.remove(monitor.TRACKING_FILE)
    yield
    if os.path.exists(monitor.TRACKING_FILE):
        os.remove(monitor.TRACKING_FILE)


# -------------------------------------------------------------------------
# 2. Test: get_previous_count() with no file
# -------------------------------------------------------------------------
def test_get_previous_count_no_file():
    count = monitor.get_previous_count()
    assert count == 0


# -------------------------------------------------------------------------
# 3. Test: update_tracking_file() and read back
# -------------------------------------------------------------------------
def test_update_and_get_previous_count():
    monitor.update_tracking_file(1234)
    result = monitor.get_previous_count()
    assert result == 1234


# -------------------------------------------------------------------------
# 4. Test: get_current_row_count() with arcpy mocked
# -------------------------------------------------------------------------
@patch("scripts.modeling.reinforcement_learning.data_update_monitor.arcpy")
def test_get_current_row_count(mock_arcpy):
    mock_arcpy.management.GetCount.return_value = [42]
    count = monitor.get_current_row_count()
    assert count == 42


# -------------------------------------------------------------------------
# 5. Test: main() detects change and updates file
# -------------------------------------------------------------------------
@patch(
    "scripts.modeling.reinforcement_learning.data_update_monitor.get_current_row_count"
)
@patch(
    "scripts.modeling.reinforcement_learning.data_update_monitor.update_tracking_file"
)
@patch("scripts.modeling.reinforcement_learning.data_update_monitor.get_previous_count")
def test_main_new_data_triggers_update(mock_prev, mock_update, mock_current):
    mock_prev.return_value = 10
    mock_current.return_value = 15

    monitor.main()
    mock_update.assert_called_once_with(15)


# -------------------------------------------------------------------------
# 6. Test: main() detects no new data
# -------------------------------------------------------------------------
@patch(
    "scripts.modeling.reinforcement_learning.data_update_monitor.get_current_row_count"
)
@patch(
    "scripts.modeling.reinforcement_learning.data_update_monitor.update_tracking_file"
)
@patch("scripts.modeling.reinforcement_learning.data_update_monitor.get_previous_count")
def test_main_no_change(mock_prev, mock_update, mock_current):
    mock_prev.return_value = 100
    mock_current.return_value = 100

    monitor.main()
    mock_update.assert_not_called()
