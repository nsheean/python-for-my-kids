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
Title: Test — State Vector Schema Validator (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for the validate_input_schema.py module using controlled
    temporary CSV samples. Ensures field type validation and required field
    detection logic is working as expected.

Version v1.3.0: Initial test suite using tempfile-based CSV generation.
===============================================================================
""".format(version=__version__)

import os
import tempfile

import pandas as pd
import pytest

from scripts.modeling.utils.logger import log
from scripts.modeling.utils.validate_input_schema import validate_input_schema

SCHEMA_PATH = os.path.join("config", "state_vector_input_schema.json")


# ------------------------------------------------------------------------------
# Helper to write temporary CSV for testing
# ------------------------------------------------------------------------------
def create_temp_csv(data: dict) -> str:
    df = pd.DataFrame(data)
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    df.to_csv(tmp.name, index=False)
    return tmp.name


# ------------------------------------------------------------------------------
# Test Case: Valid input should pass
# ------------------------------------------------------------------------------
def test_valid_input_schema():
    valid_data = {
        "sensor_id": ["abc123"],
        "occupancy_level": [2],
        "fault_active": [False],
        "relay_status": ["on"],
        "full_outage": [False],
        "current_amp": [15.2],
        "temp_c": [21.4],
    }

    csv_path = create_temp_csv(valid_data)
    result = validate_input_schema(csv_path, SCHEMA_PATH)
    os.remove(csv_path)

    assert result["valid"] is True
    assert result["missing_fields"] == []
    assert result["type_mismatches"] == []
    log("[TEST] test_valid_input_schema passed.")


# ------------------------------------------------------------------------------
# Test Case: Missing required fields
# ------------------------------------------------------------------------------
def test_missing_fields():
    incomplete_data = {"sensor_id": ["abc123"], "temp_c": [22.5]}

    csv_path = create_temp_csv(incomplete_data)
    result = validate_input_schema(csv_path, SCHEMA_PATH)
    os.remove(csv_path)

    assert result["valid"] is False
    assert "occupancy_level" in result["missing_fields"]
    log("[TEST] test_missing_fields passed.")


# ------------------------------------------------------------------------------
# Test Case: Wrong data types
# ------------------------------------------------------------------------------
def test_type_mismatch():
    bad_types_data = {
        "sensor_id": ["abc123"],
        "occupancy_level": ["HIGH"],  # should be integer
        "fault_active": ["no"],  # should be boolean
        "relay_status": ["on"],
        "full_outage": [False],
        "current_amp": ["twenty"],  # should be number
        "temp_c": [23.1],
    }

    csv_path = create_temp_csv(bad_types_data)
    result = validate_input_schema(csv_path, SCHEMA_PATH)
    os.remove(csv_path)

    assert result["valid"] is False
    assert any("occupancy_level" in s for s in result["type_mismatches"])
    assert any("current_amp" in s for s in result["type_mismatches"])
    log("[TEST] test_type_mismatch passed.")
