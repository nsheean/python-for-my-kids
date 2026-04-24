# Thesis Appendix: BIMv3 Pipeline Walkthrough (v1.3.6) [Archived]

Status: Historical reference.  
Scope: Documents the v1.3.6 thesis pipeline.  
Authority: Superseded by current developer guides.

For the active, versioned runbook see:
- `docs/guides/pipeline/00_overview.md`
- `docs/ARCHITECTURE.md`
- `CHANGELOG.md`

Do not modify this appendix except to fix broken links. Keep narrative intact for historical traceability.

===============================================================================
BIMv3 Pipeline Walkthrough (v1.3.6)
Author: Nathanael Sheean
Date: May 2025
===============================================================================
 
This document provides a complete and version-verified breakdown of the BIMv3
Federated AI Pipeline as executed in its final form (v1.3.6). It includes all 
scripts, modules, and logic flows used during simulation, preprocessing, model 
training, inference, diagnostics, and feedback-based re-simulation. 
 
Where applicable, earlier script versions and deprecated modules are acknowledged 
to trace the architectural evolution toward the final deployment structure. All 
outputs, retraining cycles, and feedback mechanisms are reproducible and tracked 
in centralized logs and diagnostic folders.
 
Each section below reflects one major functional layer in the system.
 
-------------------------------------------------------------------------------
1. SIMULATION LAYER – Synthetic IoT Sensor Generation (Historical + Feedback-Looped)
-------------------------------------------------------------------------------
 
This layer creates realistic, multi-year panel-level sensor data that mimics the 
behavior of building infrastructure under various environmental, occupancy, and 
operational conditions. It is the foundational source of training and evaluation 
data for all downstream modules, including forecasters, anomaly detection agents, 
and retraining pipelines.
 
1.1 simulate_sensors.py  
    - Purpose:
        ▸ Generate synthetic multi-year panel-level IoT sensor data for Amp_Load,
          HVAC faults, occupancy, and temperature, using NOAA and BIM metadata.
 
    - Inputs:
        ▸ NOAA weather data (CSV)
        ▸ Panel metadata: `PANELS_CSV_PATH` (includes panel_id, floor_level, elevation)
        ▸ Configuration from `env_config.py` and `state_vector_config.yaml`
 
    - Behavior:
        ▸ For each month between start and end year:
            ▹ Loops through all panel_ids
            ▹ Simulates realistic Amp_Load based on:
                - Hourly temperature interpolation (TMIN/TMAX)
                - Occupancy model
                - Fault modifiers (HVAC fault multipliers, snow/precip flags)
            ▹ Injects randomness with controlled reproducibility (seeded)
        ▸ Stores fault indicators and panel metadata alongside Amp_Load
 
    - Outputs:
        ▸ `data/Simulated_IoT_historical/Sensor_Stream_YYYYMM.csv`
        ▸ Includes:
            ▹ Amp_Load, Fault_Active, Occupancy_Level, TMAX, TMIN, PRCP, SNOW
            ▹ Latitude_y, Longitude_x, Elevation_z, panel_type, floor_level
 
    - Role in Pipeline:
        ▸ Entry point for synthetic data generation
        ▸ Forms the basis of all downstream LSTM and RL state vectors
 
    - Historical Development:
        ▸ Introduced in v1.0.0 with static profiles
        ▸ Enhanced in v1.3.2 with drift-aware HVAC faults and snow/occupancy modifiers
        ▸ Finalized in v1.3.6 to support live streaming via `live_simulate_sensors.py`
 
1.2 eda_cleaning.py  
    - Purpose:
        ▸ Clean and validate all monthly synthetic sensor CSVs from the simulation stage.
        ▸ Remove corrupted, NaN, or structurally incomplete rows prior to state vector encoding.
 
    - Inputs:
        ▸ Folder of `Sensor_Stream_*.csv` files from `simulate_sensors.py`
        ▸ Feature list from `state_vector_config.yaml`
 
    - Behavior:
        ▸ Iterates through all monthly CSVs:
            ▹ Drops rows with any NaNs in required features
            ▹ Checks for column mismatch, null-only columns, and corrupted timestamps
            ▹ Logs row count before/after cleaning
        ▸ Keeps only valid and schema-compliant files
        ▸ Optionally trims rows with static or all-zero Amp_Load values
 
    - Outputs:
        ▸ Cleaned monthly files saved as:
            ▹ `data/Simulated_IoT_cleaned/Sensor_Stream_<YYYYMM>_clean.csv`
        ▸ `eda_log.csv` – summary of row counts and drop rates by month
 
    - Role in Pipeline:
        ▸ Provides high-integrity input data for downstream LSTM forecasting
        ▸ Eliminates early propagation of null vectors or corrupted rows
 
    - Historical Development:
        ▸ Replaces `data_cleaning.py` from v1.2.x
        ▸ Formalized in v1.3.5 with integrated logging and schema validation
        ▸ Finalized in v1.3.6 with support for both forecast and RL preprocessing compatibility
 
1.3 simulation_diagnostics_plotter.py  
    - Purpose:
        ▸ Visually verify the realism and variability of synthetic sensor outputs.
        ▸ Confirm that simulation produces plausible panel behaviors across weather, occupancy, and faults.
 
    - Inputs:
        ▸ Cleaned CSVs from `eda_cleaning.py`
        ▸ Panel metadata (e.g., location, elevation, panel_type)
        ▸ Config from `env_config.py` and `state_vector_config.yaml`
 
    - Behavior:
        ▸ For each month and panel_type:
            ▹ Plots Amp_Load over time
            ▹ Highlights occupancy level overlays
            ▹ Annotates fault intervals and seasonal transitions
        ▸ Additional charts:
            ▹ Distribution of Amp_Load across temperature bins
            ▹ Elevation vs. average load scatterplot
        ▸ Flag outliers or static panels for debugging
 
    - Outputs:
        ▸ Diagnostic plots saved to `PLOTS_FOLDER/simulation_diagnostics/`
        ▸ Includes:
            ▹ `Amp_Load_vs_Temperature_<month>.png`
            ▹ `Occupancy_and_Load_<panel_type>.png`
            ▹ `Fault_Timeline_<panel_id>.png`
        ▸ Summary CSV of flagged anomalies (optional)
 
    - Role in Pipeline:
        ▸ Confirms simulation realism before forecasting or inference
        ▸ Supports iterative simulation tuning (e.g., for HVAC profiles)
 
    - Historical Development:
        ▸ Introduced in v1.3.0 as a QA tool
        ▸ Finalized in v1.3.6 with binning logic and fault overlays
 
-------------------------------------------------------------------------------
2. FORECASTING & RESIDUAL INFERENCE – LSTM Forecasting, Metrics, and Residual Analysis
-------------------------------------------------------------------------------
 
This layer transforms cleaned sensor data into structured time series suitable 
for supervised learning models. It trains LSTM networks to predict Amp_Load behavior 
across different panel types, seasons, and occupancy patterns. Inference results 
are then compared to observed values to compute residuals and support downstream 
drift monitoring and RL agent training.
 
2.1 state_vector_preprocessing.py  
    - Purpose:
        ▸ Construct time-aligned, feature-rich state vectors for both forecasting and RL agents.
        ▸ Apply windowing, normalization, one-hot encoding, and contextual feature joining.
 
    - Inputs:
        ▸ Cleaned sensor data files:
            ▹ `Sensor_Stream_<YYYYMM>_clean.csv`
        ▸ Panel metadata (`PANELS_CSV_PATH`)
        ▸ Configured feature schema from `state_vector_config.yaml`
 
    - Behavior:
        ▸ Applies sliding window feature engineering:
            ▹ Uses window size defined in config (e.g., 3-step lag)
            ▹ Computes z-scores for Amp_Load and Temperature
        ▸ Joins contextual features: elevation, panel_type, floor_level
        ▸ Encodes categorical fields (e.g., HVAC_Status, panel_type) as one-hot vectors
        ▸ Drops rows with all-zero windows or NaN after shifting
        ▸ Supports residual-aware mode (merging with LSTM forecast outputs)
 
    - Outputs:
        ▸ Forecast-ready vectors:
            ▹ `data/StateVectors/forecast_Amp_Load_<YYYYMM>.csv`
        ▸ Inference-ready residuals (optional)
        ▸ RL-ready training input:
            ▹ `data/StateVectors/rl_Amp_Load_<YYYYMM>.csv`
 
    - Role in Pipeline:
        ▸ Provides input format for both `train_forecaster.py` and `train_dqn.py`
        ▸ Ensures feature consistency and ordering across models
        ▸ Filters corrupted windows early in the pipeline
 
    - Historical Development:
        ▸ Built in v1.3.2 to replace static state builders
        ▸ Extended in v1.3.4 to merge residuals from `train_forecaster.py`
        ▸ Finalized in v1.3.6 with CLI override support and automatic feature alignment
 
2.2 train_forecaster.py  
    - Purpose:
        ▸ Train panel-specific LSTM (or optional Random Forest) models to forecast Amp_Load 
          using structured state vectors and contextual features.
 
    - Inputs:
        ▸ Forecast-ready vectors from `state_vector_preprocessing.py`:
            ▹ `forecast_Amp_Load_<YYYYMM>.csv`
        ▸ Feature schema from `state_vector_config.yaml`
        ▸ CLI arguments: model type, output folder, forecast window size, residual mode
 
    - Behavior:
        ▸ Loads per-month training data and groups by panel_type
        ▸ Trains either:
            ▹ LSTM model (default) – sequential Keras model with dropout, patience, and early stop
            ▹ Random Forest regressor – used for benchmarking
        ▸ Saves:
            ▹ Model (`*.keras` or `.joblib`)
            ▹ Forecast results with residuals: `forecast_Amp_Load_<YYYYMM>.csv`
        ▸ Automatically computes:
            ▹ MAE, RMSE, MSE, R²
            ▹ Wasserstein drift score vs. prior month
 
    - Outputs:
        ▸ `data/Simulated_IoT_historical/Forecasts/forecast_Amp_Load_<YYYYMM>.csv`
        ▸ `models/forecast_model_<sensor_type>_<timestamp>.keras` or `.joblib`
        ▸ `forecast_metrics_log.csv` – evaluation summary
        ▸ `forecast_drift_log.csv` – drift detection summary
 
    - Role in Pipeline:
        ▸ Provides per-panel_type predictions for Amp_Load
        ▸ Supplies residuals to RL training via `inference.py` or merged vectors
 
    - Historical Development:
        ▸ Replaced `forecast_module.py` in v1.3.2
        ▸ Gained drift calculation and RF mode in v1.3.4
        ▸ Finalized in v1.3.6 with CLI modularity and model export paths
 
2.3 metrics.py  
    - Purpose:
        ▸ Compute post-training forecast metrics and detect performance drift
          based on statistical divergence and panel-level grouping.
 
    - Inputs:
        ▸ Forecast CSVs from `train_forecaster.py`:
            ▹ `forecast_Amp_Load_<YYYYMM>.csv`
        ▸ Configuration from `state_vector_config.yaml`
 
    - Behavior:
        ▸ Calculates per-panel-type and per-month:
            ▹ MAE, RMSE, R²
            ▹ Drift via Wasserstein distance from historical baseline
        ▸ Aggregates metrics across:
            ▹ Panel types, temperature bins, and occupancy levels
        ▸ Flags panels with performance degradation or excessive residual spread
 
    - Outputs:
        ▸ `forecast_metrics_log.csv`
        ▸ `forecast_drift_log.csv`
        ▸ Optional: temp-binned CSVs and drift-tagged panels for diagnostics
 
    - Role in Pipeline:
        ▸ Quantifies forecast quality and identifies targets for retraining or anomaly tracking
        ▸ Supports adaptive drift-triggered feedback paths
 
    - Historical Development:
        ▸ Developed alongside `train_forecaster.py` in v1.3.3
        ▸ Finalized in v1.3.6 with z-score tagging, drift flags, and grouped export logic
 
2.4 inference.py  
    - Purpose:
        ▸ Apply trained LSTM (or RF) forecast models to unseen panel data,
          compute residuals, and validate inference accuracy across months.
 
    - Inputs:
        ▸ Forecast-ready state vectors:
            ▹ `forecast_Amp_Load_<YYYYMM>.csv`
        ▸ Trained models:
            ▹ `.keras` (LSTM) or `.joblib` (RF) from `train_forecaster.py`
        ▸ `state_vector_config.yaml` for inference feature schema
 
    - Behavior:
        ▸ Loads and aligns each input file with its corresponding model
        ▸ Predicts `Amp_Load_pred` and computes:
            ▹ `Amp_Load_residual = Amp_Load_true - Amp_Load_pred`
            ▹ `Amp_Zscore` for residual normalization
        ▸ Bins residuals by time, temperature, and occupancy for diagnostics
        ▸ Ensures field alignment via column schema validation
 
    - Outputs:
        ▸ `data/Simulated_IoT_historical/ForecastResults/inference_Amp_Load_<YYYYMM>.csv`
        ▸ Fields include:
            ▹ Amp_Load_pred, Amp_Load_true, Amp_Load_residual
            ▹ TMAX, TMIN, Temp_Zscore, Amp_Zscore
            ▹ Occupancy_Level, HVAC_Status, Elevation_z, floor_level
 
    - Role in Pipeline:
        ▸ Feeds residual information to `data_update_monitor.py` and `train_dqn.py`
        ▸ Provides validation of model generalization and supports drift detection
 
    - Historical Development:
        ▸ Added in v1.3.3 to complete the forecast-inference loop
        ▸ Finalized in v1.3.6 with rolling inference logic, schema enforcement, and CLI
 
2.5 Excel + Manual Review Workflows  
    - Purpose:
        ▸ Supplement automated diagnostics with interpretive, visual, and exploratory
          analysis to detect anomalous behavior, identify drift onset, and evaluate 
          subgroup model performance.
        ▸ Facilitate figure generation, comparative scenario analysis, and interim 
          hypothesis validation outside of fixed script pipelines.
 
    - Inputs:
        ▸ `forecast_Amp_Load_*.csv`
        ▸ `inference_Amp_Load_*.csv`
        ▸ `forecast_metrics_summary.csv`, `forecast_CI_bounds.csv`
        ▸ Optional: intermediate outputs from `metrics.py` and drift logs
 
    - Behavior:
        ▸ Use Excel conditional formatting and filtering to:
            ▹ Highlight Amp_Load residuals > ±2.5σ
            ▹ Visualize R² by temperature bin or occupancy level
            ▹ Compare forecast vs. inference spread
        ▸ Annotate and classify error patterns by:
            ▹ Time of day, month, panel_type, HVAC usage
        ▸ Export pre-processed data for:
            ▹ Boxplot generation
            ▹ Panel type summary tables
            ▹ Scenario-based drift analysis
 
    - Outputs:
        ▸ Annotated Excel tables for use in:
            ▹ Chapter 3 visualizations and diagnostics
            ▹ Appendix D residual behavior summaries
        ▸ CSV exports used in:
            ▹ `training_diagnostics_plotter.py`
            ▹ `data_update_monitor.py` configuration and validation
 
    - Role in Pipeline:
        ▸ Provides interpretability bridge between raw outputs and academic conclusions
        ▸ Enables quality assurance before advancing to RL training or drift detection
        ▸ Supports iterative tuning and real-world analog scenario comparison
 
    - Historical Development:
        ▸ Incorporated formally in v1.3.3 as part of QA/QC staging between forecasting and RL
        ▸ Used to validate Figure 3.x (residual distributions by season)
        ▸ Became essential for panel-specific anomaly confirmation prior to feedback resimulation
 
-------------------------------------------------------------------------------
3. REINFORCEMENT LEARNING AGENT TRAINING – Forecast-Enriched Double DQN Architecture
-------------------------------------------------------------------------------
 
This layer trains reinforcement learning agents to detect anomalous operational
patterns using forecast-residual-enriched state vectors. The agent leverages a
Double DQN architecture with experience replay, target network updates, and Huber
loss to produce panel-specific control or flagging policies.
 
3.1 train_dqn.py  
    - Purpose:
        ▸ Train a Double DQN reinforcement learning agent to detect anomalous behavior 
          in electrical panel load patterns using forecast-informed state vectors.
 
    - Inputs:
        ▸ RL-ready state vectors:
            ▹ `rl_Amp_Load_<YYYYMM>.csv` from `state_vector_preprocessing.py`
        ▸ Residual-enriched features (merged or forecast-augmented)
        ▸ Configurations:
            ▹ `state_vector_config.yaml` – for feature schema and reward weights
            ▹ CLI flags – for window size, discount factor, logging, resume training, etc.
 
    - Behavior:
        ▸ Loads panel-level input data, filters out all-zero and NaN sequences
        ▸ Initializes forecast-aware `SensorEnv` environment using filtered vectors
        ▸ Builds and trains a Double DQN architecture using:
            ▹ Experience replay
            ▹ Target Q-network updates
            ▹ Huber loss for Q-value stabilization
        ▸ Logs metrics to TensorBoard and CSV:
            ▹ Episode reward, epsilon decay, average loss, Q-values
        ▸ Saves models:
            ▹ Final: `dqn_final_model.keras`
            ▹ Checkpoints: `dqn_checkpoint_episode_<n>.keras`
 
    - Outputs:
        ▸ `RL_MODEL_OUTPUT_FOLDER/`
            ▹ Trained model files (.keras)
            ▹ `rl_training_log.csv`
            ▹ `inference_runs/` subfolder for TensorBoard logs
 
    - Role in Pipeline:
        ▸ Reinforcement learning agent that uses forecast-informed state to learn 
          anomaly signatures and temporal deviations
        ▸ Output actions represent learned anomaly scores or control policy classes
 
    - Historical Development:
        ▸ Introduced in v1.3.0 with vanilla DQN
        ▸ Replaced with Double DQN and Huber loss in v1.3.4
        ▸ Finalized in v1.3.6 with CLI flexibility, filtering logic, and TensorBoard diagnostics
 
3.2 training_diagnostics_plotter.py  
    - Purpose:
        ▸ Visualize Double DQN training behavior across key metrics such as episode reward, 
          Q-value distribution, and epsilon decay.
 
    - Inputs:
        ▸ `rl_training_log.csv` – log of per-episode rewards, epsilon, avg_loss
        ▸ CLI parameters: `--log_csv`, `--output_dir`, `--plot_only` flags
 
    - Behavior:
        ▸ Loads training log into pandas DataFrame
        ▸ Generates time series and distribution plots:
            ▹ `reward_over_time.png` – episode reward progression
            ▹ `epsilon_decay.png` – exploration vs. exploitation trend
            ▹ `reward_histogram.png` – histogram of reward frequency with KDE overlay
        ▸ Annotates key transitions (e.g., early stopping points, epsilon floor)
 
    - Outputs:
        ▸ `PLOTS_FOLDER/rl_diagnostics/`
            ▹ `reward_over_time.png`
            ▹ `epsilon_decay.png`
            ▹ `reward_histogram.png`
 
    - Role in Pipeline:
        ▸ Supports interpretability and convergence tracking of the RL agent
        ▸ Verifies training stability across episodes and policy improvement
 
    - Historical Development:
        ▸ Introduced in v1.3.4 as an isolated RL diagnostics module
        ▸ Finalized in v1.3.6 with proper KDE overlay, CLI support, and clean academic styling
 
3.3 TensorBoard Integration  
    - Purpose:
        ▸ Provide real-time, interactive diagnostics during Double DQN training
          via TensorBoard visualizations of scalar metrics, distributions, and
          convergence behavior.
        ▸ Enhance interpretability of the agent’s learning process for both 
          debugging and academic analysis.
 
    - Inputs:
        ▸ Scalar logs from `train_dqn.py`
            ▹ episode_reward
            ▹ rolling_reward_avg
            ▹ avg_loss (Huber loss)
            ▹ epsilon
            ▹ q_value_mean
        ▸ Histogram logs (Q-value distribution over time)
 
    - Behavior:
        ▸ Live-streamed log files stored under:
            ▹ `RL_MODEL_OUTPUT_FOLDER/logs/rl_training_runs/`
        ▸ Tracked visualizations include:
            ▹ Time series of scalar metrics (reward, loss, epsilon)
            ▹ Histograms of Q-value output distributions
            ▹ Per-layer weight distributions (optional, if enabled)
        ▸ Diagnostic clues:
            ▹ Early plateauing of reward → poor exploration
            ▹ High Q-value variance → unstable agent
            ▹ Loss explosion or collapse → faulty gradient signals
 
    - Outputs:
        ▸ TensorBoard-readable log directory (`event*` files)
        ▸ Optional TensorBoard screenshots or exports for thesis figures
 
    - Role in Pipeline:
        ▸ Supports convergence tracking across long training runs
        ▸ Enables detection of training anomalies not obvious in raw logs
        ▸ Used to produce diagnostic comparisons (e.g., yellow vs blue run in thesis)
 
    - Historical Development:
        ▸ Scalar logging added in v1.3.0
        ▸ Histogram logging introduced in v1.3.2
        ▸ Finalized in v1.3.6 with structured folder logic and episode tagging
 
-------------------------------------------------------------------------------
4. FEEDBACK MONITORING & DRIFT TRIGGERING – Residual Drift Detection and Adaptive Feedback
-------------------------------------------------------------------------------
 
This layer detects performance degradation or contextual shift in the behavior of
panel-level forecasts and inference results. When drift is detected, the system
can optionally trigger retraining of models or resimulation of updated conditions,
thereby enabling a closed-loop feedback mechanism for digital twin resilience.
 
4.1 data_update_monitor.py  
    - Purpose:
        ▸ Monitor the `SENSORS_FC` feature class for row count changes that may indicate 
          new data availability, model drift, or sensor updates.
        ▸ Trigger retraining or feedback simulation based on update detection.
 
    - Inputs:
        ▸ ArcGIS-connected sensor table (`SENSORS_FC`) via `arcpy`
        ▸ Local record of last known sensor count (`last_sensor_count.txt`)
        ▸ Configuration from `env_config.py`
 
    - Behavior:
        ▸ Queries current row count from ArcGIS feature class
        ▸ Compares with local cache
            ▹ If increase detected:
                ▹ Triggers `train_pipeline_orchestrator.py` via `subprocess.run`
                ▹ Logs update timestamp and trigger result
            ▹ If no change, exits without action
        ▸ Logs all activity and warnings to diagnostics folder
 
    - Outputs:
        ▸ `forecast_trigger_log.csv` – time, trigger status, and row change delta
        ▸ Log flush output via `flush_logger()`
 
    - Role in Pipeline:
        ▸ Acts as a real-time or scheduled monitor for pipeline activation
        ▸ Enables responsive retraining when infrastructure conditions change
 
    - Historical Development:
        ▸ Built in v1.3.4 to interface with simulated ArcGIS feature classes
        ▸ Finalized in v1.3.6 with logging and subprocess-based orchestration trigger
 
4.2 live_simulate_sensors.py  
    - Purpose:
        ▸ Simulate real-time or retroactive (replay) sensor data streaming for individual 
          panels or the full building.
        ▸ Supports adaptive feedback loop regeneration when model drift is detected.
 
    - Inputs:
        ▸ Panel metadata (`PANELS_CSV_PATH`)
        ▸ NOAA weather CSVs
        ▸ CLI arguments:
            ▹ `--mode stream` or `--mode replay`
            ▹ `--month`, `--year`, `--duration` for time selection
            ▹ `--parallel` to enable concurrent panel simulation
 
    - Behavior:
        ▸ If `stream` mode:
            ▹ Simulates hourly updates for current or specified month
            ▹ Saves a rolling CSV every few hours for incremental feedback
        ▸ If `replay` mode:
            ▹ Regenerates synthetic data for drift-flagged months only
            ▹ Ensures alignment with previously simulated weather trends
        ▸ Applies the same Amp_Load simulation logic as `simulate_sensors.py` with:
            ▹ HVAC faults, snow/PRCP flags, occupancy modifiers
            ▹ Interpolation and smoothing for realistic behavior
 
    - Outputs:
        ▸ `data/Simulated_IoT_historical/Stream/`:
            ▹ `Sensor_Stream_<YYYYMM>_partial_<DDHH>.csv` – stream outputs
            ▹ `Sensor_Stream_<YYYYMM>_replay.csv` – replay outputs (if triggered)
        ▸ Execution log and summary report
 
    - Role in Pipeline:
        ▸ Provides real-time or retroactive synthetic data during drift feedback
        ▸ Enables on-demand re-entry into the full forecast + RL loop
 
    - Historical Development:
        ▸ Introduced in v1.3.4 for feedback testing
        ▸ Extended in v1.3.5 with replay mode
        ▸ Finalized in v1.3.6 with ThreadPoolExecutor parallelization and partial CSV streaming
 
4.3 Federated Readiness and Trigger Path Logic  
    - Purpose:
        ▸ Ensure that the feedback pipeline supports selective, modular retraining
          of panels, clusters, or sensor types without retraining the entire system.
        ▸ Lay the foundation for scalable deployment across infrastructure units 
          in a federated learning or multi-agent control paradigm.
 
    - Inputs:
        ▸ `forecast_drift_log.csv` with grouped flags by:
            ▹ panel_id
            ▹ panel_type
            ▹ floor_level
            ▹ temperature_bin
        ▸ Optional: building zone maps, HVAC circuit grouping
 
    - Behavior:
        ▸ Identifies retraining units (panels or clusters) based on drift grouping
        ▸ Maps each trigger event to:
            ▹ LSTM retraining (forecast-focused)
            ▹ RL retraining (behavioral pattern recognition)
            ▹ Resimulation (synthetic data update)
        ▸ Flags each panel for targeted processing, not global retraining
 
    - Example:
        ▸ A localized drift event affecting "panel_type: HVAC" on floors 2 and 3 
          triggers a forecast retraining only for HVAC-class panels in that range.
        ▸ RL retraining is restricted to those with similar elevation_z and occupancy level.
 
    - Role in Pipeline:
        ▸ Supports modular execution and resource-aware training in edge environments
        ▸ Ensures retraining is efficient, reproducible, and geographically contextual
        ▸ Enables migration to multi-agent RL in future versions of BIMv3
 
    - Future Extensions:
        ▸ Integrate federated averaging for independent model updates
        ▸ Use semantic metadata (e.g., BIM-GIS-RDF) to group agents for collaborative learning
        ▸ Enable edge-node scheduling via Makefile or GitHub Actions once containerized retraining is finalized
 
    - Historical Development:
        ▸ Trigger flags were initially applied globally in v1.3.1
        ▸ In v1.3.4, the system gained awareness of spatial and semantic grouping
        ▸ v1.3.6 supports trigger logic for grouped panel types and elevation strata
 
-------------------------------------------------------------------------------
5. DEPLOYMENT, CI/CD, AND CONTAINERIZATION – Modular Automation and Edge Inference
-------------------------------------------------------------------------------
 
This layer is designed to deploy trained models and inference logic to containerized
environments, allowing BIMv3 to function on centralized servers or edge devices such
as gateways, microcontrollers, or HVAC relay panels. While core training is complete,
these deployment modules are under active development as of v1.3.6.
 
5.1 serve_model.py  
    - Purpose:
        ▸ Provide a RESTful API interface for running inference, validating state vectors, 
          uploading CSVs, and triggering training inside a Dockerized container.
        ▸ Intended for future integration with live inference dashboards or batch 
          scheduling platforms.
 
    - Inputs:
        ▸ `trained_rl_model.keras` or `forecast_lstm_model.keras`
        ▸ JSON or CSV requests (via POST)
        ▸ `state_vector_input_schema.json` (for feature validation)
 
    - Behavior:
        ▸ Endpoints:
            ▹ `/predict` – return prediction from model given feature vector
            ▹ `/upload-csv` – receive and save new inference dataset
            ▹ `/validate-csv` – check input CSV against config schema
            ▹ `/model-metrics` – return stored training/inference metrics
            ▹ `/run-training` – launch full pipeline orchestrator
        ▸ Logs inference request and returns status+output
 
    - Outputs:
        ▸ JSON responses, prediction logs, pipeline triggers
 
    - Role in Pipeline:
        ▸ Intended for containerized deployment; currently beta
        ▸ Bridges CLI-based architecture with web or API clients
 
    - Status (v1.3.6):
        ▸ Functional endpoints exist; no authentication or async queueing
        ▸ Not production-hardened; under development
 
    - Historical Development:
        ▸ Framework scaffolded in v1.3.3
        ▸ API definitions finalized in v1.3.6 for testing and thesis purposes
 
5.2 run_docker.sh  
    - Purpose:
        ▸ Serve as Docker entrypoint to build and run BIMv3 models and serve API endpoints.
        ▸ Automates container launch, environment injection, and mount setup.
 
    - Inputs:
        ▸ `.env` file with local environment variable definitions
        ▸ Docker image tags, model folders, and optional port override
 
    - Behavior:
        ▸ If `--direct` flag is passed:
            ▹ Runs container using `docker run` with interactive or detached flags
        ▸ Else:
            ▹ Uses `docker-compose` with `docker-compose.yml`
        ▸ Maps volume for model input/output and logging
        ▸ Configurable user and permissions for HPC or edge-safe execution
 
    - Outputs:
        ▸ Running container serving `serve_model.py` API on port 8501
        ▸ Mounted logs, saved models, and response JSONs
 
    - Role in Pipeline:
        ▸ Used in thesis for simulated Docker deployment (incomplete)
        ▸ Enables lightweight edge testing
 
    - Status (v1.3.6):
        ▸ Beta – Functional for API and model mounting
        ▸ Not yet integrated with Makefile or full CI/CD test harness
 
    - Historical Development:
        ▸ Originally `launch_stack.sh`, renamed in v1.3.6 for Docker alignment
        ▸ First used for demo deployment in thesis architecture diagrams
 
5.3 Makefile  
    - Purpose:
        ▸ Provide a declarative task interface for running BIMv3 scripts modularly,
          supporting batch execution, CI integration, and developer reproducibility.
 
    - Inputs:
        ▸ No arguments directly; uses hardcoded `python3` calls for each stage
 
    - Behavior:
        ▸ Targets:
            ▹ simulate
            ▹ preprocess
            ▹ forecast
            ▹ infer
            ▹ drift
            ▹ train-rl
            ▹ plot-rl
            ▹ all
        ▸ Targets call relevant scripts in sequence or isolation
 
    - Outputs:
        ▸ Standard output, CSVs, and logs from executed scripts
 
    - Role in Pipeline:
        ▸ Enables staged execution in CI/CD pipelines or local testing
        ▸ Serves as fallback if `run_docker.sh` is unavailable
 
    - Status (v1.3.6):
        ▸ Beta – Fully functional but lacks:
            ▹ Dependency resolution
            ▹ CLI arg injection
            ▹ Target conditionals
        ▸ Planned for full CI/GitHub Actions support in v1.4.x
 
    - Historical Development:
        ▸ Introduced in v1.3.3 as reproducibility scaffold
        ▸ Extended in v1.3.5; stabilized for thesis run in v1.3.6
 
5.4 Deployment Readiness Summary  
    - Purpose:
        ▸ Summarize current deployment capabilities of BIMv3 v1.3.6 and assess readiness 
          for full-stack Docker-based or edge-device deployment.
 
    - Confirmed Container-Ready Modules:
        ▸ `simulate_sensors.py`
        ▸ `eda_cleaning.py`
        ▸ `simulation_diagnostics_plotter.py`
        ▸ `state_vector_preprocessing.py`
        ▸ `train_forecaster.py`
        ▸ `metrics.py`
        ▸ `inference.py`
        ▸ `train_dqn.py`
        ▸ `training_diagnostics_plotter.py`
 
    - Partial / Incomplete Modules:
        ▸ `serve_model.py` – functional API, but lacks security, queuing, and error handling  
        ▸ `run_docker.sh` – works for basic launches, but lacks orchestration logic  
        ▸ `Makefile` – defines all targets, but lacks chaining, conditional execution, and CI hooks
 
    - Edge AI Compatibility:
        ▸ `.keras` models exportable to TensorFlow Lite
        ▸ `inference.py` supports low-memory execution on edge platforms (e.g., Jetson)
        ▸ Forecast models can be applied offline; full retraining still CPU/GPU dependent
 
    - CI/CD Readiness:
        ▸ Logs and models are hash-verified and version-tagged
        ▸ Pipeline stages are reproducible using consistent configs and Make targets
        ▸ Git-based tracking, but no automated GitHub Actions or test matrix yet
 
    - Remaining for v1.4:
        ▸ Harden API with async job queue and retry logic
        ▸ Complete Docker Compose integration with health checks
        ▸ Expand Makefile to support dependency checking, drift-response reentry, and CI
 
    - Historical Development:
        ▸ Deployment design modularized in v1.3.0
        ▸ Containerization reached minimum viable state by v1.3.5
        ▸ v1.3.6 adds feedback loop streaming, edge inference, and reproducibility verification
 
-------------------------------------------------------------------------------
6. EXECUTION FLOW SUMMARY – Modular Call Chain and Script Dependencies
-------------------------------------------------------------------------------
 
This section summarizes the canonical execution order of the BIMv3 v1.3.6 pipeline.
Each script or module is shown in dependency order, from data simulation through
drift-based feedback. Optional branches are marked, and beta-stage components are
included for completeness.
 
Order of Execution:
───────────────────────────────────────────────────────────────────────────────
1. simulate_sensors.py  
    → Raw synthetic panel-level IoT sensor data generated
 
2. eda_cleaning.py  
    → Removes corrupted/null rows and verifies feature completeness
 
3. simulation_diagnostics_plotter.py  
    → Validates simulation quality via visual diagnostics
 
4. state_vector_preprocessing.py  
    → Constructs sliding time window feature vectors for forecasting and RL
 
5. train_forecaster.py  
    → Trains LSTM models to forecast Amp_Load
 
6. metrics.py  
    → Evaluates MAE, RMSE, and R² by group; flags instability
 
7. inference.py  
    → Applies LSTM to new or unseen sequences and computes residuals
 
8. data_update_monitor.py  
    → Detects drift in inference residuals; logs trigger events
 
─── Optional Feedback Branch (if drift detected) ──────────────────────────────
    9a. live_simulate_sensors.py  
        → Regenerates synthetic data for drifted panels
 
    9b. state_vector_preprocessing.py  
        → Reprocessed state vectors using new data
 
    9c. train_forecaster.py  
        → Retrains LSTM model if forecast drift significant
 
───────────────────────────────────────────────────────────────────────────────
10. train_dqn.py  
    → Trains RL agent using forecast-enriched state vectors
 
11. training_diagnostics_plotter.py  
    → Plots episode reward, loss, and Q-value metrics
 
12. TensorBoard (internal, optional)  
    → Streams training diagnostics for live review
 
───────────────────────────────────────────────────────────────────────────────
13. run_docker.sh or Makefile  
    → Automates execution flow across all stages (WIP)
 
14. serve_model.py (optional)  
    → Placeholder API for deployment of inference or control models
 
-------------------------------------------------------------------------------
7. DEPRECATED AND REMOVED SCRIPTS – Legacy Modules and Replaced Components
-------------------------------------------------------------------------------
 
This section identifies scripts that were removed, renamed, or refactored out of 
the final BIMv3 v1.3.6 execution path. These entries are retained here for version 
control history and academic transparency but are no longer used in any production
runs.
 
7.1 data_cleaning.py  
    ▸ Status: Replaced  
    ▸ Superseded by: `eda_cleaning.py`  
    ▸ Reason: Original script lacked diagnostics and filtering logic needed to validate 
              simulation output; provided only basic NaN removal without visualization.
 
7.2 forecast_module.py  
    ▸ Status: Replaced  
    ▸ Superseded by: `train_forecaster.py` + `metrics.py`  
    ▸ Reason: Monolithic architecture made testing, validation, and configuration difficult. 
              Split into modular forecast training and evaluation components.
 
7.3 forecast_and_inference_plotter.py  
    ▸ Status: Deprecated  
    ▸ Superseded by: `simulation_diagnostics_plotter.py`, `training_diagnostics_plotter.py`, 
                     and manual Excel workflows  
    ▸ Reason: Original design merged forecast and inference evaluation logic, creating 
              logical ambiguity and poor separation of concerns. Residual analysis is 
              now modular and grouped by purpose and temporal mode.
 
7.4 launch_stack.sh  
    ▸ Status: Renamed  
    ▸ Superseded by: `run_docker.sh`  
    ▸ Reason: Name changed in v1.3.6 to better reflect Docker-first architecture. Original 
              version lacked RL integration and recovery logic.
 
7.5 forecast_residual_plotter.py  
    ▸ Status: Removed  
    ▸ Superseded by: metrics-driven evaluation and Excel-based review  
    ▸ Reason: Early script used static scatterplots with limited diagnostic power. Replaced 
              by grouped statistical summaries and visual overlays in thesis deliverables.
 
7.6 temp_state_builder.py  
    ▸ Status: Abandoned prototype  
    ▸ Superseded by: `state_vector_preprocessing.py`  
    ▸ Reason: Used during early experimentation with LSTM windows; lacked alignment logic, 
              config injection, and schema validation.
 
Note:
All deprecated scripts have been moved to the `/archive/` folder and are not included 
in the current pipeline configuration. They remain under Git version history for review.
