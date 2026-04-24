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
Title: clean_sensitive_artifacts.py (v{version})
Author: Nathanael Sheean
Date: 15 April 2025
Location: scripts/security/clean_sensitive_artifacts.py

Description:
    This script systematically scans for and optionally deletes files that may 
    contain sensitive information within the working directory and its 
    subdirectories. It uses pre-configured filename and content patterns to 
    detect cryptographic keys, environment files, and other high-risk artifacts 
    that should not be retained or distributed.

    By default, the script performs a non-destructive scan, logging all 
    findings. When executed with auto-deletion enabled, it removes flagged 
    files to help maintain a secure codebase.

Usage:
    python scripts/security/clean_sensitive_artifacts.py
    By default, the script runs in scan-only mode. To enable automatic deletion, 
    set auto_delete=True within the script.

Notes:
    - Version information is dynamically loaded from VERSION.txt.
    - Additional filename and content patterns can be added to customize 
      scanning rules.
    - Intended primarily for development and testing environments. Use with 
      caution in production.

===============================================================================
""".format(version=__version__)

# scripts/security/clean_sensitive_artifacts.py (v{version})
import os
import re
from pathlib import Path

from scripts.modeling.utils.logger import flush_logger, setup_logger

logger = setup_logger("clean_sensitive_artifacts")

# File types and content patterns to flag
SENSITIVE_FILE_PATTERNS = [
    re.compile(r".*\.pem$"),
    re.compile(r".*\.key$"),
    re.compile(r".*\.p12$"),
    re.compile(r".*\.asc$"),
    re.compile(r"^id_rsa.*"),
    re.compile(r".*\.env.*"),
]

SENSITIVE_CONTENT_PATTERNS = [
    re.compile(r"-----BEGIN OPENSSH PRIVATE KEY-----"),
    re.compile(r"-----BEGIN RSA PRIVATE KEY-----"),
    re.compile(r"-----BEGIN EC PRIVATE KEY-----"),
    re.compile(r"AWS_SECRET_ACCESS_KEY"),
    re.compile(r"AZURE_CLIENT_SECRET"),
    re.compile(r"GOOGLE_CLOUD_KEY"),
]


def scan_file_for_secrets(file_path):
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            for pattern in SENSITIVE_CONTENT_PATTERNS:
                if pattern.search(content):
                    return True
    except Exception as e:
        logger.warning(f"Could not read {file_path}: {e}")
    return False


def clean_sensitive_files(base_dir=".", auto_delete=False):
    logger.info("Scanning for sensitive files...")
    flagged_files = []

    for root, dirs, files in os.walk(base_dir):
        for file in files:
            path = Path(root) / file
            rel_path = str(path.relative_to(base_dir))

            # Match filename patterns
            if any(pat.match(rel_path) for pat in SENSITIVE_FILE_PATTERNS):
                flagged_files.append((rel_path, "Filename pattern match"))
                continue

            # Match content patterns
            if scan_file_for_secrets(path):
                flagged_files.append((rel_path, "Sensitive content found"))

    if not flagged_files:
        logger.info("No sensitive files found.")
    else:
        logger.warning("Sensitive files detected:")
        for file, reason in flagged_files:
            logger.warning(f" - {file} [{reason}]")

        if auto_delete:
            for file, _ in flagged_files:
                try:
                    os.remove(Path(base_dir) / file)
                    logger.info(f"Deleted: {file}")
                except Exception as e:
                    logger.error(f"Failed to delete {file}: {e}")
        else:
            logger.info("Run with auto_delete=True to remove these files.")

    flush_logger()


if __name__ == "__main__":
    clean_sensitive_files(auto_delete=False)
