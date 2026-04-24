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
Title: Test RL Environment for Forecast-Aware IoT Sensor Model (v{version})
Author: Nathanael Sheean
Date: March 2025

Description:
    Unit tests for the Forecast-Aware RL Environment (`rl_env.py`) designed for
    IoT sensor anomaly detection and predictive maintenance in digital twin
    applications. Validates environment configuration, reset/step behavior,
    reward output, and safe error handling.

===============================================================================
""".format(version=__version__)

import os
import tempfile
import unittest

import numpy as np
import pandas as pd
import yaml

from scripts.modeling.reinforcement_learning.rl_env import SensorEnv
from scripts.modeling.utils.logger import log_error, setup_logger

# Logger for this test module
logger = setup_logger("test_rl_env")


class TestSensorEnv(unittest.TestCase):
    """
    Unit tests for the SensorEnv class (BIMv3 RL Environment).
    """

    def setUp(self):
        """
        Set up the RL test environment with mock data and a temporary YAML config.
        """
        logger.info("Setting up SensorEnv unit tests...")

        # Generate mock data for 100 steps
        self.mock_data = pd.DataFrame(
            {
                "energy_consumption": np.random.rand(100),
                "temperature": np.random.normal(loc=22, scale=3, size=100),
                "microclimate_index": np.random.rand(100),
                "shadow_index": np.random.rand(100),
                "orientation_deg": np.random.uniform(0, 360, size=100),
            }
        )

        # Create temporary YAML config
        self.temp_dir = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.temp_dir.name, "state_vector_config.yaml")

        mock_config = {
            "features": list(self.mock_data.columns),
            "window_size": 5,
            "ideal_temperature": 22,
            "reward_weights": {
                "energy_penalty": -1.0,
                "temperature_penalty": -0.5,
                "microclimate_bonus": 1.0,
                "shadow_penalty": -0.2,
                "orientation_bonus": 0.1,
                "forecast_penalty": 0.5,
                "forecast_bonus": 1.5,
                "relay_action_penalty": -2.0,
            },
        }

        with open(self.config_path, "w") as f:
            yaml.dump(mock_config, f)

        # Create forecast metrics CSV
        self.metrics_path = os.path.join(self.temp_dir.name, "forecast_metrics_log.csv")
        pd.DataFrame([{"MSE": 0.1, "MAE": 0.08, "RMSE": 0.316, "R2": 0.85}]).to_csv(
            self.metrics_path, index=False
        )

        # Initialize SensorEnv
        self.env = SensorEnv(
            data=self.mock_data,
            config_path=self.config_path,
            metrics_log=self.metrics_path,
        )

    def test_reset_output_shape(self):
        """
        Ensure reset returns a valid state vector of correct shape.
        """
        state = self.env.reset()
        self.assertIsInstance(state, np.ndarray)
        self.assertEqual(state.shape, (self.env.state_size,))
        logger.info("[PASS] Environment reset shape validated.")

    def test_step_returns_valid_structure(self):
        """
        Ensure step() returns a valid (state, reward, done, info) tuple.
        """
        self.env.reset()
        next_state, reward, done, info = self.env.step(1)
        self.assertEqual(next_state.shape, (self.env.state_size,))
        self.assertIsInstance(reward, float)
        self.assertIsInstance(done, bool)
        self.assertIsInstance(info, dict)
        logger.info(f"[PASS] Step output structure validated. Reward={reward}")

    def test_done_flag_triggers_correctly(self):
        """
        Confirm that `done` becomes True at end of data window.
        """
        done = False
        self.env.reset()
        while not done:
            _, _, done, _ = self.env.step(0)
        self.assertTrue(done)
        logger.info("[PASS] Episode end condition (done=True) triggers as expected.")

    def test_reward_logic_range(self):
        """
        Check that reward returns a float within a reasonable bounded range.
        """
        self.env.reset()
        _, reward, _, _ = self.env.step(1)
        self.assertIsInstance(reward, float)
        self.assertGreaterEqual(reward, -100)
        self.assertLessEqual(reward, 100)
        logger.info(f"[PASS] Reward value sanity check passed: {reward}")

    def test_internal_reward_calculation(self):
        """
        Directly test the private reward logic with a real row.
        """
        state_row = self.mock_data.iloc[10]
        reward = self.env._calculate_reward(state_row, action=1)
        self.assertIsInstance(reward, float)
        logger.info(f"[PASS] Internal reward function validated: {reward}")

    def tearDown(self):
        """
        Clean up temporary files and environment.
        """
        self.temp_dir.cleanup()
        logger.info("TearDown complete. SensorEnv test session ended.")


if __name__ == "__main__":
    unittest.main()
