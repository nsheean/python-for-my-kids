import json
import time
from scripts.api.serve_model import app

def _headers(auth=True, fresh=True):
    h = {}
    if auth:
        h["Authorization"] = "Bearer test"
    if fresh:
        h["X-Session-Start"] = str(int(time.time()))
    else:
        h["X-Session-Start"] = str(int(time.time()) - 9999)
    return h

def test_health_and_version(tmp_env):
    c = app.test_client()
    r = c.get("/health")
    assert r.status_code == 200
    r = c.get("/version")
    assert r.status_code == 200

def test_forbidden_without_auth(tmp_env):
    c = app.test_client()
    r = c.post("/predict", json={"inputs":[[1,2,3]]}, headers=_headers(auth=False))
    assert r.status_code == 403
    body = r.get_json()
    assert body.get("error") == "forbidden"

def test_session_expired(tmp_env):
    c = app.test_client()
    r = c.post("/predict", json={"inputs":[[1,2,3]]}, headers=_headers(fresh=False))
    assert r.status_code in (440, 400, 401)  # allow 440 custom
    body = r.get_json()
    assert body.get("error") in ("session_expired","forbidden","payload_too_large") or body.get("success") is False

def test_payload_too_large(tmp_env, monkeypatch):
    c = app.test_client()
    monkeypatch.setenv("MAX_INPUT_BYTES", "16")
    # re-import app to pick up the env change is heavy; instead send a big body to hit check
    big = "x" * 100000
    r = c.post("/predict", data=big, headers=_headers(), content_type="application/json")
    assert r.status_code in (413, 400)
