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
Title: Enhanced Sensor EDA and Feature Engineering Script (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/preprocessing/eda_cleaning.py

Description:
    Performs enhanced feature engineering for BIMv3 RL training.
    Parses IoT simulation CSVs and splits outputs into monthly timestamped files.
    Extracts time features, season labeling, rolling averages, and encodes state.

    Output format: sensors_<Month><Year>.csv (e.g., sensors_July2020.csv)
===============================================================================
""".format(version=__version__)

# ---------------------------------------------------------------------
# 1) Imports and Configuration
# ---------------------------------------------------------------------
import os
import glob
import pandas as pd
from datetime import datetime


from config.env_config import (
    STATE_VECTOR_FOLDER,
    SIM_OUTPUT_FOLDER as SIM_HISTORICAL_IOT_FOLDER,
    SIM_STREAMED_IOT_FOLDER,
)

from scripts.modeling.utils.logger import setup_logger, flush_logger

logger = setup_logger("eda_cleaning")

# ---------------------------------------------------------------------
# 2) Multi-File Loader: Ingest Sensor_Data_*.csv and Sensor_Stream_*.csv
# ---------------------------------------------------------------------
def load_all_simulation_data():
    """
    Loads and deduplicates all Sensor_Data and Sensor_Stream files
    from both historical and live stream folders.
    Supports mixed casing and avoids double-loading.
    """

    folders = [str(SIM_HISTORICAL_IOT_FOLDER), str(SIM_STREAMED_IOT_FOLDER)]
    all_files = set()

    for folder in folders:
        logger.info(f"[DEBUG] Scanning folder: {folder}")
        for root, _, files in os.walk(folder):
            logger.info(f"[DEBUG] Found {len(files)} files in {root}")
            for file in files:
                lower_file = file.lower()
                if (lower_file.startswith("sensor_data_") or lower_file.startswith("sensor_stream_")) and lower_file.endswith(".csv"):
                    abs_path = os.path.normpath(os.path.join(root, file))
                    all_files.add(abs_path)
                    logger.info(f"[DEBUG] File path: {abs_path}")

    if not all_files:
        logger.error("No simulation files found in expected directories.")
        return None

    dataframes = []
    for file in sorted(all_files):
        try:
            df = pd.read_csv(file, low_memory=False)
            dataframes.append(df)
            logger.info(f"[LOAD] Loaded: {file}")
        except Exception as e:
            logger.warning(f"[SKIP] Failed to load {file}: {e}")

    return pd.concat(dataframes, ignore_index=True) if dataframes else None

# ---------------------------------------------------------------------
# 3) Main EDA Pipeline
# ---------------------------------------------------------------------
def run_eda():
    from pandas.tseries.offsets import MonthEnd

    sensor_data = load_all_simulation_data()
    if sensor_data is None or sensor_data.empty:
        logger.error("Sensor dataset is empty after loading.")
        return

    logger.info(f"[PROCESS] Loaded {len(sensor_data)} total records from input sources.")

        # 3a) Deduplicate repeated runs (with static field protection)
    logger.info("[DEDUPE] Averaging repeated entries by Panels_GlobalID and timestamp...")
    sensor_data["timestamp"] = pd.to_datetime(sensor_data["timestamp"], errors="coerce")

    # Define static columns that should not be averaged
    static_cols = [
        "panel_id", "panel_type", "location_category", "floor_level", "breaker_rating",
        "voltage_rating", "Latitude_y", "Longitude_x", "Elevation_z", "occupancy_rating",
        "install_date", "sensor_id", "reading_id"
    ]

    for col in static_cols:
        if col not in sensor_data.columns:
            sensor_data[col] = None

    # Exclude static fields from numeric averaging
    numeric_cols = [
        col for col in sensor_data.select_dtypes(include="number").columns
        if col not in static_cols
    ]

    # Set aggregation dictionary
    agg_dict = {col: "mean" for col in numeric_cols}
    for col in static_cols:
        agg_dict[col] = "first"

    sensor_data = (
        sensor_data
        .groupby(["Panels_GlobalID", "timestamp"], as_index=False)
        .agg(agg_dict)
    )

    logger.info(f"[DEDUPE] Completed. Collapsed to {len(sensor_data)} unique records.")

    # Explicitly cast floor_level to string (to avoid float conversion like 3.0)
    if "floor_level" in sensor_data.columns:
        sensor_data["floor_level"] = sensor_data["floor_level"].astype(str).str.strip()

    # Ensure all expected columns exist after deduplication
    fallback_defaults = {
        "fault_active": False,
        "full_outage": False,
        "fault_spike": False,
        "final_frac": 1.0,
        "PRCP": 0.0,
        "SNOW": 0.0,
        "temperature_value": 22.0,
        "temp_warning_status": "normal",
        "temp_alert_status": "none",
    }
    for col, default in fallback_defaults.items():
        if col not in sensor_data.columns:
            sensor_data[col] = default

        # 3b) Timestamp features
    sensor_data["hour"] = sensor_data["timestamp"].dt.hour
    sensor_data["day"] = sensor_data["timestamp"].dt.day
    sensor_data["month"] = sensor_data["timestamp"].dt.month
    sensor_data["year"] = sensor_data["timestamp"].dt.year
    sensor_data["season"] = sensor_data["month"].map({
        12: "winter", 1: "winter", 2: "winter",
        3: "spring", 4: "spring", 5: "spring",
        6: "summer", 7: "summer", 8: "summer",
        9: "fall",   10: "fall",  11: "fall",
    })

    # Ensure required modeling inputs exist
    required_model_features = [
        "temperature", "humidity", "occupancy", "external_temp", "wind_speed",
        "microclimate_index", "shadow_index", "orientation_deg"
    ]
    for col in required_model_features:
        if col not in sensor_data.columns:
            logger.warning(f"[IMPUTE] Column '{col}' missing — inserting zeros for modeling compatibility.")
            sensor_data[col] = 0.0  # Safe numeric placeholder

    # 3b-extra) Feature alignment for forecasting pipeline (12 total features)
    sensor_data["Amp_Load"] = sensor_data["amp_load"].fillna(0.0) if "amp_load" in sensor_data else 0.0

    # Normalize occupancy_level string labels if stored as float probabilities
    def categorize_occupancy(val):
        if isinstance(val, str):
            return val.strip().title()
        try:
            val = float(val)
            if val < 0.05:
                return "Unoccupied"
            elif val < 0.3:
                return "Low"
            elif val < 0.6:
                return "Office"
            elif val < 0.8:
                return "High"
            else:
                return "Full"
        except:
            return "Unoccupied"

    sensor_data["occupancy_level"] = sensor_data["occupancy_level"].apply(categorize_occupancy)
    
    sensor_data["Occupancy_Level"] = sensor_data["occupancy_level"].map({
        "Unoccupied": 0.0,
        "Low": 0.25,
        "Office": 0.5,
        "Medium": 0.5,
        "High": 0.75,
        "Full": 1.0
    }).fillna(0.0)

    sensor_data["TMAX"] = sensor_data["temperature_value"].fillna(22.0) if "temperature_value" in sensor_data else 22.0
    sensor_data["TMIN"] = sensor_data["temperature_value"].fillna(22.0) if "temperature_value" in sensor_data else 22.0

    sensor_data["Temp_Zscore"] = (
        sensor_data.groupby("panel_id")["temperature_value"]
        .transform(lambda x: (x - x.mean()) / x.std(ddof=0))
        if "temperature_value" in sensor_data else 0.0
    )
    sensor_data["Temp_Zscore"] = sensor_data["Temp_Zscore"].fillna(0.0)

    sensor_data["Amp_Zscore"] = (
        sensor_data.groupby("panel_id")["amp_load"]
        .transform(lambda x: (x - x.mean()) / x.std(ddof=0))
        if "amp_load" in sensor_data else 0.0
    )
    sensor_data["Amp_Zscore"] = sensor_data["Amp_Zscore"].fillna(0.0)

    sensor_data["kWh_estimate"] = sensor_data["kwh_usage"].fillna(0.0) if "kwh_usage" in sensor_data else 0.0

    sensor_data["is_weekend"] = sensor_data["timestamp"].dt.dayofweek >= 5
    sensor_data["is_weekend"] = sensor_data["is_weekend"].astype(int)

    sensor_data["HVAC_Status"] = (
        sensor_data["relay_status"].fillna("OFF").astype(str).str.upper().map({"ON": 1, "OFF": 0})
        if "relay_status" in sensor_data else 0
    )
    sensor_data["HVAC_Status"] = sensor_data["HVAC_Status"].fillna(0).astype(int)

    sensor_data["Recovery_Memory"] = sensor_data["full_outage_extra"].fillna(0.0) if "full_outage_extra" in sensor_data else 0.0

    # 3c) Type encoding (Safe fallback + coercion)
    fallback_columns = {
        "fault_active": False,
        "full_outage": False,
        "fault_spike": False,
        "occupancy_level": "",
        "relay_status": "OFF",
        "temp_warning_status": "normal",
        "temp_alert_status": "none"
    }

    for col, default in fallback_columns.items():
        if col not in sensor_data.columns:
            sensor_data[col] = default
        if col in ["fault_active", "full_outage", "fault_spike"]:
            sensor_data[col] = sensor_data[col].astype(bool)
        else:
            sensor_data[col] = sensor_data[col].astype(str)

    # 3d) Rolling averages
    sensor_data.sort_values(["panel_id", "timestamp"], inplace=True)
    sensor_data["amp_load_rolling_avg"] = (
        sensor_data.groupby("panel_id")["amp_load"]
        .transform(lambda x: x.rolling(window=5, min_periods=1).mean())
    )
    sensor_data["kwh_rolling_avg"] = (
        sensor_data.groupby("panel_id")["kwh_usage"]
        .transform(lambda x: x.rolling(window=5, min_periods=1).mean())
    )

    # 3e) Monthly output and repair
    os.makedirs(STATE_VECTOR_FOLDER, exist_ok=True)
    grouped = sensor_data.groupby(["year", "month"])
    all_panels = sensor_data["panel_id"].unique()

    for (yr, mo), df_month in grouped:
        filename = f"sensors_{yr}{mo:02d}.csv"
        outpath = os.path.join(STATE_VECTOR_FOLDER, filename)
        
        start_ts = pd.Timestamp(year=yr, month=mo, day=1, hour=0)
        end_ts = (start_ts + MonthEnd(1)).replace(hour=23)
        
        if os.path.exists(outpath):
            try:
                existing_df = pd.read_csv(outpath, parse_dates=["timestamp"])
                # Check if it spans the full month range and contains all panels
                expected_range = pd.date_range(start=start_ts, end=end_ts, freq="H")
                existing_index = pd.to_datetime(existing_df["timestamp"])
                panel_coverage_ok = all(panel in existing_df["panel_id"].unique() for panel in all_panels)
                time_coverage_ok = set(expected_range).issubset(set(existing_index))

                if panel_coverage_ok and time_coverage_ok:
                    logger.info(f"[SKIP] File {filename} already complete with full panel and timestamp coverage.")
                    continue
                else:
                    logger.warning(f"[REPROCESS] File {filename} is missing hours or panels. Regenerating.")
            except Exception as e:
                logger.warning(f"[REPROCESS] Failed to validate existing {filename}: {e}. Regenerating.")

        full_range = pd.date_range(start=start_ts, end=end_ts, freq="h")

        repaired_rows = []

        for panel in all_panels:
            df_panel = df_month[df_month["panel_id"] == panel].copy()
            df_panel.set_index("timestamp", inplace=True)
            expected_index = pd.DatetimeIndex(full_range, name="timestamp")
            missing_ts = expected_index.difference(df_panel.index)

            if not missing_ts.empty:
                logger.warning(f"[REPAIR] {len(missing_ts)} missing hours for panel {panel} in {yr}-{mo:02d}")
                repair_df = pd.DataFrame(index=missing_ts)
                repair_df["panel_id"] = panel
                repair_df["timestamp"] = repair_df.index
                repair_df["year"] = yr
                repair_df["month"] = mo
                repair_df["day"] = repair_df["timestamp"].dt.day
                repair_df["hour"] = repair_df["timestamp"].dt.hour
                repair_df["season"] = mo
                repair_df["season"] = repair_df["season"].map({
                    12: "winter", 1: "winter", 2: "winter",
                    3: "spring", 4: "spring", 5: "spring",
                    6: "summer", 7: "summer", 8: "summer",
                    9: "fall",   10: "fall",  11: "fall",
                })

                # Static metadata
                meta_cols = [
                    "breaker_rating", "floor_level", "location_category", "panel_type", "occupancy_rating",
                    "voltage_rating", "Latitude_y", "Longitude_x", "Elevation_z", "install_date", "Panels_GlobalID"
                ]
                for col in meta_cols:
                    val = df_panel[col].dropna().unique()
                    repair_df[col] = val[0] if len(val) == 1 else pd.NA

                # Dynamic placeholder fields
                dynamic_cols = [
                    "amp_load", "kwh_usage", "amp_load_rolling_avg", "kwh_rolling_avg",
                    "temperature_value", "fault_active", "full_outage", "fault_spike",
                    "final_frac", "PRCP", "SNOW", "temp_warning_status", "temp_alert_status",
                    "sensor_id", "reading_id", "occupancy_level", "relay_status"
                ]
                for col in dynamic_cols:
                    if col not in repair_df.columns:
                        repair_df[col] = pd.NA

                repaired_rows.append(repair_df)  # timestamp remains as column, avoids error

        if repaired_rows:
            df_repair = pd.concat(repaired_rows, ignore_index=True)
            if not df_repair.empty and not df_repair.dropna(how="all").empty:
                df_month = pd.concat([df_month.reset_index(), df_repair], ignore_index=True)

        df_month.sort_values(["panel_id", "timestamp"], inplace=True)

        preferred_order = [
            "sensor_id", "panel_id", "breaker_rating", "floor_level", "location_category",
            "panel_type", "occupancy_rating", "voltage_rating", "Latitude_y", "Longitude_x",
            "Elevation_z", "install_date", "reading_id", "timestamp", "hour", "day", "month",
            "year", "season", "amp_load", "kwh_usage", "amp_load_rolling_avg", "kwh_rolling_avg",
            "temperature_value", "temp_warning_status", "temp_alert_status", "occupancy_level",
            "relay_status", "fault_active", "full_outage", "fault_spike", "final_frac", "PRCP",
            "SNOW", "Panels_GlobalID", "full_outage_extra"
        ]

        missing = [col for col in preferred_order if col not in df_month.columns]
        if missing:
            logger.warning(f"[WARNING] Missing expected columns in {filename}: {missing}. These columns will be skipped in ordering.")
            logger.info(f"[SUMMARY] Cleaning complete. Processed {len(grouped)} months, saved to {STATE_VECTOR_FOLDER}")

        else:
            df_month = df_month[preferred_order]

            # --- Enforce string formatting for key numeric metadata fields ---
            string_meta_cols = [
                "breaker_rating", "floor_level", "voltage_rating",
                "Latitude_y", "Longitude_x", "Elevation_z"
            ]
            for col in string_meta_cols:
                if col in df_month.columns:
                    df_month[col] = df_month[col].apply(
                        lambda x: str(int(x)) if pd.notnull(x) and float(x).is_integer()
                        else str(x) if pd.notnull(x)
                        else ""
                    )

        df_month.to_csv(outpath, index=False)
        logger.info(f"[CLEANED] Saved repaired and ordered monthly data to {outpath}")

# ---------------------------------------------------------------------
# 4) Entrypoint
# ---------------------------------------------------------------------
if __name__ == "__main__":
    run_eda()
    logger.info("Logger flushed successfully.")
    flush_logger()
