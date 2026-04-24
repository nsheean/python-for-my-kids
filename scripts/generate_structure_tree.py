#!/usr/bin/env python
# -*- coding: utf-8 -*-

# === Load Version Dynamically ===
from pathlib import Path
VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION.txt"
try:
    __version__ = VERSION_FILE.read_text(encoding="utf-8").strip()
except FileNotFoundError:
    __version__ = "0.0.0"  # fallback if file is missing


"""
================================================================================
BIMv3 – README Architecture Tree Generator
Author: Nathanael Sheean
Version: v{version}
Description:
    Recursively generates a clean, readable directory tree and YAML structure
    for use in README.md or release documentation. Writes atomically to avoid
    partial files and excludes its own generated outputs on subsequent runs.
================================================================================
""".format(version=__version__)

import os
import sys
import tempfile
from datetime import datetime
from typing import Any, Optional, Dict

# === LOGGER HOOK (Auto-import from project, else fallback to print) ===
sys.path.insert(0, os.path.abspath(os.path.join(".", "scripts")))
try:
    from scripts.modeling.utils.logger import log as log_info, log_error
except Exception:
    def log_info(msg: Any) -> None:
        print(f"[INFO] {msg}")
    def log_error(msg: Any, context: Optional[Any] = None) -> None:
        print(f"[ERROR] {context}: {msg}")

# === CONFIGURATION ===
EXCLUDED_DIRS = {
    ".git", "__pycache__", "venv", ".venv", "bimv3-env", ".mypy_cache", ".vscode",
    "node_modules", "env", ".idea", ".pytest_cache", ".DS_Store", "build", "dist",
    ".github"
}
EXCLUDED_FILES = {
    ".gitignore", ".env", ".env.example", "LICENSE", "README.md",
    "RELEASE_NOTES_v1.3.0.md", "run_docker.sh", "setup.sh", "Makefile"
}
MAX_DEPTH = 5
ROOT_DIR = "."
DOCS_DIR = os.path.join("docs")
MARKDOWN_OUTFILE = os.path.join(DOCS_DIR, "structure_tree.md")
YAML_OUTFILE = os.path.join(DOCS_DIR, "bimv3_structure.yaml")

# Ensure generated artifacts don’t show up on subsequent runs
GENERATED_BASENAMES = {
    os.path.basename(MARKDOWN_OUTFILE),
    os.path.basename(YAML_OUTFILE),
}

# === UTILITIES ===
def _atomic_write_text(path: str, content: str) -> None:
    """Write text atomically to avoid partial files."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=os.path.dirname(path), delete=False) as tmp:
        tmp.write(content)
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp_path = tmp.name
    os.replace(tmp_path, path)

def generate_tree(root_path: str, depth: int = 0) -> Dict[str, Optional[dict]]:
    if depth > MAX_DEPTH:
        return {}
    try:
        entries = sorted(os.listdir(root_path))
    except (PermissionError, FileNotFoundError) as e:
        log_error(str(e), context=f"listdir[{root_path}]")
        return {}

    tree: Dict[str, Optional[dict]] = {}
    for name in entries:
        if name in GENERATED_BASENAMES:
            continue
        full_path = os.path.join(root_path, name)

        # Skip symlinks to avoid cycles/unexpected traversals
        if os.path.islink(full_path):
            continue

        if os.path.isdir(full_path):
            if name in EXCLUDED_DIRS:
                continue
            subtree = generate_tree(full_path, depth + 1)
            tree[name + "/"] = subtree
        elif os.path.isfile(full_path):
            if name in EXCLUDED_FILES or name.endswith((".pyc", ".log", ".zip")):
                continue
            tree[name] = None
    return tree

def render_markdown(tree: Dict[str, Optional[dict]], prefix: str = "") -> list[str]:
    lines: list[str] = []
    entries = list(tree.items())
    for i, (name, subtree) in enumerate(entries):
        connector = "└── " if i == len(entries) - 1 else "├── "
        lines.append(f"{prefix}{connector}{name}")
        if isinstance(subtree, dict):
            extension = "    " if i == len(entries) - 1 else "│   "
            lines.extend(render_markdown(subtree, prefix + extension))
    return lines

def write_outputs(tree: Dict[str, Optional[dict]]) -> None:
    # Markdown
    md_header = f"# BIMv3 Project Structure (Generated {datetime.now().isoformat()})\n\n"
    md_body = "\n".join(render_markdown(tree))
    md_full = md_header + "```\n" + md_body + "\n```\n"
    try:
        _atomic_write_text(MARKDOWN_OUTFILE, md_full)
        log_info(f"[SUCCESS] Markdown tree written to {MARKDOWN_OUTFILE}")
    except Exception as e:
        log_error(str(e), context="write_markdown")

    # YAML (graceful if PyYAML missing)
    try:
        import yaml  # local import to allow fallback when not installed
        yaml_text = yaml.dump(tree, sort_keys=False, default_flow_style=False)
        _atomic_write_text(YAML_OUTFILE, yaml_text)
        log_info(f"[SUCCESS] YAML structure written to {YAML_OUTFILE}")
    except Exception as e:
        log_error(str(e), context="write_yaml (PyYAML missing?)")

# === MAIN ===
if __name__ == "__main__":
    log_info("[BIMv3] Generating project structure tree…")
    full_tree = generate_tree(ROOT_DIR)
    write_outputs(full_tree)
    log_info("[BIMv3] Structure generation complete.")
