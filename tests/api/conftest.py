import os
import json
import tempfile
import shutil
import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("AUTH_REQUIRED", "true")
os.environ.setdefault("SESSION_TTL_SECONDS", "30")
os.environ.setdefault("MAX_INPUT_BYTES", str(2 * 1024 * 1024))
os.environ.setdefault("MAX_INPUT_ROWS", "8192")
os.environ.setdefault("ONT_ALLOW_ENDPOINTS", "predict,validate-csv,upload-csv,model-metrics,run-training")
os.environ.setdefault("PRINT_GATE_MODE", "allowlist")
os.environ.setdefault("ALLOW_RETURN_FIELDS", "predictions,success,message,_meta,model_name,timestamp,mse,mae,r2,reward")
os.environ.setdefault("API_PORT", "8501")
os.environ.setdefault("MODEL_NAME", "forecast_lstm")
os.environ.setdefault("MODEL_VERSION", "test-1.0.0")
os.environ.setdefault("USE_GPU", "false")
os.environ.setdefault("DEBUG_MODE", "false")

# Predict JSON Schema (simple, not CSV schema)
PREDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "inputs": {
            "type": "array",
            "items": {"type": "array", "items": {"type": "number"}}
        }
    },
    "required": ["inputs"]
}

@pytest.fixture(scope="session")
def tmp_env(tmp_path_factory, monkeypatch):
    root = tmp_path_factory.mktemp("bimv3")
    logs = root / "logs"; logs.mkdir()
    uploads = root / "data" / "Simulated_IoT_historical" / "UploadedCSVs"; uploads.mkdir(parents=True)
    deepq = root / "data" / "Simulated_IoT_historical" / "DeepQ"; deepq.mkdir(parents=True)
    models_dir = deepq / "models"; models_dir.mkdir(parents=True)

    # Predict schema file
    cfg_dir = root / "config"; cfg_dir.mkdir()
    predict_schema_path = cfg_dir / "predict_input_schema.json"
    predict_schema_path.write_text(json.dumps(PREDICT_SCHEMA), encoding="utf-8")
    monkeypatch.setenv("PREDICT_SCHEMA_PATH", str(predict_schema_path))

    # Minimal model registry and training results
    (deepq / "training_results.csv").write_text("MSE,MAE,R2,Final Reward\n1.0,0.5,0.9,100\n", encoding="utf-8")
    (models_dir / "model_registry.csv").write_text("model_name,timestamp\nforecast_lstm,2025-08-01T00:00:00Z\n", encoding="utf-8")

    # Fake TF model path (we’ll monkeypatch TF load/predict)
    model_path = root / "models" / "forecast_lstm.keras"; model_path.parent.mkdir(parents=True)
    model_path.write_bytes(b"placeholder")
    monkeypatch.setenv("MODEL_PATH", str(model_path))

    # Point app to temp folders
    monkeypatch.chdir(root)
    monkeypatch.setenv("UPLOAD_FOLDER", str(uploads))
    return {"root": root, "logs": logs, "uploads": uploads, "deepq": deepq, "cfg": cfg_dir}

@pytest.fixture(autouse=True)
def patch_tf(monkeypatch):
    class _FakeModel:
        def predict(self, arr):
            # deterministic shape: sum per row
            return np.sum(arr, axis=1, keepdims=True)

    class _FakeTF:
        class keras:
            class models:
                @staticmethod
                def load_model(path):
                    return _FakeModel()

    monkeypatch.setitem(__import__("sys").modules, "tensorflow", _FakeTF())
    return
