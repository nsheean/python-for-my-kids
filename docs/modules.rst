.. BIMv3 Module Index - v1.3.6
   Date: 2025-05-08
   Author: Nathanael Sheean

BIMv3 Modules Overview
=======================

The BIMv3 framework is structured into distinct modules for simulation, modeling, data processing, and visualization.

Module Structure:

Simulation and Data Generation
------------------------------

.. toctree::
   :maxdepth: 1

   scripts/simulation/simulate_sensors
   scripts/simulation/live_simulate_sensor

Preprocessing and Data Management
----------------------------------

.. toctree::
   :maxdepth: 1

   scripts/preprocessing/eda_cleaning
   scripts/preprocessing/state_vector_preprocessing

Forecasting and Inference
--------------------------

.. toctree::
   :maxdepth: 2

   scripts/modeling/forecasting/forecasting_module
   scripts/modeling/forecasting/inference
   scripts/modeling/forecasting/train_forecaster
   scripts/modeling/forecasting/metrics

Reinforcement Learning
-----------------------

.. toctree::
   :maxdepth: 2

   scripts/modeling/reinforcement_learning/train_dqn
   scripts/modeling/reinforcement_learning/run_rl_inference
   scripts/modeling/reinforcement_learning/train_pipeline_orchestrator
   scripts/modeling/reinforcement_learning/reward_anomaly_detector
   scripts/modeling/reinforcement_learning/data_update_monitor

Visualization and Diagnostics
------------------------------

.. toctree::
   :maxdepth: 1

   tools/visualizations/confusion_matrix_overlay
   tools/visualizations/forecast_drift_tracker
   tools/visualizations/model_performance_plots
   tools/visualizations/simulation_diagnostics_plotter
   tools/visualizations/simulation_diagnostics_plotter_pre
   tools/visualizations/training_diagnostics_plotter

Testing and Validation
-----------------------

.. toctree::
   :maxdepth: 1

   tests/test_train_dqn
   tests/test_forecasting_module
   tests/test_rl_env
   tests/test_serve_model
