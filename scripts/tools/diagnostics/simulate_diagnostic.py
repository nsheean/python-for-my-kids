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
Title: Simulated IoT Data Diagnostic Script (v{version})
Author: BIMv3 Diagnostics Suite
Date: 1 April 2025
Location: scripts/tools/diagnostics/simulate_diagnostic.py

Description:
    This script performs diagnostics on simulated IoT data files. It checks for:
        1. Unique timestamps per panel.
        2. Total expected vs actual rows.
        3. Duplicate timestamp entries.
===============================================================================
""".format(version=__version__)

import pandas as pd

df = pd.read_csv(
    "data/Simulated_IoT_historical/Sensor_Data_20250410_113520.csv",
    parse_dates=["timestamp"],
)

# How many unique timestamps per panel?
print(df.groupby("panel_id")["timestamp"].nunique().sort_values())

# Check total expected vs actual
print(f"Expected rows: {22 * 48912}")
print(f"Actual rows: {len(df)}")

# Look for duplicates
dupes = df[df.duplicated(subset=["panel_id", "timestamp"])]
print(f"Duplicate timestamp entries: {len(dupes)}")
