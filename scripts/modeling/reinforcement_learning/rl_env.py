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
Title           : Forecast‑Aware IoT Sensor RL Environment (v{version})
Author          : Nathanael Sheean
Date            : 17 April 2025 (updated)
Location        : scripts/modeling/reinforcement_learning/rl_env.py
Description     : Custom Gym environment for reinforcement learning
===============================================================================
""".format(version=__version__)

from __future__ import annotations

# ‑‑ Standard library
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

# ‑‑ RL / Gym
from gym import Env, spaces

# ‑‑ Project config & utils
from config.env_config import (
    FORECAST_OUTPUT_FOLDER,
    STATE_VECTOR_CONFIG,
)
from scripts.modeling.utils.logger import log_error, setup_logger

# ‑‑ Scoped logger
logger = setup_logger("rl_env")


class SensorEnv(Env):
    """
    Forecast‑aware reinforcement‑learning environment tailored for
    IoT sensor anomaly detection & predictive maintenance.
    """

    # ------------------------------------------------------------------ #
    # Constructor                                                         #
    # ------------------------------------------------------------------ #
    def __init__(
        self,
        data: pd.DataFrame,
        *,
        config_path: str = STATE_VECTOR_CONFIG,
        metrics_log: str | None = str(
            FORECAST_OUTPUT_FOLDER / "forecast_metrics_log.csv"
        ),
        features: list[str] | None = None,   # <- allows caller override
    ):
        super().__init__()
        logger.info("Initializing Sensor RL Environment")

        # ----- 0.1 Load YAML configuration
        self.config: dict = self._load_config(config_path)

        # ----- 0.2 Determine state‑vector columns
        self.features: list[str] = (
            features if features is not None else self.config["features"]
        )
        self.window_size: int = self.config.get("window_size", 5)

        # ----- 0.3 Reward‑function constants
        self.reward_weights: dict = self.config["reward_weights"]
        self.ideal_temperature: float = self.config.get("ideal_temperature", 22.0)
        self.verbose_reward: bool = self.config.get("verbose_reward", False)

        # ----- 0.4 External forecast‑error metrics
        self.forecast_errors: dict = self._load_forecast_metrics(metrics_log)

        # ----- 0.5 In‑memory dataset (with full context for reward shaping)
        # Filter RL features (numeric) and retain context_features (non-numeric)
        context_fields = self.config.get("context_features", [])
        available_features = [f for f in self.features if f in data.columns]
        available_context = [c for c in context_fields if c in data.columns]

        filtered_data = data[available_features + available_context].copy()

        # Coerce numeric RL features
        filtered_data[available_features] = filtered_data[available_features].apply(pd.to_numeric, errors="coerce")
        filtered_data = filtered_data.dropna(subset=available_features, how="all").reset_index(drop=True)

        self._raw_data = filtered_data.copy(deep=True)
        self.data = self._raw_data.copy(deep=True)

        logger.info(f"[CONTEXT] Retained context columns: {available_context}")

        # ------------------------------------------------------------------ #
        # Action & observation spaces                                         #
        # ------------------------------------------------------------------ #
        self.state_size: int = len(self.features) * self.window_size
        self.current_step: int = 0
        if not self.features:
            raise ValueError("SensorEnv initialised with zero valid features.")

        # Binary relay: 0 = OFF, 1 = ON
        self.action_space = spaces.Discrete(2)

        # Flattened sliding‑window vector
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(self.state_size,), dtype=np.float32
        )

        # ------------------------------------------------------------------ #
        # 0.6 Feature sanity‑check                                            #
        # ------------------------------------------------------------------ #
        missing = [f for f in self.features if f not in self.data.columns]
        if missing:
            logger.warning(
                f"[ENV] Dropping {len(missing)} features not in dataset: {missing}"
            )
            self.features = [f for f in self.features if f in self.data.columns]

        if len(self.data) < self.window_size + 1:
            logger.error(
                f"[INIT] Insufficient data rows for window size "
                f"{self.window_size}: only {len(self.data)} rows provided."
            )
        else:
            logger.info(
                f"[INIT] Dataset length = {len(self.data)} | "
                f"Window size = {self.window_size} | Environment ready."
            )

# ==================================================================
# 1. YAML Configuration Loader
# ==================================================================
    def _load_config(self, path: str) -> dict:
        """
        Load YAML configuration that specifies:
            • state‑vector feature list
            • reward‑weight dictionary
            • optional misc. params (window_size, ideal_temperature, …)
        Falls back to a sane default config if the file is missing or invalid.
        """

        default_cfg = {
            "features": ["Amp_Load_pred"],
            "reward_weights": {
                "energy_penalty": -1.0,
                "temperature_penalty": -0.5,
                "microclimate_bonus": 0.3,
                "shadow_penalty": -0.3,
                "orientation_bonus": 0.2,
                "forecast_penalty": 0.5,
                "forecast_bonus": 1.5,
                "relay_action_penalty": -1.0,
            },
            "window_size": 5,
            "ideal_temperature": 22,
            "verbose_reward": False,
        }

        cfg_path = Path(path)
        try:
            if not cfg_path.exists():
                raise FileNotFoundError(f"Config file not found: {cfg_path}")

            with cfg_path.open("r") as f:
                cfg = yaml.safe_load(f) or {}

            merged = {**default_cfg, **cfg}  # shallow merge → user keys win
            logger.info("[CONFIG] RL configuration successfully loaded.")
            return merged

        except Exception as e:
            log_error(str(e), "rl_env::_load_config")
            logger.warning("[CONFIG] Using built‑in default configuration.")
            return default_cfg

# ==================================================================
# 2. Forecast‑Metrics Loader (rolling smoothing)
# ==================================================================
    def _load_forecast_metrics(self, path: str | None) -> dict:
        """
        Retrieve recent forecast‑performance metrics to shape the reward.
        Uses an exponentially‑weighted mean over the last 5 rows.
        """
        fallback = {"MSE": 1.0, "MAE": 1.0, "RMSE": 1.0, "R2": 0.0}

        if path is None:
            logger.warning("[METRICS] No metrics_log path supplied — using defaults.")
            return fallback

        try:
            df = pd.read_csv(path)
            if df.empty:
                raise ValueError("Forecast metrics log is empty.")

            recent = df.tail(5)  # most recent 5 entries
            metrics = {
                "MSE": recent["mse"].ewm(span=3).mean().iloc[-1],
                "MAE": recent["mae"].ewm(span=3).mean().iloc[-1],
                "RMSE": recent["rmse"].ewm(span=3).mean().iloc[-1],
                "R2": recent["r2"].ewm(span=3).mean().iloc[-1],
            }
            logger.info(f"[METRICS] Smoothed forecast metrics for reward tuning: {metrics}")
            return metrics

        except Exception as e:
            log_error(str(e), "rl_env::_load_forecast_metrics")
            logger.warning("[METRICS] Falling back to default metric values.")
            return fallback

# ==================================================================
# 3. State‑Vector Helper
# ==================================================================
    def _get_state_vector(self, start_idx: int) -> np.ndarray:
        """
        Return a flattened (window_size × len(self.features)) vector of
        numeric values beginning at `start_idx`.  
        The slice is **guaranteed** to be the correct length; NaNs are
        replaced with 0.0 and the dtype is float32.
        """
        window = self.data[self.features].iloc[start_idx : start_idx + self.window_size]
        if len(window) < self.window_size:
            raise IndexError("Window shorter than expected.")

        state = (
            window.astype("float32")
                .fillna(0.0)
                .to_numpy()
                .flatten()
        )

        logger.debug(f"[STATE SHAPE CHECK] Shape={state.shape} from idx={start_idx}")
        return state

# ==================================================================
# 4. Episode Reset
# ==================================================================
    def reset(self, *, random_start: bool = True) -> np.ndarray:
        """
        Initialise (or re‑initialise) the environment.
        """
        try:
            # Restore from cached clean data
            self.data = self._raw_data.copy(deep=True)

            if len(self.data) < self.window_size:
                raise ValueError(
                    f"Dataset too short for window {self.window_size}: "
                    f"only {len(self.data)} rows remain after cleaning."
                )

            valid_starts = [
                i for i in range(len(self.data) - self.window_size)
                if not self.data.iloc[i : i + self.window_size].isna().all(axis=None)
            ]
            if not valid_starts:
                raise ValueError("No valid window found after NaN filtering.")

            self.current_step = (
                np.random.choice(valid_starts) if random_start else valid_starts[0]
            )
            logger.info(f"[RESET] episode start index = {self.current_step}")

            state_window = self.data[self.features].iloc[self.current_step : self.current_step + self.window_size]

            non_numeric_cols = state_window.select_dtypes(exclude=["number"]).columns
            if not non_numeric_cols.empty:
                raise ValueError(f"[RESET ERROR] Non-numeric columns in state window: {non_numeric_cols.tolist()}")

            state_vector = state_window.fillna(0.0).astype("float32").values.flatten()

            return state_vector

        except Exception as e:
            log_error(str(e), "rl_env::reset")
            logger.error(
                f"[RESET] Failed to initialise state — returning zeros. "
                f"(window {self.window_size}, features {len(self.features)})"
            )
            self.current_step = 0
            return np.zeros(self.state_size, dtype="float32")

# ===================================================================
# 5. Reward Function ( forecast‑aware )
# ===================================================================
    def _calculate_reward(self, state_row: pd.Series, action: int) -> float:
        """
        Compute a scalar reward that balances:
        • energy use penalty
        • temperature comfort
        • microclimate and shadow effects
        • panel orientation
        • forecast accuracy (RMSE/R²)
        • spatial context bonuses (latitude, floor level)
        """

        if isinstance(state_row, pd.DataFrame):
            logger.warning("[REWARD] state_row is a DataFrame, expected Series. Converting first row.")
            state_row = state_row.iloc[0]

        def safe_cast(value, default=0.0):
            try:
                if isinstance(value, pd.Series):
                    value = value.iloc[0]
                value = pd.to_numeric(value, errors="coerce")
                return float(value) if not pd.isna(value) else default
            except Exception:
                return default

        try:
            # Extract core inputs
            energy       = safe_cast(state_row.get("kWh_estimate"),       0.0)
            temp         = safe_cast(state_row.get("temperature_value"),  self.ideal_temperature)
            microclimate = safe_cast(state_row.get("microclimate_index"), 0.0)
            shadow       = safe_cast(state_row.get("shadow_index"),       0.0)
            orientation  = safe_cast(state_row.get("orientation_deg"),    0.0)

            # Orientation proxy bonus (mean of sin and cos)
            orientation_bonus = np.mean([
                np.sin(np.radians(orientation)),
                np.cos(np.radians(orientation))
            ])

            # Forecast-based dynamic weights
            rmse_penalty = self.forecast_errors["RMSE"] * self.reward_weights.get("forecast_penalty", 0.5)
            r2_bonus     = self.forecast_errors["R2"]   * self.reward_weights.get("forecast_bonus", 1.5)

            # ----- New spatial context bonuses --------------------------------
            lat_bonus_val = 0.0
            lat = safe_cast(state_row.get("Latitude_y"), None)
            if lat is not None:
                abs_lat = abs(lat)
                if 20 <= abs_lat <= 40:  # solar-optimal latitude band
                    lat_bonus_val = self.reward_weights.get("latitude_bonus", 0.0)

            floor_bonus_val = 0.0
            floor = safe_cast(state_row.get("floor_level"), None)
            if floor is not None and floor >= 3:  # skip ground/basement
                floor_bonus_val = self.reward_weights.get("floor_level_bonus", 0.0)

            # Combine all into final reward
            reward = (
                self.reward_weights.get("energy_penalty",        -1.0) * energy +
                self.reward_weights.get("temperature_penalty",  -0.5) * abs(temp - self.ideal_temperature) +
                self.reward_weights.get("microclimate_bonus",    0.3) * microclimate +
                self.reward_weights.get("shadow_penalty",       -0.3) * shadow +
                self.reward_weights.get("orientation_bonus",     0.2) * orientation_bonus +
                lat_bonus_val +
                floor_bonus_val +
                r2_bonus - rmse_penalty
            )

            # Optional penalty for toggling ON when already cool
            if action == 1 and temp < self.ideal_temperature:
                reward += self.reward_weights.get("relay_action_penalty", -1.0)

            if self.verbose_reward:
                logger.info(
                    "[REWARD] E:{:.3f} T:{:.1f} MC:{:.2f} S:{:.2f} O:{:.3f} "
                    "LatBonus:{:.2f} FloorBonus:{:.2f} R2b:{:.2f} RMSEp:{:.2f} → {:.3f}".format(
                        energy, temp, microclimate, shadow, orientation_bonus,
                        lat_bonus_val, floor_bonus_val, r2_bonus, rmse_penalty, reward
                    )
                )

            return float(reward)

        except Exception as e:
            log_error(str(e), "rl_env::_calculate_reward")
            return 0.0

# ===================================================================
# 6. Step Function — one interaction with the environment
# ===================================================================
    def step(self, action: int):
        """
        Advance the environment by a single time‑step.

        Parameters
        ----------
        action : int
            0 = keep current relay state  
            1 = toggle relay ON (energy‑consuming)

        Returns
        -------
        next_state : np.ndarray  shape (self.state_size,)
        reward     : float
        done       : bool
        info       : dict        {'step': int, 'action': int}
        """
        info = {"step": self.current_step, "action": int(action)}

        try:
            # ---------- [CRITICAL FIX] Ensure correct feature filtering -------
            if set(self.data.columns) != set(self.features):
                self.data = self.data[self.features]

            # ---------- 1) validate current window -----------------------------
            start = self.current_step
            end = start + self.window_size
            window_df = self.data.iloc[start:end]

            if len(window_df) < self.window_size:
                raise IndexError("State window shorter than window_size")

            # ---------- 2) compute reward from last row ------------------------
            reward = self._calculate_reward(window_df.iloc[-1], action)

            # ---------- 3) increment step + check terminal ---------------------
            self.current_step += 1
            done = self.current_step + self.window_size >= len(self.data)

            # ---------- 4) construct next_state window -------------------------
            next_window = self.data[self.features].iloc[self.current_step:self.current_step + self.window_size]

            if len(next_window) < self.window_size:
                pad_rows = self.window_size - len(next_window)
                next_window = pd.concat(
                    [next_window,
                     pd.DataFrame(0.0, index=range(pad_rows), columns=self.features)],
                    ignore_index=True,
                )

            next_state = next_window.fillna(0.0).astype("float32").values.flatten()

            logger.warning(
                f"[DEBUG] next_state shape: {next_state.shape} | "
                f"features={len(self.features)} | window={self.window_size}"
            )
            logger.debug(
                f"[STEP] idx={self.current_step:05d}  act={action}  "
                f"rew={reward:.3f}  done={done}"
            )

            return next_state, float(reward), done, info

        except Exception as e:
            log_error(str(e), f"rl_env::step failed at step {self.current_step}")
            zero_state = np.zeros(self.state_size, dtype=np.float32)
            return zero_state, 0.0, True, info

# ===================================================================
# 7. Optional Enhancements — seed, render, __repr__
# ===================================================================

    from typing import Optional, List

    def seed(self, seed: Optional[int] = None) -> List[int]:
        """
        Sets the environment’s random seed for reproducibility.

        Parameters
        ----------
        seed : int or None
            Random seed value (or None to use system default).

        Returns
        -------
        list[int]
            A list containing the seed used.
        """
        seed_val = seed if seed is not None else np.random.randint(0, 2**32 - 1)
        np.random.seed(seed_val)
        return [seed_val]

    def render(self, mode="human") -> None:
        """
        Render the environment (optional stub).
        
        Gym requires this method for integration. You can expand this
        to show plots, ASCII output, or custom visualizations if needed.
        """
        logger.info(f"[RENDER] Step={self.current_step} | Features={len(self.features)}")

    def __repr__(self) -> str:
        """
        Textual representation of the environment — useful for debugging.
        """
        return (
            f"<SensorEnv | steps={len(self.data)} | features={len(self.features)} "
            f"| window={self.window_size} | current_step={self.current_step}>"
        )
