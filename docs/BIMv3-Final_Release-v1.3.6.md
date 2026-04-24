# BIMv3 – Adaptive AI Digital Twin Framework

Author: Nathanael Sheean  
Version: Refer to `VERSION.txt` for the current version.  
Last updated: See commit history for details.

──────────────────────────────────────
PACKAGE CONTENTS OVERVIEW – v1.3.6:
──────────────────────────────────────

1. /scripts/

   * full\_pipeline\_runner.py    → Executes complete pipeline flow
   * year\_over\_year\_trend\_learning.py → Forecasting trend analysis
   * simulation/         → Sensor data simulation and replay modules

     * `simulate_sensors.py`      - Multi-year synthetic data generation
     * `live_simulate_sensors.py` - Live stream and feedback replay modes
   * preprocessing/      → Data cleaning, state vector generation

     * `eda_cleaning.py`            - Data validation and EDA
     * `state_vector_preprocessing.py` - Forecast and RL input vector generation
   * modeling/

     * forecasting/               → LSTM and Random Forest forecasting

       * `train_forecaster.py`    - Forecast model training
       * `inference.py`           - Residual calculation and inference
     * reinforcement\_learning/   → Double DQN training, inference, and anomaly detection

       * `run_rl_inference.py`   - Inference using trained RL models
       * `train_dqn.py`            - RL agent training
       * `data_update_monitor.py`  - Feedback loop monitoring and retraining
     * utils/                    → Utility modules
     * `logger.py` - Logging and error tracking
     * `metrics.py` - Evaluation metrics calculations
     * `data_loader.py` - Data ingestion and preprocessing
     * `state_vector_builder.py` - State vector construction for ML inputs

2. /config/

   * security/                → Data sanitization and artifact cleaning

     * `clean_sensitive_artifacts.py` - Secure artifact cleanup
   * `env_config.py`            - Path management and config loading
   * `state_vector_config.yaml` - Feature mapping and reward logic
   * `state_vector_input_schema.json` - Input validation schema

3. /data/

   * `BIMv3_DATA/`                   - GDB, sensor schema, NOAA structure
   * `Simulated_IoT_historical/`     - Streaming, Replay, Forecasts, Drift
   * `DeepQ/ForecastResults/`        - Forecast and inference results
   * `DeepQ/models/`                 - Trained LSTM and RL models
   * `ForecastsDrift/`               - Drift logs and analysis outputs

4. /logs/

   * `pipeline_run_summary.csv`   - Comprehensive run log
   * `model_performance.log`      - RL training and evaluation logs
   * `diagnostics/`               - Plot outputs and diagnostics
   * `secure_error_log.txt`       - Sanitized error logs

5. /tests/

   * `test_data_update_monitor.py` - Feedback loop testing
   * `test_rl_env.py` - RL environment stability testing
   * `test_train_pipeline_orchestrator.py` - End-to-end pipeline execution tests
   * `test_inference_cli.py` - Inference module CLI tests
   * `test_eda_cleaning.py` - EDA module validation
   * `test_forecasting_module.py` - Forecast model validation
   * `test_train_dqn.py` - RL training unit tests
   * `test_serve_model.py` - API server endpoint tests

6. /docs/

   * `usage_instruction.md`      - Operational guidance
   * `RELEASE_NOTES_v1.3.x.md`   - Changelog for v1.3.x series
   * `bimv3_schema.md`           - Schema structure and validation
   * `script_headers/`           - Modular script breakdown

7. /tools/

   * dashboard\_server.py       - Real-time visualization server for diagnostics and inference

   * diagnostics/              → Data validation and preprocessing checks

     * `check_header_safety.py` - Verifies data headers
     * `fix_datetime_shadowing.py` - Resolves timestamp conflicts
     * `simulate_diagnostic.py` - Simulation data integrity checks

   * visualizations/           → Forecast and RL analysis visualizations

     * `confusion_matrix_overlay.py` - Forecast vs. inference confusion matrix
     * `forecast_and_inference_plotter.py` - Forecast vs. inference trend plots
     * `forecast_drift_tracker.py` - Drift analysis
     * `model_performance_plots.py` - RL training diagnostics
     * `reward_distribution_plotter.py` - RL reward distribution visualizations
     * `reward_trend_change_detector.py` - RL reward trend analysis
     * `sensor_load_plotter.py` - Sensor load distribution plots
     * `training_diagnostics_plotter.py` - RL training diagnostic visualization

   * `Dockerfile`                - Secure container build

   * `run_docker.sh`             - Complete pipeline deployment

8. /docker/

   * Dockerfile                - Multi-stage container build
   * run\_docker.sh             - Complete pipeline deployment

9. /security/

   * clean\_sensitive\_artifacts.py - Secure data sanitization and artifact removal

10. /app/

    * React dashboard           - Frontend with data upload, visualization
    * React dashboard (React + Tailwind + Esri SDK)

──────────────────────────────────────
EXECUTION FLOW:
──────────────────────────────────────

* Full pipeline execution via `full_pipeline_runner.py` or `Makefile`
* Modular execution via `Makefile` targets (simulate, preprocess, forecast, train-rl, infer)
* API endpoints (`serve_model.py`): `/predict`, `/run-training`, `/model-metrics`
* Real-time streaming and replay modes (`live_simulate_sensors.py`)
* Drift analysis and feedback loop monitoring (`data_update_monitor.py`)

──────────────────────────────────────
NOTES:
──────────────────────────────────────

* Data paths are modularized for forecast, inference, and drift outputs.
* Real-time streaming and replay modes operational in v1.3.6.
* API endpoints (`serve_model.py`) provide access to `/predict`, `/run-training`, and `/model-metrics`.
* Complete pipeline execution available via `Makefile` (Beta) and `run_docker.sh` (Pending full testing).

──────────────────────────────────────
END OF RELEASE FILE
