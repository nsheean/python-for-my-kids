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
Title: IoT Sensor Data Update Monitor (v{version})
Author: Nathanael Sheean
Date: 29 March 2025
Location: scripts/modeling/reinforcement_learning/data_update_monitor.py

Description:
    Monitors the geodatabase Sensors Feature Class for new data entries.
    If new records are detected (based on row count delta), it logs the change
    and triggers the full BIMv3 training pipeline orchestrator.

    Fully integrated with schema validation, logger flush system, and
    subprocess-safe execution for robust automation.
===============================================================================
""".format(version=__version__)

import os
import subprocess

from config.env_config import SENSORS_FC
from scripts.modeling.utils.logger import flush_logger, log, log_error

TRACKING_FILE = os.path.join("scripts", "modeling", "utils", "last_sensor_count.txt")


# -------------------------------------------------------------------------
# 1) Get Current Row Count from Sensors Feature Class
# -------------------------------------------------------------------------
def get_current_row_count():
    try:
        import arcpy

        count = int(arcpy.management.GetCount(SENSORS_FC)[0])
        log(f"[Monitor] Current row count in Sensors FC: {count}")
        return count
    except Exception as e:
        log_error(f"[Monitor] Failed to retrieve current row count: {e}")
        return 0


# -------------------------------------------------------------------------
# 2) Retrieve Previous Stored Count
# -------------------------------------------------------------------------
def get_previous_count():
    try:
        if os.path.exists(TRACKING_FILE):
            with open(TRACKING_FILE, "r") as f:
                return int(f.read().strip())
        return 0
    except Exception as e:
        log_error(f"[Monitor] Failed to read previous count from tracking file: {e}")
        return 0


# -------------------------------------------------------------------------
# 3) Update Tracking File with New Count
# -------------------------------------------------------------------------
def update_tracking_file(new_count):
    try:
        with open(TRACKING_FILE, "w") as f:
            f.write(str(new_count))
        log(f"[Monitor] Tracking file updated with new count: {new_count}")
    except Exception as e:
        log_error(f"[Monitor] Failed to update tracking file: {e}")


# -------------------------------------------------------------------------
# 4) Trigger Pipeline Orchestrator
# -------------------------------------------------------------------------
def trigger_pipeline():
    try:
        log("[Monitor] Triggering BIMv3 full training pipeline...")
        subprocess.run(
            [
                "python",
                "scripts/modeling/reinforcement_learning/train_pipeline_orchestrator.py",
            ],
            check=True,
        )
        log("[Monitor] Pipeline execution completed.")
    except subprocess.CalledProcessError as e:
        log_error(
            f"[Monitor] Pipeline execution failed with return code {e.returncode}"
        )
    except Exception as e:
        log_error(f"[Monitor] Pipeline execution error: {e}")


# -------------------------------------------------------------------------
# 5) Main Execution Logic
# -------------------------------------------------------------------------
def main():
    log("[Monitor] Sensor data update check started.")
    current_count = get_current_row_count()
    previous_count = get_previous_count()

    if current_count > previous_count:
        new_rows = current_count - previous_count
        log(f"[Monitor] New data detected: {new_rows} new rows.")
        update_tracking_file(current_count)
        trigger_pipeline()
    else:
        log("[Monitor] No new sensor data detected. No action triggered.")

    flush_logger()


# -------------------------------------------------------------------------
# 6) Entry Point
# -------------------------------------------------------------------------
if __name__ == "__main__":
    main()
