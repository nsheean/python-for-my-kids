# BIMv3: Adaptive AI Framework for Digital Twin IoT Sensor Intelligence

Author: Nathanael Sheean  
Version: Refer to `VERSION.txt` for the current version.  
Last updated: See commit history for details.

---

## Table of Contents

* [Overview](#overview)
* [Features](#features)
* [Project Structure](#project-structure)
* [Quick Start](#quick-start)
* [Detailed Documentation](#detailed-documentation)
* [License](#license)
* [Contact](#contact)

---

## Overview

BIMv3 is an advanced, adaptive artificial intelligence framework designed to support digital twin applications in smart buildings and infrastructure management. By integrating Building Information Modeling (BIM), Geographic Information Systems (GIS), and Internet of Things (IoT) sensor data, BIMv3 facilitates sophisticated forecasting, anomaly detection, and operational intelligence.

---

## Features

* **Synthetic Data Generation**: Realistic multi-year simulation of IoT sensor data.
* **Machine Learning Forecasting**: Predictive analytics using Long Short-Term Memory (LSTM) and Random Forest models.
* **Reinforcement Learning**: Double Deep Q-Network (Double DQN) for anomaly detection and optimization.
* **Real-time Drift Detection**: Automated monitoring and adaptive feedback loops.
* **Edge Deployment**: Dockerized and lightweight deployment suitable for edge computing environments.
* **Interactive Visualization**: Web-based frontend using React and Esri SDK for real-time data visualization.

---

## Project Structure

The BIMv3 pipeline consists of the following key modules:

1. **Simulation Layer**

   * `simulate_sensors.py`
   * `eda_cleaning.py`
   * `simulation_diagnostics_plotter.py`

2. **Forecasting and Residual Analysis**

   * `state_vector_preprocessing.py`
   * `train_forecaster.py`
   * `metrics.py`
   * `inference.py`

3. **Reinforcement Learning Layer**

   * `train_dqn.py`
   * `training_diagnostics_plotter.py`

4. **Feedback and Drift Monitoring**

   * `data_update_monitor.py`
   * `live_simulate_sensors.py`

5. **Deployment and Automation**

   * `serve_model.py`
   * `run_docker.sh`
   * `Makefile`

For a detailed breakdown, see the [Pipeline Walkthrough](docs/Pipeline_Walkthrough.md).

---

## Quick Start

### Prerequisites

* Python 3.8+
* Docker (for containerized deployment)

### Installation

```bash
python -m venv bimv3-env
source bimv3-env/bin/activate  # Windows: .\bimv3-env\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Optional developer tools
```

### Docker Deployment

```bash
chmod +x run_docker.sh
./run_docker.sh
```

### Running the Pipeline

Execute full pipeline using provided Makefile:

```bash
make all
```

Or run individual stages:

```bash
make simulate
make preprocess
make forecast
make train-rl
```

---

## Detailed Documentation

Explore the detailed guides for deeper insights and advanced usage:

* [Pipeline Walkthrough](docs/bimv3_pipeline_walkthrough_v1.3.6.md)
* [Model Training and Evaluation](docs/Model_Training_and_Evaluation.md)
* [Deployment Guide](docs/Deployment_Guide.md)
* [Visualization Guide](docs/Visualization_Guide.md)

---

## License

See [LICENSE](LICENSE) for full details.

---

## Contact

For questions, contributions, or support, please contact Nathanael Sheean at [nsheean@gmail.com](mailto:nsheean@gmail.com).

---
