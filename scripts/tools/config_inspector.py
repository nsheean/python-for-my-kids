#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
============================================================================
Title: BIMv3 Project – Configuration Inspector
Author: Nathanael Sheean
Date: June 2025
Location: scripts/tools/config_inspector.py

Description:
    This tool inspects and validates required environment variables and
    configuration file presence for the BIMv3 Adaptive AI system.

    It is RDF-aware and tailored to support semantic components such as
    ForecastModel, RLAgent, ConfigFile, DashboardInterpreter, and the
    SimulationModule. This version uses structured logging in place of print.
============================================================================
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# ──────────────────────────────────────────────────────────────────────────────
# LOGGING CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

LOG_LEVEL = os.getenv("BIMV3_LOG_LEVEL", "INFO").upper()
LOG_FORMAT = "[%(levelname)s] %(message)s"
logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)
logger = logging.getLogger("config_inspector")

# ──────────────────────────────────────────────────────────────────────────────
# ENVIRONMENT SETUP
# ──────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV = PROJECT_ROOT / "config" / ".env.dev"
ENV_FILE = os.getenv("BIMV3_ENV_FILE", str(DEFAULT_ENV))

if os.path.exists(ENV_FILE):
    load_dotenv(dotenv_path=ENV_FILE)
    logger.info(f"Loaded environment variables from: {ENV_FILE}")
else:
    logger.warning(f"No environment file found at: {ENV_FILE}")
    logger.info("Using system environment variables only")

ENV = os.getenv("BIMV3_ENV", "development")
DEBUG_MODE = ENV == "development"

if DEBUG_MODE:
    logger.debug(f"Active environment: {ENV}")

# ──────────────────────────────────────────────────────────────────────────────
# EXPECTED CONFIG VARIABLES
# ──────────────────────────────────────────────────────────────────────────────

REQUIRED_ENV_VARS = {
    "MODEL_PATH": {"type": str, "desc": "Path to trained forecast model"},
    "UPLOAD_FOLDER": {"type": str, "desc": "Directory for uploaded CSVs"},
    "API_PORT": {"type": int, "desc": "Port for the Flask-based API"},
    "RL_CONFIG_PATH": {"type": str, "desc": "RLAgent configuration file (YAML)"},
    "REPLAY_BUFFER_PATH": {"type": str, "desc": "Experience replay buffer path"},
    "SIM_CONFIG_PATH": {"type": str, "desc": "Simulation config YAML path"},
    "FED_NODE_ID": {"type": str, "desc": "Federated node identifier"},
}

REQUIRED_FILES = [
    PROJECT_ROOT / "config" / "state_vector_config.yaml",
    PROJECT_ROOT / "config" / "bimv3_schema.json",
    PROJECT_ROOT / "config" / "state_vector_input_schema.json",
    PROJECT_ROOT / "scripts" / "simulation" / "simulation_config.yaml",
]

# ──────────────────────────────────────────────────────────────────────────────
# VALIDATION FUNCTIONS
# ──────────────────────────────────────────────────────────────────────────────

def validate_env_variables() -> bool:
    logger.info("Validating required environment variables.")
    all_valid = True

    for key, meta in REQUIRED_ENV_VARS.items():
        raw = os.getenv(key)
        if raw is None:
            logger.error(f"Missing environment variable: {key} ({meta['desc']})")
            all_valid = False
            continue
        try:
            cast = meta["type"](raw)
            logger.debug(f"{key} is set to: {cast} ({meta['desc']})")
        except ValueError:
            logger.error(f"Type error for {key}. Expected {meta['type'].__name__}")
            all_valid = False

    if all_valid:
        logger.info("All required environment variables are valid.")
    else:
        logger.warning("One or more environment variables are invalid or missing.")
    return all_valid

def validate_file_paths() -> bool:
    logger.info("Validating presence of required configuration files.")
    all_exist = True

    for path in REQUIRED_FILES:
        if not path.exists():
            logger.error(f"Missing required file: {path.relative_to(PROJECT_ROOT)}")
            all_exist = False
        else:
            logger.debug(f"Found file: {path.relative_to(PROJECT_ROOT)}")

    if all_exist:
        logger.info("All required configuration files are present.")
    else:
        logger.warning("One or more required files are missing.")
    return all_exist

# ──────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

def main():
    env_ok = validate_env_variables()
    files_ok = validate_file_paths()

    if env_ok and files_ok:
        logger.info("Configuration inspection completed successfully.")
    else:
        logger.warning("Configuration inspection completed with issues.")

if __name__ == "__main__":
    main()
