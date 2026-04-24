# Thesis_IoT_BIM_GIS_Schema.gdb Placeholder

This directory serves as a placeholder for the optional Esri File Geodatabase (`.gdb`) developed specifically for the thesis-phase simulation component of this project.

The geodatabase was used during the thesis research process to support parameter development, spatial enrichment, and sensor logic validation using Esri ArcGIS Pro. It enabled simulation of building-specific scenarios based on BIM and GIS integration, which helped establish the training environment for sensor-based forecasting and anomaly detection models.

This `.gdb` is not required for the current operational pipeline.

The BIMv3 v1.2.0 framework is designed for real-world, live data ingestion via a Docker-based architecture. Simulated data and real-time inputs are handled entirely through CSV-based streams, MQTT ingestion, and schema-validated pipelines. All core components—simulation, preprocessing, model training, and deployment—function independently of Esri tools.

If users wish to replicate or extend the original thesis-based GIS simulation environment, they may build their own `.gdb` in this directory following the data structures defined in:

- `panel_schema.json`
- `sensor_schema.json`
- `noaa_daily_weather_schema.json`

To request the original `.gdb` for academic purposes, contact the project maintainer. This file is included to preserve the expected directory structure and provide context for those interested in reproducing the thesis research design.

The Esri *.gdb used in the generation of the simulated data can be downloaded from here (https://arcg.is/zKXzL) or here (https://arcg.is/1nG8ze) for academic or personal research.
