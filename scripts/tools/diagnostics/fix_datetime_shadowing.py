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
Title: Auto Fix datetime Shadowing (v{version})
Author: BIMv3 Diagnostics Suite
Date: 1 April 2025
Location: scripts/tools/diagnostics/fix_datetime_shadowing.py

Description:
    Scans Python files and replaces:
        - 'import datetime' → 'import datetime'
        - 'datetime.datetime(...)' → 'datetime.datetime(...)'
        - 'datetime.timedelta(...)' → 'datetime.timedelta(...)'
    This eliminates accidental shadowing of datetime.

    Skips virtual envs, external packages, and auto-ignores based on context.
===============================================================================
""".format(version=__version__)

import os
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SKIP_DIRS = {
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "bimv3-env",
    ".git",
    "site-packages",
    "dist",
    "build",
}

# Patterns to match and replace
HEADER_PATTERN = re.compile(r"from\s+datetime\s+import\s+datetime\s*,\s*timedelta")
DATETIME_CALL_PATTERN = re.compile(
    r"(?<!\.)\bdatetime\s*\("
)  # not datetime.datetime(...)
TIMEDELTA_CALL_PATTERN = re.compile(
    r"(?<!\.)\btimedelta\s*\("
)  # not datetime.timedelta(...)


def clean_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except Exception as e:
        print(f"❌ Skipped (read error): {path} — {e}")
        return

    updated = False
    new_lines = []

    for line in lines:
        original = line
        if HEADER_PATTERN.search(line):
            line = HEADER_PATTERN.sub("import datetime", line)
            updated = True
        if DATETIME_CALL_PATTERN.search(line):
            line = DATETIME_CALL_PATTERN.sub("datetime.datetime(", line)
            updated = True
        if TIMEDELTA_CALL_PATTERN.search(line):
            line = TIMEDELTA_CALL_PATTERN.sub("datetime.timedelta(", line)
            updated = True
        new_lines.append(line)

    if updated:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
            print(f"✅ Fixed: {path}")
        except Exception as e:
            print(f"❌ Failed to write: {path} — {e}")


def scan_project(root_dir):
    print("🔧 Scanning project for datetime shadowing fixes...\n")
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Prune directories we want to skip
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for file in filenames:
            if file.endswith(".py"):
                full_path = Path(dirpath) / file
                clean_file(full_path)


if __name__ == "__main__":
    scan_project(PROJECT_ROOT)
