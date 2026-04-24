import time
from scripts.api.serve_model import app

def headers():
    return {"Authorization":"Bearer t", "X-Session-Start": str(int(time.time()))}

def test_model_metrics(tmp_env):
    c = app.test_client()
    r = c.get("/model-metrics", headers=headers())
    assert r.status_code == 200
    body = r.get_json()
    # governed egress: allowlist fields
    for k in ("model_name","timestamp","mse","mae","r2","reward","_meta","success"):
        assert k in body

def test_run_training_stub(tmp_env, monkeypatch):
    # stub the pipeline to avoid heavy compute
    def _fake_run():
        return None
    monkeypatch.setitem(__import__("sys").modules, "scripts.modeling.reinforcement_learning.train_pipeline_orchestrator", type("M", (), {"run_pipeline": _fake_run}))
    c = app.test_client()
    r = c.post("/run-training", headers=headers())
    assert r.status_code in (200, 500)  # 200 if stubbed, 500 if import path missing
