# Sensors Feature Class – Schema Documentation

This document describes the schema structure for the `Sensors` feature class used in the BIMv3 simulation and digital twin environment. This feature class stores time-series sensor observations linked to specific panels, supporting electrical load simulation, predictive analytics, and forecasting integration.

---

## Feature Class: `Sensors`

| Field Name           | Alias                | Data Type | Allow NULL | Domain                   | Default | Length |
|----------------------|----------------------|-----------|-------------|---------------------------|---------|--------|
| OBJECTID             | OBJECTID             | Object ID | FALSE       | None                      | None    | —      |
| Shape                | SHAPE                | Geometry  | TRUE        | None                      | None    | —      |
| sensor_id            | sensor_id            | Text      | FALSE       | None                      | None    | 50     |
| sensor_type          | sensor_type          | Text      | TRUE        | None                      | None    | 50     |
| panel_id             | panel_id             | Text      | FALSE       | None                      | None    | 50     |
| breaker_number       | breaker_number       | Text      | TRUE        | None                      | None    | 50     |
| units                | units                | Text      | TRUE        | None                      | None    | 20     |
| description          | description          | Text      | TRUE        | None                      | None    | 255    |
| install_date         | install_date         | Date      | TRUE        | None                      | None    | —      |
| reading_id           | reading_id           | Text      | TRUE        | None                      | None    | 50     |
| timestamp            | timestamp            | Date      | TRUE        | None                      | None    | —      |
| value                | value                | Double    | TRUE        | None                      | None    | —      |
| value_type           | value_type           | Text      | TRUE        | None                      | None    | 50     |
| source               | source               | Text      | TRUE        | None                      | None    | 20     |
| prediction_id        | prediction_id        | Text      | TRUE        | None                      | None    | 50     |
| model_name           | model_name           | Text      | TRUE        | None                      | None    | 50     |
| prediction_value     | prediction_value     | Double    | TRUE        | None                      | None    | —      |
| confidence_score     | confidence_score     | Double    | TRUE        | None                      | None    | —      |
| temperature_value    | temperature_value    | Double    | TRUE        | None                      | None    | —      |
| temp_warning_status  | temp_warning_status  | Text      | TRUE        | None                      | None    | 20     |
| temp_alert_status    | temp_alert_status    | Text      | TRUE        | None                      | None    | 20     |
| Kwh_value            | Kwh_value            | Double    | TRUE        | None                      | None    | —      |
| occupancy_level      | occupancy_level      | Text      | TRUE        | None                      | None    | 20     |
| relay_status         | relay_status         | Text      | TRUE        | None                      | None    | 20     |
| automation_event     | automation_event     | Text      | TRUE        | None                      | None    | 50     |
| peak_load_flag       | peak_load_flag       | Short     | TRUE        | Peak_Load_TF             | None    | —      |
| Flex_Text1           | Flex_Text1           | Text      | TRUE        | None                      | None    | 255    |
| Flex_Text2           | Flex_Text2           | Text      | TRUE        | None                      | None    | 255    |
| Panel_Trip           | Panel_Trip           | Short     | TRUE        | Boolean_TF               | None    | —      |
| Flex_Flag2           | Flex_Flag2           | Short     | TRUE        | Boolean_Vrfd_NdsFllwUp   | None    | —      |
| Panels_GlobalID      | Panels_GlobalID      | GUID      | TRUE        | None                      | None    | —      |
| Building_Outage      | Building_Outage      | Short     | TRUE        | Boolean_TF               | None    | —      |
| Panels_GlobalID_1    | Panels_GlobalID      | Text      | TRUE        | None                      | None    | 8000   |

---

### Notes:

- The fields `sensor_id`, `panel_id`, `timestamp`, `value`, and `temperature_value` are critical for time-series sensor analysis, state vector construction, and DQN training input.
- Fields such as `peak_load_flag`, `Panel_Trip`, and `Building_Outage` provide contextual signals for control automation, anomaly detection, and risk estimation.
- This schema supports both raw simulation output insertion and forecast model validation workflows within the BIMv3 ML pipeline.
