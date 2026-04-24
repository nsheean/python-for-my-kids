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
BIMv3 Diagnostic Tool – Shebang and UTF-8 Header Checker (v{version})
Author: Nathanael Sheean
Date: April 2025

Description:
    Scans Python source files in the BIMv3 repo to check if they include:
      1. A proper shebang: #!/usr/bin/env python
      2. A UTF-8 encoding declaration: # -*- coding: utf-8 -*-

    Skips __init__.py, virtual environments, and 3rd party packages.
===============================================================================
""".format(version=__version__)

import os
from pathlib import Path

ROOT_DIR = os.getcwd()
REQUIRED_HEADER_LINES = ["#!/usr/bin/env python", "# -*- coding: utf-8 -*-"]
EXCLUDE_DIRS = {"venv", ".venv", "env", "bimv3-env", "__pycache__", "site-packages"}

issues = []


def needs_header_check(filepath):
    if filepath.name == "__init__.py":
        return False
    return filepath.suffix == ".py"


def scan_headers(file_path):
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = [f.readline().strip() for _ in range(2)]  # Only need top 2 lines
    except Exception as e:
        issues.append((file_path, f"Unreadable file: {e}"))
        return

    missing_lines = [
        required
        for i, required in enumerate(REQUIRED_HEADER_LINES)
        if i >= len(lines) or lines[i] != required
    ]
    if missing_lines:
        issues.append((file_path, f"Missing: {', '.join(missing_lines)}"))


def scan_directory(root):
    for dirpath, _, filenames in os.walk(root):
        if any(excl in dirpath for excl in EXCLUDE_DIRS):
            continue
        for fname in filenames:
            path = Path(dirpath) / fname
            if needs_header_check(path):
                scan_headers(path)


if __name__ == "__main__":
    print("🔍 Scanning for missing shebang and UTF-8 headers...\n")
    scan_directory(ROOT_DIR)

    if not issues:
        print("✅ All relevant Python scripts have proper headers.\n")
    else:
        print("⚠️  Missing headers found in the following files:\n")
        for file_path, problem in issues:
            rel_path = os.path.relpath(file_path, ROOT_DIR)
            print(f" - {rel_path}: {problem}")
        print("\n💡 Consider adding required headers to these files.")
