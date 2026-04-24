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
Title: BIMv3 Data Loader Utility (v{version})
Author: Nathanael Sheean
Date: March 2025
Location: scripts/modeling/utils/data_loader.py

Description:
    Utility module to load the most recent IoT sensor state vector dataset
    from either CSV files or directly from a geodatabase Sensors Feature Class.

    Includes optional wrapper to detect new GDB sensor rows and append them
    into the pipeline for continuous training support.
===============================================================================
""".format(version=__version__)

import os
from datetime import datetime

import pandas as pd

from config.env_config import DATA_FOLDER, GDB_PATH, SENSORS_FC
from scripts.modeling.utils.logger import log, log_error


# ---------------------------------------------------------------------------
# 1) Load Most Recent CSV-Based State Vector Dataset
# ---------------------------------------------------------------------------
def fetch_latest_state_vector(
    state_vector_folder=None, file_prefix="State_Vector_Data"
) -> tuple[pd.DataFrame, str] | tuple[None, None]:
    """
    Load the most recent state vector CSV file (offline training standard).

    Parameters
    ----------
    state_vector_folder : str, optional
        Path to DeepQ folder. If None, uses default from env_config.

    file_prefix : str
        Filename prefix to identify state vector files.

    Returns
    -------
    tuple[pd.DataFrame, str] or (None, None)
        DataFrame and timestamp suffix, or None if loading fails.
    """
    try:
        if state_vector_folder is None:
            state_vector_folder = os.path.join(
                DATA_FOLDER, "Simulated_IoT_historical", "DeepQ"
            )

        if not os.path.exists(state_vector_folder):
            raise FileNotFoundError(f"Missing folder: {state_vector_folder}")

        csv_files = [
            f
            for f in os.listdir(state_vector_folder)
            if f.startswith(file_prefix) and f.endswith(".csv")
        ]
        if not csv_files:
            log(f"No state vector CSV files found in {state_vector_folder}")
            return None, None

        csv_files.sort(
            key=lambda x: os.path.getmtime(os.path.join(state_vector_folder, x)),
            reverse=True,
        )
        latest_file = csv_files[0]
        latest_path = os.path.join(state_vector_folder, latest_file)
        timestamp_suffix = latest_file.replace(file_prefix + "_", "").replace(
            ".csv", ""
        )

        df = pd.read_csv(latest_path)
        log(f"Latest state vector CSV loaded: {latest_file} | Rows: {len(df)}")
        return df, timestamp_suffix

    except Exception as e:
        log_error(
            f"Failed to load latest state vector CSV: {e}",
            context="fetch_latest_state_vector",
        )
        return None, None


# ---------------------------------------------------------------------------
# 2) Load State Vector Directly from Sensors FC in GDB (Optional)
# ---------------------------------------------------------------------------
def fetch_state_vector_from_gdb(
    gdb_path=GDB_PATH, sensors_fc=SENSORS_FC, fields=None
) -> pd.DataFrame | None:
    """
    Load state vector data directly from the Sensors Feature Class in a GDB.

    Parameters
    ----------
    gdb_path : str
        Path to the geodatabase (.gdb)

    sensors_fc : str
        Name of the feature class (e.g., "Sensors")

    fields : list[str], optional
        List of fields to extract. If None, uses all non-OID/non-geometry fields.

    Returns
    -------
    pd.DataFrame or None
        Loaded DataFrame, or None if error occurs.
    """
    try:
        import arcpy

        full_fc_path = os.path.join(gdb_path, sensors_fc)
        if not arcpy.Exists(full_fc_path):
            raise FileNotFoundError(f"Sensors FC not found: {full_fc_path}")

        if fields is None:
            fields = [
                f.name
                for f in arcpy.ListFields(full_fc_path)
                if f.type not in ("OID", "Geometry")
            ]

        data = [
            dict(zip(fields, row))
            for row in arcpy.da.SearchCursor(full_fc_path, fields)
        ]
        df = pd.DataFrame(data)
        log(f"GDB sensor data loaded from: {full_fc_path} | Records: {len(df)}")
        return df

    except ImportError:
        log_error(
            "arcpy module not available. Please ensure ArcGIS Pro environment is active.",
            context="fetch_state_vector_from_gdb",
        )
        return None
    except Exception as e:
        log_error(
            f"Failed to read from GDB: {e}", context="fetch_state_vector_from_gdb"
        )
        return None


# ---------------------------------------------------------------------------
# 3) Append GDB Sensor Data to DeepQ CSV (Hybrid Pipeline Extension)
# ---------------------------------------------------------------------------
def append_gdb_sensors_to_state_vector(
    state_vector_folder=None, fields=None
) -> str | None:
    """
    Append the current GDB sensor records into a new CSV for hybrid learning.

    Parameters
    ----------
    state_vector_folder : str, optional
        Target folder to save CSV

    fields : list[str], optional
        Optional list of fields to extract from GDB

    Returns
    -------
    str or None
        Path to output CSV or None if failed
    """
    try:
        if state_vector_folder is None:
            state_vector_folder = os.path.join(
                DATA_FOLDER, "Simulated_IoT_historical", "DeepQ"
            )

        df = fetch_state_vector_from_gdb(fields=fields)
        if df is None or df.empty:
            log("No data extracted from GDB. Append skipped.")
            return None

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_file = os.path.join(
            state_vector_folder, f"State_Vector_Data_{timestamp}.csv"
        )
        df.to_csv(out_file, index=False)
        log(f"GDB sensor data appended to new CSV: {out_file}")
        return out_file

    except Exception as e:
        log_error(
            f"Failed to append GDB sensor data to state vector CSV: {e}",
            context="append_gdb_sensors_to_state_vector",
        )
        return None
