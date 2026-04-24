.. BIMv3 Documentation - v1.3.6
   Date: 2025-05-08
   Author: Nathanael Sheean

Welcome to the BIMv3 Documentation
==================================

BIMv3 is an adaptive AI digital twin framework integrating IoT, GIS, and AI for advanced infrastructure monitoring and forecasting.

Contents:

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   modules
   config
   security
   tools
   testing
   deployment
   usage

Metadata
--------

- Version: 1.3.6
- Last Updated: 2025-05-08
- Author: Nathanael Sheean
- Project Structure: bimv3_structure.yaml

Environment Configuration
--------------------------

.. toctree::
   :maxdepth: 1

   config/env_config
   config/state_vector_config
   config/state_vector_input_schema

Security and Data Protection
-----------------------------

.. toctree::
   :maxdepth: 1

   security/clean_sensitive_artifacts

Simulation and Data Generation
------------------------------

.. toctree::
   :maxdepth: 1

   scripts/simulation/simulate_sensors
   scripts/simulation/live_simulate_sensor

Modeling and Forecasting
-------------------------

.. toctree::
   :maxdepth: 2

   scripts/modeling/forecasting/forecasting_module
   scripts/modeling/forecasting/inference
   scripts/modeling/forecasting/train_forecaster
   scripts/modeling/reinforcement_learning/train_dqn
   scripts/modeling/reinforcement_learning/run_rl_inference
   scripts/modeling/reinforcement_learning/train_pipeline_orchestrator

Visualization and Diagnostics
------------------------------

.. toctree::
   :maxdepth: 1

   tools/visualizations/confusion_matrix_overlay
   tools/visualizations/model_performance_plots
   tools/visualizations/reward_distribution_plotter
   tools/visualizations/simulation_diagnostics_plotter
   tools/visualizations/training_diagnostics_plotter

Testing and Validation
-----------------------

.. toctree::
   :maxdepth: 1

   tests/test_train_dqn
   tests/test_rl_env
   tests/test_serve_model
   tests/test_forecasting_module

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
