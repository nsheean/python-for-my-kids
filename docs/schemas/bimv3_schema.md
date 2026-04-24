# BIMv3 Unified Schema Reference – v1.3.6

**Author:** Nathanael Sheean  
**Authority:** Canonical data contract for BIMv3 pipelines  
**Location (recommended):** `docs/schemas/bimv3_schema.md`  
**Machine-readable:** `config/schemas/*.json` and `config/state_vector_config.yaml`  
**Ontology & Shapes:** `ontology/qci/*.ttl`, `ontology/constraints/shacl/*.ttl`

---

## Conventions

- **Timestamps:** ISO 8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).  
- **Booleans:** `0|1` in CSV, `true|false` in JSON.  
- **IDs:** Stable, opaque, case-sensitive.  
- **Field casing:** `snake_case` for all tabular schemas.  
- **Missing values:** Empty string or `null`.  
- **Units:** SI unless noted.

---

## 1) Data Ingestion – CSV Upload

**Type:** `input`  
**Emitted by:** external upload (user/API)  
**Consumed by:** `serve_model.py`, `validate_input_schema.py`, `state_vector_preprocessing.py`  
**Schema JSON:** `config/schemas/ingest_input.schema.json`

| Field              | Type        | Required | Constraints / Enum                   | Notes                                |
|-------------------|-------------|----------|--------------------------------------|--------------------------------------|
| panel_id          | string      | yes      |                                      | Foreign key to Panel Metadata        |
| breaker_rating    | number      | no       | ≥ 0                                   | amps                                  |
| floor_level       | integer     | no       |                                      |                                       |
| location_category | string      | no       |                                      | e.g., office, retail                  |
| occupancy_rating  | string      | no       |                                      | domain label                          |
| voltage_rating    | number      | no       | ≥ 0                                   | volts                                 |
| latitude_y        | number      | no       | -90..90                               | WGS84                                 |
| longitude_x       | number      | no       | -180..180                             | WGS84                                 |
| elevation_z       | number      | no       | meters                                |                                       |
| amp_load          | number      | yes      | ≥ 0                                   | amps                                  |
| kwh_usage         | number      | no       | ≥ 0                                   | kWh                                   |
| temperature_value | number      | no       |                                      | °C                                    |
| occupancy_level   | string      | no       | `low` `medium` `high`                 |                                       |
| fault_active      | integer     | no       | `0` `1`                               | boolean flag                          |
| full_outage       | integer     | no       | `0` `1`                               | boolean flag                          |
| relay_status      | string      | no       | `ON` `OFF`                            |                                       |
| timestamp         | string      | yes      | ISO 8601 UTC                          |                                       |

---

## 2) Simulation Output – Sensor Stream

**Type:** `simulation_output`  
**Emitted by:** `simulate_sensors.py`  
**Consumed by:** `eda_cleaning.py`, `state_vector_preprocessing.py`  
**Schema JSON:** `config/schemas/simulated_sensor_stream.schema.json`

| Field               | Type    | Required | Constraints / Enum            | Notes                           |
|--------------------|---------|----------|-------------------------------|---------------------------------|
| sensor_id          | string  | yes      |                               | UUID                            |
| sensor_type        | string  | yes      | e.g., `amp_load`              | data channel                    |
| panel_id           | string  | yes      |                               | FK                              |
| breaker_number     | string  | no       |                               |                                 |
| units              | string  | yes      |                               | SI                              |
| description        | string  | no       |                               |                                 |
| install_date       | string  | no       | `YYYY-MM-DD`                  |                                 |
| reading_id         | string  | yes      |                               | UUID                            |
| timestamp          | string  | yes      | ISO 8601 UTC                  |                                 |
| value              | number  | yes      |                               | observed value                  |
| value_type         | string  | yes      | e.g., `amp_load`              |                                 |
| source             | string  | yes      | `Simulated`                   |                                 |
| prediction_id      | string  | no       |                               | join to forecast/inference      |
| model_name         | string  | no       |                               |                                 |
| prediction_value   | number  | no       | ≥ 0                            | forecast carry-through          |
| confidence_score   | number  | no       | 0..1                           |                                 |
| temperature_value  | number  | no       |                               | °C                              |
| temp_warning_status| string  | no       | `Normal` `Warning` `Caution`  |                                 |
| temp_alert_status  | string  | no       | `High` or empty               |                                 |
| kwh_value          | number  | no       | ≥ 0                            | kWh                             |
| occupancy_level    | string  | no       | `low` `medium` `high`         |                                 |
| relay_status       | string  | no       | `ON` `OFF`                    |                                 |
| automation_event   | string  | no       |                               |                                 |
| peak_load_flag     | integer | no       | `0` `1`                       | ≥ 85% capacity                  |
| flex_text1         | string  | no       |                               | location category               |
| flex_text2         | string  | no       |                               | occupancy rating                |
| panel_trip         | integer | no       | `0` `1`                       |                                 |
| flex_flag2         | integer | no       | `0` `1`                       | reserved                        |
| panels_globalid    | string  | no       |                               | GDB join                        |
| building_outage    | integer | no       | `0` `1`                       |                                 |

---

## 3) Forecast Output – Predictions

**Type:** `forecast_output`  
**Emitted by:** `train_forecaster.py`, `inference.py`  
**Consumed by:** `train_dqn.py`, dashboards  
**Schema JSON:** `config/schemas/forecast_output.schema.json`

| Field        | Type   | Required | Notes                     |
|-------------|--------|----------|---------------------------|
| timestamp   | string | yes      | ISO 8601 UTC              |
| sensor_id   | string | yes      |                           |
| sensor_type | string | yes      |                           |
| prediction  | number | yes      |                           |
| actual      | number | no       | present when available    |

---

## 4) State Vector – Engineered Input

**Type:** `training_input`  
**Emitted by:** `state_vector_preprocessing.py`  
**Consumed by:** `train_forecaster.py`, `train_dqn.py`  
**Schema YAML:** `config/state_vector_config.yaml`

| Field               | Type        | Required | Notes                              |
|--------------------|-------------|----------|------------------------------------|
| state_vector_<n>   | number      | yes      | sliding-window engineered features |
| temperature_value  | number      | no       | °C                                 |
| amp_load           | number      | yes      | amps                               |
| kwh_usage          | number      | no       | kWh                                |
| occupancy_level    | string      | no       | `low` `medium` `high`              |
| fault_active       | integer     | no       | `0` `1`                            |
| full_outage        | integer     | no       | `0` `1`                            |
| relay_status       | string      | no       | `ON` `OFF`                         |
| timestamp          | string      | yes      | ISO 8601 UTC                       |
| sensor_type        | string      | yes      |                                    |
| globalid           | string      | no       | spatial join FK                    |

---

## 5) DQN Training Tuple – RL

**Type:** `training_input_rl`  
**Emitted by:** `state_vector_preprocessing.py`  
**Consumed by:** `train_dqn.py`  
**Schema JSON:** `config/schemas/rl_tuple.schema.json`

| Field       | Type           | Required | Notes                   |
|------------|----------------|----------|-------------------------|
| state      | array[number]  | yes      |                         |
| action     | integer        | yes      |                         |
| reward     | number         | yes      |                         |
| next_state | array[number]  | yes      |                         |
| done       | boolean        | yes      |                         |

---

## 6) Training Results – Metrics Log

**Type:** `training_output`  
**Emitted by:** `train_forecaster.py`, `train_dqn.py`, `metrics.py`  
**Consumed by:** dashboards  
**Schema JSON:** `config/schemas/training_results.schema.json`

| Field             | Type    | Required | Notes                     |
|------------------|---------|----------|---------------------------|
| timestamp        | string  | yes      | ISO 8601 UTC              |
| sensor_type      | string  | no       |                           |
| model_type       | string  | yes      | `LSTM` `RF` `DQN`         |
| mse              | number  | no       |                           |
| mae              | number  | no       |                           |
| rmse             | number  | no       |                           |
| r2               | number  | no       |                           |
| final_reward     | number  | no       | RL only                   |
| early_stopped    | boolean | no       |                           |
| model_path       | string  | no       |                           |
| duration_minutes | number  | no       |                           |

---

## 7) Model Registry – Versions

**Type:** `metadata`  
**Emitted by:** `train_forecaster.py`, `train_dqn.py`  
**Consumed by:** `serve_model.py`, dashboards  
**Schema JSON:** `config/schemas/model_registry.schema.json`

| Field       | Type   | Required | Notes                 |
|------------|--------|----------|-----------------------|
| model_name | string | yes      | e.g., `LSTM_v3`       |
| timestamp  | string | yes      | ISO 8601 UTC          |
| model_path | string | yes      | storage URI or path   |

---

## 8) NOAA Weather – Daily Observations

**Type:** `external_reference`  
**Emitted by:** NOAA imports  
**Consumed by:** `simulate_sensors.py`  
**Schema JSON:** `config/schemas/noaa_daily.schema.json`

| Field | Type   | Required | Notes           |
|------|--------|----------|-----------------|
| date | string | yes      | `YYYY-MM-DD`    |
| tmax | number | no       | °C              |
| tmin | number | no       | °C              |
| prcp | number | no       | mm              |
| snow | number | no       | mm              |
| x    | number | no       | station lon     |
| y    | number | no       | station lat     |

---

## 9) Panel Metadata – Static

**Type:** `spatial_reference`  
**Emitted by:** GDB/CSV imports  
**Consumed by:** `simulate_sensors.py`, `state_vector_preprocessing.py`  
**Schema JSON:** `config/schemas/panel_metadata.schema.json`

| Field              | Type    | Required | Notes              |
|-------------------|---------|----------|--------------------|
| panel_id          | string  | yes      | PK                 |
| floor_level       | integer | no       |                    |
| voltage_rating    | number  | no       | volts              |
| latitude_y        | number  | no       |                    |
| longitude_x       | number  | no       |                    |
| breaker_rating    | number  | no       | amps               |
| occupancy_rating  | string  | no       |                    |
| location_category | string  | no       |                    |
| elevation_z       | number  | no       | meters             |
| install_date      | string  | no       | `YYYY-MM-DD`       |

---

## 10) Sensor Feature Class – Archive

**Type:** `spatial_timeseries`  
**Emitted by:** `simulate_sensors.py`  
**Consumed by:** diagnostics, archive, dashboards  
**Schema JSON:** `config/schemas/sensor_feature_class.schema.json`

| Field               | Type    | Required | Notes                  |
|--------------------|---------|----------|------------------------|
| sensor_id          | string  | yes      |                        |
| timestamp          | string  | yes      | ISO 8601 UTC           |
| value              | number  | yes      |                        |
| prediction_value   | number  | no       |                        |
| confidence_score   | number  | no       | 0..1                   |
| relay_status       | string  | no       | `ON` `OFF`             |
| panel_trip         | integer | no       | `0` `1`                |
| panels_globalid    | string  | no       |                        |
| temp_warning_status| string  | no       | `High` `Normal`        |

---

## Bindings to Ontology and SHACL

- **Ontology (RDF/OWL):** Entity classes and properties defined under `ontology/qci/*.ttl`.  
- **SHACL Shapes:** Validation rules for each dataset under `ontology/constraints/shacl/*.ttl`.  
- **Commit Gate:** All persisted writes must pass SHACL; violations are rejected.

---

## Versioning and Change Control

- All schema changes must be updated in:  
  - `docs/schemas/bimv3_schema.md`  
  - `config/schemas/*.json`  
  - `config/state_vector_config.yaml`  
- Linked scripts:  
  `simulate_sensors.py`, `validate_input_schema.py`, `state_vector_preprocessing.py`,  
  `train_forecaster.py`, `inference.py`, `metrics.py`, `train_dqn.py`, `serve_model.py`  
- Changes require a version bump in `VERSION.txt` and a `CHANGELOG.md` entry.  
- Backward-incompatible changes require a migration note and deprecation window.

---
