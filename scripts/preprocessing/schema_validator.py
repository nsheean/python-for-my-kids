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
Title: Schema Validation Utility (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/preprocessing/schema_validator.py

Description:
    Validates Enhanced Sensor CSVs and State Vectors for structural correctness.
    Supports individual and batch file validation via CLI.

Usage:
    python schema_validator.py --input path/to/file.csv
    python schema_validator.py --batch data/state_vectors/
===============================================================================
""".format(version=__version__)

import os
import json
import pandas as pd
from pathlib import Path
from jsonschema import validate, ValidationError
from config.env_config import STATE_VECTOR_FOLDER, DQN_OUTPUT_FOLDER
from scripts.modeling.utils.logger import setup_logger, log, log_error, flush_logger

logger = setup_logger("schema_validator")

# ---------------------------------------------------------------------
# 1. Normalize common binary/text relay values
# ---------------------------------------------------------------------
def normalize_relay_status(val) -> str:
    if pd.isnull(val) or val == "":
        return "OFF"
    val_str = str(val).strip().lower()
    if val_str in {"1", "1.0", "true", "on"}:
        return "ON"
    if val_str in {"0", "0.0", "false", "off"}:
        return "OFF"
    return val_str.upper()

# ---------------------------------------------------------------------
# 2. Load Expected JSON Schema
# ---------------------------------------------------------------------
def load_schema(path, key=None):
    try:
        with open(path, "r") as f:
            full_schema = json.load(f)
        return full_schema[key] if key else full_schema
    except Exception as e:
        log_error(f"[SCHEMA LOAD ERROR] Failed to read or parse schema: {e}")
        raise

# ---------------------------------------------------------------------
# 3. Validate One CSV File Against Schema
# ---------------------------------------------------------------------
def schema_validator(csv_path, schema):
    result = {"valid": True, "missing_fields": [], "type_mismatches": []}
    try:
        df = pd.read_csv(csv_path, low_memory=False)
        if df.empty:
            raise ValueError("CSV is empty.")

        # Extract schema fields for filtering
        schema_fields = set(schema.get("properties", {}).keys())
        # Dynamically determine type expectations
        schema_types = {
            field: props.get("type")
            for field, props in schema.get("properties", {}).items()
        }

        # Pull one record and coerce as needed
        sample_record = df.iloc[0].to_dict()
        coerced_record = {}

        for key, val in sample_record.items():
            if key not in schema_fields:
                continue  # Skip unknown fields

            expected_type = schema_types.get(key)
            if expected_type == "string":
                if key == "relay_status":
                    coerced_record[key] = normalize_relay_status(val)
                else:
                    coerced_record[key] = "" if pd.isnull(val) else str(val).strip()

            elif expected_type == "boolean":
                if isinstance(val, str):
                    val_str = val.lower().strip()
                    coerced_record[key] = val_str in {"1", "true", "on"}
                else:
                    coerced_record[key] = bool(val)

            elif expected_type == "number":
                try:
                    coerced_record[key] = float(val)
                except Exception:
                    coerced_record[key] = None

            elif expected_type == "integer":
                try:
                    coerced_record[key] = int(float(val))
                except Exception:
                    coerced_record[key] = None

            else:
                coerced_record[key] = val  # fallback

        # Perform validation
        validate(instance=coerced_record, schema=schema)
        return result

    except ValidationError as ve:
        result["valid"] = False
        result["type_mismatches"].append(ve.message)
        log_error(f"[VALIDATION ERROR] Field path: {' -> '.join(str(p) for p in ve.absolute_path)}")
    except Exception as e:
        result["valid"] = False
        result["missing_fields"].append(str(e))

    return result

# ---------------------------------------------------------------------
# 4. CLI Entrypoint
# ---------------------------------------------------------------------
if __name__ == "__main__":
    try:
        import argparse

        parser = argparse.ArgumentParser(description="BIMv3 Input Schema Validator")
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--input", type=str, help="Path to single input CSV file")
        group.add_argument("--batch", nargs='?', const=str(DQN_OUTPUT_FOLDER), help="Optional: path to directory of CSVs. Defaults to DQN_OUTPUT_FOLDER if used without value.")
        parser.add_argument("--schema-path", type=str, default=None, help="Optional override path for JSON schema file")
        parser.add_argument("--schema-key", type=str, default=None, help="Optional schema key if using a combined JSON schema file")

        args = parser.parse_args()

        PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        default_schema = (
            os.path.join(PROJECT_ROOT, "config", "bimv3_schema.json")
            if args.schema_key else
            os.path.join(PROJECT_ROOT, "config", "state_vector_input_schema.json")
        )
        schema_path = args.schema_path or default_schema
        schema = load_schema(schema_path, key=args.schema_key)

        if args.input:
            result = schema_validator(args.input, schema)
            if result["valid"]:
                log(f"[VALID] {args.input}")
            else:
                log_error(f"[INVALID] {args.input}")
                log_error(f"  Missing fields: {result['missing_fields']}")
                log_error(f"  Type mismatches: {result['type_mismatches']}")

        elif args.batch is not None:
            batch_dir = Path(args.batch or DQN_OUTPUT_FOLDER).resolve()
            if not batch_dir.exists() or not batch_dir.is_dir():
                log_error(f"[BATCH] Directory does not exist: {batch_dir}")
            else:
                csv_files = sorted(batch_dir.glob("*.csv"))
                if not csv_files:
                    log_error(f"[BATCH] No CSV files found in: {batch_dir}")
                for csv_file in csv_files:
                    log(f"[BATCH] Validating: {csv_file}")
                    result = schema_validator(csv_file, schema)
                    if result["valid"]:
                        log(f"[VALID] {csv_file}")
                    else:
                        log_error(f"[INVALID] {csv_file}")
                        log_error(f"  Missing fields: {result['missing_fields']}")
                        log_error(f"  Type mismatches: {result['type_mismatches']}")
        
    except Exception as e:
        log_error(f"[CLI ERROR] {e}")
    finally:
        flush_logger()
