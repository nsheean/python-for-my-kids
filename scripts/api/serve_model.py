#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
BIMv3 API – Ontology-First Boundary with Governed Egress
File: scripts/api/serve_model.py

Ingress:  Gateway → AuthZ → Session TTL → Validator
Contracts: JSON Schema (predict payload), CSV schema check at boundary
Handlers:  /predict, /validate-csv, /upload-csv, /model-metrics, /run-training
Egress:    OntologyGate (allowlist) → Assurance (SLO tags) → PrintGate → Audit (content-free hash chain)

Responses are minimal and deterministic. No prompts, embeddings, or logits leak.
"""

from __future__ import annotations

import json
import os
import time
import uuid
import hashlib
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from flask import Flask, jsonify, request, Response, g
from werkzeug.utils import secure_filename

# Optional dependencies
try:
    import tensorflow as tf  # type: ignore
except Exception:  # pragma: no cover
    tf = None

try:
    from jsonschema import validate as jsonschema_validate  # type: ignore
except Exception:  # pragma: no cover
    jsonschema_validate = None

# --------------------------------------------------------------------------------------
# Version
# --------------------------------------------------------------------------------------
VERSION_FILE = Path(__file__).resolve().parents[2] / "VERSION.txt"
try:
    __version__ = VERSION_FILE.read_text(encoding="utf-8").strip()
except Exception:
    __version__ = "0.0.0"

# --------------------------------------------------------------------------------------
# Configuration (env)
# --------------------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOGS_FOLDER = PROJECT_ROOT / "logs"
UPLOAD_FOLDER = Path(
    os.getenv(
        "UPLOAD_FOLDER",
        PROJECT_ROOT / "data" / "Simulated_IoT_historical" / "UploadedCSVs",
    )
)
ALLOWED_EXTENSIONS = {"csv"}

MODEL_PATH = os.getenv("MODEL_PATH", "")
MODEL_NAME = os.getenv("MODEL_NAME", "forecast_lstm")
MODEL_VERSION = os.getenv("MODEL_VERSION", __version__)
DQN_OUTPUT_FOLDER = os.getenv(
    "DQN_OUTPUT_FOLDER",
    str(PROJECT_ROOT / "data" / "Simulated_IoT_historical" / "DeepQ"),
)

API_PORT = int(os.getenv("API_PORT", "8501"))
DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"
USE_GPU = os.getenv("USE_GPU", "false").lower() == "true"

# Boundary policy
AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "true").lower() == "true"
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "30"))
MAX_INPUT_ROWS = int(os.getenv("MAX_INPUT_ROWS", "8192"))
MAX_INPUT_BYTES = int(os.getenv("MAX_INPUT_BYTES", str(2 * 1024 * 1024)))  # 2 MiB

# Contract paths
PREDICT_SCHEMA_PATH = Path(
    os.getenv("PREDICT_SCHEMA_PATH", PROJECT_ROOT / "config" / "predict_input_schema.json")
)
CSV_SCHEMA_PATH = Path(
    os.getenv("CSV_SCHEMA_PATH", PROJECT_ROOT / "config" / "state_vector_input_schema.json")
)

# Egress policy
ONT_ALLOW_ENDPOINTS = set(
    (os.getenv("ONT_ALLOW_ENDPOINTS", "predict,validate-csv,upload-csv,model-metrics,run-training")).split(",")
)
PRINT_GATE_MODE = os.getenv("PRINT_GATE_MODE", "allowlist")  # allowlist|denyall
ALLOW_RETURN_FIELDS = set(
    (os.getenv("ALLOW_RETURN_FIELDS", "predictions,model_name,timestamp,mse,mae,r2,reward,message,success")).split(",")
)
ASSURANCE_SLO_MS = int(os.getenv("ASSURANCE_SLO_MS", "500"))

# Data and registry
TRAINING_RESULTS_PATH = PROJECT_ROOT / "data" / "Simulated_IoT_historical" / "DeepQ" / "training_results.csv"
MODEL_REGISTRY_PATH = PROJECT_ROOT / "data" / "Simulated_IoT_historical" / "DeepQ" / "models" / "model_registry.csv"

# Logs
SUMMARY_LOG = LOGS_FOLDER / "pipeline_run_summary.csv"
AUDIT_CHAIN_LOG = LOGS_FOLDER / "audit_chain.log"
LAST_HASH_FILE = LOGS_FOLDER / "audit_chain_last.hash"

# Create dirs
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
LOGS_FOLDER.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------------------
# App
# --------------------------------------------------------------------------------------
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_INPUT_BYTES  # hard cap at Flask level

# --------------------------------------------------------------------------------------
# Logging and audit
# --------------------------------------------------------------------------------------
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _log_event(stage: str, status: str, notes: str = "") -> None:
    try:
        row = {"timestamp": _now_iso(), "stage": stage, "status": status, "notes": notes}
        if SUMMARY_LOG.exists():
            df = pd.read_csv(SUMMARY_LOG)
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        else:
            df = pd.DataFrame([row])
        df.to_csv(SUMMARY_LOG, index=False)
    except Exception:
        pass  # do not fail the request on logging issues

def _audit_chain_write(entry: Dict[str, Any]) -> None:
    try:
        prev_hash = LAST_HASH_FILE.read_text(encoding="utf-8").strip() if LAST_HASH_FILE.exists() else ""
        payload = f"{entry.get('time')}|{entry.get('req_id')}|{entry.get('endpoint')}|{entry.get('tenant')}|{entry.get('status')}|{prev_hash}"
        h = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        with AUDIT_CHAIN_LOG.open("a", encoding="utf-8") as f:
            f.write(f"{payload}|{h}\n")
        LAST_HASH_FILE.write_text(h, encoding="utf-8")
    except Exception:
        pass

# --------------------------------------------------------------------------------------
# Ingress guards (Gateway/AuthZ → Session TTL → Size → OntologyGate)
# --------------------------------------------------------------------------------------
def _require_auth() -> None:
    if not AUTH_REQUIRED:
        return
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        _log_event("AuthZ", "Denied", "Missing or invalid Authorization header")
        raise PermissionError("unauthorized")

def _require_session_ttl() -> None:
    val = request.headers.get("X-Session-Start")
    if not val:
        _log_event("Session", "Denied", "Missing X-Session-Start")
        raise TimeoutError("session_expired")
    try:
        start = int(val)
    except ValueError:
        _log_event("Session", "Denied", "Invalid X-Session-Start")
        raise TimeoutError("session_expired")
    if (int(time.time()) - start) > SESSION_TTL_SECONDS:
        _log_event("Session", "Denied", "TTL exceeded")
        raise TimeoutError("session_expired")

def _limit_payload() -> None:
    length = request.content_length or 0
    if length > MAX_INPUT_BYTES:
        _log_event("Validator", "Denied", f"Payload too large: {length} bytes")
        raise ValueError("payload_too_large")

def _endpoint_allowed(endpoint_name: str) -> None:
    if endpoint_name not in ONT_ALLOW_ENDPOINTS:
        _log_event("OntologyGate", "Denied", f"Endpoint '{endpoint_name}' not allowed")
        raise PermissionError("endpoint_not_allowed")

def boundary_guard(handler_name: str):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            g.req_id = request.headers.get("X-Request-Id", str(uuid.uuid4()))
            g.tenant = request.headers.get("X-Tenant", "unknown")
            g.start_ts = time.perf_counter()
            try:
                _endpoint_allowed(handler_name)
                _require_auth()
                _require_session_ttl()
                _limit_payload()
            except PermissionError:
                _audit_chain_write(
                    {"time": _now_iso(), "req_id": g.req_id, "endpoint": handler_name, "tenant": g.tenant, "status": "403"}
                )
                return jsonify({"error": "forbidden"}), 403
            except TimeoutError:
                _audit_chain_write(
                    {"time": _now_iso(), "req_id": g.req_id, "endpoint": handler_name, "tenant": g.tenant, "status": "440"}
                )
                return jsonify({"error": "session_expired"}), 440
            except ValueError:
                _audit_chain_write(
                    {"time": _now_iso(), "req_id": g.req_id, "endpoint": handler_name, "tenant": g.tenant, "status": "413"}
                )
                return jsonify({"error": "payload_too_large"}), 413
            return fn(*args, **kwargs)
        return wrapped
    return deco

# --------------------------------------------------------------------------------------
# Contract helpers
# --------------------------------------------------------------------------------------
def _load_json(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}

def _validate_predict_payload(payload: Dict[str, Any]) -> List[str]:
    if jsonschema_validate is None:
        return []
    schema = _load_json(PREDICT_SCHEMA_PATH)
    if not schema:
        return []
    try:
        jsonschema_validate(instance=payload, schema=schema)
        return []
    except Exception as e:  # pragma: no cover
        return [str(e)]

def _csv_schema_check(df: pd.DataFrame) -> Dict[str, Any]:
    schema = _load_json(CSV_SCHEMA_PATH)
    missing, mismatches = [], []
    required = schema.get("required", [])
    props = schema.get("properties", {})
    for field in required:
        if field not in df.columns:
            missing.append(field)
            continue
        expected = props.get(field, {}).get("type")
        if expected == "number" and not pd.api.types.is_numeric_dtype(df[field]):
            mismatches.append(f"{field} should be numeric")
        elif expected == "boolean" and not pd.api.types.is_bool_dtype(df[field]):
            mismatches.append(f"{field} should be boolean")
        elif expected == "string" and not pd.api.types.is_string_dtype(df[field]):
            mismatches.append(f"{field} should be string")
        elif expected == "integer" and not pd.api.types.is_integer_dtype(df[field]):
            mismatches.append(f"{field} should be integer")
    return {"missing": missing, "mismatches": mismatches}

# --------------------------------------------------------------------------------------
# Model load (lazy)
# --------------------------------------------------------------------------------------
_model: Optional[Any] = None
_model_error: Optional[str] = None

def _ensure_model() -> None:
    global _model, _model_error
    if _model is not None:
        return
    if tf is None:
        _model_error = "tensorflow_unavailable"
        return
    if not MODEL_PATH:
        _model_error = "model_path_missing"
        return
    try:
        _model = tf.keras.models.load_model(MODEL_PATH)
    except Exception as e:  # pragma: no cover
        _model_error = f"model_load_failed: {e}"

# --------------------------------------------------------------------------------------
# Egress (Assurance → PrintGate → Audit)
# --------------------------------------------------------------------------------------
def _assure_and_emit(payload: Dict[str, Any], handler_name: str, status_code: int = 200) -> Response:
    elapsed_ms = int((time.perf_counter() - getattr(g, "start_ts", time.perf_counter())) * 1000)
    payload["_meta"] = {
        "req_id": getattr(g, "req_id", ""),
        "elapsed_ms": elapsed_ms,
        "slo_ms": ASSURANCE_SLO_MS,
        "slo_breached": elapsed_ms > ASSURANCE_SLO_MS,
        "model": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "server_version": __version__,
    }

    if PRINT_GATE_MODE == "denyall":
        safe = {k: v for k, v in payload.items() if k in {"_meta", "message", "success"}}
    else:
        safe = {k: v for k, v in payload.items() if k in ALLOW_RETURN_FIELDS or k == "_meta"}

    _audit_chain_write({
        "time": _now_iso(),
        "req_id": getattr(g, "req_id", ""),
        "endpoint": handler_name,
        "tenant": getattr(g, "tenant", "unknown"),
        "status": str(status_code),
    })
    return jsonify(safe), status_code

# --------------------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------------------
@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "BIMv3 API boundary is live", "version": __version__})

@app.route("/health", methods=["GET"])
def health():
    _ensure_model()
    ok = (_model is not None) and (_model_error is None)
    return jsonify({"ok": ok, "model_loaded": ok, "model_error": _model_error})

@app.route("/version", methods=["GET"])
def version():
    return jsonify({"server": __version__, "model": MODEL_VERSION, "name": MODEL_NAME})

@app.route("/predict", methods=["POST"])
@boundary_guard("predict")
def predict():
    _ensure_model()
    if _model is None:
        return _assure_and_emit({"success": False, "message": f"model_unavailable: {_model_error}"}, "predict", 503)

    try:
        payload = request.get_json(force=True, silent=False)
        if not isinstance(payload, dict):
            return _assure_and_emit({"success": False, "message": "invalid_payload"}, "predict", 400)

        errs = _validate_predict_payload(payload)
        if errs:
            return _assure_and_emit({"success": False, "message": "schema_validation_failed"}, "predict", 422)

        inputs = payload.get("inputs")
        if inputs is None:
            return _assure_and_emit({"success": False, "message": "missing_inputs"}, "predict", 400)

        arr = np.asarray(inputs)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        if arr.shape[0] > MAX_INPUT_ROWS:
            return _assure_and_emit({"success": False, "message": "too_many_rows"}, "predict", 413)

        preds = _model.predict(arr).tolist()  # type: ignore[attr-defined]
        return _assure_and_emit({"success": True, "predictions": preds}, "predict", 200)

    except Exception:
        _log_event("predict", "Failed", "Unhandled exception")
        return _assure_and_emit({"success": False, "message": "internal_error"}, "predict", 500)

@app.route("/upload-csv", methods=["POST"])
@boundary_guard("upload-csv")
def upload_csv():
    file = request.files.get("file")
    if not file or not file.filename:
        return _assure_and_emit({"success": False, "message": "no_file"}, "upload-csv", 400)
    if "." not in file.filename or file.filename.rsplit(".", 1)[1].lower() not in ALLOWED_EXTENSIONS:
        return _assure_and_emit({"success": False, "message": "unsupported_type"}, "upload-csv", 400)
    try:
        filename = secure_filename(file.filename)
        save_path = UPLOAD_FOLDER / filename
        file.save(str(save_path))
        _log_event("CSV Upload", "Success", filename)
        return _assure_and_emit({"success": True, "message": "uploaded"}, "upload-csv", 200)
    except Exception:
        _log_event("CSV Upload", "Failed", "exception")
        return _assure_and_emit({"success": False, "message": "internal_error"}, "upload-csv", 500)

@app.route("/validate-csv", methods=["POST"])
@boundary_guard("validate-csv")
def validate_csv():
    file = request.files.get("file")
    if not file or not file.filename:
        return _assure_and_emit({"success": False, "message": "no_file"}, "validate-csv", 400)
    if "." not in file.filename or file.filename.rsplit(".", 1)[1].lower() not in ALLOWED_EXTENSIONS:
        return _assure_and_emit({"success": False, "message": "unsupported_type"}, "validate-csv", 400)

    try:
        df = pd.read_csv(file)
        check = _csv_schema_check(df)
        if not check["missing"] and not check["mismatches"]:
            return _assure_and_emit({"success": True, "message": "schema_ok"}, "validate-csv", 200)
        return _assure_and_emit(
            {
                "success": False,
                "message": "schema_invalid",
                "missing": check["missing"],
                "mismatches": check["mismatches"],
            },
            "validate-csv",
            422,
        )
    except Exception:
        return _assure_and_emit({"success": False, "message": "internal_error"}, "validate-csv", 500)

@app.route("/model-metrics", methods=["GET"])
@boundary_guard("model-metrics")
def model_metrics():
    try:
        latest: Dict[str, Any] = {}
        if TRAINING_RESULTS_PATH.exists():
            df = pd.read_csv(TRAINING_RESULTS_PATH)
            if not df.empty:
                latest = df.iloc[-1].to_dict()

        model_name, model_timestamp = "Unknown", ""
        if MODEL_REGISTRY_PATH.exists():
            reg = pd.read_csv(MODEL_REGISTRY_PATH)
            if not reg.empty:
                model_name = reg.iloc[-1].get("model_name", "Unknown")
                model_timestamp = reg.iloc[-1].get("timestamp", "")

        return _assure_and_emit(
            {
                "success": True,
                "model_name": model_name,
                "timestamp": model_timestamp,
                "mse": latest.get("MSE", "N/A"),
                "mae": latest.get("MAE", "N/A"),
                "r2": latest.get("R2", "N/A"),
                "reward": latest.get("Final Reward", "N/A"),
            },
            "model-metrics",
            200,
        )
    except Exception:
        return _assure_and_emit({"success": False, "message": "internal_error"}, "model-metrics", 500)

@app.route("/run-training", methods=["POST"])
@boundary_guard("run-training")
def run_training():
    try:
        from scripts.modeling.reinforcement_learning.train_pipeline_orchestrator import run_pipeline  # type: ignore
        run_pipeline()
        _log_event("Training Trigger", "Success", "manual_api")
        return _assure_and_emit({"success": True, "message": "training_started"}, "run-training", 200)
    except Exception:
        _log_event("Training Trigger", "Failed", "exception")
        return _assure_and_emit({"success": False, "message": "internal_error"}, "run-training", 500)

# --------------------------------------------------------------------------------------
# Entry
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=API_PORT, debug=DEBUG_MODE)
