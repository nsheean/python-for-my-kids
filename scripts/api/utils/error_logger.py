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
Title: Secure API Error Logger (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Secure logging utility for capturing traceback-level error messages
    within the BIMv3 API and backend systems. Writes to a separate file
    not exposed to frontend users. Used for Flask routes to prevent stack
    trace leakage and for safe long-term debugging of failures.

Version v1.3.0: Removed print() fallback, added auto-flush registration,
              safer exception chain handling, and ENV_MODE check.
Version v{version}: Updated to use atexit for auto-flush on exit, ensuring all logs are
              written before the program terminates. This is particularly useful for
===============================================================================
""".format(version=__version__)

import atexit
import os
import traceback
from datetime import datetime

# === 1. Setup secure log location ===
LOG_FOLDER = os.path.join("logs")
os.makedirs(LOG_FOLDER, exist_ok=True)
SECURE_LOG_FILE = os.path.join(LOG_FOLDER, "secure_error_log.txt")

ENV_MODE = os.getenv("ENV_MODE", "DEV").upper()


# === 2. Secure error logger ===
def log_error(source: str, err: Exception, flush: bool = True) -> None:
    """
    Securely logs detailed error tracebacks to a protected log file.

    Args:
        source (str): Identifier for where the error occurred (e.g., route name).
        err (Exception): The caught exception object.
        flush (bool): Whether to flush the log immediately after writing.
    """
    if ENV_MODE == "TEST":
        return  # Skip error logging in test mode

    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        trace = traceback.format_exc()
        entry = f"[{timestamp}] Source: {source}\n{trace}\n{'-'*60}\n"
        with open(SECURE_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry)
            if flush:
                f.flush()
    except Exception:
        # Silent fail — avoid cascading failure during error logging
        pass


# === 3. Manual flush utility (for system exit) ===
def flush_secure_log() -> None:
    """
    Explicitly flushes the secure error log file.
    Useful during crashes or to ensure buffered data is written.
    """
    try:
        with open(SECURE_LOG_FILE, "a", encoding="utf-8") as f:
            f.flush()
    except Exception:
        pass  # Silent fail to avoid logging loop


# === 4. Auto-flush on exit ===
atexit.register(flush_secure_log)
