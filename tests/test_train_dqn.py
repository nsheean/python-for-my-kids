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
Title: Test — Double DQN Training Script (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit test for the train_dqn.py training loop. Runs a short mock training
    cycle with synthetic data to validate model build, training loop,
    epsilon decay, log export, and model save logic.

Version v1.3.0: Short-circuit test with 2 episodes and mock data injection.
===============================================================================
""".format(version=__version__)

import os
import shutil
import unittest
from datetime import datetime

import numpy as np
import pandas as pd
from keras.models import load_model

from config.env_config import DQN_OUTPUT_FOLDER
from scripts.modeling.reinforcement_learning.train_dqn import \
    main as train_dqn_main
from scripts.modeling.utils.logger import log_error, setup_logger

# Setup test logger
logger = setup_logger("test_train_dqn")


class TestTrainDQN(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        logger.info("[SETUP] Creating mock state vector file for training test...")

        # Create synthetic state vector data
        mock_data = pd.DataFrame(
            {
                "globalid": ["id1"] * 100,
                "panel_id": ["p1"] * 100,
                "timestamp": pd.date_range("2025-03-28", periods=100, freq="H"),
            }
        )

        # Add mock features
        for i in range(20):  # simulate 20 features
            mock_data[f"feature_{i}"] = np.random.rand(100)

        # Save to DQN_OUTPUT_FOLDER
        cls.test_csv_path = os.path.join(
            DQN_OUTPUT_FOLDER, "State_Vector_Data_TEST.csv"
        )
        mock_data.to_csv(cls.test_csv_path, index=False)
        logger.info(f"[MOCK DATA] Created: {cls.test_csv_path}")

    def test_training_pipeline_execution(self):
        try:
            logger.info("[TEST] Starting short Double DQN training test...")
            train_dqn_main()
            logger.info("[PASS] Training main() executed without fatal error.")

            # Verify model file was created
            saved_models = [
                f
                for f in os.listdir(DQN_OUTPUT_FOLDER)
                if f.startswith("deepq_model_doubleDQN") and f.endswith(".keras")
            ]
            self.assertTrue(len(saved_models) > 0, "No model file was saved.")

            # Attempt to load the most recent model
            latest_model = max(
                saved_models,
                key=lambda f: os.path.getmtime(os.path.join(DQN_OUTPUT_FOLDER, f)),
            )
            model_path = os.path.join(DQN_OUTPUT_FOLDER, latest_model)
            model = load_model(model_path)
            self.assertIsNotNone(model, "Saved model could not be loaded.")
            logger.info(f"[PASS] Model saved and loaded successfully: {latest_model}")

            # Verify training results log exists
            results_path = os.path.join(DQN_OUTPUT_FOLDER, "training_results.csv")
            self.assertTrue(
                os.path.exists(results_path), "Training results CSV was not created."
            )

            results_df = pd.read_csv(results_path)
            self.assertIn(
                "Epsilon", results_df.columns, "Missing 'Epsilon' column in results."
            )
            self.assertIn(
                "Loss", results_df.columns, "Missing 'Loss' column in results."
            )
            logger.info("[PASS] Training diagnostics CSV verified.")

        except Exception as e:
            log_error(e, "Training pipeline test failed")
            self.fail("Training pipeline test failed.")

    @classmethod
    def tearDownClass(cls):
        logger.info("[CLEANUP] Removing test CSV and any generated test models...")
        try:
            os.remove(cls.test_csv_path)
            for f in os.listdir(DQN_OUTPUT_FOLDER):
                if "TEST" in f or "deepq_model_doubleDQN" in f:
                    os.remove(os.path.join(DQN_OUTPUT_FOLDER, f))
        except Exception as cleanup_error:
            log_error(cleanup_error, "Cleanup failed")


if __name__ == "__main__":
    unittest.main()
