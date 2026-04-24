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
Title: BIMv3 Logger Utilities (v{version})
Author: Nathanael Sheean
Date: 28 March 2025
Location: scripts/modeling/utils/logger.py

Description:
    Centralized logger utility for BIMv3 forecasting, reinforcement learning,
    simulation, preprocessing, monitoring, and API subsystems.

    Provides:
    - Stream + File logging with production-safe filtering
    - Environment-based log level control via ENV_MODE
    - Structured training result logging (to CSV)
    - Secure exception logging (no exposure in PROD)
    - Logger flushing utility (flush_logger) with auto-exit safety
===============================================================================
""".format(version=__version__)

import atexit
import csv
import logging
import io
import os
import sys
from datetime import datetime
from typing import Optional

# === 1. Setup Constants ===
LOGS_FOLDER = os.path.join("logs")
os.makedirs(LOGS_FOLDER, exist_ok=True)

TRAINING_LOG_CSV = os.path.join(LOGS_FOLDER, "training_results_log.csv")
GENERAL_LOG_FILE = os.path.join(LOGS_FOLDER, "bimv3_pipeline.log")

# === 2. Determine Logging Mode by ENV_MODE ===
ENV_MODE = os.getenv("ENV_MODE", "DEV").upper()
IS_PROD = ENV_MODE == "PROD"


def get_log_level() -> int:
    """Determine the logging level based on the environment."""
    if IS_PROD:
        return logging.INFO
    log_level_str = os.getenv("LOG_LEVEL", "DEBUG").upper()
    levels = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    return levels.get(log_level_str, logging.INFO)


# === 3. Setup Logger ===
def setup_logger(
    name: str = "BIMv3Logger",
    log_file: str = GENERAL_LOG_FILE,
    level: Optional[int] = None,
) -> logging.Logger:
    """
    Set up the logger with the specified name and log file.

    Args:
        name (str): Logger name.
        log_file (str): Path to the log file.
        level (Optional[int]): Logging level, defaults to None (uses get_log_level).

    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger(name)

    if level is None:
        level = get_log_level()
    logger.setLevel(level)

    # Avoid duplicating handlers
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    # Ensure UTF-8 encoding for file logs
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Only stream to console in DEV/TEST
    if not IS_PROD:
        try:
            # Wrap sys.stdout in UTF-8 to avoid UnicodeEncodeError on Windows
            stream = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
        except AttributeError:
            stream = sys.stdout
        stream_handler = logging.StreamHandler(stream)
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    return logger

# === 4. Global Logger ===
logger = setup_logger()


# === 5. Public Logging Interface ===
def log(message: str) -> None:
    """Log an informational message."""
    logger.info(message)


def log_warning(message: str) -> None:
    """Log a warning message."""
    logger.warning(message)


def log_error(message: str, context: Optional[str] = None) -> None:
    """
    Log an error message and optionally the context.

    Args:
        message (str): The error message to log.
        context (Optional[str]): Optional context for the error.
    """
    safe_message = str(message)
    if context:
        logger.error(f"{context}: {safe_message}")
    else:
        logger.error(safe_message)
    if not IS_PROD:
        logger.exception(safe_message)


def log_critical(message: str) -> None:
    """Log a critical message."""
    logger.critical(message)


# === 6. Training Summary CSV Logger ===
def log_training_results(
    sensor_type: str,
    episodes: int,
    best_reward: float,
    final_epsilon: float,
    model_path: str,
    early_stopped: bool,
    total_duration_seconds: float,
) -> None:
    """
    Log the training results to a CSV file.

    Args:
        sensor_type (str): The type of sensor used in training.
        episodes (int): The number of training episodes.
        best_reward (float): The best reward achieved during training.
        final_epsilon (float): The final epsilon value at the end of training.
        model_path (str): The path where the trained model is saved.
        early_stopped (bool): Flag indicating if training was early stopped.
        total_duration_seconds (float): Total duration of training in seconds.
    """
    fieldnames = [
        "timestamp",
        "sensor_type",
        "episodes",
        "best_reward",
        "final_epsilon",
        "early_stopped",
        "model_path",
        "duration_minutes",
    ]

    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sensor_type": sensor_type,
        "episodes": episodes,
        "best_reward": round(best_reward, 3),
        "final_epsilon": round(final_epsilon, 4),
        "early_stopped": int(early_stopped),
        "model_path": model_path,
        "duration_minutes": round(total_duration_seconds / 60.0, 2),
    }

    file_exists = os.path.isfile(TRAINING_LOG_CSV)
    try:
        with open(TRAINING_LOG_CSV, mode="a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(log_entry)

        log(f"[TRAINING SUMMARY] Logged: {sensor_type} -> {TRAINING_LOG_CSV}")
    except Exception as e:
        log_error(str(e), context="log_training_results")


# === 7. Flush Logger Utility ===
def flush_logger(clear_handlers: bool = False) -> None:
    """
    Flush all handlers and optionally detach them.
    """
    try:
        for handler in logger.handlers:
            handler.flush()
        if clear_handlers:
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)
        if not IS_PROD:
            log("Logger flushed successfully.")
    except Exception as e:
        log_error(str(e), context="flush_logger")


# === 8. Register Auto-Flush on Exit ===
atexit.register(flush_logger)

# === 9. Public Import Hook ===
__all__ = ["setup_logger", "get_logger", "flush_logger"]

# Manually expose key methods
get_logger = setup_logger  # Alias for backward compatibility

# Pipeline logging setup
import json

def log_to_pipeline(entry: dict) -> None:
    """
    Appends a structured JSON entry to bimv3_pipeline.log for traceable events.

    Args:
        entry (dict): Structured key-value dictionary describing the event.
    """
    try:
        entry["timestamp"] = datetime.now().isoformat()
        with open(GENERAL_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        if not IS_PROD:
            log(f"[PIPELINE LOGGED] {entry.get('event')} → {GENERAL_LOG_FILE}")
    except Exception as e:
        log_error(f"Failed to log to pipeline log: {e}", context="log_to_pipeline")
