# BIMv3 Model Training and Evaluation Guide - v1.3.6

## Overview
This guide provides comprehensive instructions for training and evaluating models in BIMv3, covering forecasting and reinforcement learning modules, along with evaluation procedures using TensorBoard and JupyterLab.

---

## Prerequisites
- Docker v24+
- Python 3.11+
- TensorFlow 2.15+
- Matplotlib, Seaborn
- TensorBoard
- JupyterLab

---

## Step 1: Initialize the Environment

- Ensure that the Docker container is running:

```bash
cd docker
docker-compose up -d --build
```

---

## Step 2: Forecast Model Training

- Navigate to the forecasting module:

```bash
docker exec -it bimv3_app bash
cd scripts/modeling/forecasting
```

- Train the LSTM forecasting model:

```bash
python train_forecaster.py --epochs 50 --batch_size 32 --logdir ../../logs/forecasting
```

- Monitor training via TensorBoard:

```bash
tensorboard --logdir=../../logs/forecasting --port 6006
```

---

## Step 3: RL Model Training

- Navigate to the reinforcement learning module:

```bash
cd ../reinforcement_learning
```

- Train the Double DQN model:

```bash
python train_dqn.py --episodes 100 --batch_size 64 --logdir ../../logs/rl_training
```

- Monitor training via TensorBoard:

```bash
tensorboard --logdir=../../logs/rl_training --port 6006
```

---

## Step 4: Evaluation Procedures

- Navigate to the evaluation scripts:

```bash
cd ../../tools/visualizations
```

- Evaluate Forecasting Model:

```bash
python model_performance_plots.py --logdir ../../logs/forecasting --output ../../logs/plots/forecast_evaluation.png
```

- Evaluate RL Model:

```bash
python reward_distribution_plotter.py --logdir ../../logs/rl_training --output ../../logs/plots/reward_distribution.png
```

---

## Step 5: Post-Training Analysis

- Review generated plots in the `logs/plots` directory.
- Inspect TensorBoard for training metrics and performance analysis.
- Use JupyterLab to further analyze residuals and custom plots:

```bash
jupyter lab --ip 0.0.0.0 --port 8888 --allow-root
```

---

## Cleanup and Log Management

- To clear generated plots and logs:

```bash
rm -rf ../../logs/plots/*
rm -rf ../../logs/tensorboard.log
```

---

## Additional Notes
- Ensure that all paths in the command arguments are updated based on your local environment setup.
- TensorBoard logs are generated in the `/logs` directory, while evaluation plots are saved in `/logs/plots`.
