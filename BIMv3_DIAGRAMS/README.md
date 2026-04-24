```markdown
# BIMv3 Diagrams – Master Index

**Scope:** Visual reference for BIMv3 and Overmind architecture.  
**Authority:** Non-governing. Diagrams support understanding and planning.  
**Audience:** Developers, architects, program leads, and reviewers.

---

## Purpose

These diagrams provide a concise visual model of BIMv3’s design. They illustrate contracts, boundaries, handlers, core modules, governed egress, enclave controls, and RDF persistence semantics. They are baseline references that may be updated as the system evolves. The source of truth for implementation remains in code, ontology, and the architecture documents.

---

## Directory Layout

```

BIMv3\_DIAGRAMS/
├── BIMv3\_PLAN/                     # Strategic plan and contribution workflow
│   ├── developer\_contributions.mmd
│   ├── developer\_contributions.png
│   ├── system\_design\_plan.mmd
│   ├── system\_design\_plan.png
│   └── README.md                   # Optional, local notes as needed
├── BIMv3\_RDF/                      # RDF graph and commit semantics
│   ├── BIMv3\_PROVISIONAL\_PATENT\_FIGURE\_1\_RDF\_GRAPH\_SYSTEM.mmd
│   ├── BIMv3\_PROVISIONAL\_PATENT\_FIGURE\_1\_RDF\_GRAPH\_SYSTEM.png
│   └── README.md                   # Optional, local notes as needed
├── BIMv3\_LLM/                      # Secure enclave for LLM sessions
│   ├── LLM\_SECURE\_ENCLAVE.mmd
│   ├── LLM\_SECURE\_ENCLAVE.png
│   └── README.md                   # Optional, local notes as needed
└── BIMv3\_API/                      # API boundary and contract-first views
├── API\_END-TO-END.mmd
├── API\_END-TO-END.png
├── CONTRACT-FIRST.mmd
├── CONTRACT-FIRST.png
└── README.md                   # Optional, local notes as needed

````

---

## Conventions

- **Source of truth:** `.mmd` files (Mermaid).  
- **Rendered images:** `.png` files for quick viewing.  
- **Connector semantics:**
  - Ontology references: `-.->`
  - SHACL gates: `==>`
  - JSON Schema paths: `-->`
- **Egress chain:** `EG → OG → AG → PG → AU` when present.  
- **Ingress chain (API):** `GW → AZ → SE → VR → IN → EP` when present.  
- **Layer coloring:** Diagrams may use `classDef` blocks for CONTRACTS, BOUNDARY, CORE, EGRESS, and ENCLAVE.

---

## Editing and Rendering

Install Mermaid CLI:

```bash
npm install -g @mermaid-js/mermaid-cli
````

Render an individual diagram:

```bash
mmdc -i BIMv3_API/API_END-TO-END.mmd -o BIMv3_API/API_END-TO-END.png
```

Render all diagrams (optional local automation):

```bash
find BIMv3_DIAGRAMS -name '*.mmd' -print0 | while IFS= read -r -d '' f; do
  mmdc -i "$f" -o "${f%.mmd}.png"
done
```

---

## Governance and Change Policy

* Diagrams are **non-authoritative** and **do not govern** code execution.
* Update diagrams when logical interfaces, contracts, or runtime paths change.
* Keep `.mmd` and `.png` in sync for each update.
* Reference diagrams in `docs/ARCHITECTURE.md` and deployment guides for context.

---

## Cross-References

* `docs/ARCHITECTURE.md` – canonical architecture and control layers
* `docs/guides/deployment/DEVELOPMENT_DevGuide.md` – local developer workflows
* `docs/guides/deployment/DEVELOPMENT_InfraOps.md` – infrastructure and operations
* `docs/CHANGELOG.md` – version history and milestones

---

## Maintenance Checklist

* [ ] `.mmd` renders without errors using `mmdc`.
* [ ] `.png` regenerated after each edit to `.mmd`.
* [ ] Egress and ingress chains present where applicable.
* [ ] Contract connectors (Ontology, SHACL, JSON Schema) consistent with system semantics.
* [ ] Links from architecture and guides point to the current `.png` paths.

---

## Notes

* Prefer small, focused diagrams over large composites when feasible.
* Keep labels concise and consistent across folders.
* Retire outdated diagrams by moving them to `docs/archive/` with a date and reason.

```
```
