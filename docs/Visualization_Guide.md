# BIMv3 Visualization Guide - v1.3.6

## Overview
This guide provides instructions for generating and analyzing visualizations in BIMv3, including TensorBoard, JupyterLab, and custom visualization scripts.

---

## Prerequisites
- Docker v24+
- Python 3.11+
- TensorBoard
- Matplotlib, Seaborn
- JupyterLab

---

## Step 1: Initialize the Visualization Environment

- Ensure that the Docker container is running:

```bash
cd docker
docker-compose up -d --build
```

---

## Step 2: Launch TensorBoard

- Start TensorBoard with log monitoring:

```bash
docker exec -it bimv3_app bash -c "
  tensorboard --logdir=logs --port 6006 &
  tail -f logs/tensorboard.log
"
```

- Access TensorBoard via [http://localhost:6006](http://localhost:6006)

---

## Step 3: JupyterLab for Custom Visualizations

- Start JupyterLab with log monitoring:

```bash
docker exec -it bimv3_app bash -c "
  jupyter lab --ip 0.0.0.0 --port 8888 --allow-root &
  tail -f logs/jupyter.log
"
```

- Access JupyterLab via [http://localhost:8888](http://localhost:8888)

---

## Step 4: Running Visualization Scripts

Navigate to the `/tools/visualizations` directory:

```bash
cd scripts/tools/visualizations
mkdir -p ../logs/plots
```

- Example 1: Sensor Load Plotter

```bash
python sensor_load_plotter.py --input ../data/sensor_data.csv --output ../logs/plots/sensor_load.png
```

- Example 2: Reward Distribution Plotter

```bash
python reward_distribution_plotter.py --logdir ../logs/rewards --output ../logs/plots/reward_distribution.png
```

---

## Step 5: Post-Visualization Analysis

- Review generated plots in the `logs/plots` directory.
- Inspect TensorBoard for training metrics and performance analysis.
- Use JupyterLab to further analyze residuals and custom plots.

---

## Cleanup and Log Management

- To clear generated plots and logs:

```bash
rm -rf ../logs/plots/*
rm -rf ../logs/tensorboard.log ../logs/jupyter.log
```

---

## Additional Notes
- Ensure that all paths in the command arguments are updated based on your local environment setup.
- TensorBoard logs are generated in the `/logs` directory, while custom plots are saved in `/logs/plots`.
