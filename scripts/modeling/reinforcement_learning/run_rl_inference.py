#!/usr/bin/env python
# -*- coding: utf-8 -*-
# === Load Version Dynamically ===
import os
from pathlib import Path

VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION.txt"
try:
    with open(VERSION_FILE, "r") as vf:
        __version__ = vf.read().strip()
except FileNotFoundError:
    __version__ = "0.0.0"  # fallback if file is missing


"""
===============================================================================
Title       : Run RL Inference (Double DQN) for BIMv3
Author      : Nathanael Sheean
Date        : 21 April 2025
Location    : scripts/modeling/reinforcement_learning/run_rl_inference.py

Description : Loads all trained .keras DQN models and runs single-episode 
              inference using the most recent state vector. Outputs TensorBoard logs.
===============================================================================
""".format(version=__version__)

import os
import sys
import numpy as np
import pandas as pd
import tensorflow as tf

from datetime import datetime
from tensorflow.summary import create_file_writer

# -- Add project root to PYTHONPATH
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
sys.path.insert(0, PROJECT_ROOT)

# -- BIMv3 modules
from scripts.modeling.reinforcement_learning.rl_env import SensorEnv
from config.env_config import RL_MODEL_OUTPUT_FOLDER, FORECAST_OUTPUT_FOLDER
from scripts.modeling.utils.logger import setup_logger

# -- Initialize logger
logger = setup_logger("run_rl_inference")

# ---------------------------------------------------------------------
# 1. Load most recent forecast CSV (used as input to SensorEnv)
# ---------------------------------------------------------------------
csv_files = sorted(
    [f for f in os.listdir(FORECAST_OUTPUT_FOLDER)
     if f.startswith("forecast_Amp_Load_") and f.endswith(".csv")]
)

if not csv_files:
    logger.error("No forecast_Amp_Load_*.csv files found in FORECAST_OUTPUT_FOLDER.")
    raise FileNotFoundError("No forecast CSVs found.")

latest_csv = os.path.join(FORECAST_OUTPUT_FOLDER, csv_files[-1])
inference_data = pd.read_csv(latest_csv)
logger.info(f"[LOAD] Using forecast input: {latest_csv}")

# ---------------------------------------------------------------------
# 2. Loop through each saved DQN model and run inference
# ---------------------------------------------------------------------
model_files = [f for f in os.listdir(RL_MODEL_OUTPUT_FOLDER) if f.endswith(".keras")]
if not model_files:
    logger.error("No .keras models found in RL_MODEL_OUTPUT_FOLDER.")
    raise FileNotFoundError("No .keras models found.")

for model_file in model_files:
    model_path = os.path.join(RL_MODEL_OUTPUT_FOLDER, model_file)
    logger.info(f"[MODEL] Loading: {model_file}")

    from tensorflow.keras.models import load_model
    model = load_model(model_path)

    # -- Create a TensorBoard summary writer for this model
    log_dir = os.path.join(
        RL_MODEL_OUTPUT_FOLDER, "inference_runs", model_file.replace(".keras", "")
    )
    os.makedirs(log_dir, exist_ok=True)
    summary_writer = create_file_writer(log_dir)

    # -- Initialize environment with forecast data
    env = SensorEnv(data=inference_data)
    state = env.reset()
    done = False

    while not done:
        q_values = model.predict(np.expand_dims(state, axis=0), verbose=0)
        action = int(np.argmax(q_values))
        next_state, reward, done, info = env.step(action)
        state = next_state

        logger.info(
            f"[INFER] Model: {model_file} | Step: {info['step']} | "
            f"Action: {action} | Reward: {reward:.3f} | Done: {done}"
        )

        # Log to TensorBoard
        with summary_writer.as_default():
            tf.summary.scalar("reward", reward, step=info["step"])
            tf.summary.scalar("action", action, step=info["step"])
            tf.summary.scalar("max_q", float(np.max(q_values)), step=info["step"])
            summary_writer.flush()
