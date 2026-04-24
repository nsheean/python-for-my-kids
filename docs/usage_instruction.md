# BIMv3 Usage Instructions – Adaptive AI Digital Twin Infrastructure

Author: Nathanael Sheean  
Version: Refer to `VERSION.txt` for the current version.  
Last updated: See commit history for details.

──────────────────────────────────────
OVERVIEW:
──────────────────────────────────────

This document provides comprehensive usage guidelines for operating the BIMv3 v1.3.6 end-to-end digital twin system. The platform includes simulation, preprocessing, forecasting, anomaly detection, and reinforcement learning workflows, structured for facility-scale and urban-scale infrastructure using adaptive AI.

All instructions adhere to reproducibility standards and DevOps best practices for pipeline automation, modular execution, and API integration.

──────────────────────────────────────
PIPELINE OVERVIEW:
──────────────────────────────────────

BIMv3 v1.3.6 is structured as a modular, adaptive AI pipeline with the following execution flow:

1. Data Simulation:

   * Synthetic IoT sensor data generation using `simulate_sensors.py`.
   * Live and replay modes through `live_simulate_sensors.py`.

2. Data Preprocessing:

   * EDA cleaning (`eda_cleaning.py`) and state vector construction (`state_vector_preprocessing.py`).

3. Forecasting:

   * Model training (`train_forecaster.py`) and residual calculation (`inference.py`).

4. Reinforcement Learning:

   * Double DQN training (`train_dqn.py`) and drift-triggered retraining (`data_update_monitor.py`).

5. Inference and Feedback Loop:

   * Real-time inference via `serve_model.py`.
   * Feedback-looped resimulation for detected drift using `live_simulate_sensors.py` in replay mode.

6. Modular Execution:

   * Modular pipeline execution via `Makefile` or CLI commands.

7. Docker Deployment:

   * End-to-end deployment using `run_docker.sh` (Beta, pending full validation).

──────────────────────────────────────

1. ENVIRONMENT SETUP:
   ──────────────────────────────────────

### REQUIREMENTS:

* **Python 3.11.10**
* **Node.js 18+**
* **Docker Engine 24+**
* **CUDA 11.8 / cuDNN 8.6** (for GPU inference)
* **Esri ArcGIS Pro 3.2+** (for geodatabase export, simulation input)

### CORE PYTHON DEPENDENCIES:

```bash
tensorflow==2.15.0
pandas
numpy
scikit-learn
openpyxl
flask
gunicorn
requests
sqlalchemy
matplotlib
seaborn
gym
pyyaml
```

### SETUP INSTRUCTIONS:

```bash
# Create and activate virtual environment
python -m venv bimv3-env
source bimv3-env/bin/activate  # Windows: .\bimv3-env\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Optional: Developer tools
pip install -r requirements-dev.txt
```

### INITIALIZE REACT FRONTEND:

```bash
cd app
npm install
```

──────────────────────────────────────
2\. RUN IoT SENSOR SIMULATION:

Generate synthetic IoT sensor data:

```bash
python scripts/simulation/simulate_sensors.py
```

Execute live streaming and replay modes:

```bash
python scripts/simulation/live_simulate_sensors.py --mode stream --month 5 --year 2025 --parallel
python scripts/simulation/live_simulate_sensors.py --mode replay --duration 6
```

Data paths:

* Streaming outputs: `data/Simulated_IoT_historical/Stream/`
* Replay outputs: `data/Simulated_IoT_historical/Replay/`
  ──────────────────────────────────────

Generate synthetic IoT sensor data:

```bash
python scripts/simulation/simulate_sensors.py
```

Execute live streaming and replay modes:

```bash
python scripts/simulation/live_simulate_sensors.py --mode stream
python scripts/simulation/live_simulate_sensors.py --mode replay
```

Output data is saved in:

```
data/Simulated_IoT_historical/Sensor_Data_<timestamp>.csv
```

──────────────────────────────────────
3\. DATA PREPROCESSING:
──────────────────────────────────────

### EDA Cleaning:

```bash
python scripts/preprocessing/eda_cleaning.py
```

### State Vector Generation:

```bash
python scripts/preprocessing/state_vector_preprocessing.py
```

Data paths:

* `data/processed/state_vectors/`
* `logs/pipeline_run_summary.csv`

──────────────────────────────────────
4\. TRAIN FORECASTING MODEL:
──────────────────────────────────────

Train LSTM or Random Forest model:

```bash
python scripts/modeling/forecasting/train_forecaster.py
```

Model outputs:

* `data/Simulated_IoT_historical/DeepQ/models/trained_forecast_model/`
* `data/Simulated_IoT_historical/DeepQ/training_results.csv`

──────────────────────────────────────
5\. TRAIN DOUBLE DQN MODEL:

Train reinforcement learning agent:

```bash
python scripts/modeling/reinforcement_learning/train_dqn.py
```

Optional feedback loop logic based on detected drift:

```bash
python scripts/preprocessing/state_vector_preprocessing.py
python scripts/modeling/forecasting/train_forecaster.py
python scripts/simulation/live_simulate_sensors.py --mode replay
```

──────────────────────────────────────

Train reinforcement learning agent:

```bash
python scripts/modeling/reinforcement_learning/train_dqn.py
```

Output logs and checkpoints:

* `logs/model_performance.log`
* `logs/pipeline_run_summary.csv`
* `data/Simulated_IoT_historical/DeepQ/models/rl_models/`

──────────────────────────────────────
6\. RUN COMPLETE PIPELINE:

The complete pipeline can be executed using the Makefile. This includes simulation, preprocessing, forecasting, RL training, and feedback-looped inference:

```bash
make all
```

Individual targets can also be executed:

```bash
make simulate
make preprocess
make forecast
make train-rl
make infer
```

**NOTE:** Modular execution and feedback loop retraining are marked as Beta and pending further testing.
──────────────────────────────────────

Execute the full pipeline using Makefile:

```bash
make all
```

Run individual modules:

```bash
make simulate
make preprocess
make forecast
make train-rl
```

**NOTE:** Full pipeline execution is in Beta, pending validation of edge cases and conditional logic.

──────────────────────────────────────
7\. LAUNCH API SERVER:

Run the API server:

```bash
python scripts/api/serve_model.py
```

Endpoints:

* `/predict` – Forecast inference
* `/upload-csv` – Data upload and schema validation
* `/validate-csv` – Validate CSV input schema against `state_vector_input_schema.json`
* `/model-metrics` – Access model performance metrics and drift logs
* `/run-training` – Trigger full pipeline execution (Beta, pending further testing)
  ──────────────────────────────────────

Run the API server:

```bash
python scripts/api/serve_model.py
```

Endpoints:

* `/predict` – Forecast inference
* `/upload-csv` – Data upload and schema validation
* `/model-metrics` – Access model performance metrics
* `/run-training` – Trigger full pipeline execution

──────────────────────────────────────
8\. DOCKER DEPLOYMENT:

Build and deploy using Docker:

```bash
chmod +x run_docker.sh
./run_docker.sh
```

Current Status:

* Docker deployment is functional but pending full validation for conditional logic and multi-stage orchestration.
* Modular Makefile execution is in Beta and may not handle specific fault scenarios.
  ──────────────────────────────────────

Build and deploy using Docker:

```bash
chmod +x run_docker.sh
./run_docker.sh
```

**NOTE:** Docker automation is under testing for specific edge cases.

──────────────────────────────────────
9\. LOGS AND MONITORING:
──────────────────────────────────────

Logs and diagnostic outputs:

* `logs/pipeline_run_summary.csv`
* `logs/model_performance.log`
* `logs/diagnostics/`
* `logs/secure_error_log.txt`

──────────────────────────────────────
10\. MODEL AND DATA MANAGEMENT:

* Forecast models: `.keras` format under `trained_forecast_model/`

* Model registry: `model_registry.csv`

* Forecast outputs: `DeepQ/ForecastResults/forecast_Amp_Load_*.csv`

* Inference outputs: `DeepQ/ForecastResults/inference_Amp_Load_*.csv`

* Drift logs: `data/Simulated_IoT_historical/ForecastsDrift/forecast_drift_log.csv`

* Simulation data: `Simulated_IoT_historical/Stream/` and `Simulated_IoT_historical/Replay/`
  ──────────────────────────────────────

* Forecast models: `.keras` format under `trained_forecast_model/`

* Model registry: `model_registry.csv`

* Inference outputs: `DeepQ/ForecastResults/`

* Simulation data: `Simulated_IoT_historical/`

──────────────────────────────────────
END OF USAGE INSTRUCTIONS – BIMv3 v1.3.6
