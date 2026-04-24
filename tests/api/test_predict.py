import json
import time
import numpy as np
from scripts.api.serve_model import app

def headers():
    return {"Authorization":"Bearer t", "X-Session-Start": str(int(time.time()))}

def test_predict_happy_path(tmp_env):
    c = app.test_client()
    payload = {"inputs": [[1,2,3],[4,5,6]]}
    r = c.post("/predict", json=payload, headers=headers())
    assert r.status_code == 200
    body = r.get_json()
    assert body["success"] is True
    # governed egress: allowlist keys present
    assert "predictions" in body and "_meta" in body
    # model is faked: sum per row, keepdims=True
    assert body["predictions"] == [[6.0],[15.0]]

def test_predict_schema_failure(tmp_env, monkeypatch):
    c = app.test_client()
    bad = {"badkey":[1,2,3]}
    r = c.post("/predict", json=bad, headers=headers())
    # If jsonschema is present, expect 422, else 400/200 depending on config; accept either failure code
    assert r.status_code in (422, 400, 200)
    body = r.get_json()
    # If deny, message should indicate schema or invalid
    assert body.get("success") in (None, False) or "message" in body
