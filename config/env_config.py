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
Title: BIMv3 Environment Configuration (v{version})
Author: Nathanael Sheean
Date: 15 April 2025
Location: config/env_config.py

Description:
    Centralized environment configuration for BIMv3 simulation and modeling.
    Defines all paths to input/output folders for each ML pipeline stage,
    ensuring clarity and modular reproducibility across training, simulation,
    inference, diagnostics, and model serving.

    Updated v1.3.1 to fix input/output folder role confusion in forecasting and
    reinforce correct file naming standards across stages.
===============================================================================
""".format(version=__version__)

import datetime
import os
from pathlib import Path
import yaml

# === Environment Variables ===

# Define the project root as the grandparent of this file (e.g., config/env_config.py)
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Cross-platform data root path (can override with BIMV3_DATA_PATH env variable)
BASE_DATA_DIR = PROJECT_ROOT / "data"

# === Environment Mode ===
# Options: "DEV", "TEST", "PROD"
ENV_MODE = os.getenv("ENV_MODE", "DEV")  # Default to DEV
DEBUG_MODE = ENV_MODE in ["DEV", "TEST"]

# === Project Root Detection ===
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# === Input CSV Sources (NOAA and Panels) ===
PANELS_CSV_PATH = PROJECT_ROOT / "data" / "UploadedCSVs" / "panels.csv"
NOAA_CSV_PATH = PROJECT_ROOT / "data" / "UploadedCSVs" / "NOAA.csv"

# === Simulation Outputs ===
SIM_OUTPUT_FOLDER = BASE_DATA_DIR / "Simulated_IoT_historical"    # simulate_sensors.py
SIM_STREAMED_IOT_FOLDER   = BASE_DATA_DIR / "Simulated_IoT_streaming"     # live_simulate_sensor.py

# === EDA Output ===
STATE_VECTOR_FOLDER       = BASE_DATA_DIR / "state_vectors"               # eda_cleaning.py

# === State Vector Output for Forecast/RL ===
DQN_STATE_VECTOR_FOLDER   = SIM_OUTPUT_FOLDER / "DeepQ"           # state_vector_preprocessing.py

# === Forecasting Outputs (train_forecaster.py) ===
FORECAST_OUTPUT_FOLDER    = SIM_OUTPUT_FOLDER / "Forecasts"       # forecast_*.csv, model_*.joblib
FORECAST_RESULT_FOLDER    = SIM_OUTPUT_FOLDER / "ForecastResults" # inference_*.csv (true output)

# === Drift, Importance, and Yearly Evaluation ===
FORECAST_DRIFT_FOLDER     = SIM_OUTPUT_FOLDER / "ForecastsDrift"      # forecast_drift_tracker.py
FORECAST_IMPORTANCE_FOLDER = SIM_OUTPUT_FOLDER / "ForecastsImportance" # feature_importance_reporter.py
FORECAST_YEARLY_SUMMARY_FOLDER = SIM_OUTPUT_FOLDER / "ForecastsYearly" # year_over_year_trend_learning.py

# === RL Output ===
RL_MODEL_OUTPUT_FOLDER    = BASE_DATA_DIR / "model_outputs" / "rl_models"
METRICS_OUTPUT_FOLDER     = BASE_DATA_DIR / "model_outputs" / "metrics"

# === Diagnostic and Visualization Plots ===
PLOTS_FOLDER              = BASE_DATA_DIR / "plots"
SIMULATION_DIAGNOSTICS_FOLDER = BASE_DATA_DIR / "processed" / "simulation_diagnostics"

# === Logs ===
LOGS_FOLDER               = PROJECT_ROOT / "logs"

# === State Vector Config File ===
STATE_VECTOR_CONFIG       = PROJECT_ROOT / "config" / "state_vector_config.yaml"

# === Ensure All Output Folders Exist ===
def create_folders():
    folder_list = [
        SIM_OUTPUT_FOLDER,
        SIM_STREAMED_IOT_FOLDER,
        STATE_VECTOR_FOLDER,
        DQN_STATE_VECTOR_FOLDER,
        FORECAST_OUTPUT_FOLDER,
        FORECAST_RESULT_FOLDER,
        FORECAST_DRIFT_FOLDER,
        FORECAST_IMPORTANCE_FOLDER,
        FORECAST_YEARLY_SUMMARY_FOLDER,
        RL_MODEL_OUTPUT_FOLDER,
        METRICS_OUTPUT_FOLDER,
        PLOTS_FOLDER,
        SIMULATION_DIAGNOSTICS_FOLDER,
        LOGS_FOLDER,
    ]
    for folder in folder_list:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if DEBUG_MODE:
                print(f"[env_config] Created or verified: {folder}")
        except Exception as e:
            if DEBUG_MODE:
                print(f"[env_config] ERROR: Failed to create {folder} - {str(e)}")
            raise

create_folders()

# === Timestamped Filename Generator for Simulation Outputs ===
def get_simulation_csv_filename():
    """
    Generate a timestamped filename for simulation output CSVs.
    Format: simulated_sensor_data_<timestamp>.csv
    """
    timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"simulated_sensor_data_{timestamp_str}.csv"

# =============================================================================
#  Feature Naming Standards (v{version})
# =============================================================================
# These lists ensure consistent feature usage and enforce proper shape
# expectations across forecasting, inference, and reinforcement learning.
# Feature ordering matters for LSTM models and input alignment.

# === Forecasting Input Features (Excludes Target Variable) ===
FORECAST_FEATURES = [
    "Occupancy_Level",     # Real-time or simulated occupancy estimate
    "TMAX",                # Daily max temperature
    "TMIN",                # Daily min temperature
    "PRCP",                # Daily precipitation
    "SNOW",                # Daily snowfall
    "Temp_Zscore",         # Z-score of temperature
    "Amp_Zscore",          # Z-score of amp load
    "kWh_estimate",        # Estimated energy use in kWh
    "is_weekend",          # Boolean indicator for weekends
    "hour",                # Hour of day
    "month",               # Month of year
    "HVAC_Status",         # Boolean or state flag
    "Recovery_Memory",     # Boolean flag or rolling memory of recovery
    "floor_level",         # Panel floor metadata
    "Elevation_z",         # Elevation of panel in meters
    "Latitude_y",          # Geographic location
    "Longitude_x",         # Geographic location
]

# === Forecast Target (Amp_Load by default) ===
FORECAST_TARGET = "Amp_Load"

# === LSTM Shape Expectation ===
# The LSTM expects input of shape (None, 10, 17) where 17 = len(FORECAST_FEATURES)
# and 10 = rolling window size.
# This LSTM section is under review and may change in future versions.

# === Reinforcement Learning State Vector Fields (v{version}) ===
# These are expected to be present in each row of the RL training dataset.

# ---------------------------------------------------------------------
# RL Input Features (Forecast-Only Mode) — Compatible with Forecast Merge Output
# ---------------------------------------------------------------------

def load_yaml_features():
    config_path = STATE_VECTOR_CONFIG
    try:
        with open(config_path, "r") as f:
            yaml_config = yaml.safe_load(f)
        return yaml_config.get("features", [])
    except Exception as e:
        print(f"[env_config] ERROR loading YAML features: {e}")
        return []

RL_STATE_FEATURES = load_yaml_features()

# ------------------------------------------------------------------
# Extra Context Columns — Restored After Cleaning, Not Used in RL
# ------------------------------------------------------------------
def load_yaml_context_features():
    try:
        with open(STATE_VECTOR_CONFIG, "r") as f:
            yaml_config = yaml.safe_load(f)
        return yaml_config.get("context_features", [])
    except Exception as e:
        print(f"[env_config] ERROR loading YAML context_features: {e}")
        return []
EXTRA_CONTEXT_COLS = load_yaml_context_features()

# ------------------------------------------------------------------
# Forecast and Inference Diagnostics Required Fields 
# ------------------------------------------------------------------
with open(STATE_VECTOR_CONFIG, "r") as f:
    YAML_CONFIG = yaml.safe_load(f)
FORECAST_REQUIRED_FIELDS = set(YAML_CONFIG.get("forecast_features", []))

with open(STATE_VECTOR_CONFIG, "r") as f:
    YAML_CONFIG = yaml.safe_load(f)
INFERENCE_REQUIRED_FIELDS = set(YAML_CONFIG.get("inference_features", []))
