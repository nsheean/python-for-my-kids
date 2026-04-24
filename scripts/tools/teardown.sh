#!/usr/bin/env bash

# ==============================================================================
# BIMv3 Project – Environment Teardown Script (teardown.sh)
# Author: Nathanael Sheean
# Version: 1.2.1 – Safe Cleanup, Cross-Platform, Informative
# ==============================================================================

set -e  # Exit immediately on any error

VENV_NAME="bimv3-env"

# ──────────────────────────────────────────────────────────────────────────────
# CLEAN UP VIRTUAL ENVIRONMENT
# ──────────────────────────────────────────────────────────────────────────────

echo "[CLEAN] Removing virtual environment: $VENV_NAME"
if [ -d "$VENV_NAME" ]; then
    rm -rf "$VENV_NAME"
    echo "[CLEAN] Virtual environment removed."
else
    echo "[INFO] No virtual environment found at: $VENV_NAME"
fi

# ──────────────────────────────────────────────────────────────────────────────
# CLEAN UP __pycache__ DIRECTORIES
# ──────────────────────────────────────────────────────────────────────────────

echo "[CLEAN] Removing all __pycache__ directories..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    # PowerShell approach for Windows
    Remove-Item -Recurse -Force ".\__pycache__\"
else
    # UNIX-based approach for Linux/macOS
    find . -type d -name "__pycache__" -exec rm -rf {} +
fi
echo "[CLEAN] __pycache__ cleanup complete."

# ──────────────────────────────────────────────────────────────────────────────
# OPTIONAL: CLEAN UP LOGS / CACHES (comment out if not needed)
# ──────────────────────────────────────────────────────────────────────────────

# Uncomment if you want to remove other logs or temp files
# echo "[CLEAN] Removing log files..."
# find . -name "*.log" -exec rm -rf {} +
# echo "[CLEAN] Logs cleanup complete."

# ──────────────────────────────────────────────────────────────────────────────
# FINAL MESSAGE
# ──────────────────────────────────────────────────────────────────────────────

echo "[CLEAN] Teardown complete."
