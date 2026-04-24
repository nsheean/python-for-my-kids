#!/usr/bin/env bash

# ==============================================================================
# BIMv3 Project – Hardened Environment Setup Script (setup.sh)
# Author: Nathanael Sheean
# Version: 1.2.1 – Secure, Reproducible, With Reset and Dev Support
# ==============================================================================

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

VENV_NAME="bimv3-env"
PYTHON_VERSION="python3.11"
REQUIREMENTS="requirements.txt"
HASHED_REQUIREMENTS="requirements.lock"
DEV_REQUIREMENTS="requirements-dev.txt"
EXPECTED_HASH="f97820a132e6822e5a41919abf2015a2c8a304a5b72fd504302695764077edc7"

# ──────────────────────────────────────────────────────────────────────────────
# PARSE FLAGS
# ──────────────────────────────────────────────────────────────────────────────

RESET=false
WITH_DEV=false

for arg in "$@"; do
    case "$arg" in
        --reset)
            RESET=true
            ;;
        --with-dev)
            WITH_DEV=true
            ;;
    esac
done

# ──────────────────────────────────────────────────────────────────────────────
# ROOT CHECK & VALIDATION
# ──────────────────────────────────────────────────────────────────────────────

set -e  # Exit immediately on any error

if [ "$EUID" -eq 0 ]; then
    echo "[WARNING] You are running this script as root. This is strongly discouraged."
    exit 1
fi

if ! command -v $PYTHON_VERSION &> /dev/null; then
    echo "[ERROR] $PYTHON_VERSION not found. Please install Python 3.11.x first."
    exit 1
fi

# ──────────────────────────────────────────────────────────────────────────────
# OPTIONAL: TEARDOWN BEFORE SETUP
# ──────────────────────────────────────────────────────────────────────────────

if [ "$RESET" = true ]; then
    echo "[RESET] Executing teardown.sh before setup..."
    bash teardown.sh
fi

# ──────────────────────────────────────────────────────────────────────────────
# HASH VALIDATION
# ──────────────────────────────────────────────────────────────────────────────

if [ ! -f "$REQUIREMENTS" ]; then
    echo "[ERROR] $REQUIREMENTS not found in current directory."
    exit 1
fi

if [ ! -f "$HASHED_REQUIREMENTS" ]; then
    echo "[ERROR] $HASHED_REQUIREMENTS not found. Run 'make lock' first."
    exit 1
fi

ACTUAL_HASH=$(sha256sum $REQUIREMENTS | awk '{ print $1 }')
if [ "$EXPECTED_HASH" != "INSERT_SHA256_HASH_HERE" ] && [ "$EXPECTED_HASH" != "$ACTUAL_HASH" ]; then
    echo "[ERROR] Checksum mismatch on $REQUIREMENTS. Aborting setup."
    echo "Expected: $EXPECTED_HASH"
    echo "Actual:   $ACTUAL_HASH"
    exit 1
fi

# ──────────────────────────────────────────────────────────────────────────────
# ENVIRONMENT CREATION
# ──────────────────────────────────────────────────────────────────────────────

echo "[SETUP] Creating virtual environment: $VENV_NAME"
$PYTHON_VERSION -m venv $VENV_NAME

if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    ACTIVATE="$VENV_NAME/Scripts/activate"
else
    ACTIVATE="$VENV_NAME/bin/activate"
fi

source "$ACTIVATE"
echo "[SETUP] Virtual environment activated."

# ──────────────────────────────────────────────────────────────────────────────
# INSTALL LOCKED DEPENDENCIES
# ──────────────────────────────────────────────────────────────────────────────

echo "[INSTALL] Installing locked production dependencies..."
pip install --upgrade pip
pip install --require-hashes -r "$HASHED_REQUIREMENTS"

# ──────────────────────────────────────────────────────────────────────────────
# OPTIONAL: INSTALL DEVELOPMENT REQUIREMENTS
# ──────────────────────────────────────────────────────────────────────────────

if [ "$WITH_DEV" = true ]; then
    if [ -f "$DEV_REQUIREMENTS" ]; then
        echo "[DEV] Installing development dependencies..."
        pip install -r "$DEV_REQUIREMENTS"
    else
        echo "[DEV] Skipped: $DEV_REQUIREMENTS not found."
    fi
fi

# ──────────────────────────────────────────────────────────────────────────────
# VERIFY
# ──────────────────────────────────────────────────────────────────────────────

echo "[VERIFY] Validating environment with pip check..."
pip check

echo "[SUCCESS] BIMv3 environment setup complete."
