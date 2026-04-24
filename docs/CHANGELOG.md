# CHANGELOG – BIMv3 Adaptive AI Digital Twin Infrastructure

All notable changes to this project are documented here.  
The current version is listed in `VERSION.txt`.  
Dates are recorded in the commit history.

---

## v1.0.x – Initial Public Release

### Added
- Modular simulation pipeline with ArcPy-based sensor engine, fault/outage modeling, and timestamped CSV output.
- EDA and preprocessing modules for state vector generation and feature engineering.
- LSTM and Random Forest forecasting pipeline with reusable abstraction and performance logging.
- Double DQN reinforcement learning with hybrid offline/online training and enhanced reward shaping.
- End-to-end AI orchestration via `train_pipeline_orchestrator.py`.
- Flask-based model inference API and React dashboard interface with Esri SDK integration.
- Docker containerization and deployment-ready architecture.

### Known Limitations
- ArcGIS Pro required.
- Model export limited to `.keras` format.
- Early-stage frontend graphs only.

---

## v1.1.x – Logging, Error Handling, Deployment

### Added
- Centralized logging system using Python’s `logging` module.
- Comprehensive error handling and secure error logs.
- Docker deployment enhancements and multi-service orchestration.
- Improved reward shaping and diagnostics in RL pipeline.
- Refined React frontend UI and performance graphs.
- Enhanced integration of training and forecasting logs.

### Known Limitations
- ArcGIS Pro required.
- Model export format unchanged.
- Frontend visualization features still maturing.

---

## v1.2.x – Modular Schema, Hybrid Learning, Secure API

### Added
- Unified schema configuration and validation across all modules.
- Adaptive hybrid learning orchestration with LSTM, Random Forest, and Double DQN.
- Secure data update monitoring and audit logging.
- Dual forecasting model support and real-time inference infrastructure.
- Secure RESTful API with schema enforcement and error logging.
- Integrated diagnostic visualization suite for drift, reward, and performance metrics.
- Docker-based production deployment and CLI support.

### Compatibility
- Python 3.11.10
- TensorFlow 2.15.0
- PyTorch 2.0.1+cpu

### Roadmap
- Federated learning
- MQTT ingestion
- ONNX/TFLite export
- Model interpretability

### Known Limitations
- ArcGIS Pro required.
- Edge models and federated learning in development.

---

## v1.3.x – Real-Time Fault Detection, Modular Pipeline, CI/CD

### Added
- Real-time fault detection and adaptive learning with robust RL agents and drift analysis.
- Modular pipeline with CI/CD integration via Makefile, Docker, and GitHub Actions.
- Forecasting enhancements with dynamic state vector and residual handling.
- Simulation improvements: HVAC fault injection, live streaming, multi-year simulation.
- Visualization suite: RL training plots, residual trendlines, fault timelines, heatmaps.

### Changed
- RL pipeline improved with Huber loss, replay buffer tuning, and TensorBoard diagnostics.
- LSTM pipeline optimized with dynamic state vector alignment.
- Docker pipeline modularized and hardened for container security.
- API endpoint updates with schema enforcement.

### Sub-Releases
- **v1.3.1** – Huber loss for RL, improved replay buffer.
- **v1.3.2** – TensorBoard diagnostics, dynamic state vector alignment.
- **v1.3.3** – Optimized LSTM pipeline, HVAC fault injection, modular Docker builds.
- **v1.3.4** – Pipeline orchestration and RL agent training improvements.
- **v1.3.5** – Enhanced visualization, drift detection, container security.
- **v1.3.6** – Finalized RL pipeline, real-time fault streaming, updated API endpoints, Makefile automation.

### Compatibility
- Python 3.11.10
- TensorFlow 2.15.0
- Docker Engine 24.0+
- ArcGIS Pro 3.2+
- CUDA 11.8

### Roadmap
- Full pipeline automation
- Federated learning
- Real-time sensor streaming
- Advanced visualization

### Known Limitations
- Edge deployment for ARM/Jetson in progress.
- Esri streaming integration pending.
- Docker/Makefile automation under final testing.

---

**End of Changelog**
