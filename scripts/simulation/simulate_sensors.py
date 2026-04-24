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
Title: IoT Sensor Simulation Script (CSV-based,(v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/simulation/simulate_sensors.py

Description:
    Generates high-fidelity hourly IoT sensor readings using building panel
    metadata and NOAA (National Oceanic and Atmospheric Administration) weather.
    Optimized for:
    - Stable weather-fault interaction
    - Vectorized substation aggregation
    - Realistic temperature and PRCP/SNOW drift
    - Efficient multi-threaded simulation per panel
Inputs:
    - data/UploadedCSVs/panels.csv : panel metadata
    - data/UploadedCSVs/NOAA.csv   : daily weather
Outputs:
    - data/Simulated_IoT_historical/Sensor_Data_<timestamp>.csv
===============================================================================
""".format(version=__version__)

import os
import random
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------
# 1) Paths and Global Constants
# ---------------------------------------------------------------------
from scripts.modeling.utils.logger import flush_logger, get_logger
from config.env_config import NOAA_CSV_PATH, PANELS_CSV_PATH, SIM_OUTPUT_FOLDER as OUTPUT_DIR

PANELS_CSV = PANELS_CSV_PATH
NOAA_CSV = NOAA_CSV_PATH

SIM_START_DATE = datetime(2015, 1, 1)
SIM_END_DATE = datetime(2020, 7, 30, 23, 59, 59)

logger = get_logger("simulate_sensors")

# Centralized state maps (populated once during simulation startup)
PANELS_DATA_MAP = {}
NOAA_DATA_MAP = {}
SUBSTATION_STATUS_MAP = {}  # Stores {"active": True/False}


# ---------------------------------------------------------------------
# 2) Load Panel Metadata
# ---------------------------------------------------------------------
def load_panels_data():
    """
    Loads panel-level electrical and spatial metadata into PANELS_DATA_MAP.
    Applies breaker rating variability based on floor level and ensures safe defaults.
    """
    global PANELS_DATA_MAP
    PANELS_DATA_MAP.clear()

    try:
        df = pd.read_csv(PANELS_CSV)
    except Exception as e:
        logger.error(f"Failed to read panels.csv: {e}")
        return

    OCCUPANCY_LABELS = {100: "Office", 75: "Retail", 50: "Storage"}

    def vary_breaker(base_rating, floor_level):
        try:
            # Strip any units like "A", then convert to float
            base_clean = str(base_rating).replace("A", "").strip()
            base_float = float(base_clean)
        except Exception:
            return 60.0  # Safe fallback

        if floor_level <= 1:
            return round(base_float * np.random.uniform(1.10, 1.25), 1)
        elif floor_level <= 4:
            return round(base_float * np.random.uniform(0.95, 1.05), 1)
        return round(base_float * np.random.uniform(0.75, 0.90), 1)

    skipped = 0
    for _, row in df.iterrows():
        try:
            pid = row["panel_id"]
            occ_val = row.get("occupancy_rating", 100)
            occ_str = (
                OCCUPANCY_LABELS.get(int(occ_val), "Office")
                if pd.notna(occ_val)
                else "Office"
            )
            floor = int(row.get("floor_level", 0))

            br_varied = vary_breaker(row.get("breaker_rating", "60"), floor)

            PANELS_DATA_MAP[pid] = {
                "panel_id": pid,
                "breaker_rating": br_varied,
                "floor_level": floor,
                "location_category": row.get("location_category", "office"),
                "occupancy_rating": occ_str,
                "voltage_rating": float(row.get("voltage_rating", 208.0)),
                "Latitude_y": row.get("Latitude_y", 0.0),
                "Longitude_x": row.get("Longitude_x", 0.0),
                "Elevation_z": row.get("Elevation_z", 0.0),
                "install_date": row.get("install_date", None),
                "panel_type": str(row.get("panel_type", "Unknown")).strip(),
                "Panels_GlobalID": row.get("GlobalID", ""),
            }

        except Exception as e:
            skipped += 1
            logger.warning(
                f"Skipped panel row (ID: {row.get('panel_id')}, Type: {row.get('panel_type')}) due to error: {e}"
            )

    logger.info(
        f"Loaded {len(PANELS_DATA_MAP)} panels from CSV. Skipped {skipped} malformed rows."
    )

    # DEBUG: Report all unique panel types found
    panel_types = {v["panel_type"] for v in PANELS_DATA_MAP.values()}
    logger.info(f"[DEBUG] Unique panel types loaded: {sorted(panel_types)}")


# ---------------------------------------------------------------------
# 3) Load NOAA Weather Data
# ---------------------------------------------------------------------
def load_noaa_data():
    """
    Loads NOAA TMAX, TMIN, PRCP, and SNOW values into a date-indexed dictionary.
    Each key is a date string in the form 'YYYY-MM-DD'.
    """
    global NOAA_DATA_MAP
    NOAA_DATA_MAP.clear()

    try:
        df = pd.read_csv(NOAA_CSV, parse_dates=["Date"])
    except Exception as e:
        logger.error(f"Failed to read NOAA.csv: {e}")
        return

    for _, row in df.iterrows():
        try:
            date_str = row["Date"].strftime("%Y-%m-%d")
            NOAA_DATA_MAP[date_str] = {
                "TMAX": float(row["TMAX"]) if pd.notna(row["TMAX"]) else 25.0,
                "TMIN": float(row["TMIN"]) if pd.notna(row["TMIN"]) else 15.0,
                "PRCP": float(row["PRCP"]) if pd.notna(row["PRCP"]) else 0.0,
                "SNOW": float(row["SNOW"]) if pd.notna(row["SNOW"]) else 0.0,
            }
        except Exception as e:
            logger.warning(f"Skipped NOAA row due to error: {e}")

    logger.info(f"Loaded {len(NOAA_DATA_MAP)} NOAA daily records.")


# ---------------------------------------------------------------------
# 4) NOAA Fallback Logic with Random Shifts
# ---------------------------------------------------------------------
def get_noaa_record(sim_date):
    """
    Retrieves the NOAA record for a given simulation date.
    Falls back to a nearby date if missing; otherwise returns randomized defaults.
    """
    ds = sim_date.strftime("%Y-%m-%d")

    # Return early if within cached range
    if SIM_START_DATE <= sim_date <= SIM_END_DATE:
        if ds in NOAA_DATA_MAP:
            return NOAA_DATA_MAP[ds]

        # Try up to ±7 days
        for offset in range(1, 8):
            for delta in [timedelta(days=offset), -timedelta(days=offset)]:
                fallback_date = (sim_date + delta).strftime("%Y-%m-%d")
                if fallback_date in NOAA_DATA_MAP:
                    logger.warning(f"[NOAA] Missing {ds}, fallback to {fallback_date}")
                    return NOAA_DATA_MAP[fallback_date]

        logger.warning(f"[NOAA] No fallback found for {ds}, returning drifted values.")

    # Return drifted defaults
    return {
        "TMAX": round(25.0 + np.random.uniform(-2.0, 2.0), 1),
        "TMIN": round(15.0 + np.random.uniform(-2.0, 2.0), 1),
        "PRCP": 0.0,
        "SNOW": 0.0,
    }


# ---------------------------------------------------------------------
# 5) Hourly Temperature (Piecewise) and Precipitation Distribution
# ---------------------------------------------------------------------
def approximate_hourly_temperature(dt, tmin, tmax):
    """
    Estimates outdoor temperature for a specific hour using a realistic
    piecewise sinusoidal curve shaped by sunrise/sunset pattern.

    Noise is applied only to the daily spread (TMAX-TMIN), and rare
    excursions simulate extreme deviations.
    """
    hour = dt.hour
    min_hour = 5  # dawn
    max_hour = 15  # afternoon peak

    # Inject realistic daily spread noise
    spread = tmax - tmin
    spread *= np.random.normal(loc=1.0, scale=0.05)  # ~5% daily variability

    # Rare excursions (~1% of days have 2–4°C freak shift)
    if np.random.rand() < 0.01:
        excursion = np.random.choice([-1, 1]) * np.random.uniform(2, 4)
        tmax += excursion
        tmin += excursion
        spread = tmax - tmin

    if hour < min_hour:
        frac = hour / float(min_hour)
        early_base = tmin + 1.0
        temp_no_noise = early_base - (early_base - tmin) * frac
    elif hour < max_hour:
        span = max_hour - min_hour
        frac = (hour - min_hour) / float(span)
        temp_no_noise = tmin + spread * frac
    else:
        span = 24 - max_hour
        frac = (hour - max_hour) / float(span)
        temp_no_noise = tmax - spread * frac

    return round(temp_no_noise, 1)


def distribute_daily_total(total_mm, seed=None):
    """
    Spreads a daily precipitation or snowfall total across 24 hours
    using a skewed beta distribution to simulate storm timing.
    """
    if total_mm <= 0:
        return [0.0] * 24

    if seed is not None:
        np.random.seed(seed)

    weights = np.random.beta(a=2.0, b=5.0, size=24)
    hourly_values = weights / weights.sum() * total_mm
    return np.round(hourly_values, 3).tolist()


# ---------------------------------------------------------------------
# 6) Occupancy & Seasonal Load Modulation
# ---------------------------------------------------------------------
def get_occupancy_level(dt, occupancy_type):
    """
    Returns occupancy level ("high", "medium", "low") based on hour,
    panel use type, and weekend/weekday.
    """
    hour = dt.hour
    typ = str(occupancy_type).lower()
    weekend = dt.weekday() in [5, 6]

    if "office" in typ:
        if 8 <= hour < 18:
            lvl = "high"
        elif 6 <= hour < 8 or 18 <= hour < 22:
            lvl = "medium"
        else:
            lvl = "low"
        if weekend and lvl == "high":
            return "medium"
        return lvl

    elif "retail" in typ or "store" in typ:
        if 10 <= hour < 20:
            lvl = "high"
        elif 8 <= hour < 10 or 20 <= hour < 22:
            lvl = "medium"
        else:
            lvl = "low"
        if weekend and lvl == "medium":
            return "high"
        return lvl

    return "low"


def occupancy_factor(level):
    """
    Converts occupancy level into a usage multiplier.
    """
    return {
        "high": np.random.uniform(0.8, 1.0),
        "medium": np.random.uniform(0.6, 0.8),
        "low": np.random.uniform(0.4, 0.6),
    }.get(level, 0.5)


NYC_MONTHLY_OCCUPANCY_MULTIPLIER = {
    1: 0.92,
    2: 0.94,
    3: 0.96,
    4: 0.98,
    5: 1.00,
    6: 1.08,
    7: 1.10,
    8: 1.08,
    9: 1.00,
    10: 1.00,
    11: 0.98,
    12: 1.05,
}


def get_monthly_occupancy_multiplier(month, floor_level):
    """
    Applies seasonal adjustment. Higher floors are less affected.
    """
    base = NYC_MONTHLY_OCCUPANCY_MULTIPLIER.get(month, 1.0)
    if floor_level <= 1:
        return base
    # Reduce seasonal variance on higher floors
    return 1.0 + (base - 1.0) * 0.25


# ---------------------------------------------------------------------
# 7) Fault Tracker Class (Revised for All Panel Types)
# ---------------------------------------------------------------------
class FaultTracker:
    def __init__(self):
        self.panel_fault_state = {}  # panel_id: (fault_active, end_time)

    def is_faulting(self, panel_id, timestamp):
        """Returns True if panel is still in fault window."""
        state = self.panel_fault_state.get(panel_id, (False, None))
        return state[0] and timestamp <= state[1] if state else False

    def should_trip(self, row, temp_series, fault_history):
        """
        Determines whether a fault should start at this time step.
        Adds peak-hour smoothing bias (9–5 weight), plus weather-aware feeder logic.
        """
        panel_id = row["panel_id"]
        panel_type = row["panel_type"]
        timestamp = row["timestamp"]
        temperature = row["temperature_value"]

        if self.is_faulting(panel_id, timestamp):
            return True

        fault_start = False
        duration_hours = 0

        # Streak detection: 96-hour heat/cold pattern
        window = 96
        temps = temp_series.get(panel_id)
        if temps is not None and timestamp in temps.index:
            idx = temps.index.get_loc(timestamp)
            if idx >= window:
                window_temps = temps.iloc[idx - window : idx]
                heatwave = (window_temps > 30).sum() >= 72
                coldwave = (window_temps < -5).sum() >= 72
            else:
                heatwave = coldwave = False
        else:
            heatwave = coldwave = False

        # Hour-weighted smoothing (favor business hours)
        rng = np.random.default_rng(seed=hash((panel_id, timestamp)) % (2**32))
        hour = timestamp.hour
        hour_bias = 1.5 if 9 <= hour <= 17 else 1.0

        # Panel-specific fault logic
        if panel_type == "HVAC Panel":
            if heatwave and rng.random() < 0.01 * hour_bias:
                fault_start = True
                duration_hours = rng.integers(1, 3)

        elif panel_type == "Furnace Room Panel":
            if coldwave and rng.random() < 0.008 * hour_bias:
                fault_start = True
                duration_hours = rng.integers(1, 3)

        elif panel_type == "Mechanical Room Panel":
            if (heatwave or coldwave) and rng.random() < 0.0065 * hour_bias:
                fault_start = True
                duration_hours = rng.integers(1, 2)

        elif panel_type == "Floor Distribution Panel":
            if rng.random() < (2 / (365 * 24)) * hour_bias:
                fault_start = True
                duration_hours = rng.integers(1, 2)

        elif panel_type == "Shop Panel":
            if rng.random() < (6 / (365 * 24)) * hour_bias:
                fault_start = True
                duration_hours = rng.integers(1, 2)

        elif panel_type == "Stores Panel":
            if rng.random() < (6 / (365 * 24)) * hour_bias:
                fault_start = True
                duration_hours = rng.integers(1, 2)

        elif panel_type == "Server Room Panel":
            if rng.random() < (0.55 / (365 * 24)) * hour_bias:
                fault_start = True
                duration_hours = 1

        elif panel_type == "FDNY Panel":
            if rng.random() < (0.45 / (365 * 24)) * hour_bias:
                fault_start = True
                duration_hours = 1

        elif panel_type == "Substation Feeder Room Panel":
            # Substation faults are now fully managed in Section 8
            return False

        # Commit fault state if triggered
        if fault_start and duration_hours > 0:
            end_time = timestamp + pd.Timedelta(hours=duration_hours)
            self.panel_fault_state[panel_id] = (True, end_time)
            return True

        return False


# ---------------------------------------------------------------------
# 8) Simulate Sensor for a Single Panel (with fault smoothing + amp drift)
# ---------------------------------------------------------------------
def simulate_sensor_for_panel(
    panel_row, weather_df, fault_tracker, substation_faults, temp_series, fault_history
):
    panel_id = panel_row["panel_id"]
    panel_type = panel_row["panel_type"]
    breaker_rating = int(panel_row.get("breaker_rating", 60))
    voltage = float(panel_row.get("voltage_rating", 240.0))
    install_date = pd.to_datetime(panel_row.get("install_date", "2015-01-01"))

    timestamps = weather_df.index
    records = []

    is_fault = False
    fault_duration = 0
    was_recovering = False
    heatwave_days = 0
    cold_snap_days = 0

    rng_panel = np.random.default_rng(hash(panel_id) % (2**32))
    seasonal_month_weights = {12: 2.0, 1: 2.0, 2: 1.5, 6: 2.0, 7: 2.5, 8: 2.0}
    month_bias = [seasonal_month_weights.get(ts.month, 1.0) for ts in timestamps]

    if not hasattr(simulate_sensor_for_panel, "substation_fault_years"):
        simulate_sensor_for_panel.substation_fault_years = set()
    if not hasattr(simulate_sensor_for_panel, "severe_streak_count_by_year"):
        simulate_sensor_for_panel.severe_streak_count_by_year = {}

    for i, ts in enumerate(timestamps):
        weather = weather_df.iloc[i]
        temp_C = weather["temperature"]
        prcp = weather["PRCP"]
        snow = weather["SNOW"]
        seasonal_weight = month_bias[i]

        occ_level = get_occupancy_level(ts, panel_row.get("location_category"))
        occ_mod = occupancy_factor(occ_level)

        # --- Corrected Amp Load Logic (with occupancy modulation) ---
        if panel_type == "HVAC Panel":
            base = 80 + 20 * np.sin((ts.month - 1) * np.pi / 6)
            noise = np.random.normal(0, breaker_rating * 0.07)
            amp_load = np.clip((base + noise) * occ_mod, 20, min(100, breaker_rating))

        elif panel_type == "Furnace Room Panel":
            base = 65 + 20 * np.cos((ts.month - 1) * np.pi / 6)
            noise = np.random.normal(0, breaker_rating * 0.06)
            amp_load = np.clip((base + noise) * occ_mod, 20, min(95, breaker_rating))

        elif panel_type == "Mechanical Room Panel":
            seasonal_curve = 10 * np.sin(2 * np.pi * (ts.timetuple().tm_yday / 365))
            noise = np.random.normal(0, breaker_rating * 0.05)
            base = 70 + seasonal_curve
            amp_load = np.clip((base + noise) * occ_mod, 20, min(85, breaker_rating))

        elif panel_type == "Floor Distribution Panel":
            base = breaker_rating * (0.55 + 0.1 * np.sin((ts.month - 1) * np.pi / 6))
            noise = rng_panel.normal(0, breaker_rating * 0.05)
            amp_load = np.clip((base + noise) * occ_mod, 30, breaker_rating)

        elif panel_type == "Shop Panel":
            seasonal_variation = 0.06 * np.sin((ts.month - 1) * np.pi / 6 + 1.5)
            base = breaker_rating * (0.5 + seasonal_variation)
            noise = rng_panel.normal(0, breaker_rating * 0.06)
            amp_load = np.clip((base + noise) * occ_mod, 20, min(80, breaker_rating))

        elif panel_type == "Stores Panel":
            seasonal_variation = 0.05 * np.cos((ts.month - 1) * np.pi / 6)
            base = breaker_rating * (0.6 + seasonal_variation)
            noise = rng_panel.normal(0, breaker_rating * 0.05)
            amp_load = np.clip((base + noise) * occ_mod, 25, min(90, breaker_rating))

        elif panel_type == "Server Room Panel":
            base = breaker_rating * 0.65
            noise = np.random.normal(0, breaker_rating * 0.03)
            amp_load = np.clip((base + noise) * occ_mod, 30, min(95, breaker_rating))

        elif panel_type == "FDNY Panel":
            base = breaker_rating * 0.7
            noise = np.random.normal(0, breaker_rating * 0.02)
            amp_load = np.clip((base + noise) * occ_mod, 25, min(100, breaker_rating))

        elif panel_type == "Substation Feeder Room Panel":
            base = breaker_rating * 0.6
            noise = np.random.normal(0, breaker_rating * 0.05)
            amp_load = np.clip((base + noise) * occ_mod, 20, breaker_rating)

            full_outage = False
            current_year = ts.year

            if i >= 72:
                temp_window = weather_df.iloc[i - 72 : i]["temperature"]
                prcp_window = weather_df.iloc[i - 72 : i]["PRCP"]
                snow_window = weather_df.iloc[i - 72 : i]["SNOW"]
                temp_extremes = (temp_window > 33).sum() + (temp_window < -7).sum()
                wet_hours = (prcp_window > 3.5).sum() + (snow_window > 3.5).sum()
                severe_streak = temp_extremes >= 30 and wet_hours >= 20

                if severe_streak:
                    logger.info(
                        f"[SUB-CHECK] Severe streak detected at {ts} (T={temp_extremes} / W={wet_hours})"
                    )
                    simulate_sensor_for_panel.severe_streak_count_by_year[
                        current_year
                    ] = (
                        simulate_sensor_for_panel.severe_streak_count_by_year.get(
                            current_year, 0
                        )
                        + 1
                    )

                    if (
                        current_year
                        not in simulate_sensor_for_panel.substation_fault_years
                    ):
                        streaks = simulate_sensor_for_panel.severe_streak_count_by_year[
                            current_year
                        ]
                        fault_prob = min(
                            0.15 + 0.10 * streaks + np.log1p(streaks) * 0.08, 0.95
                        )
                        if np.random.rand() < fault_prob:
                            is_fault = True
                            full_outage = True
                            fault_duration = np.random.randint(4, 12)
                            simulate_sensor_for_panel.substation_fault_years.add(
                                current_year
                            )
                            logger.info(
                                f"[SUBSTATION] Fault triggered at {ts}, duration: {fault_duration}h"
                            )
                            for j in range(fault_duration):
                                outage_ts = ts + pd.Timedelta(hours=j)
                                substation_faults[outage_ts] = True
        else:
            base = breaker_rating * 0.4
            noise = np.random.normal(0, breaker_rating * 0.05)
            amp_load = np.clip((base + noise) * occ_mod, 5, breaker_rating)

        # ----------------------
        # Rolling Fault Conditions
        # ----------------------
        if panel_type in {
            "HVAC Panel",
            "Furnace Room Panel",
            "Mechanical Room Panel",
            "Floor Distribution Panel",
            "Shop Panel",
            "Stores Panel",
        }:
            if temp_C > 29:
                heatwave_days += 1
                cold_snap_days = 0
            elif temp_C < -5:
                cold_snap_days += 1
                heatwave_days = 0
            else:
                heatwave_days = cold_snap_days = 0

            in_heatwave = heatwave_days >= 4
            in_coldsnap = cold_snap_days >= 4

            if not is_fault:
                if panel_type == "HVAC Panel" and (in_heatwave or in_coldsnap):
                    if random.random() < 0.015 * seasonal_weight:
                        is_fault = True
                        fault_duration = random.randint(1, 2)
                elif panel_type == "Furnace Room Panel" and in_coldsnap:
                    if random.random() < 0.017 * seasonal_weight:
                        is_fault = True
                        fault_duration = random.randint(1, 2)
                elif panel_type == "Mechanical Room Panel":
                    prob = (12 if ts.month in [12, 1, 2, 6, 7, 8] else 4) / (365 * 24)
                    if random.random() < prob * seasonal_weight:
                        is_fault = True
                        fault_duration = random.randint(1, 2)
                elif panel_type == "Floor Distribution Panel":
                    if random.random() < (3 / (365 * 24)) * seasonal_weight:
                        is_fault = True
                        fault_duration = random.randint(1, 2)
                elif panel_type == "Shop Panel":
                    if random.random() < (8 / (365 * 24)) * seasonal_weight:
                        is_fault = True
                        fault_duration = random.randint(1, 2)
                elif panel_type == "Stores Panel":
                    if random.random() < (8 / (365 * 24)) * seasonal_weight:
                        is_fault = True
                        fault_duration = random.randint(1, 2)

            if is_fault:
                fault_duration -= 1
                if fault_duration <= 0:
                    is_fault = False

        # ----------------------
        # Substation Fault Cascade
        # ----------------------
        fault_active = False
        full_outage = False
        fault_spike = False

        if substation_faults.get(ts, False):
            fault_active = True
            full_outage = True
            amp_load = 0
        else:
            if panel_type in {
                "HVAC Panel",
                "Furnace Room Panel",
                "Mechanical Room Panel",
                "Floor Distribution Panel",
                "Shop Panel",
                "Stores Panel",
            }:
                fault_active = is_fault
                if is_fault:
                    full_outage = random.random() < 0.85
                    amp_load = (
                        0 if full_outage else amp_load * random.uniform(0.25, 0.75)
                    )
                    fault_spike = not full_outage
            else:
                if fault_tracker.should_trip(
                    row={
                        "panel_id": panel_id,
                        "panel_type": panel_type,
                        "timestamp": ts,
                        "temperature_value": temp_C,
                        "PRCP": prcp,
                        "SNOW": snow,
                    },
                    temp_series=temp_series,
                    fault_history=fault_history,
                ):
                    fault_active = True
                    full_outage = random.random() < 0.85
                    amp_load = (
                        0 if full_outage else amp_load * random.uniform(0.25, 0.75)
                    )
                    fault_spike = not full_outage

        kwh_usage = (amp_load * voltage) / 1000.0

        row = {
            "sensor_id": f"SNS-{panel_id}",
            "panel_id": panel_id,
            "breaker_rating": breaker_rating,
            "floor_level": panel_row.get("floor_level"),
            "location_category": panel_row.get("location_category"),
            "panel_type": panel_type,
            "occupancy_rating": panel_row.get("occupancy_rating"),
            "voltage_rating": voltage,
            "Latitude_y": panel_row.get("Latitude_y"),
            "Longitude_x": panel_row.get("Longitude_x"),
            "Elevation_z": panel_row.get("Elevation_z"),
            "install_date": install_date,
            "reading_id": f"RD-{panel_id}-{ts:%Y%m%d%H}",
            "timestamp": ts,
            "amp_load": round(amp_load, 2),
            "kwh_usage": round(kwh_usage, 3),
            "temperature_value": temp_C,
            "temp_warning_status": temp_C > 35 or temp_C < -5,
            "temp_alert_status": temp_C > 40 or temp_C < -10,
            "occupancy_level": np.random.uniform(0.5, 1.0),
            "relay_status": 1 if not fault_active else 0,
            "fault_active": fault_active,
            "full_outage": full_outage,
            "fault_spike": fault_spike,
            "final_frac": round(np.random.uniform(0.7, 1.0), 2),
            "PRCP": prcp,
            "SNOW": snow,
            "Panels_GlobalID": panel_row.get("Panels_GlobalID"),
            "full_outage_extra": full_outage,
        }

        row, drop_flag = inject_sensor_noise(
            row, breaker_rating=breaker_rating, noise_enabled=True
        )
        if not drop_flag:
            records.append(row)

    return records


# ---------------------------------------------------------------------
# 8a) Inject Sensor Noise into a Data Row (Optional Realism Layer)
# ---------------------------------------------------------------------
def inject_sensor_noise(row, breaker_rating, noise_enabled=True):
    """
    Applies random sensor noise to a single row of panel simulation data.

    Types of noise:
        - NaN: simulate sensor dropout or telemetry corruption
        - Spike: over-reporting from miscalibration or surge
        - Drop: clipped reading or frozen sensor (causes pause)

    Additionally injects panel-specific amp load Gaussian drift
    (relative to rating) and weekend modulation.

    Returns:
        (row, drop_time_flag)
    """
    if not noise_enabled or pd.isna(row["amp_load"]):
        return row, False

    drop_time_flag = False
    amp = row["amp_load"]
    ts = row["timestamp"]
    panel_type = row["panel_type"]

    # 1. Proportional Gaussian noise drift
    amp_noise_scale = {
        "HVAC Panel": 4.0,
        "Furnace Room Panel": 3.5,
        "Mechanical Room Panel": 3.0,
        "Shop Panel": 2.0,
        "Stores Panel": 2.0,
        "Substation Feeder Room Panel": 6.0,
        "FDNY Panel": 1.0,
        "Server Room Panel": 1.0,
    }.get(panel_type, 2.5)

    drift = np.random.normal(loc=0.0, scale=amp_noise_scale)
    amp += drift

    # 2. Weekend modulation
    if ts.weekday() >= 5:
        amp *= np.random.uniform(0.85, 0.97)

    # 3. Clamp after noise
    amp = max(0.0, min(amp, breaker_rating))
    row["amp_load"] = round(amp, 2)
    row["kwh_usage"] = round((amp * row["voltage_rating"]) / 1000.0, 3)

    # 4. Random rare sensor error injection
    if np.random.rand() < 0.0075:
        noise_type = random.choice(["NaN", "Spike", "Drop"])

        if noise_type == "NaN":
            row["amp_load"] = np.nan
            row["kwh_usage"] = np.nan

        elif noise_type == "Spike":
            spike_factor = np.random.uniform(1.5, 2.0)
            row["amp_load"] = min(row["amp_load"] * spike_factor, breaker_rating)
            row["kwh_usage"] = round(
                (row["amp_load"] * row["voltage_rating"]) / 1000.0, 3
            )

        elif noise_type == "Drop":
            drop_time_flag = True

    return row, drop_time_flag


# ---------------------------------------------------------------------
# 9) Substation Aggregation with Vectorized Merge (Final Fix)
# ---------------------------------------------------------------------
def update_substation_totals(df):
    """
    Aggregates amp/kWh for substation feeder panels based on summed values
    from other panels. Handles realistic outage logic and smooths gaps or
    fault-spike transitions. Prevents reindexing issues from duplicate timestamps.
    """
    try:
        feeder_mask = df["panel_type"] == "Substation Feeder Room Panel"
        non_feeder_df = df[~feeder_mask].copy()
        feeder_df = df[feeder_mask].copy()

        if feeder_df.empty:
            logger.warning("No Substation Feeder Room Panel found for aggregation.")
            return df

        # Step 1: Ensure unique timestamps per panel
        non_feeder_df.drop_duplicates(subset=["timestamp", "panel_id"], inplace=True)
        feeder_df.drop_duplicates(subset=["timestamp", "panel_id"], inplace=True)

        # Step 2: Aggregate amp/kWh from all non-substation panels
        agg = (
            non_feeder_df.groupby("timestamp", sort=False)[["amp_load", "kwh_usage"]]
            .sum()
            .reset_index()
        )
        agg["timestamp"] = pd.to_datetime(agg["timestamp"], errors="coerce")
        agg.drop_duplicates(subset=["timestamp"], inplace=True)

        # Step 3: Prepare feeder_df for merge
        feeder_df["timestamp"] = pd.to_datetime(feeder_df["timestamp"], errors="coerce")
        feeder_df.drop(columns=["amp_load", "kwh_usage"], inplace=True, errors="ignore")

        merged = feeder_df.merge(
            agg, on="timestamp", how="left", validate="many_to_one"
        )

        # Step 4: Merge outage status back in
        outage_map = df.loc[
            feeder_mask, ["timestamp", "panel_id", "full_outage"]
        ].copy()
        outage_map["timestamp"] = pd.to_datetime(
            outage_map["timestamp"], errors="coerce"
        )
        outage_map.drop_duplicates(subset=["timestamp", "panel_id"], inplace=True)

        merged = merged.merge(outage_map, on=["timestamp", "panel_id"], how="left")

        # Ensure full_outage flag is explicitly boolean
        merged["full_outage"] = merged["full_outage"].fillna(False).astype(bool)

        # Step 5: Smooth outages: hold last good value if not in outage
        amp_out, kwh_out = [], []
        last_amp, last_kwh = 0.0, 0.0

        for _, row in merged.iterrows():
            feeder_out = bool(row.get("full_outage", False))
            amp = row.get("amp_load", np.nan)
            kwh = row.get("kwh_usage", np.nan)

            if pd.isna(amp):
                amp = 0.0 if feeder_out else last_amp
                kwh = 0.0 if feeder_out else last_kwh
            else:
                if not feeder_out:
                    last_amp = amp
                    last_kwh = kwh

            amp_out.append(0.0 if feeder_out else amp)
            kwh_out.append(0.0 if feeder_out else kwh)

        merged["amp_load"] = amp_out
        merged["kwh_usage"] = kwh_out

        # Step 6: Reintegration
        df = df[~feeder_mask].copy()
        df = pd.concat([df, merged], axis=0, ignore_index=True)
        df.sort_values(by=["timestamp", "panel_id"], inplace=True)
        df.reset_index(drop=True, inplace=True)

        return df

    except Exception as e:
        logger.error(f"[AGGREGATION ERROR] {e}")
        return df


# ---------------------------------------------------------------------
# 10) Helpers
# ---------------------------------------------------------------------
def check_temp_status(temp_c):
    """
    Determines if the temperature should trigger warning or alert flags.
    """
    warning = temp_c >= 32.0 or temp_c <= 0.0
    alert = temp_c >= 37.0 or temp_c <= -5.0
    return warning, alert


def compute_kwh(amp, volt, is_outage, is_fault, was_recovering=False, panel_type=""):
    """
    Converts amperage and voltage to kilowatt-hours, adjusted for fault or outage.
    Includes optional post-recovery spike for HVAC-like panels.

    - During outages, returns 0.0.
    - During faults, power use is reduced by 25% to simulate disruption.
    - After recovery, certain panel types see a modest energy surge to simulate catch-up.
    """
    if is_outage:
        return 0.0

    power_kw = (amp * volt) / 1000.0

    if is_fault:
        usage = power_kw * 0.75  # Fault penalty
    else:
        usage = power_kw * np.random.uniform(0.97, 1.00)

    if was_recovering and panel_type in [
        "HVAC Panel",
        "Furnace Room Panel",
        "Mechanical Room Panel",
    ]:
        usage *= np.random.uniform(1.05, 1.10)

    return round(usage, 3)


# ---------------------------------------------------------------------
# 11) Main Simulation Executor
# ---------------------------------------------------------------------
def run_simulation():
    logger.info("[SIM] Starting BIMv3 IoT simulation...")

    load_panels_data()
    load_noaa_data()

    panel_ids = list(PANELS_DATA_MAP.keys())
    logger.info(f"[SIM] {len(panel_ids)} panels loaded, beginning simulation.")

    # Prepare weather data as time-indexed DataFrame
    all_dates = pd.date_range(SIM_START_DATE, SIM_END_DATE, freq="h")
    weather_records = []
    for dt in all_dates:
        date_str = dt.strftime("%Y-%m-%d")
        day_weather = NOAA_DATA_MAP.get(date_str, get_noaa_record(dt))
        temp = approximate_hourly_temperature(
            dt, day_weather["TMIN"], day_weather["TMAX"]
        )
        prcp = distribute_daily_total(day_weather["PRCP"])[dt.hour]
        snow = distribute_daily_total(day_weather["SNOW"])[dt.hour]
        weather_records.append(
            {"timestamp": dt, "temperature": temp, "PRCP": prcp, "SNOW": snow}
        )

    weather_df = pd.DataFrame(weather_records).set_index("timestamp")

    # Prepare per-panel temperature series for streak analysis
    temp_series = {pid: weather_df["temperature"].copy() for pid in panel_ids}

    fault_tracker = FaultTracker()
    fault_history = {}
    substation_faults = {}
    records = []

    # First pass: collect substation feeder outages
    for pid in panel_ids:
        panel_row = PANELS_DATA_MAP[pid]
        if panel_row["panel_type"] == "Substation Feeder Room Panel":
            sim_rows = simulate_sensor_for_panel(
                panel_row,
                weather_df,
                fault_tracker,
                substation_faults=substation_faults,
                temp_series=temp_series,
                fault_history=fault_history,
            )

            for row in sim_rows:
                if row["full_outage"]:
                    substation_faults[row["timestamp"]] = True
            records.extend(sim_rows)

    # Second pass: simulate all other panels with outage propagation
    for pid in panel_ids:
        panel_row = PANELS_DATA_MAP[pid]
        if panel_row["panel_type"] != "Substation Feeder Room Panel":
            sim_rows = simulate_sensor_for_panel(
                panel_row,
                weather_df,
                fault_tracker,
                substation_faults=substation_faults,
                temp_series=temp_series,
                fault_history=fault_history,
            )
            records.extend(sim_rows)

    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df.sort_values(by=["panel_id", "timestamp"], inplace=True)

    # Deduplicate before aggregation to ensure valid indexing
    df.drop_duplicates(subset=["panel_id", "timestamp"], keep="first", inplace=True)

    # Final substation aggregation
    df = update_substation_totals(df)

    # Run summary diagnostics
    summarize_simulation(df)

    # Export
    tstamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(OUTPUT_DIR, f"Sensor_Data_{tstamp}.csv")
    df.to_csv(out_path, index=False)
    logger.info(f"[EXPORT] Simulation complete. Data saved to: {out_path}")


# ---------------------------------------------------------------------
# 11a) Post-Simulation Summary Logger
# ---------------------------------------------------------------------
def summarize_simulation(df):
    try:
        logger.info("[SUMMARY] Running simulation diagnostics...")

        total_rows = len(df)
        unique_panels = df["panel_id"].nunique()
        fault_counts = df[df["fault_active"] == True]["panel_id"].value_counts()
        outage_counts = df[df["full_outage"] == True]["panel_id"].value_counts()
        mean_amp_by_type = df.groupby("panel_type")["amp_load"].mean().round(2)
        feeder_faults = df[
            (df["panel_type"] == "Substation Feeder Room Panel")
            & (df["full_outage"].fillna(False))
        ]

        logger.info(f"[SUMMARY] Total Records: {total_rows:,}")
        logger.info(f"[SUMMARY] Unique Panels: {unique_panels}")
        logger.info(f"[SUMMARY] Panels with Faults: {len(fault_counts)}")
        logger.info(f"[SUMMARY] Feeder Faults: {len(feeder_faults)}")

        logger.info("[SUMMARY] Top 5 Panels by Fault Count:")
        for pid, count in fault_counts.head(5).items():
            logger.info(f"    {pid}: {count} faults")

        logger.info("[SUMMARY] Top 5 Panels by Outage Count:")
        for pid, count in outage_counts.head(5).items():
            logger.info(f"    {pid}: {count} outages")

        logger.info("[SUMMARY] Mean Amp Load by Panel Type:")
        for panel_type, mean_val in mean_amp_by_type.items():
            logger.info(f"    {panel_type}: {mean_val} A")

    except Exception as e:
        logger.error(f"[SUMMARY ERROR] Failed to summarize: {e}")


# ---------------------------------------------------------------------
# 12) Entrypoint
# ---------------------------------------------------------------------

def main():
    try:
        run_simulation()
    finally:
        flush_logger()

if __name__ == "__main__":
    main()
