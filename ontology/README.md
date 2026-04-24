```markdown
# QCI Ontology Repository

**Quantum–Civic Infrastructure Ontology (QCI)**  
**Author:** Nathanael David Sheean  
**License:** All rights reserved. Unauthorized reproduction, distribution, or modification prohibited.

---

## Overview

The QCI Ontology formalizes a complete semantic architecture for agentic, self-governing, quantum-ready cities.  
It enables federated interoperability, enforceable governance, and verifiable safety through RDF/OWL ontologies with SHACL constraints.

**Claim.** QCI provides a governed knowledge backbone for urban intelligence.  
**Mechanism.** Ontology modules with bound SHACL shape graphs and a policy-driven gateway.  
**Outcome.** Safe, auditable, and role-scoped reasoning across domains and LLM enclaves.

---

## Repository Layout

```

schema.json                      # Single manifest for modules, shapes, and policies

ontology/
qci.ttl                        # Root ontology (imports all modules)
catalog.xml                    # XML Catalog for local IRI resolution

# Base domain modules

qcore/qcore.ttl
governance/governance.ttl
infrastructure/infrastructure.ttl
mobility/mobility.ttl
cognition/cognition.ttl
simulation/simulation.ttl
ethics/ethics.ttl
conceptual/conceptual.ttl
social/social.ttl
quantum/quantum.ttl
federation/federation.ttl
speculative/speculative.ttl

# LLM governance modules (flat)

llm-core.ttl
llm-governance.ttl
llm-safety.ttl
llm-audit.ttl

constraints/
shacl/
qci-profile.ttl                # Global profile (optional, if used)
governance.shapes.ttl          # Base governance shapes (optional, if used)
\# LLM shapes (enforced)
llm-governance.shapes.ttl
llm-safety.shapes.ttl
llm-audit.shapes.ttl

examples/
allow-profile-engineer.ttl
leakage-windows.ttl

````

---

## Namespaces

All modules publish under `http://ontology.qci.global/`. Document IRIs resolve via `ontology/catalog.xml` for offline work.

| Module (TTL)          | Prefix     | Namespace IRI                                      |
|-----------------------|------------|----------------------------------------------------|
| qcore.ttl             | `qcore`    | `http://ontology.qci.global/qcore#`               |
| governance.ttl        | `gov`      | `http://ontology.qci.global/governance#`          |
| infrastructure.ttl    | `infra`    | `http://ontology.qci.global/infrastructure#`      |
| mobility.ttl          | `mobility` | `http://ontology.qci.global/mobility#`            |
| cognition.ttl         | `cognition`| `http://ontology.qci.global/cognition#`           |
| simulation.ttl        | `simulation`| `http://ontology.qci.global/simulation#`         |
| ethics.ttl            | `ethics`   | `http://ontology.qci.global/ethics#`              |
| conceptual.ttl        | `conceptual`| `http://ontology.qci.global/conceptual#`         |
| social.ttl            | `social`   | `http://ontology.qci.global/social#`              |
| quantum.ttl           | `quantum`  | `http://ontology.qci.global/quantum#`             |
| federation.ttl        | `federation`| `http://ontology.qci.global/federation#`         |
| speculative.ttl       | `spec`     | `http://ontology.qci.global/speculative#`         |
| llm-core.ttl          | `llm-core` | `http://ontology.qci.global/llm/core#`            |
| llm-governance.ttl    | `llm-gov`  | `http://ontology.qci.global/llm/governance#`      |
| llm-safety.ttl        | `llm-safe` | `http://ontology.qci.global/llm/safety#`          |
| llm-audit.ttl         | `llm-audit`| `http://ontology.qci.global/llm/audit#`           |

> The TTL is authoritative. Human-readable scope in diagrams is explanatory.

---

## Manifest

`schema.json` at the repo root is the single manifest. It declares:
- **modules**: IDs, namespaces, document paths  
- **shapes**: SHACL files and their target modules  
- **policy**: validation behavior and graph hygiene  
- **coverage**: `ontology/**`, `constraints/shacl/**`, `examples/**`

---

## Validation

### Python (pySHACL + RDFLib)

```bash
pip install pyshACL rdflib

# Validate LLM governance graph against its shapes
python - <<'PY'
from pyshacl import validate
from rdflib import Graph
data = Graph().parse("ontology/llm-governance.ttl", format="turtle")
shapes = Graph().parse("constraints/shacl/llm-governance.shapes.ttl", format="turtle")
conforms, results_graph, results_text = validate(
    data_graph=data, shacl_graph=shapes, inference='rdfs'
)
print(results_text)
assert conforms, "llm-governance SHACL violations detected"
PY
````

### Apache Jena SHACL CLI

```bash
# Single module + shapes
shacl validate \
  --data ontology/llm-safety.ttl \
  --shapes constraints/shacl/llm-safety.shapes.ttl \
  --catalog=ontology/catalog.xml

# End-to-end check (root imports + LLM shapes)
shacl validate \
  --data ontology/qci.ttl \
  --shapes constraints/shacl/llm-governance.shapes.ttl \
  --shapes constraints/shacl/llm-safety.shapes.ttl \
  --shapes constraints/shacl/llm-audit.shapes.ttl \
  --catalog=ontology/catalog.xml
```

---

## Governance and Versioning

* **Authority:** Nathanael David Sheean
* **Versioning:** Semantic versioning in each TTL via `owl:versionInfo` and `owl:versionIRI`
* **Change control:** All edits must pass SHACL, maintain stable IRIs, and update `schema.json`
* **Imports:** `ontology/qci.ttl` holds the canonical `owl:imports` list; `catalog.xml` controls local resolution

---

## Integration Guidance

* Load each TTL into a **named ontology graph**.
* Load each shapes file into a **dedicated shapes graph**.
* Enforce validation at the gateway: **writes to a module graph must conform to its shapes graph**.
* The LLM enclave uses `llm-core`, `llm-governance`, `llm-safety`, and `llm-audit`.
* The print path emits **visualizations only**. The audit path stores **content-free tuples only**.

**Acceptance targets**

* Runtime leakage rate ≤ **1e-7** over **10M** tokens.
* False block rate ≤ **2%** on approved prompts.
* Attestation pass **100%** on served requests.
* Zeroization latency ≤ **50 ms**.

---

## Licensing and Attribution

All content is the original work of **Nathanael David Sheean**.
All rights reserved. No license is granted without written consent.

```
```
