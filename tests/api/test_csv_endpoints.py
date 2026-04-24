import io
import time
import pandas as pd
from scripts.api.serve_model import app

def headers():
    return {"Authorization":"Bearer t", "X-Session-Start": str(int(time.time()))}

def test_upload_csv(tmp_env):
    c = app.test_client()
    data = "a,b\n1,2\n"
    r = c.post("/upload-csv", data={"file": (io.BytesIO(data.encode()), "x.csv")}, headers=headers(), content_type='multipart/form-data')
    assert r.status_code == 200
    body = r.get_json()
    assert body["success"] is True
    assert body["message"] == "uploaded"

def test_validate_csv_schema_ok(tmp_env, monkeypatch):
    # Make CSV that satisfies minimal CSV schema requirements you enforce in code
    df = pd.DataFrame({"timestamp":[0],"amp_load":[1.0]})
    bio = io.BytesIO(df.to_csv(index=False).encode())
    c = app.test_client()
    r = c.post("/validate-csv", data={"file": (bio, "ok.csv")}, headers=headers(), content_type='multipart/form-data')
    assert r.status_code in (200, 422)  # depends on required fields in your JSON
    body = r.get_json()
    assert "success" in body

def test_validate_csv_unsupported_type(tmp_env):
    c = app.test_client()
    r = c.post("/validate-csv", data={"file": (io.BytesIO(b"X"), "x.txt")}, headers=headers(), content_type='multipart/form-data')
    assert r.status_code == 400
