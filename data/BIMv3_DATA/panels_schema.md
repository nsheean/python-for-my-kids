# Panels Feature Class – Schema Documentation

This document describes the schema structure for the `Panels` feature class, which represents electrical panel metadata in the BIMv3 simulation and digital twin environment.

---

## Feature Class: `Panels`

| Field Name             | Alias                 | Data Type | Allow NULL | Domain                 | Default | Length |
|------------------------|-----------------------|-----------|-------------|-------------------------|---------|--------|
| OBJECTID               | OBJECTID              | Object ID | FALSE       | None                    | None    | —      |
| Shape                  | SHAPE                 | Geometry  | TRUE        | None                    | None    | —      |
| panel_id               | panel_id              | Text      | FALSE       | None                    | None    | 50     |
| panel_type             | panel_type            | Text      | TRUE        | None                    | None    | 50     |
| panel_name             | panel_name            | Text      | TRUE        | None                    | None    | 100    |
| building_id            | building_id           | Text      | TRUE        | None                    | None    | 50     |
| floor_level            | floor_level           | Text      | TRUE        | None                    | None    | 10     |
| room_id                | room_id               | Text      | TRUE        | None                    | None    | 50     |
| install_date           | install_date          | Date      | TRUE        | None                    | None    | —      |
| Longitude_x            | Longitude_x           | Double    | TRUE        | None                    | None    | —      |
| Latitude_y             | Latitude_y            | Double    | TRUE        | None                    | None    | —      |
| Elevation_z            | Elevation_z           | Double    | TRUE        | None                    | None    | —      |
| description            | description           | Text      | TRUE        | None                    | None    | 255    |
| source                 | source                | Text      | TRUE        | None                    | None    | 20     |
| breaker_type           | breaker_type          | Text      | TRUE        | None                    | None    | 20     |
| breaker_rating         | breaker_rating        | Text      | TRUE        | None                    | None    | 10     |
| electrical_meter_id    | electrical_meter_id   | Text      | TRUE        | None                    | None    | 50     |
| meter_status           | meter_status          | Text      | TRUE        | None                    | None    | 20     |
| last_calibration_date  | last_calibration_date | Date      | TRUE        | None                    | None    | —      |
| location_category      | location_category     | Text      | TRUE        | None                    | None    | 50     |
| Flex_Text1             | Flex_Text1            | Text      | TRUE        | None                    | None    | 255    |
| Flex_Text2             | Flex_Text2            | Text      | TRUE        | None                    | None    | 255    |
| Flex_Flag1             | Flex_Flag1            | Short     | TRUE        | Boolean_TF              | None    | —      |
| Flex_Flag2             | Flex_Flag2            | Short     | TRUE        | Boolean_Vrfd_NdsFllwUp  | None    | —      |
| GlobalID               | GlobalID              | GUID      | TRUE        | None                    | None    | —      |
| occupancy_rating       | occupancy_rating      | Text      | TRUE        | None                    | None    | 10     |
| voltage_rating         | voltage_rating        | Float     | TRUE        | None                    | None    | —      |

---

### Notes:

- This schema supports integration of panel-specific electrical and locational attributes into the BIMv3 simulation engine.
- Fields such as `panel_id`, `breaker_rating`, `voltage_rating`, and `install_date` are critical for modeling load distribution, operational diagnostics, and predictive maintenance workflows.
