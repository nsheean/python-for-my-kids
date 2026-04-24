```markdown
# BIMv3 Infrastructure & Operations Deployment Guide – v1.3.6

**Scope:** Production deployment of BIMv3 using containerization, orchestration, assurance gates, and runtime security.  
**Audience:** DevOps engineers and system operators.  
**Status:** Authoritative for v1.3.6. Updates tracked in `CHANGELOG.md`.

---

## Core Principles

- **Ontology-first contracts**: Ingress validated via RDF/OWL, SHACL, and JSON Schema.  
- **Controlled boundary**: Gateway, AuthZ, Session, Validator modules enforce secure ingress.  
- **Assurance chain**: Ontology Gate → Assurance → PrintGate → Audit are runtime invariants.  
- **Persistence and reproducibility**: Logs, models, and metrics are versioned and hash-chained.  
- **Edge readiness**: Forecast models support TFLite/ONNX export for ARM/Jetson.

---

## Requirements

- Python 3.11.10  
- TensorFlow 2.15.0 / PyTorch 2.0.1+cpu  
- Docker Engine v24.0+  
- Docker Compose v2.20+  
- NVIDIA Container Toolkit (for GPU)  
- NGINX or Traefik (for HTTPS reverse proxy)

---

## Directory Layout

```

docker/
├── Dockerfile
├── docker-compose.yml
├── run\_docker.sh
├── requirements.txt
└── DEPLOYMENT\_InfraOps.md

config/
├── .env
├── state\_vector\_config.yaml
├── state\_vector\_input\_schema.json
└── predict\_request.schema.json

ontology/
├── qcore/*.ttl
├── constraints/shacl/*.ttl
└── governance/\*.ttl

scripts/
├── api/serve\_model.py
├── api/middleware/auth.py
├── api/middleware/session.py
├── api/middleware/validator.py
├── simulation/\*
├── forecast/\*
├── training/\*
├── rdf/\*
├── assurance/\*
├── egress/\*
├── audit/\*
└── security/clean\_sensitive\_artifacts.py

logs/
├── secure\_error\_log.txt
├── audit\_chain.log
└── rl\_training\_runs/

````

---

## Build and Run

Build signed container image:

```bash
docker build -t bimv3_pipeline -f docker/Dockerfile .
````

Run with mounted volumes:

```bash
docker run -it --rm \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  --env-file .env \
  bimv3_pipeline
```

Detached mode:

```bash
bash docker/run_docker.sh --detach
```

---

## Environment Variables

`.env` file:

```env
MODEL_PATH=data/Simulated_IoT_historical/DeepQ/models/trained_forecast_model
UPLOAD_FOLDER=data/Simulated_IoT_historical/UploadedCSVs
API_PORT=8501
ASSURANCE_POLICY=ontology/gates/policy.ttl
```

---

## Runtime Services

* **Ingress**

  * `scripts/api/serve_model.py` served with Gunicorn
  * Middleware: `auth.py`, `session.py`, `validator.py`

* **Core**

  * Simulation (`scripts/simulation/`)
  * Forecasting/Training (`scripts/forecast/`, `scripts/training/`)
  * RDF store access (`scripts/rdf/`)

* **Egress**

  * Ontology Gate and Assurance (`scripts/assurance/`)
  * PrintGate and signing (`scripts/egress/`)
  * Forward-secure audit chain (`scripts/audit/`)
  * Logs persisted in `logs/`

---

## Reverse Proxy

Example NGINX block:

```nginx
server {
    listen 443 ssl;
    server_name bimv3.example.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        limit_req zone=api burst=10 nodelay;
    }
}
```

---

## GPU Deployment

Update Dockerfile:

```Dockerfile
FROM tensorflow/tensorflow:2.15.0-gpu
```

Run with GPU:

```bash
docker run --gpus all \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  bimv3_pipeline
```

---

## CI/CD and Integrity

* `Makefile` defines reproducible targets (`simulate`, `preprocess`, `forecast`, `train-rl`, etc.)
* Images must be signed before deployment
* Logs and models hash-verified, audit chain updated on each run
* CI/CD planned via GitHub Actions with schema validation and smoke tests

---

## Edge and Federated Ops

* Export `.keras` → TFLite for ARM/Jetson deployment
* `data_update_monitor.py` triggers selective retraining on drift
* `live_simulate_sensors.py` regenerates panel data during feedback loops
* Federated averaging to be integrated in v1.4

---

## Operations Checklist

* [ ] Containers running (`docker ps`)
* [ ] Logs present in `logs/`
* [ ] Models in `data/Simulated_IoT_historical/DeepQ/`
* [ ] Reverse proxy active with HTTPS
* [ ] Audit chain updated and hash-verifiable
* [ ] Security cleanup run (`clean_sensitive_artifacts.py`)

---

**End of `DEVELOPMENT_InfraOps.md`**

```
```
