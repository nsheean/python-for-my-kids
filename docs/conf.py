#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
============================================================================
BIMv3 Project – Sphinx Documentation Configuration
Author: Nathanael Sheean
Date: May 2025
Location: docs/conf.py

Description:
    This configuration file defines the Sphinx setup for BIMv3 documentation.
    It includes project metadata, secure path resolution, extension support,
    and optional environment-aware debugging and security logging.

    Unauthorized access to outside-project paths is logged to support auditing
    and secure documentation generation in production environments.
============================================================================
"""

import os
import sys
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────────────
# VERSION
# ──────────────────────────────────────────────────────────────────────────────

VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION.txt"
try:
    with open(VERSION_FILE, "r") as vf:
        __version__ = vf.read().strip()
except FileNotFoundError:
    __version__ = "0.0.0"

# ──────────────────────────────────────────────────────────────────────────────
# ENVIRONMENT CONFIG
# ──────────────────────────────────────────────────────────────────────────────

ENV = os.getenv("BIMV3_ENV", "development")
DEBUG_MODE = ENV == "development"

if DEBUG_MODE:
    print(f"[Sphinx] Environment: {ENV}")

# ──────────────────────────────────────────────────────────────────────────────
# PROJECT METADATA
# ──────────────────────────────────────────────────────────────────────────────

project = "BIMv3"
author = "Nathanael Sheean"
release = __version__

# ──────────────────────────────────────────────────────────────────────────────
# PATH MANAGEMENT (SECURE)
# ──────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def secure_path(relative: str) -> Path:
    path = (PROJECT_ROOT / relative).resolve()
    if not str(path).startswith(str(PROJECT_ROOT)):
        log_unauthorized_access(str(path))
        raise PermissionError(f"Unauthorized path access: {path}")
    return path

# Inject scripts/ into Python path for autodoc
sys.path.insert(0, str(secure_path("scripts")))

# ──────────────────────────────────────────────────────────────────────────────
# SECURITY LOGGING
# ──────────────────────────────────────────────────────────────────────────────

def log_unauthorized_access(path: str):
    log_path = secure_path("logs") / "secure_error_log.txt"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a") as log:
        log.write(f"[UNAUTHORIZED ACCESS] Attempted access to: {path}\n")

# ──────────────────────────────────────────────────────────────────────────────
# SPHINX EXTENSIONS
# ──────────────────────────────────────────────────────────────────────────────

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx_autodoc_typehints",
    "myst_parser",
]

autodoc_default_options = {
    "members": True,
    "undoc-members": True,
    "show-inheritance": True,
}

autodoc_typehints = "description"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

# ──────────────────────────────────────────────────────────────────────────────
# SOURCE FILE TYPES
# ──────────────────────────────────────────────────────────────────────────────

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

# ──────────────────────────────────────────────────────────────────────────────
# HTML OUTPUT OPTIONS
# ──────────────────────────────────────────────────────────────────────────────

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
html_theme_options = {
    "collapse_navigation": False,
    "style_external_links": True,
}
