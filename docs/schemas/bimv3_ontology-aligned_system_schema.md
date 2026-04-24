````markdown
# BIMv3 Ontology-Aligned System Schema – v1.3.6

**Author:** Nathanael Sheean  
**Authority:** Canonical ontology-first schema for BIMv3  
**Location:** `docs/schemas/bimv3_schema.md`  
**Ontology:** `ontology/qci/*.ttl`  
**Shapes:** `ontology/constraints/shacl/*.ttl`  
**Store:** RDF graph in `CORE/RDF Store`

---

## 1. Namespaces

| Prefix | IRI                                   |
|-------:|---------------------------------------|
| qci:   | http://qci.example/ontology#          |
| bim:   | http://bimv3.example/schema#          |
| sh:    | http://www.w3.org/ns/shacl#           |
| xsd:   | http://www.w3.org/2001/XMLSchema#     |
| prov:  | http://www.w3.org/ns/prov#            |
| qudt:  | http://qudt.org/schema/qudt/          |

---

## 2. Core classes

| Class                    | IRI               | Purpose |
|--------------------------|-------------------|---------|
| qci:Location             | Entity            | Spatial container. |
| qci:CityBlock            | Entity            | City unit. |
| qci:Building             | Entity            | Building asset. |
| qci:Panel                | Entity            | Electrical panel. |
| qci:HVACSystem           | Entity            | HVAC subsystem. |
| qci:WaterSystem          | Entity            | Water subsystem. |
| qci:LightingSystem       | Entity            | Lighting subsystem. |
| qci:Sensor               | Entity            | Telemetry origin. |
| qci:MeasurementType      | Entity            | Quantity class. |
| qci:Unit                 | Entity            | Measurement unit (link to qudt). |
| qci:TimeInterval         | Entity            | Temporal bucket. |
| qci:WeatherCondition     | Entity            | External driver. |
| qci:OccupancyLevel       | Entity            | Load context. |
| qci:SensorReading        | Fact              | Observation row. |
| qci:DataStream           | Fact              | Stream grouping. |
| qci:SimulationScenario   | Process           | Synthetic generator. |
| qci:SimulationBaseline   | Artifact          | Baseline dataset. |
| qci:ForecastModel        | Artifact          | Trained forecaster. |
| qci:ForecastRun          | Process           | Forecast execution. |
| qci:ForecastOutput       | Fact              | Prediction record. |
| qci:ForecastResidual     | Fact              | Residual record. |
| qci:DriftLog             | Fact              | Drift signal. |
| qci:FeedbackTrigger      | Fact              | Retrain or re-simulate trigger. |
| qci:RLAgent              | Artifact          | Trained RL policy. |
| qci:RLTrainingRun        | Process           | RL training execution. |
| qci:ModelArtifact        | Artifact          | Saved model file. |
| qci:ModelRegistryEntry   | Metadata          | Registry row. |
| qci:MaintenanceAction    | Fact              | Recommended action. |
| qci:ServingEndpoint      | Boundary          | API surface descriptor. |
| qci:Session              | Boundary          | Authenticated session. |
| qci:EgressEnvelope       | Egress            | Governed output wrapper. |
| qci:AuditRecord          | Egress            | Content-free audit row. |

---

## 3. Object properties

| Property                 | Domain                  | Range                    | Cardinality | Note |
|--------------------------|-------------------------|--------------------------|------------:|------|
| qci:contains             | Location, CityBlock     | CityBlock, Building      | 0..*        | Spatial hierarchy. |
| qci:hasPanel             | Building                | Panel                    | 0..*        | Asset topology. |
| qci:hasSystem            | Building                | HVACSystem, WaterSystem, LightingSystem | 0..* | Subsystems. |
| qci:monitoredBy          | Panel, *System          | Sensor                   | 0..*        | Telemetry link. |
| qci:measures             | Sensor                  | MeasurementType          | 1..1        | Sensor channel type. |
| qci:hasUnit              | MeasurementType         | Unit                     | 1..1        | Use qudt where possible. |
| qci:affects              | WeatherCondition        | Sensor                   | 0..*        | External driver. |
| qci:affects              | OccupancyLevel          | Sensor, Panel            | 0..*        | Context driver. |
| qci:alignedTo            | DataStream              | TimeInterval             | 1..1        | Bucket alignment. |
| qci:generates            | Sensor                  | SensorReading            | 0..*        | Observation emission. |
| qci:feeds                | DataStream              | ForecastModel            | 0..*        | Training input. |
| qci:produces             | ForecastRun             | ForecastOutput           | 0..*        | Prediction rows. |
| qci:hasResidual          | ForecastOutput          | ForecastResidual         | 0..1        | Residual join. |
| qci:comparesWith         | ForecastResidual        | SensorReading            | 1..1        | Ground truth join. |
| qci:triggers             | ForecastResidual        | DriftLog                 | 0..1        | Drift signal. |
| qci:initiates            | DriftLog                | FeedbackTrigger          | 0..1        | Feedback path. |
| qci:updates              | FeedbackTrigger         | ForecastModel, RLAgent   | 0..*        | Selective retraining. |
| qci:recommends           | RLAgent                 | MaintenanceAction        | 0..*        | Action proposal. |
| qci:hasArtifact          | ForecastModel, RLAgent  | ModelArtifact            | 1..*        | Files per model. |
| qci:registeredAs         | ModelArtifact           | ModelRegistryEntry       | 1..1        | Registry mapping. |
| qci:servedBy             | ModelArtifact           | ServingEndpoint          | 0..*        | Deployment. |
| qci:wrappedBy            | Any                     | EgressEnvelope           | 0..1        | Governed egress. |
| prov:wasGeneratedBy      | Artifact, Fact          | Process                  | 1..1        | Provenance. |
| prov:wasDerivedFrom      | Artifact, Fact          | Artifact, Fact           | 0..*        | Lineage. |

---

## 4. Data properties

| Property                 | Domain              | Type          | Note |
|--------------------------|---------------------|---------------|------|
| qci:observedAt           | SensorReading       | xsd:dateTime  | UTC ISO 8601. |
| qci:value                | SensorReading       | xsd:double    | Measured value. |
| qci:prediction           | ForecastOutput      | xsd:double    | Predicted value. |
| qci:actual               | ForecastOutput      | xsd:double    | Optional ground truth. |
| qci:residual             | ForecastResidual    | xsd:double    | actual − prediction. |
| qci:confidence           | ForecastOutput      | xsd:double    | 0..1. |
| qci:occupancyLevel       | SensorReading       | xsd:string    | low|medium|high. |
| qci:relayStatus          | SensorReading       | xsd:string    | ON|OFF. |
| qci:faultActive          | SensorReading       | xsd:boolean   | 0/1 or true/false. |
| qci:buildingOutage       | SensorReading       | xsd:boolean   | 0/1 or true/false. |
| qci:latitude             | Panel, Building     | xsd:double    | WGS84. |
| qci:longitude            | Panel, Building     | xsd:double    | WGS84. |
| qci:elevation            | Panel, Building     | xsd:double    | meters. |
| qci:ratedVoltage         | Panel               | xsd:double    | volts. |
| qci:ratedCurrent         | Panel               | xsd:double    | amps. |
| qci:horizonSteps         | ForecastRun         | xsd:int       | forecast horizon. |
| qci:windowSize           | ForecastRun         | xsd:int       | state window. |
| qci:driftScore           | DriftLog            | xsd:double    | divergence metric. |
| qci:status               | ModelRegistryEntry  | xsd:string    | staging|production|retired. |
| qci:uri                  | ModelArtifact       | xsd:string    | storage URI. |
| prov:generatedAtTime     | Any                 | xsd:dateTime  | provenance. |
| prov:wasAttributedTo     | Any                 | xsd:string    | producer id. |

---

## 5. SHACL shape summary

**SensorReadingShape**
- `qci:observedAt` present. `xsd:dateTime`.
- `qci:value` present. `xsd:double`.
- Exactly one `qci:measures` through the sensor link.
- Optional `qci:occupancyLevel` in set {low, medium, high}.
- Optional `qci:relayStatus` in set {ON, OFF}.

**ForecastOutputShape**
- `qci:prediction` present. `xsd:double`.
- Optional `qci:actual`. If present, attach `qci:hasResidual` to a `qci:ForecastResidual`.
- Optional `qci:confidence` in [0,1].

**PanelShape**
- `qci:ratedVoltage` ≥ 0.
- `qci:ratedCurrent` ≥ 0.

**EgressEnvelopeShape**
- Payload class in allowlist {Statistics, Narrative, Visualization}.
- No direct inclusion of raw prompts, embeddings, or logits.

---

## 6. Example: TTL fragments

**Panel and sensor**
```turtle
@prefix qci: <http://qci.example/ontology#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

bim:Building_A qci:Building ;
  qci:hasPanel bim:Panel_12 .

bim:Panel_12 qci:Panel ;
  qci:ratedVoltage "480"^^xsd:double ;
  qci:ratedCurrent "200"^^xsd:double .

bim:Sensor_12A qci:Sensor ;
  qci:measures qci:amp_load ;
  qci:monitoredBy bim:Panel_12 .
````

**Observation and forecast**

```turtle
bim:Read_2025_08_31T10 qci:SensorReading ;
  qci:value "43.1"^^xsd:double ;
  qci:observedAt "2025-08-31T10:00:00Z"^^xsd:dateTime ;
  prov:wasGeneratedBy bim:Stream_Run_55 .

bim:Forecast_Out_10 qci:ForecastOutput ;
  qci:prediction "41.7"^^xsd:double ;
  prov:wasGeneratedBy bim:Forecast_Run_77 ;
  qci:hasResidual bim:Residual_10 .

bim:Residual_10 qci:ForecastResidual ;
  qci:residual "1.4"^^xsd:double ;
  qci:comparesWith bim:Read_2025_08_31T10 .
```

---

## 7. Example: SHACL (SensorReading)

```turtle
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix qci: <http://qci.example/ontology#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

bim:SensorReadingShape a sh:NodeShape ;
  sh:targetClass qci:SensorReading ;
  sh:property [
    sh:path qci:observedAt ; sh:datatype xsd:dateTime ; sh:minCount 1
  ] ;
  sh:property [
    sh:path qci:value ; sh:datatype xsd:double ; sh:minCount 1
  ] ;
  sh:property [
    sh:path qci:relayStatus ; sh:in ("ON" "OFF") ; sh:minCount 0
  ] ;
  sh:property [
    sh:path qci:occupancyLevel ; sh:in ("low" "medium" "high") ; sh:minCount 0
  ] .
```

---

## 8. Physical mappings

**Simulation CSV → RDF (selected)**

| CSV column   | RDF subject          | Predicate        | Object              |
| ------------ | -------------------- | ---------------- | ------------------- |
| sensor\_id   | `bim:Sensor_<id>`    | rdf\:type        | qci\:Sensor         |
| timestamp    | `bim:Read_<id>_<ts>` | qci\:observedAt  | xsd\:dateTime       |
| value        | `bim:Read_<id>_<ts>` | qci\:value       | xsd\:double         |
| sensor\_type | `bim:Sensor_<id>`    | qci\:measures    | qci:\<sensor\_type> |
| panel\_id    | `bim:Panel_<id>`     | qci\:monitoredBy | `bim:Sensor_<id>`   |

**Forecast CSV → RDF (selected)**

| CSV column | RDF subject                | Predicate         | Object        |
| ---------- | -------------------------- | ----------------- | ------------- |
| prediction | `bim:Forecast_Out_<k>`     | qci\:prediction   | xsd\:double   |
| actual     | `bim:Forecast_Out_<k>`     | qci\:actual       | xsd\:double   |
| residual   | `bim:Residual_<k>`         | qci\:residual     | xsd\:double   |
| join key   | link Forecast\_Out to Read | qci\:comparesWith | SensorReading |

---

## 9. Governance bindings

* All persisted triples pass SHACL at commit.
* Forecasts and residuals carry `prov:*` links to their runs.
* Egress requires `qci:EgressEnvelope` with allowlisted payload class.
* Sessions and endpoints are modeled as `qci:Session` and `qci:ServingEndpoint` for boundary audits.

---

## 10. Versioning

* The ontology version is recorded in `ontology/qci/version.ttl`.
* Shape sets are versioned by folder tag in `ontology/constraints/shacl/`.
* Any breaking change triggers a new major version and a migration note in `docs/schemas/`.

```
```
