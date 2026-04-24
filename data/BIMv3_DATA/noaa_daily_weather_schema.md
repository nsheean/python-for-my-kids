# NOAA Daily Weather Table – Schema Documentation

This document describes the schema structure for the `NOAA_Daily_Weather` table, used in the BIMv3 simulation workflow. This table provides historical daily weather parameters sourced from NOAA’s Global Historical Climatology Network (GHCN) datasets. The data supports simulation modeling of electrical load variation and environmental impacts on building operations.

---

## Table: `NOAA_Daily_Weather`

| Field Name     | Alias         | Data Type | Allow NULL | Domain | Default | Length |
|----------------|---------------|-----------|-------------|--------|---------|--------|
| OBJECTID       | OBJECTID      | Object ID | FALSE       | None   | None    | —      |
| GHCN_DIN       | GHCN_DIN      | Text      | TRUE        | None   | None    | 8000   |
| PRCP           | PRCP          | Double    | TRUE        | None   | None    | —      |
| SNOW           | SNOW          | Double    | TRUE        | None   | None    | —      |
| TMAX           | TMAX          | Double    | TRUE        | None   | None    | —      |
| TMIN           | TMIN          | Double    | TRUE        | None   | None    | —      |
| ELEVATION      | ELEVATION     | Double    | TRUE        | None   | None    | —      |
| NAME           | NAME          | Text      | TRUE        | None   | None    | 8000   |
| COORD          | COORD         | Text      | TRUE        | None   | None    | 8000   |
| COORD_X        | COORD_X       | Double    | TRUE        | None   | None    | —      |
| COORD_Y        | COORD_Y       | Double    | TRUE        | None   | None    | —      |
| COUNTRY_CODE   | COUNTRY_CODE  | Text      | TRUE        | None   | None    | 8000   |
| Date           | DATE          | Date      | TRUE        | None   | None    | —      |
| Field          | Field         | Long      | TRUE        | None   | None    | —      |

---

### Notes:

- `TMAX` and `TMIN` are used in simulation modeling to approximate outdoor temperature conditions affecting internal building environments and HVAC electrical loads.
- `PRCP` (precipitation) and `SNOW` are factored into outage probability modeling to simulate external environmental stressors.
- `Date` serves as the **temporal join key** for integrating weather data with simulation outputs and IoT sensor streams.
