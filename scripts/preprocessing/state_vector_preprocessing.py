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
Title: State Vector Preprocessing Script (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/preprocessing/state_vector_preprocessing.py

Description:
    Transforms cleaned IoT EDA output into ML-ready state vectors.
    Parses monthly sensor CSVs and derives reinforcement learning input features.
    Includes CLI interface for automation.
===============================================================================
""".format(version=__version__)

import os
import re
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime

# ---------------------------------------------------------------------
# 2) Configuration and Environment Paths
# ---------------------------------------------------------------------
from config.env_config import (
    STATE_VECTOR_FOLDER,
    DQN_STATE_VECTOR_FOLDER,
    create_folders,
)

from scripts.modeling.utils.logger import setup_logger, flush_logger

logger = setup_logger("state_vector_preprocessing")

# Optional: CLI can pass this to reprocess specific month/year or all
MONTHLY_PATTERN = re.compile(r"sensors_(\d{6})\.csv", re.IGNORECASE)

# ---------------------------------------------------------------------
# 3) Helper Functions
# ---------------------------------------------------------------------
def extract_timestamp_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Derives time-based features from the timestamp field.
    Adds: hour, day, weekday, is_weekend
    """
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["hour"] = df["timestamp"].dt.hour
    df["day"] = df["timestamp"].dt.day
    df["weekday"] = df["timestamp"].dt.weekday
    df["is_weekend"] = df["weekday"] >= 5
    return df

def normalize_amp_load(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes normalized amp ratio and z-score.
    """
    if "breaker_rating" in df.columns and "amp_load" in df.columns:
        df["amp_ratio"] = df["amp_load"] / df["breaker_rating"].replace({0: np.nan})
        df["amp_zscore"] = (
            df.groupby("panel_id")["amp_load"]
            .transform(lambda x: (x - x.mean()) / (x.std() + 1e-5))
        )
    return df

def encode_panel_type(df: pd.DataFrame) -> pd.DataFrame:
    """
    One-hot encodes the panel_type field for model input compatibility.
    """
    if "panel_type" in df.columns:
        panel_dummies = pd.get_dummies(df["panel_type"], prefix="type", dtype=int)
        df = pd.concat([df, panel_dummies], axis=1)
    return df

# ---------------------------------------------------------------------
# 4) Main Preprocessing Logic
# ---------------------------------------------------------------------
def process_state_vector(input_path, output_path=None) -> pd.DataFrame:
    """
    Loads a single cleaned monthly CSV from EDA output and processes it
    into a modeling-ready state vector.

    Parameters:
        input_path (str or Path): Path to cleaned monthly CSV file
        output_path (str or Path, optional): Destination for saved state vector CSV

    Returns:
        pd.DataFrame: The processed state vector DataFrame
    """
    input_path = Path(input_path)
    output_path = Path(output_path) if output_path else None

    df = pd.read_csv(input_path, low_memory=False)
    df = extract_timestamp_features(df)
    df = normalize_amp_load(df)
    df = encode_panel_type(df)

    # -----------------------------------------------------------------
    # Infer sensor type based on dominant signal columns
    # -----------------------------------------------------------------
    if "amp_load" in df.columns:
        df["sensor_type"] = "Amp_Load"
    elif "temperature_value" in df.columns:
        df["sensor_type"] = "Temperature"
    elif "co2_ppm" in df.columns:
        df["sensor_type"] = "CO2"
    elif "humidity_percent" in df.columns:
        df["sensor_type"] = "Humidity"
    elif "pressure_hpa" in df.columns:
        df["sensor_type"] = "Pressure"
    else:
        logger.warning("[WARN] Unknown sensor type. Defaulting to 'Unknown'")
        df["sensor_type"] = "Unknown"

    # Ensure core pipeline fields are present (minimal schema validation)
    required = [
        "sensor_id", "panel_id", "timestamp", "hour", "day", "month", "year",
        "panel_type", "amp_load", "kwh_usage", "amp_ratio", "amp_zscore",
        "fault_active", "full_outage", "occupancy_level", "sensor_type"
    ]
    for col in required:
        if col not in df.columns:
            raise ValueError(f"[SCHEMA ERROR] Required column missing: {col}")

    if output_path:
        df.to_csv(output_path, index=False)
        logger.info(f"[SAVE] State vector written to: {output_path}")

    return df

# ---------------------------------------------------------------------
# 5) CLI Entrypoint (Supports --input or --batch)
# ---------------------------------------------------------------------
if __name__ == "__main__":
    create_folders()  # Ensure all paths from env_config are present

    parser = argparse.ArgumentParser(
        description="BIMv3 State Vector Preprocessing Utility (v1.3.1)",
        epilog=(
            "Examples:\n"
            "  Single: python state_vector_preprocessing.py --input data/state_vectors/sensors_July2020.csv\n"
            "  Batch:  python state_vector_preprocessing.py --batch"
        ),
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument(
        "--input", "-i", type=str,
        help="Path to a single cleaned monthly sensor CSV (from eda_cleaning.py)"
    )
    parser.add_argument(
        "--output", "-o", type=str,
        help="Optional path for output CSV. If omitted, no file is saved (for single mode only)."
    )
    parser.add_argument(
        "--batch", "-b", action="store_true",
        help="Enable batch mode to process all monthly cleaned files in state_vectors/"
    )

    args = parser.parse_args()

    logger.info("[CLI] Starting state vector preprocessing...")

    try:
        if args.batch:
            # Process all sensors_YYYYMM.csv in STATE_VECTOR_FOLDER
            for file in sorted(os.listdir(STATE_VECTOR_FOLDER)):
                match = MONTHLY_PATTERN.match(file)
                if match:
                    input_path = os.path.join(STATE_VECTOR_FOLDER, file)
                    output_file = f"state_vector_{match.group(1)}.csv"
                    output_path = os.path.join(DQN_STATE_VECTOR_FOLDER, output_file)

                    logger.info(f"[BATCH] Processing: {input_path}")
                    process_state_vector(input_path=input_path, output_path=output_path)
        elif args.input:
            process_state_vector(input_path=args.input, output_path=args.output)
        else:
            raise ValueError("You must specify either --input or --batch.")
    except Exception as e:
        logger.error(f"[CLI ERROR] {e}")
        raise SystemExit(1)

    logger.info("[CLI] State vector preprocessing complete.")
    flush_logger()
