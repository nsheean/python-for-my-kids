#!/usr/bin/env python
# -*- coding: utf-8 -*-

# === Load Version Dynamically ===
from pathlib import Path

VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION.txt"
try:
    __version__ = VERSION_FILE.read_text(encoding="utf-8").strip()
except FileNotFoundError:
    __version__ = "0.0.0"  # fallback if missing


"""
===============================================================================
Title: QCI Ontology Validator (v{version})
Author: Nathanael Sheean
Date: 09 August 2025
Location: scripts/validate_qci.py

Description:
    Validates the QCI ontology stack against SHACL profiles with RDFS inference.

    Behavior:
    1) Loads ontology/qci.ttl (root) and all module TTLs under ontology/*/*.ttl.
    2) Loads global and module SHACL shapes from ontology/constraints/shacl/*.ttl.
    3) Optionally asserts that qci.ttl uses hosted import IRIs
       (http://ontology.qci.global/ontology/<module>/<module>.ttl) that match
       the on-disk folder layout (--strict).
    4) Runs pySHACL; prints a human-readable report; exits non-zero on failure.

    Example:
        pip install rdflib pyshacl
        python scripts/validate_qci.py --strict --report ontology/constraints/validation_report.txt

    Notes:
    - No network fetches are performed. All TTLs are parsed from the repo.
    - Hosted IRIs are recommended in qci.ttl; use an XML catalog at runtime
      for offline resolution in external tools.
===============================================================================
""".format(version=__version__)

import argparse
import sys
from typing import List, Set
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import OWL
from pyshacl import validate


# ------------------------------------------------------------------------------#
# Repository Layout
# ------------------------------------------------------------------------------#
REPO_ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY_DIR = REPO_ROOT / "ontology"
ROOT_FILE = ONTOLOGY_DIR / "qci.ttl"
SHACL_DIR = ONTOLOGY_DIR / "constraints" / "shacl"

# Canonical host prefix for imports
HOST_PREFIX = "http://ontology.qci.global/ontology/"

# Explicit module list for determinism and clear error messages
MODULES = [
    "qcore",
    "infrastructure",
    "mobility",
    "cognition",
    "simulation",
    "governance",
    "ethics",
    "conceptual",
    "social",
    "quantum",
    "federation",
    "speculative",
]


# ------------------------------------------------------------------------------#
# Helpers
# ------------------------------------------------------------------------------#
def discover_module_ttls() -> List[Path]:
    ttls: List[Path] = []
    for mod in MODULES:
        p = ONTOLOGY_DIR / mod / f"{mod}.ttl"
        if not p.exists():
            raise FileNotFoundError(f"Missing module file: {p}")
        ttls.append(p)
    return ttls


def discover_shape_ttls() -> List[Path]:
    if not SHACL_DIR.exists():
        return []
    # Load qci-profile.ttl first if present, then the rest alphabetically
    ttls = sorted(SHACL_DIR.glob("*.ttl"), key=lambda p: (p.name != "qci-profile.ttl", p.name))
    return ttls


def build_hosted_import_iri(local_module_path: Path) -> str:
    """
    For ontology/<module>/<module>.ttl → http://ontology.qci.global/ontology/<module>/<module>.ttl
    """
    parts = local_module_path.parts
    try:
        idx = parts.index("ontology")
        module = parts[idx + 1]
        filename = parts[idx + 2]
    except (ValueError, IndexError):
        raise ValueError(f"Unexpected module path layout: {local_module_path}")
    return f"{HOST_PREFIX}{module}/{filename}"


def extract_imports_from_root(root_file: Path) -> Set[str]:
    g = Graph()
    g.parse(root_file, format="turtle")
    imports: Set[str] = set()
    for _, _, o in g.triples((None, OWL.imports, None)):
        if isinstance(o, URIRef):
            imports.add(str(o))
    return imports


# ------------------------------------------------------------------------------#
# Core Validation
# ------------------------------------------------------------------------------#
def run_validation(strict: bool, report_path: Path | None) -> int:
    if not ROOT_FILE.exists():
        print(f"[ERROR] Root ontology not found: {ROOT_FILE}", file=sys.stderr)
        return 2

    print("[INFO] Building data graph …")
    data_graph = Graph()
    data_graph.parse(ROOT_FILE, format="turtle")

    module_ttls = discover_module_ttls()
    for ttl in module_ttls:
        data_graph.parse(ttl, format="turtle")

    print(f"[INFO] Triples loaded: {len(data_graph)}")

    # Imports sanity: hosted IRIs must match folder layout
    print("[INFO] Verifying hosted import IRIs declared in qci.ttl …")
    declared = extract_imports_from_root(ROOT_FILE)
    expected = {build_hosted_import_iri(p) for p in module_ttls}

    missing = expected - declared
    extra = declared - expected

    if missing:
        print("[WARN] qci.ttl is missing the following hosted imports:")
        for iri in sorted(missing):
            print(f"       - {iri}")
    if extra:
        print("[WARN] qci.ttl declares unexpected imports:")
        for iri in sorted(extra):
            print(f"       - {iri}")
    if strict and (missing or extra):
        print("[ERROR] Hosted import IRIs mismatch under --strict.", file=sys.stderr)
        return 3

    # Load SHACL shapes
    shape_files = discover_shape_ttls()
    if not shape_files:
        print("[WARN] No SHACL shapes found under:", SHACL_DIR)

    shapes_graph = Graph()
    for shp in shape_files:
        shapes_graph.parse(shp, format="turtle")

    print(f"[INFO] SHACL shapes: {len(shape_files)} file(s), {len(shapes_graph)} triples")

    # Validate
    print("[INFO] Running SHACL validation (RDFS inference) …")
    conforms, report_graph, report_text = validate(
        data_graph=data_graph,
        shacl_graph=shapes_graph if len(shapes_graph) > 0 else None,
        inference="rdfs",
        abort_on_first=False,
        meta_shacl=False,
        advanced=True,
        debug=False,
    )

    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_text, encoding="utf-8")
        print(f"[INFO] Report written to: {report_path}")

    banner = "CONFORMS" if conforms else "NON-CONFORMANT"
    print("\n" + "=" * 72)
    print(f"QCI SHACL VALIDATION: {banner}")
    print("=" * 72 + "\n")
    print(report_text)

    return 0 if conforms else 1


# ------------------------------------------------------------------------------#
# CLI
# ------------------------------------------------------------------------------#
def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate the QCI ontology stack with SHACL.")
    p.add_argument("--strict", action="store_true",
                   help="Fail if qci.ttl owl:imports do not match hosted IRIs inferred from the folder layout.")
    p.add_argument("--report", type=Path, default=None,
                   help="Optional path to write the validation report (TXT).")
    return p.parse_args(argv)


def main(argv: List[str]) -> int:
    try:
        args = parse_args(argv)
        return run_validation(strict=args.strict, report_path=args.report)
    except FileNotFoundError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"[ERROR] Unexpected failure: {e}", file=sys.stderr)
        return 99


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
