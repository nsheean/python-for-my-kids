# BIMv3 API Architecture Map

This document describes the ontology-first API architecture of BIMv3. 
It is the full contract surface spanning ontology, validation, provenance, leakage windows, signing, and audit.  

## Diagram Legend

In the API diagrams:

- **Dashed line (`-.->`)** = Ontology governs semantics (classes, properties, state transitions).  
- **Thick arrow (`==>`)** = SHACL validates shapes and constraints.  
- **Normal arrow (`-->`)** = JSON Schema validates non-RDF payloads.  

Request path:  
`Gateway → Auth/Policy → Session → Validator → Handler → Core (RDF/Modules)`  

Response path:  
`Handler → Egress Hub → Ontology Gate → Assurance → Print Gate → Audit`

---

## Architecture Structure and Repository Map

| Block | Responsibility | Repo path | Representative files | Interfaces / Contracts | Status |
|-------|----------------|-----------|----------------------|------------------------|--------|
| **ONT** | RDF/OWL semantics, invariants, state transitions | `ontology/` | `llm-core.ttl`, `llm-governance.ttl`, `llm-safety.ttl`, domain TTLs | Classes, properties, state rules | **Authoritative** |
| **SHP** | SHACL shapes for input/output and graph constraints | `ontology/constraints/shacl/` | `ui.shapes.ttl`, `qcore.shapes.ttl`, `federation.shapes.ttl`, others | SHACL Node/PropertyShapes | **Authoritative** |
| **JS** | JSON Schemas for non-RDF payloads | `config/` | `state_vector_input_schema.json`, *(add)* `predict_request.schema.json`, `model_metrics.schema.json`, `train_request.schema.json` | JSON Schema 2020-12 | Mixed |
| **Gateway (GW)** | Single HTTP ingress; assembles pipeline | `scripts/api/` | `serve_model.py` | HTTP/REST | Present |
| **AuthN/AuthZ (AZ)** | Identity, roles, tenant/owner scope, quotas | `scripts/api/middleware/` | *(add)* `auth_middleware.py`, `policy_middleware.py` | Tokens, policy tags from ontology | Planned |
| **Session (SE)** | Session scope, TTL, tickets, idempotency keys | `scripts/api/middleware/` | *(add)* `session_middleware.py` | `Session-Id`, `Idempotency-Key` | Planned |
| **Validator/Redactor (VR)** | Secrets classification, redaction, SHACL+JSON validation | `scripts/api/middleware/` | *(add)* `redactor.py`, `validators.py` | SHACL, JSON Schema | Planned |
| **API Surface (EP/HD)** | Endpoint dispatch to domain handlers | `scripts/api/` + subpackages | `serve_model.py`, *(add)* `forecast/`, `simulation/`, `sensors/`, `maintenance/`, `federation/`, `llm/api/` | REST routes bound to shapes | Mixed |
| **Forecast (FCT)** | Forecast request/response | `scripts/api/forecast/` | *(add)* `run.py` | `ForecastRequestShape`, `ForecastResultShape` | Planned |
| **Simulation (SIM)** | Start/control/monitor/cancel | `scripts/api/simulation/` | *(add)* `start.py`, `control.py`, `status.py`, `cancel.py` | `SimStartShape`, `SimControlShape` | Planned |
| **Sensors (SNS)** | Subscribe/revoke/list streams | `scripts/api/sensors/` | *(add)* `subscribe.py`, `revoke.py`, `list.py` | `SensorSubShape` | Planned |
| **Maintenance (MNT)** | Create/approve/execute actions | `scripts/api/maintenance/` | *(add)* `apply_action.py`, `approve.py`, `execute.py` | `MaintActionShape` | Planned |
| **Federation (FED)** | Import/export signed bundles | `scripts/api/federation/` | *(add)* `import_bundle.py`, `export_bundle.py`, `verify_signature.py` | `BundleShape` | Planned |
| **LLM Session (LLM)** | Open/manage enclave LLM sessions | `llm/api/` | *(add)* `llm_session.py` | `LLMSessionShape` | Planned |
| **ModelSvc (MSC)** | Health, predict, CSV ingest/validate, metrics, training | `scripts/api/` | Routes in `serve_model.py` | JSON Schemas; CSV schema | Present |
| **RDF store (RDF)** | Graph client, transactions, SHACL-on-commit | `scripts/rdf/` | `graph_client.py`, `transactions.py` | SPARQL/Graph APIs | Present |
| **ForecastModel (FM)** | Forecast module impl | `scripts/` | *(add)* domain module(s) | Ontology-bound functions | Planned |
| **SimScenario (SC)** | Simulation module impl | `scripts/` | *(add)* domain module(s) | Ontology-bound functions | Planned |
| **SensorStream (SS)** | Stream discovery and control | `scripts/` | *(add)* domain module(s) | Ontology-bound functions | Planned |
| **MaintAction (MA)** | Maintenance execution/provenance | `scripts/` | *(add)* domain module(s) | Ontology-bound functions | Planned |
| **ModelArtifact (ART)** | Registry artifacts, metrics linkage | `scripts/training/` | `run_pipeline.py`, `orchestrator.py` | CSV/JSON contracts | Present |
| **Ontology Gate (OG)** | Outbound semantic conformance | `scripts/assurance/` | *(add)* `ontology_gate.py` | SHACL/ontology checks | Planned |
| **Assurance (AG)** | Leakage windows, quality/SLO checks | `scripts/assurance/` | *(add)* `assurance_gate.py` | Safety TTL thresholds | Planned |
| **Print Gate (PG)** | Signing and envelope | `scripts/egress/` | *(add)* `print_gate.py`, `signing.py` | Signed envelope spec | Planned |
| **Audit (AU)** | Content-free audit, FSH chain | `scripts/audit/` | *(add)* `audit_log.py`, `hash_chain.py` | Hash chain, metadata | Planned |
| **Error Model** | Error codes and mapping | `scripts/api/utils/` | *(add)* `errors.py` | 400/401/403/404/409/422/429/500 map | Planned |
| **Global Exceptions** | Deterministic failure handling | `scripts/api/utils/` | `error_logger.py`, *(add)* `exception_handlers.py` | Structured logs | Present/Planned |
| **Rate Limit / Quotas** | Per-endpoint quotas, bursts | `scripts/api/middleware/` | *(add)* `rate_limit.py` | Token bucket config | Planned |
| **Remote Attestation** | Attestation signals at ingress | `scripts/security/` | *(add)* `attestation.py` | Attestation bundle schema | Planned |
| **Key Management** | Keys for signing and audit | `scripts/security/` | *(add)* `key_store.py` | PKI, rotation policy | Planned |
| **Signature & Envelopes** | Envelope format for outputs | `scripts/egress/` | *(add)* `envelope.py` | Envelope schema, version | Planned |
| **Provenance** | W3C PROV mappings, RDF writes | `scripts/rdf/` | *(add)* `provenance.py` | prov:Activity/Entity/Agent | Planned |
| **Content Scanning** | AV/denylist on bundles/uploads | `scripts/security/` | *(add)* `scanner.py` | File quarantine policy | Planned |
| **Storage (object/tmp)** | Upload temp, bundle staging | `storage/` | *(add)* `README.md` | Path policy, retention | Planned |
| **Config Management** | Env config, layered settings | `config/` | `.env.example`, *(add)* `settings.py` | Pydantic/Typed config | Planned |
| **Observability** | Logs, metrics, traces | `scripts/obs/` | *(add)* `logging.py`, `metrics.py`, `tracing.py` | OpenTelemetry targets | Planned |
| **Health/Readiness** | Liveness/readiness probes | `scripts/api/` | *(add)* `health.py` | `/healthz`, `/readyz` | Planned |
| **OpenAPI/Docs** | Machine and human contracts | `docs/` | *(add)* `openapi.yaml`, `api.md` | `$ref` JSON Schemas | Planned |
| **SDKs/Clients** | Typed clients for UI/tools | `sdks/` | *(add)* `python/`, `ts/` | Generated from OpenAPI | Planned |
| **Testing** | Unit, contract, property tests | `tests/` | *(add)* domain suites | CI gate with shape checks | Planned |
| **Schema Registry** | Versioned schema store | `schemas/` | *(add)* registry files | `$id`, semver | Planned |
| **Versioning** | API and envelope versions | `version.txt` | *(add)* `CHANGELOG.md` | Semver + compatibility | Planned |
| **Migrations** | Ontology/shape migration scripts | `scripts/migrations/` | *(add)* migration tool | SHACL diff → migration | Planned |
| **Data Residency** | Owner/tenant data locality | `policy/` | *(add)* `residency.yaml` | Gateway enforcement | Planned |
| **Retention** | Log and artifact retention | `policy/` | *(add)* `retention.yaml` | TTL policies | Planned |
| **Pagination/Sorting** | Standard query contracts | `config/` | *(add)* `pagination.schema.json` | Limit/offset/order fields | Planned |
| **Queue/Jobs** | Async orchestration | `scripts/queue/` | *(add)* `worker.py` | Tickets for long ops | Planned |
| **File Formats** | Allowed file types and limits | `policy/` | *(add)* `file_types.yaml` | MIME, max sizes | Planned |
| **Deployment** | Container build/run specs | `deploy/` | *(add)* `Dockerfile`, `compose.yaml` | Runtime topology | Planned |
| **CI/CD** | Lint, tests, docs, release | `.github/workflows/` | *(add)* `ci.yaml`, `release.yaml` | Gates on shapes/schemas | Planned |
| **Secrets** | Secret handling policy | `security/` | *(add)* `secrets_policy.md` | No prompts/logits at rest | Planned |
| **UI Contracts** | UI payload defs and adapters | `ontology/ui.ttl`, `app/` | UI adapter stubs | SHACL aligned | Mixed |
| **Training Registry** | Model registry and metrics | `logs/` | `training_results.csv`, `model_registry.csv` | Served via API | Present |

---

## Usage

- Use this README to navigate the repo: every block in the diagrams maps to a concrete path and file.  
- Always update **ontology and shapes first**, then align code handlers.  
- Keep both **README.md** (human-facing) and **CSV registry** (machine-facing) in sync for accuracy.
