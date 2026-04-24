#!/usr/bin/env python3
"""
update_repo_map.py — BIMv3 repo classifier

Scans the repository, classifies files by BIMv3 architecture layers, and updates:
  BIMv3_DIAGRAMS/BIMv3_Repo_Map__auto-classified_.csv

Usage:
  python scripts/tools/update_repo_map.py            # from repo root
  python scripts/tools/update_repo_map.py --root .   # explicit root
"""

from __future__ import annotations
import argparse, csv, hashlib, os, re, sys, time
from pathlib import Path
from typing import Optional, Tuple

# -----------------------------
# Configuration
# -----------------------------

DEFAULT_OUTPUT = Path("BIMv3_DIAGRAMS/BIMv3_Repo_Map__auto-classified_.csv")

EXCLUDE_DIRS = {
    ".git", ".github", ".venv", "venv", "__pycache__", "node_modules",
    "dist", "build", ".mypy_cache", ".pytest_cache", ".idea", ".vscode",
    "data", "logs", ".DS_Store"
}

# Minimal language map
LANG_BY_EXT = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".jsx": "javascript",
    ".json": "json",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".ttl": "turtle",
    ".sh": "bash",
    ".md": "markdown",
    ".mmd": "mermaid",
    ".sql": "sql",
    ".ini": "ini",
    ".cfg": "ini",
    ".toml": "toml",
    ".env": "dotenv",
    ".dockerfile": "dockerfile",
    "Dockerfile": "dockerfile",
}

# Architecture classification rules (ordered)
# Each rule: (regex, layer, subsystem, role)
RULES = [
    # Contracts
    (r"^ontology/(qci|core)/.*\.ttl$",                "CONTRACTS", "Ontology",        "Classes & Properties"),
    (r"^ontology/constraints/(shacl|shapes)/.*\.ttl$", "CONTRACTS", "SHACL",           "Shape Constraints"),
    (r"^config/schemas/.*\.(json|yaml|yml)$",          "CONTRACTS", "JSON Schemas",    "API Payload Schema"),

    # Boundary / API
    (r"^scripts/api/.*\.py$",                          "BOUNDARY",  "API",             "Handlers / Serve"),
    (r"(?:^|/)serve_model\.py$",                       "BOUNDARY",  "API",             "Serve Model"),
    (r"(^|/)gateway|auth|session|validator",           "BOUNDARY",  "Ingress",         "GW/AZ/SE/VR/IN"),

    # Endpoints (handlers by domain)
    (r"(^|/)(forecast|train_forecaster|inference).*\.py$", "ENDPOINTS", "Forecast",   "Forecast Handler"),
    (r"(^|/)(simulate|simulation|live_simulate).*\.py$",   "ENDPOINTS", "Simulation", "Simulation Handler"),
    (r"(^|/)(sensor|eda_cleaning|data_ingest).*\.py$",     "ENDPOINTS", "Sensors",    "Sensor Handler"),
    (r"(^|/)(maint|maintenance).*\.py$",                   "ENDPOINTS", "Maintenance","Maintenance Handler"),
    (r"(^|/)(federation|federated).*\.py$",                "ENDPOINTS", "Federation", "Federation Handler"),
    (r"(^|/)(llm|enclave).*",                              "ENDPOINTS", "LLM",        "LLM Session Handler"),
    (r"(^|/)(modelsvc|artifacts|registry).*",              "ENDPOINTS", "ModelSvc",   "Model Service"),

    # Core
    (r"(^|/)(state_vector|state_vector_preprocessing).*\.py$", "CORE", "State Vectors", "Feature Engineering"),
    (r"(^|/)metrics\.py$",                                 "CORE",    "Metrics",         "Forecast Metrics"),
    (r"(^|/)train_dqn\.py$",                               "CORE",    "RL",              "DQN Trainer"),
    (r"(^|/)training_diagnostics_plotter\.py$",            "CORE",    "RL",              "RL Diagnostics"),
    (r"(^|/)inference\.py$",                               "CORE",    "Forecast",        "Inference"),
    (r"(^|/)(RDF|rdf|triplestore|graph).*",                "CORE",    "RDF",             "Graph Store Config"),

    # Egress / Assurance
    (r"(^|/)(egress|assurance|audit|print_gate|audit_chain).*", "EGRESS", "Governance", "EG/OG/AG/PG/AU"),

    # LLM Enclave diagrams & config
    (r"^BIMv3_DIAGRAMS/BIMv3_LLM/.*\.(mmd|png)$",        "ENCLAVE",  "LLM",             "Enclave Diagram"),

    # Diagrams (API/RDF/PLAN)
    (r"^BIMv3_DIAGRAMS/BIMv3_API/.*\.(mmd|png)$",        "DIAGRAMS", "API",             "API Diagram"),
    (r"^BIMv3_DIAGRAMS/BIMv3_RDF/.*\.(mmd|png)$",        "DIAGRAMS", "RDF",             "RDF Diagram"),
    (r"^BIMv3_DIAGRAMS/BIMv3_PLAN/.*\.(mmd|png)$",       "DIAGRAMS", "PLAN",            "Plan Diagram"),

    # Docs
    (r"^docs/.*\.md$",                                    "DOCS",     "Docs",            "Documentation"),
]

# -----------------------------
# Helpers
# -----------------------------

def sha256_file(p: Path, max_bytes: int = 2_000_000) -> str:
    """Hash file content (cap size for speed)."""
    h = hashlib.sha256()
    try:
        with p.open("rb") as f:
            read = 0
            chunk = f.read(65536)
            while chunk:
                h.update(chunk)
                read += len(chunk)
                if read > max_bytes:
                    break
                chunk = f.read(65536)
        return h.hexdigest()
    except Exception:
        return ""

def language_for(p: Path) -> str:
    ext = p.suffix
    if ext in LANG_BY_EXT:
        return LANG_BY_EXT[ext]
    if p.name == "Dockerfile":
        return "dockerfile"
    return ext.lstrip(".").lower()

def classify(path_str: str) -> Tuple[str, str, str]:
    """Return (layer, subsystem, role)."""
    for pat, layer, sub, role in RULES:
        if re.search(pat, path_str, flags=re.IGNORECASE):
            return layer, sub, role
    return "UNCLASSIFIED", "", ""

def count_lines(p: Path) -> Optional[int]:
    try:
        with p.open("r", encoding="utf-8", errors="ignore") as f:
            return sum(1 for _ in f)
    except Exception:
        return None

def should_skip(p: Path, root: Path) -> bool:
    rel_parts = p.relative_to(root).parts
    for part in rel_parts:
        if part in EXCLUDE_DIRS:
            return True
    return False

# -----------------------------
# Main
# -----------------------------

def build_map(root: Path) -> list[dict]:
    rows = []
    now = int(time.time())
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if should_skip(p, root):
            continue
        rel = p.relative_to(root).as_posix()

        # Ensure output CSV exists even if diagrams folder missing
        if rel.endswith("__auto-classified_.csv"):
            # avoid self-inclusion
            continue

        size = p.stat().st_size
        mtime = int(p.stat().st_mtime)
        lang = language_for(p)
        layer, subsystem, role = classify(rel)
        lines = count_lines(p) if lang in {"python","javascript","typescript","turtle","yaml","json","markdown","bash","dockerfile"} else None
        digest = sha256_file(p)

        rows.append({
            "path": rel,
            "name": p.name,
            "ext": p.suffix.lower() or p.name,   # Dockerfile has no suffix
            "layer": layer,
            "subsystem": subsystem,
            "role": role,
            "language": lang,
            "bytes": size,
            "lines": lines if lines is not None else "",
            "sha256": digest[:12],
            "modified_epoch": mtime,
            "scanned_epoch": now,
        })
    # deterministic order
    rows.sort(key=lambda r: (r["layer"], r["subsystem"], r["path"]))
    return rows

def write_csv(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "path","name","ext","layer","subsystem","role","language",
        "bytes","lines","sha256","modified_epoch","scanned_epoch"
    ]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=str, default=".", help="Repo root")
    ap.add_argument("--out", type=str, default=str(DEFAULT_OUTPUT), help="Output CSV path")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out = (root / args.out).resolve()
    rows = build_map(root)
    write_csv(rows, out)
    print(f"[OK] Wrote {out} ({len(rows)} entries)")

if __name__ == "__main__":
    sys.exit(main())
