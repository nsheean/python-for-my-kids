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
Title: Real-Time IoT Sensor Streamer (live_simulate_sensor.py,(v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/simulation/live_simulate_sensor.py

Description:
    Streams simulated IoT sensor data using synthetic weather interpolation
    derived from historical climatology, seasonal behavior, and climate drift.

    Panel behavior is modeled using the core logic from simulate_sensors.py,
    including fault generation, amp load realism, substation propagation, and
    recovery behavior. Two distinct modes are supported:

    ▸ stream  – Real-time mode, resumes from last timestamp, saves continuously.
    ▸ replay  – Fast-forward mode, fills missing monthly CSVs from earliest gap.

Key Features:
    - Generates temperature, precipitation, and snowfall per hour using 
      synthetic NOAA-driven interpolation with seasonal + stochastic noise.
    - Applies realistic panel-level simulation with embedded logic per type.
    - Uses simulate_sensor_for_panel() to inherit all amp/fault logic.
    - Writes output hourly to partial checkpoint files, and full monthly exports.
    - Stream mode resumes from the last seen timestamp across all files.
    - Replay mode scans month-by-month and fills only missing full months.
    - Final monthly CSVs include timestamped suffix to ensure reproducibility.
    - Partial files (Sensor_Stream_YYYYMM_partial_DDHH.csv) are created every 24h.
    - Final flushes write out pending data to avoid loss on exit or crash.
    - Output location is configured by SIM_STREAMED_IOT_FOLDER in env_config.py.

Replay Mode Enhancements:
    - Fully separates live vs replay stream control logic
    - Guarantees that no month is skipped in output, even if simulation is fast
    - Prevents overwriting or reprocessing completed data months
    - Ensures stream pointer is preserved across runs; replay uses backfill logic
    - Integrates structured logging into pipeline log (pipeline.log)

Output Pattern:
    - Partial: Sensor_Stream_<YYYYMM>_partial_<DDHH>.csv
    - Monthly Final: Sensor_Stream_<YYYYMM>_<timestamp>.csv
    - Final Flush: Sensor_Stream_<YYYYMM>_partial_final_<DDHH>.csv

CLI Usage:
    python scripts/simulation/live_simulate_sensor.py --mode stream
    python scripts/simulation/live_simulate_sensor.py --mode replay --speed 100000
===============================================================================
""".format(version=__version__)

import os
import re
import random
import time
import uuid
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from pathlib import Path  # Add at the top if not already

import numpy as np
import pandas as pd

from scripts.modeling.utils.logger import flush_logger, get_logger, log_to_pipeline
from scripts.simulation.simulate_sensors import FaultTracker, simulate_sensor_for_panel

# ---------------------------------------------------------------------
# 1) Paths and Constants
# ---------------------------------------------------------------------
DEFAULT_LIVE_START = datetime(2020, 7, 31, 0, 0)
from config.env_config import (
    PANELS_CSV_PATH,
    SIM_STREAMED_IOT_FOLDER as STREAM_DIR,
    create_folders,
)

PANELS_CSV = PANELS_CSV_PATH

logger = get_logger("live_simulate_sensor")

create_folders()

# ---------------------------------------------------------------------
# 2) Breaker Parsing and Panel Loader
# ---------------------------------------------------------------------
def vary_breaker(breaker_str):
    try:
        return float(str(breaker_str).replace("A", "").strip())
    except Exception:
        return 60.0

def load_panels_csv(csv_path):
    panels_map = {}
    try:
        df = pd.read_csv(csv_path)
        for _, row in df.iterrows():
            panel_id = row.get("panel_id")
            if not panel_id:
                continue
            panels_map[panel_id] = {
                "panel_id": panel_id,
                "breaker_rating": vary_breaker(row.get("breaker_rating", "60")),
                "panel_type": str(row.get("panel_type", "Unknown")),
                "voltage_rating": float(row.get("voltage_rating", 240.0)),
                "floor_level": int(row.get("floor_level", 0)),
                "location_category": row.get("location_category", "Office"),
                "occupancy_rating": row.get("occupancy_rating", 100),
                "Latitude_y": row.get("Latitude_y", 0.0),
                "Longitude_x": row.get("Longitude_x", 0.0),
                "Elevation_z": row.get("Elevation_z", 0.0),
                "install_date": row.get("install_date"),
                "Panels_GlobalID": row.get("GlobalID", ""),
            }
    except Exception as e:
        logger.error(f"[LIVE] Failed to load panel metadata: {e}")
    return panels_map

# ---------------------------------------------------------------------
# 3) Monthly Climatology Baseline for NYC (Synthetic Generator)
# ---------------------------------------------------------------------
CLIMATOLOGY = {
    1:  {"TMIN": -3, "TMAX": 4,  "PRCP": 2.7, "SNOW": 180.0},
    2:  {"TMIN": -2, "TMAX": 6,  "PRCP": 2.3, "SNOW": 140.0},
    3:  {"TMIN": 2,  "TMAX": 10, "PRCP": 3.0, "SNOW": 80.0},
    4:  {"TMIN": 6,  "TMAX": 16, "PRCP": 3.5, "SNOW": 20.0},
    5:  {"TMIN": 12, "TMAX": 22, "PRCP": 3.8, "SNOW": 0.0},
    6:  {"TMIN": 17, "TMAX": 27, "PRCP": 3.5, "SNOW": 0.0},
    7:  {"TMIN": 20, "TMAX": 30, "PRCP": 4.0, "SNOW": 0.0},
    8:  {"TMIN": 19, "TMAX": 29, "PRCP": 4.1, "SNOW": 0.0},
    9:  {"TMIN": 15, "TMAX": 25, "PRCP": 3.2, "SNOW": 0.0},
    10: {"TMIN": 9,  "TMAX": 17, "PRCP": 3.4, "SNOW": 5.0},
    11: {"TMIN": 4,  "TMAX": 10, "PRCP": 3.6, "SNOW": 40.0},
    12: {"TMIN": -1, "TMAX": 5,  "PRCP": 3.0, "SNOW": 100.0},
}

def generate_synthetic_weather(ts):
    month = ts.month
    year_offset = ts.year - 2020
    base = CLIMATOLOGY[month]

    tmin = base["TMIN"] + np.random.normal(0, 1.5) + year_offset * 0.02
    tmax = base["TMAX"] + np.random.normal(0, 2.0) + year_offset * 0.02
    prcp = max(0.0, np.random.normal(base["PRCP"], 0.7) * (1.0 - 0.003 * year_offset))
    snow = max(0.0, np.random.normal(base["SNOW"], 15.0) * (1.0 - 0.005 * year_offset))

    return {"TMIN": tmin, "TMAX": tmax, "PRCP": prcp, "SNOW": snow}

# ---------------------------------------------------------------------
# 4) Drift-Aware Hourly Weather Generator
# ---------------------------------------------------------------------
def generate_live_weather_frame(ts):
    rec = generate_synthetic_weather(ts)
    tmin = rec["TMIN"]
    tmax = rec["TMAX"]
    prcp = rec["PRCP"]
    snow = rec["SNOW"]

    hour = ts.hour
    min_hour = 5
    max_hour = 15
    spread = tmax - tmin
    spread *= np.random.normal(loc=1.0, scale=0.05)

    if hour < min_hour:
        frac = hour / float(min_hour)
        early_base = tmin + 1.0
        temp = early_base - (early_base - tmin) * frac
    elif hour < max_hour:
        span = max_hour - min_hour
        frac = (hour - min_hour) / float(span)
        temp = tmin + spread * frac
    else:
        span = 24 - max_hour
        frac = (hour - max_hour) / float(span)
        temp = tmax - spread * frac

    prcp_dist = distribute_daily_total(prcp, seed=hour)
    snow_dist = distribute_daily_total(snow, seed=hour)

    return {
        "timestamp": ts,
        "temperature": round(temp, 1),
        "PRCP": prcp_dist[hour],
        "SNOW": snow_dist[hour],
    }

def distribute_daily_total(total_mm, seed=None):
    if total_mm <= 0:
        return [0.0] * 24
    if seed is not None:
        np.random.seed(seed)
    weights = np.random.beta(a=2.0, b=5.0, size=24)
    hourly = weights / weights.sum() * total_mm
    return np.round(hourly, 3).tolist()

# ---------------------------------------------------------------------
# 5a) Stream Resumption Logic — Timestamp and Month Detection (Fixed v1.3.3)
# ---------------------------------------------------------------------
def get_last_stream_timestamp():
    """
    Returns the next timestamp to resume streaming. Scans all stream files
    (including partials and finals), finds the latest timestamp, and resumes +1h.
    """
    try:
        if not os.path.exists(STREAM_DIR):
            return None

        files = [f for f in os.listdir(STREAM_DIR) if f.startswith("Sensor_Stream_") and f.endswith(".csv")]
        if not files:
            return None

        latest_ts = None
        for f in files:
            try:
                filepath = STREAM_DIR / f
                df = pd.read_csv(filepath, usecols=["timestamp"], parse_dates=["timestamp"])
                if df.empty:
                    continue
                file_max_ts = df["timestamp"].max()
                if latest_ts is None or file_max_ts > latest_ts:
                    latest_ts = file_max_ts
            except Exception as e:
                logger.warning(f"[LIVE] Failed to parse timestamp from {f}: {e}")
                continue

        if latest_ts:
            return latest_ts.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)

        return None

    except Exception as e:
        logger.warning(f"[LIVE] Failed to determine last stream timestamp: {e}")
        return None

def find_all_missing_months(default_start=datetime(2020, 7, 31, 0, 0)):
    """
    Returns a sorted list of all full months not yet written to the stream folder.
    """
    missing_months = []
    try:
        if not os.path.exists(STREAM_DIR):
            return []

        existing_months = set()
        for f in os.listdir(STREAM_DIR):
            match = re.search(r"Sensor_Stream_(\d{6})", f)
            if match:
                existing_months.add(match.group(1))

        current = default_start.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        while current < datetime.now():
            mstr = current.strftime("%Y%m")
            if mstr not in existing_months:
                missing_months.append(current)
            current += relativedelta(months=1)

    except Exception as e:
        logger.warning(f"[REPLAY] Failed to detect all missing months: {e}")

    return missing_months

# ---------------------------------------------------------------------
# 5b) Live Stream Initialization and Mode Routing (Stream vs Replay,(v{version})
# ---------------------------------------------------------------------

def run_live_stream(duration_minutes=None, replay_mode=False, replay_speed=1.0):
    """
    Entry point for executing BIMv3 IoT sensor stream simulation.

    ▸ In 'stream' mode, resumes from the latest timestamp found in output CSVs.
    ▸ In 'replay' mode, finds all missing full months and simulates each one.
    """
    logger.info(f"[LIVE] Starting {'replay' if replay_mode else 'stream'} mode sensor simulation...")

    os.makedirs(STREAM_DIR, exist_ok=True)
    panels_map = load_panels_csv(PANELS_CSV)
    panel_dicts = list(pd.DataFrame.from_dict(panels_map, orient="index").to_dict(orient="records"))

    if replay_mode:
        missing_months = find_all_missing_months(default_start=DEFAULT_LIVE_START)
        if not missing_months:
            logger.info("[REPLAY] No missing months found. Exiting.")
            return

        for ts_now in missing_months:
            current_month = ts_now.strftime("%Y-%m")
            simulated_month_str = ts_now.strftime("%Y%m")
            outname_prefix = f"Sensor_Stream_{simulated_month_str}"
            logger.info(f"[REPLAY] Simulating missing month: {current_month}")

            _simulate_stream(
                ts_start=ts_now,
                panel_dicts=panel_dicts,
                fault_tracker=FaultTracker(),
                fault_history={},
                substation_faults={},
                temp_series={},
                prcp_cache={},
                snow_cache={},
                current_month=current_month,
                outname_prefix=outname_prefix,
                existing_pairs=set(),
                duration_minutes=None,  # Always simulate full month
                replay_mode=True,
                replay_speed=replay_speed
            )

    else:
        last_ts = get_last_stream_timestamp()
        ts_now = last_ts or DEFAULT_LIVE_START
        logger.info(f"[STREAM] Resuming simulation from: {ts_now}")

        current_month = ts_now.strftime("%Y-%m")
        simulated_month_str = ts_now.strftime("%Y%m")
        outname_prefix = f"Sensor_Stream_{simulated_month_str}"

        existing_pairs = set()
        try:
            latest_file = sorted([
                f for f in os.listdir(STREAM_DIR)
                if f.startswith(outname_prefix) and f.endswith(".csv")
            ])[-1]
            df_existing = pd.read_csv(STREAM_DIR / latest_file, parse_dates=["timestamp"])
            existing_pairs = set(zip(df_existing["timestamp"], df_existing["panel_id"]))
        except Exception as e:
            logger.warning(f"[LIVE] Could not preload existing rows from latest stream file: {e}")

        _simulate_stream(
            ts_start=ts_now,
            panel_dicts=panel_dicts,
            fault_tracker=FaultTracker(),
            fault_history={},
            substation_faults={},
            temp_series={},
            prcp_cache={},
            snow_cache={},
            current_month=current_month,
            outname_prefix=outname_prefix,
            existing_pairs=existing_pairs,
            duration_minutes=duration_minutes,
            replay_mode=False,
            replay_speed=1.0
        )

# ---------------------------------------------------------------------
# 5c) Streaming Core Loop and File Writer (Time-Safe, Deduplication-Aware)
# ---------------------------------------------------------------------

def _simulate_stream(
    ts_start,
    panel_dicts,
    fault_tracker,
    fault_history,
    substation_faults,
    temp_series,
    prcp_cache,
    snow_cache,
    current_month,
    outname_prefix,
    existing_pairs,
    duration_minutes,
    replay_mode,
    replay_speed
):
    """
    Simulation loop for hourly IoT streaming. Handles:
    - per-hour weather and panel simulation
    - deduplication (stream mode)
    - checkpoint and monthly saving
    - partial file cleanup in replay mode
    """
    month_rows = []
    start_time = time.time()
    ts_now = ts_start
    previous_day_key = None

    try:
        while True:
            # Generate weather cache for the day
            day_key = ts_now.strftime("%Y-%m-%d")
            if day_key != previous_day_key:
                rec = generate_synthetic_weather(ts_now)
                prcp_cache[day_key] = distribute_daily_total(rec["PRCP"], seed=ts_now.day)
                snow_cache[day_key] = distribute_daily_total(rec["SNOW"], seed=ts_now.day)
                previous_day_key = day_key

            # Diurnal temperature interpolation
            rec = generate_synthetic_weather(ts_now)
            tmin, tmax = rec["TMIN"], rec["TMAX"]
            spread = (tmax - tmin) * np.random.normal(1.0, 0.05)
            hour = ts_now.hour
            if hour < 5:
                temp = tmin + (1.0 - hour / 5.0) * 1.0
            elif hour < 15:
                temp = tmin + spread * ((hour - 5) / 10.0)
            else:
                temp = tmax - spread * ((hour - 15) / 9.0)

            weather = {
                "timestamp": ts_now,
                "temperature": round(temp, 1),
                "PRCP": prcp_cache[day_key][hour],
                "SNOW": snow_cache[day_key][hour],
            }

            # Simulate panel readings in parallel
            hourly_rows = []
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=6) as pool:
                futures = []
                for panel_row in panel_dicts:
                    pid = panel_row["panel_id"]
                    if not replay_mode and (ts_now, pid) in existing_pairs:
                        continue
                    futures.append(
                        pool.submit(
                            simulate_sensor_for_panel,
                            panel_row,
                            pd.DataFrame([weather]).set_index("timestamp"),
                            fault_tracker,
                            substation_faults,
                            temp_series,
                            fault_history,
                        )
                    )
                for f in futures:
                    hourly_rows.extend(f.result())

            for row in hourly_rows:
                existing_pairs.add((row["timestamp"], row["panel_id"]))
            month_rows.extend(hourly_rows)

            # Write checkpoint every 24 hours
            if len(month_rows) >= len(panel_dicts) * 24:
                partial_name = f"{outname_prefix}_partial_{ts_now.strftime('%d%H')}.csv"
                pd.DataFrame(month_rows).to_csv(STREAM_DIR / partial_name, index=False)
                logger.info(f"[LIVE] Checkpointed {len(month_rows)} rows to {partial_name}")

            # Rollover to next month
            next_month = (ts_now + timedelta(hours=1)).strftime("%Y-%m")
            if next_month != current_month:
                runtime_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                outname = f"{outname_prefix}_{runtime_stamp}.csv"
                outpath = STREAM_DIR / outname
                pd.DataFrame(month_rows).to_csv(outpath, index=False)
                logger.info(f"[LIVE] Finalized month with {len(month_rows)} rows to {outpath}")

                # DELETE PARTIAL FILES after successful full export (REPLAY ONLY)
                if replay_mode:
                    partial_pattern = re.compile(f"{outname_prefix}_partial_\\d{{4}}\\.csv")
                    for f in os.listdir(STREAM_DIR):
                        if partial_pattern.match(f):
                            try:
                                os.remove(STREAM_DIR / f)
                                logger.info(f"[REPLAY] Removed partial file: {f}")
                            except Exception as e:
                                logger.warning(f"[REPLAY] Could not delete partial {f}: {e}")

                # Reset for next month
                current_month = next_month
                simulated_month_str = (ts_now + timedelta(hours=1)).strftime("%Y%m")
                outname_prefix = f"Sensor_Stream_{simulated_month_str}"
                month_rows.clear()
                existing_pairs.clear()

                # Only one month per call in replay
                if replay_mode:
                    break

            # Advance one hour
            ts_now += timedelta(hours=1)

            # Optional runtime limiter
            if duration_minutes and ((time.time() - start_time) / 60.0 >= duration_minutes):
                logger.info("[LIVE] Duration limit reached. Exiting simulation.")
                break

            time.sleep(3600.0 / replay_speed if replay_mode else 1.0)

    finally:
        if month_rows:
            flush_name = f"{outname_prefix}_partial_final_{ts_now.strftime('%d%H')}.csv"
            flush_path = STREAM_DIR / flush_name
            pd.DataFrame(month_rows).to_csv(flush_path, index=False)
            logger.info(f"[LIVE] Final flush — saved {len(month_rows)} rows to {flush_path}")

            log_to_pipeline({
                "module": "live_simulate_sensor.py",
                "event": "final_flush",
                "month": current_month,
                "rows_flushed": len(month_rows),
                "flush_type": "partial_final",
                "filepath": str(flush_path),
                "timestamp": datetime.now().isoformat()
            })

# ---------------------------------------------------------------------
# 6) CLI Entrypoint for Live Streaming Sensor Simulator (v{version})
# ---------------------------------------------------------------------
def main():
    """
    Entry point for CLI execution of live_simulate_sensor.py.

    Modes:
    - stream: Resumes from the last written timestamp and continues forward.
    - replay: Scans for the first fully missing month and simulates exactly one month.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Live BIMv3 IoT Sensor Streamer (real-time or replay mode)"
    )
    parser.add_argument(
        "--mode",
        choices=["stream", "replay"],
        default="stream",
        help="Run mode: 'stream' resumes from last timestamp, 'replay' fills missing month(s)"
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Replay speed multiplier (higher = faster; only used in replay mode)"
    )
    parser.add_argument(
        "--duration_minutes",
        type=int,
        default=None,
        help="Optional: Maximum simulation run time (in minutes)"
    )

    args = parser.parse_args()

    try:
        if args.mode == "stream":
            run_live_stream(duration_minutes=args.duration_minutes)
        elif args.mode == "replay":
            run_live_stream(
                duration_minutes=args.duration_minutes,
                replay_mode=True,
                replay_speed=args.speed,
            )
    except KeyboardInterrupt:
        logger.warning("[LIVE] Stream manually interrupted. Exiting.")
    except Exception as e:
        logger.error(f"[LIVE] Fatal error: {e}")
    finally:
        flush_logger()


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------
# 7) Public Module Exports and Final Flush Logging (v1.3.3)
# ---------------------------------------------------------------------

__all__ = [
    "run_live_stream",
    "generate_synthetic_weather",
    "generate_live_weather_frame",
    "get_last_stream_timestamp",
    "find_first_missing_month",
    "setup_logger",
    "get_logger",
    "flush_logger",
    "log_to_pipeline",
]
