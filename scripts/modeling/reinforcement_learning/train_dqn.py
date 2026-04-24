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
Title: Double DQN Training - Forecast-Aware IoT RL  v{version}
Author: Nathanael Sheean
Date: 28 March 2025 (Updated April 2025)
Location: scripts/modeling/reinforcement_learning/train_dqn.py

Description:
    - Merges monthly forecast_Amp_Load_*.csv files from FORECAST_OUTPUT_FOLDER.
    - Initializes a forecast-aware SensorEnv with configured features and weights.
    - Trains a Double DQN model using experience replay and a target network.
    - Logs training performance to METRICS_OUTPUT_FOLDER (CSV or TensorBoard).
    - Saves final and intermediate models to RL_MODEL_OUTPUT_FOLDER as .keras files.
    - Deletes temporary merged state vector file after execution.
===============================================================================
""".format(version=__version__)

import os
import random
import time
from collections import deque
from datetime import datetime
from datetime import timedelta

import tensorflow as tf
import numpy as np
import pandas as pd
from keras import Sequential
from keras.layers import BatchNormalization, Dense, Dropout, Input
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.losses import Huber
from torch.utils.tensorboard.writer import SummaryWriter

import yaml
from config.env_config import STATE_VECTOR_CONFIG

with open(STATE_VECTOR_CONFIG, "r") as f:
    config_yaml = yaml.safe_load(f)
    RL_STATE_FEATURES = config_yaml.get("features", [])
    RL_CONTEXT_FEATURES = config_yaml.get("context_features", [])

from config.env_config import (
    RL_MODEL_OUTPUT_FOLDER,
    METRICS_OUTPUT_FOLDER,
    FORECAST_OUTPUT_FOLDER,
    SIMULATION_DIAGNOSTICS_FOLDER,
)
from scripts.modeling.reinforcement_learning.rl_env import SensorEnv
from scripts.modeling.utils.logger import flush_logger, log_error, setup_logger, logger

# ------------------------------------------------------------------------
# TensorFlow CPU Performance Optimization (WDDM GPU fallback)
# ------------------------------------------------------------------------

import os

# Limit threading to avoid CPU oversubscription
os.environ["OMP_NUM_THREADS"] = "4"                      # or match your physical cores
os.environ["TF_NUM_INTRAOP_THREADS"] = "4"
os.environ["TF_NUM_INTEROP_THREADS"] = "2"

# Suppress TensorFlow info logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

# Enable XLA (Accelerated Linear Algebra)
import tensorflow as tf
tf.config.optimizer.set_jit(True)

# Optional: limit TF logs further if needed
tf.get_logger().setLevel("ERROR")

# --- Global CLI-linked variables (set in __main__) ---
writer = None
episodes = None
resume_episode = None
resume_weights_path = None
log_format = None
save_every_n = None
SIMULATION_DIAGNOSTICS_FOLDER = None

# ---------------------------------------------------------
# 0a) Load Configurations and Set Paths
# ---------------------------------------------------------
# Set reproducibility seeds
np.random.seed(42)
random.seed(42)
tf.random.set_seed(42)

def main():
    global writer
    global args
    global episodes, resume_episode, resume_weights_path
    global log_format, save_every_n, SIMULATION_DIAGNOSTICS_FOLDER
    
    logger = setup_logger("train_dqn")

    def dedupe_columns(columns):
        seen = {}
        result = []
        for col in columns:
            if col not in seen:
                seen[col] = 1
                result.append(col)
            else:
                seen[col] += 1
                result.append(f"{col}_{seen[col]}")
        return result

    if log_format == "tensorboard":
        writer = SummaryWriter(log_dir=os.path.join(METRICS_OUTPUT_FOLDER, f"tensorboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}"))
        logger.info(f"[LOG] TensorBoard logging initialized at: {METRICS_OUTPUT_FOLDER}")

    global save_every_n
    if "save_every_n" not in globals():
        save_every_n = 0

# -----------------------------------------------------------------------
# 0b) Merge Forecast Files for RL Input (STRICTLY from FORECAST_OUTPUT_FOLDER)
# ------------------------------------------------------------------------
    merged_filename = "forecast_amp_load_merged_latest.csv"
    merged_path     = os.path.join(FORECAST_OUTPUT_FOLDER, merged_filename)

    # 1) locate monthly forecast csvs
    csv_files = sorted(
        f for f in os.listdir(FORECAST_OUTPUT_FOLDER)
        if f.startswith("forecast_Amp_Load_") and f.endswith(".csv")
    )
    if not csv_files:
        raise FileNotFoundError(
            f"[ERROR] No forecast_Amp_Load_*.csv files found in {FORECAST_OUTPUT_FOLDER}"
        )
    logger.info(f"[MERGE] Found {len(csv_files)} forecast files. Beginning merge…")

    # 2) load & normalise each file
    cleaned_dfs: list[pd.DataFrame] = []
    for fname in csv_files:
        fpath = os.path.join(FORECAST_OUTPUT_FOLDER, fname)
        df    = pd.read_csv(fpath)

        # ─ basic cleanup ──────────────────────────────────────────────────
        df = df.loc[:, ~df.columns.str.contains(r"^Unnamed", case=False)]
        if "index" in df.columns:
            df.drop(columns="index", inplace=True)

        # trim & de‑duplicate column names
        df.columns = [c.strip() for c in df.columns]
        df.columns = dedupe_columns(df.columns)

        # ─ domain‑specific renames ───────────────────────────────────────
        rename_map = {
            "Amp_Load_true": "Amp_Load",
            "amp_load":      "Amp_Load",
            "kwh_usage":     "kWh_estimate",
        }
        df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns},
                  inplace=True)

        # keep only first duplicate if any remain
        if not isinstance(df.columns, pd.Index):
            df.columns = pd.Index(df.columns)

        df = df.loc[:, ~df.columns.duplicated(keep="first")]

        # convert boolean‑like strings → 0/1 floats
        for col in ("fault_active", "fault_spike", "full_outage"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str)
                         .str.lower()
                         .map({"true": 1.0, "false": 0.0})
                         .astype("float32")
                )

        # drop still‑categorical occupancy_rating (rare)
        if "occupancy_rating" in df.columns and df["occupancy_rating"].dtype == "object":
            df.drop(columns="occupancy_rating", inplace=True)

        df.columns = [c.replace(" ", "_") for c in df.columns]   # final tidy
        cleaned_dfs.append(df)

    # 3) concatenate on a unified column list
    base_cols = (
        pd.Index(sorted(set().union(*[d.columns for d in cleaned_dfs])))
        .unique()
        .tolist()
    )
    merged_df = pd.concat(
        [d.reindex(columns=base_cols) for d in cleaned_dfs],
        ignore_index=True
    )
    logger.info(f"[MERGE] Final merged forecast dataset shape: "
                f"{merged_df.shape[0]} rows × {merged_df.shape[1]} columns.")

    # 4) persist & hand‑off
    merged_df.to_csv(merged_path, index=False)
    logger.info(f"[MERGE] Merged forecast dataset written to: {merged_path}")

    data = merged_df.copy()
    logger.info(f"[LOAD] Dataset loaded into memory: "
                f"{data.shape[0]:,} rows × {data.shape[1]:,} columns.")

# -----------------------------------------------------------------------
# 0c) Pre-clean: Drop rows with missing or zeroed-out RL state features
# -----------------------------------------------------------------------
    state_features = [f for f in RL_STATE_FEATURES if f in data.columns]
    initial_rows = len(data)

    # Drop rows with any NaNs in RL features (these likely failed forecast pipeline)
    data = data.dropna(subset=state_features, how="any").copy()
    after_na_drop = len(data)

    # Drop rows where all RL features are zero (inert vectors, no signal)
    nonzero_mask = (data[state_features] != 0.0).any(axis=1)
    zeroed_out_rows = (~nonzero_mask).sum()
    data = data[nonzero_mask].copy()

    # Log cleanup summary
    logger.info(f"[CLEAN] Forecast post-merge cleanup: dropped {(initial_rows - after_na_drop):,} rows with NaNs in RL features.")
    logger.info(f"[CLEAN] Dropped {zeroed_out_rows:,} rows with all-zero RL state vectors.")
    logger.info(f"[CLEAN] RL-ready dataset contains {len(data):,} rows.")

# -----------------------------------------------------------------------
# 1) Validate and Prepare RL Features
# -----------------------------------------------------------------------
    # 1‑a) which RL columns actually exist?
    state_features   = [f for f in RL_STATE_FEATURES if f in data.columns]
    missing_features = [f for f in RL_STATE_FEATURES if f not in data.columns]

    if missing_features:
        logger.warning(f"[VALIDATION] Missing RL features: {missing_features}")
    else:
        logger.info("[VALIDATION] All RL_STATE_FEATURES present and accounted for.")

    # 1‑b) tidy dtypes ---------------------------------------------------
    if "is_weekend" in data.columns and data["is_weekend"].dtype == bool:
        data["is_weekend"] = data["is_weekend"].astype(int)
        logger.info("[CLEAN] Converted 'is_weekend' from bool to int.")

    for col in state_features:
        if not pd.api.types.is_numeric_dtype(data[col]):
            data[col] = pd.to_numeric(data[col], errors="coerce")

    # 1‑c) drop *rows* with NaNs in the candidate RL columns -------------
    # NEW — drop rows where *all* RL features are missing
    data = data.dropna(subset=state_features, how="all").copy()

    # Then fill remaining NaNs with 0.0
    data[state_features] = data[state_features].fillna(0.0)
    logger.info(f"[CLEAN] Filled remaining NaNs in RL feature columns with 0.0")

    # 1‑d) prune ONLY extremely sparse state‑vector columns
    # ‑ keep constant columns; they still carry information
    too_sparse      = data[state_features].isna().mean() >= 0.98   # ≥ 98 % NaN
    bad_vec_cols    = too_sparse                                   # no zero‑var test

    if bad_vec_cols.any():
        dropped = bad_vec_cols[bad_vec_cols].index.tolist()
        logger.warning(f"[CLEAN] Removing {len(dropped)} state‑vector "
                       f"columns that are >98 % NaN: {dropped}")
        state_features = [f for f in state_features if f not in dropped]
    else:
        logger.info("[CLEAN] No sparse state‑vector columns removed.")

    # 1‑e) assemble working dataframe (state + context) ------------------
    present_context = [c for c in RL_CONTEXT_FEATURES if c in data.columns]
    data            = data[state_features + present_context].copy()

    logger.info(f"[DATA] Retained RL features: {state_features}")
    logger.info(f"[DATA] Retained context features: {present_context}")

    # 1‑f) diagnostics ---------------------------------------------------
    logger.info(f"[CLEAN] Final dataset: {len(data):,} rows | "
                f"{len(state_features)} state‑vector cols | "
                f"{len(present_context)} context cols")
    logger.debug(f"[DEBUG] Cleaned data shape: {data.shape}")

    if len(data) < 10:
        logger.warning("[CLEAN] Fewer than 10 rows remain — RL training will fail.")

    geo_cols = [c for c in data.columns
                if any(k in c for k in ("Latitude", "Longitude", "Elevation"))]
    logger.info(f"[LOAD] Retained geospatial metadata: {geo_cols}")

# -----------------------------------------------------------------------
# 2) Define Double DQN Architecture and Training Parameters
# -----------------------------------------------------------------------
    def build_dqn_model(input_size, output_size):
        model = Sequential([
            Input(shape=(input_size,)),
            Dense(128, activation="relu"),
            BatchNormalization(),
            Dropout(0.2),
            Dense(64, activation="relu"),
            BatchNormalization(),
            Dropout(0.2),
            Dense(output_size, activation="linear")
        ])

        learning_rate = 1e-4  # ↓ More stable for high-variance TD targets
        optimizer = Adam(learning_rate=learning_rate)
        loss_fn = Huber(delta=0.5)  # Tighter delta focuses learning near 0 error

        model.compile(optimizer=optimizer, loss=loss_fn)

        return model

    # Initialize forecast‑aware SensorEnv
    env = SensorEnv(
        data=data,
        config_path=args.config,
        metrics_log=str(FORECAST_OUTPUT_FOLDER / "forecast_metrics_log.csv"),
        features=state_features,  # <- must remain for external injection
    )

    # Extract dimensions for DQN input/output
    state_size = env.observation_space.shape[0] if hasattr(env.observation_space, "shape") else 0
    action_size = env.action_space.n if hasattr(env.action_space, "n") else 2

    expected_size = len(state_features) * env.window_size
    if state_size != expected_size:
        raise ValueError(f"Input size mismatch! Got {state_size}, expected {expected_size}")

    logger.info(f"[ENV] Observation size: {state_size}, Action size: {action_size}")
    logger.info(f"[DEBUG] state_features count: {len(state_features)}")
    logger.info(f"[DEBUG] window_size from config: {env.window_size}")
    logger.info(f"[DEBUG] Computed state_size: {state_size}")

    # Define model architecture
    online_model = build_dqn_model(state_size, action_size)
    target_model = build_dqn_model(state_size, action_size)
    target_model.set_weights(online_model.get_weights())

    # Optional: resume from checkpoint
    if resume_weights_path:
        try:
            online_model.load_weights(resume_weights_path)
            target_model.set_weights(online_model.get_weights())
            logger.info(f"[RESUME] Loaded model weights from: {resume_weights_path}")
        except Exception as e:
            log_error(str(e), "[RESUME] Failed to load model weights")

    logger.info(f"[MODEL] Double DQN architecture built. Online and target models initialized.")

    # Training hyperparameters
    max_steps = 168                        # Max steps per episode (~1 week of hourly data)
    batch_size = 128                       # Minibatch size for replay
    gamma = 0.99                           # Reward discount factor
    epsilon = 1.0                          # Initial exploration rate
    epsilon_min = 0.01                     # Minimum epsilon (exploration floor)
    epsilon_decay = 0.995                  # Epsilon decay rate per episode
    target_update_freq = 2                 # Sync interval for target model
    replay_buffer = deque(maxlen=100_000)  # Experience replay memory

    logger.info(f"[TRAINING] Hyperparameters set: gamma={gamma}, epsilon decay={epsilon_decay}, batch={batch_size}")

    # -----------------------------------------------------------------------
    # 3) Early Stopping Configuration
    # -----------------------------------------------------------------------
    early_stopping_enabled = True           # Can be overridden by --no-early-stop CLI flag
    patience = 20                           # Max consecutive episodes without reward improvement
    min_delta = 0.5                         # Reward improvement threshold
    best_reward = float("-inf")             # Track highest reward achieved
    episodes_without_improvement = 0        # Counter for early stopping logic
    reward_history = []                     # Store reward per episode for diagnostics

    logger.info(f"[EARLY STOPPING] Enabled: {early_stopping_enabled}, patience={patience}, delta={min_delta}")

# -----------------------------------------------------------------------
# 4) Action Selection Function (Double DQN Policy)
# -----------------------------------------------------------------------
    def select_action(state, epsilon_val, step_idx=None, env=None, model=None, writer=None):
        """
        Selects an action using the epsilon-greedy policy.

        Args:
            state (np.ndarray): Flattened input state vector
            epsilon_val (float): Exploration probability
            step_idx (int, optional): Training step for diagnostics
            env (SensorEnv): Active environment instance (for action_space)
            model (Keras model): DQN model for Q-value prediction
            writer (SummaryWriter): Optional TensorBoard logger

        Returns:
            Tuple[int, Optional[np.ndarray]]: Action and Q-values
        """
        if env is None or model is None:
            logger.error("[SELECT_ACTION] Missing required 'env' or 'model' parameter.")
            return 0, None  # fail-safe fallback

        if state is None or len(state) == 0:
            logger.error("[SELECT_ACTION] Received empty state. Defaulting to random action.")
            return env.action_space.sample(), None

        try:
            state = np.array(state).flatten().astype("float32")

            if state.shape[0] != state_size:
                logger.warning(f"[SHAPE MISMATCH] select_action received shape {state.shape}, expected {state_size}")
                return env.action_space.sample(), None

            if np.random.rand() < epsilon_val:
                return env.action_space.sample(), None

            q_vals = model.predict(np.array([state]), verbose=0)[0]
            if writer and step_idx is not None:
                writer.add_histogram("Q_Values", q_vals, step_idx)

            return int(np.argmax(q_vals)), q_vals

        except Exception as e:
            log_error(str(e), "select_action::predict")
            return env.action_space.sample(), None

# -----------------------------------------------------------------------
# 5) Experience Replay Function (Double DQN with Target Network)
# -----------------------------------------------------------------------
    def train_from_replay():
        if len(replay_buffer) < batch_size:
            return None  # Not enough samples to train

        minibatch = random.sample(replay_buffer, batch_size)
        total_loss = 0.0

        for idx, (state, action, reward, next_state, done) in enumerate(minibatch):
            # SAFETY PATCH — flatten and validate shape
            state = np.array(state).flatten().astype("float32")
            next_state = np.array(next_state).flatten().astype("float32")

            if len(state.shape) != 1 or state.shape[0] != state_size:
                logger.warning(f"[SHAPE MISMATCH] Replay state shape {state.shape}, expected {state_size}")
                continue
            if len(next_state.shape) != 1 or next_state.shape[0] != state_size:
                logger.warning(f"[SHAPE MISMATCH] Replay next_state shape {next_state.shape}, expected {state_size}")
                continue

            target = reward
            if not done:
                try:
                    next_qs = target_model.predict(np.array([next_state]), verbose=0)[0]
                    best_action = np.argmax(
                        online_model.predict(np.array([next_state]), verbose=0)[0]
                    )
                    target += gamma * next_qs[best_action]
                except Exception as e:
                    log_error(str(e), "[TRAIN] Target prediction failed")
                    continue

            try:
                target_f = online_model.predict(np.array([state]), verbose=0)
                target_f[0][int(action)] = target

                history = online_model.fit(
                    np.array([state]),
                    np.array([target_f[0]]),
                    epochs=1,
                    verbose=0
                )
                loss_val = history.history.get("loss", [0.0])[0] if history else 0.0
                logger.debug(f"[TRAIN] Loss for minibatch sample {idx}: {loss_val:.6f}")
                total_loss += loss_val
            except Exception as e:
                log_error(str(e), "[TRAIN] Model fit failed during replay")

        return total_loss / len(minibatch) if minibatch else 0.0

# -----------------------------------------------------------------------
# 6) Training Loop
# -----------------------------------------------------------------------
    logger.info(f"Starting Double DQN training for {episodes} episodes.")
    resume_episode = resume_episode or 0
    start_time = time.time()
    episode_log = []

    # Fallback if resume_episode not set from CLI
    if "resume_episode" not in globals():
        resume_episode = 0

    if resume_episode is None:
        resume_episode = 0
    if episodes is None:
        raise ValueError("Number of episodes is not defined.")

    for episode in range(resume_episode, resume_episode + episodes):

        try:
            state = env.reset()
            if state is None or len(state) == 0:
                raise ValueError("Initial state is invalid — cannot start episode.")

            total_reward = 0
            total_loss = 0
            loss_count = 0

            for step in range(max_steps):
                try:
                    global_step = episode * max_steps + step

                    action, q_vals = select_action(
                        state, epsilon, step_idx=global_step,
                        env=env, model=online_model, writer=writer
                    )

                    if q_vals is not None and global_step % 50 == 0 and SIMULATION_DIAGNOSTICS_FOLDER:
                        import matplotlib.pyplot as plt
                        fig, ax = plt.subplots()
                        ax.hist(q_vals, bins=10)
                        ax.set_title(f"Q-Values (Step {global_step})")
                        fig_path = os.path.join(
                            SIMULATION_DIAGNOSTICS_FOLDER,
                            f"q_values_step_{global_step:05d}.png"
                        )
                        fig.savefig(fig_path)
                        plt.close(fig)

                    next_state, reward, done, _ = env.step(action)

                    if next_state is None or len(next_state) == 0:
                        logger.warning(f"[STEP {step}] Invalid next state. Skipping to next episode.")
                        break

                    state_vector = np.array(state).flatten().astype("float32")
                    next_vector = np.array(next_state).flatten().astype("float32")

                    if state_vector.shape[0] == state_size and next_vector.shape[0] == state_size:
                        replay_buffer.append((state_vector, action, reward, next_vector, done))
                    else:
                        logger.warning(f"[STEP {step}] Skipped buffer append due to shape mismatch.")

                    state = next_state
                    total_reward += reward

                    loss = train_from_replay()
                    if loss is not None:
                        total_loss += loss
                        loss_count += 1

                    if done:
                        break

                except Exception as e:
                    log_error(str(e), f"[TRAIN] Step failed (Episode {episode}, Step {step})")
                    break

            avg_loss = total_loss / loss_count if loss_count > 0 else 0.0

            if epsilon > epsilon_min:
                epsilon *= epsilon_decay

            if (episode + 1) % target_update_freq == 0:
                target_model.set_weights(online_model.get_weights())

            reward_history.append(total_reward)

            rolling_avg = (
                np.mean(reward_history[-10:]) if len(reward_history) >= 10
                else np.mean(reward_history)
            )
            if writer:
                writer.add_scalar("Reward", total_reward, episode)
                writer.add_scalar("Avg_Loss", avg_loss, episode)
                writer.add_scalar("Epsilon", epsilon, episode)
                writer.add_scalar("Rolling_Reward_Avg", rolling_avg, episode)

            log_line = (
                f"[Episode {episode+1:03d}] Total Reward: {total_reward:.2f} | "
                f"RollingAvg: {rolling_avg:.2f} | "
                f"Epsilon: {epsilon:.4f} | Avg Loss: {avg_loss:.6f}"
            )

            if (episode + 1) % 25 == 0 or total_reward > best_reward:
                logger.info(log_line)
            else:
                logger.debug(log_line)

            # Optional: early stop if rolling average reward hits a desired target
            desired_reward_threshold = 5000.0  # <-- SET THIS BASED ON YOUR EXPECTED SUCCESS LEVEL

            if rolling_avg >= desired_reward_threshold:
                logger.info(f"[EARLY EXIT] Rolling avg reward hit threshold: {rolling_avg:.2f}")
                break

            if "save_every_n" not in globals():
                save_every_n = int(save_every_n or 0)

                intermediate_path = os.path.join(
                    RL_MODEL_OUTPUT_FOLDER,
                    f"deepq_model_episode_{episode+1:03d}.keras"
                )
                online_model.save(intermediate_path)
                logger.info(f"[SAVE] Intermediate model checkpoint: {intermediate_path}")

            episode_log.append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "episode": episode + 1,
                "Final Reward": round(total_reward, 2),
                "Epsilon": round(epsilon, 4),
                "Loss": round(avg_loss, 6),
            })

            if early_stopping_enabled:
                if total_reward > best_reward + min_delta:
                    best_reward = total_reward
                    episodes_without_improvement = 0
                else:
                    episodes_without_improvement += 1

                if episodes_without_improvement >= patience:
                    logger.warning(
                        f"[EARLY STOPPING] No improvement for {patience} episodes. "
                        f"Best reward: {best_reward:.2f}"
                    )
                    break

        except Exception as e:
            log_error(str(e), f"[TRAIN] Exception in Episode {episode + 1}")
            continue

    # -----------------------------------------------------------------------
    # Ensure model save if episodes completed
    # -----------------------------------------------------------------------
    if len(episode_log) == 0:
        logger.warning("[FINAL SAVE] No successful training episodes recorded — skipping model save.")
        return
    end_time = time.time()
    total_time = end_time - start_time
    logger.info(f"[TIMING] Training completed in {total_time:.2f} seconds.")   
    logger.info(f"[TIMING] Training duration: {timedelta(seconds=int(total_time))}")

# -----------------------------------------------------------------------
# 7) Save Final Model and Log Training Summary
# -----------------------------------------------------------------------
    os.makedirs(RL_MODEL_OUTPUT_FOLDER, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    model_save_path = os.path.join(
        RL_MODEL_OUTPUT_FOLDER, f"deepq_model_doubleDQN_{timestamp}.keras"
    )

    # Save the final trained model
    online_model.save(model_save_path)
    logger.info(f"[FINAL SAVE] Double DQN model saved to: {model_save_path}")

    # Prepare training metrics for CSV export
    training_results_csv = os.path.join(METRICS_OUTPUT_FOLDER, "training_results.csv")
    df = pd.DataFrame(episode_log)

    # Append to existing metrics log if present
    if os.path.exists(training_results_csv):
        try:
            previous = pd.read_csv(training_results_csv)
            df = pd.concat([previous, df], ignore_index=True)
        except Exception as e:
            log_error(str(e), "[LOG] Failed to load previous training_results.csv — appending skipped.")

    # Save training metrics log
    df.to_csv(training_results_csv, index=False)
    logger.info(f"[LOG] Training metrics written to: {training_results_csv}")

    logger.debug(f"[DEBUG] select_action called with state shape: {getattr(state, 'shape', 'undefined')}")

    logger.info(f"[LOG] Total episodes logged: {len(episode_log)}")

# -----------------------------------------------------------------------
# 8) CLI Entrypoint and Cleanup
# -----------------------------------------------------------------------
if __name__ == "__main__":
    
    global args
    import argparse

    parser = argparse.ArgumentParser(
        description="BIMv3 Double DQN Trainer (v1.3.2)",
        epilog=(
            "Examples:\n"
            "  python train_dqn.py\n"
            "  python train_dqn.py --episodes 500\n"
            "  python train_dqn.py --config config/custom_vector.yaml\n"
            "  python train_dqn.py --resume path/to/model.keras\n"
            "  python train_dqn.py --save-every-n 100"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    # CLI Arguments
    parser.add_argument("--episodes", type=int, default=750, help="Number of training episodes")
    parser.add_argument("--config", type=str, default="config/state_vector_config.yaml", help="Path to YAML config file")
    parser.add_argument("--resume", type=str, help="Resume training from .keras model")
    parser.add_argument("--save-every-n", type=int, default=0, help="Save model every N episodes")
    parser.add_argument("--log-format", choices=["csv", "tensorboard"], default="csv", help="Logging format")
    parser.add_argument("--no-early-stop", action="store_true", help="Disable early stopping")
    parser.add_argument("--resume-episode", type=int, default=0, help="Starting episode count (if resuming)")
    parser.add_argument("--diag-folder", type=str, help="Path to folder for saving Q-value histograms (optional)")
    parser.add_argument("--keep-merged", action="store_true", help="Preserve merged forecast file after training")
    parser.add_argument("--resume-auto", action="store_true", help="Auto-resume from most recent model checkpoint")
    parser.add_argument("--features", type=str, help="Comma-separated list of RL features to override config")

    args = parser.parse_args()

    try:
        # Bind CLI arguments to global scope
        globals()["episodes"] = args.episodes
        if args.features:
            features_override = [f.strip() for f in args.features.split(",")]
            globals()["RL_STATE_FEATURES"] = features_override
            logger.info(f"[CLI] Overriding RL features via CLI: {features_override}")

        globals()["early_stopping_enabled"] = not args.no_early_stop
        resume_weights_path = None
        if args.resume:
            resume_weights_path = args.resume
        elif args.resume_auto:
            model_files = sorted([
                f for f in os.listdir(RL_MODEL_OUTPUT_FOLDER)
                if f.startswith("deepq_model_episode_") and f.endswith(".keras")
            ], reverse=True)
            if model_files:
                resume_weights_path = os.path.join(RL_MODEL_OUTPUT_FOLDER, model_files[0])
                logger.info(f"[RESUME-AUTO] Found latest checkpoint: {resume_weights_path}")
            else:
                logger.warning("[RESUME-AUTO] No checkpoint found. Starting from scratch.")     

        globals()["resume_weights_path"] = resume_weights_path
        globals()["save_every_n"] = args.save_every_n
        globals()["log_format"] = args.log_format
        globals()["resume_episode"] = args.resume_episode
        globals()["SIMULATION_DIAGNOSTICS_FOLDER"] = args.diag_folder
        
        # Inject config into SensorEnv default args (safe override)
        SensorEnv.__init__.__defaults__ = (
            args.config,
            str(FORECAST_OUTPUT_FOLDER / "forecast_metrics_log.csv"),
        )

        logger.info(
            f"[CLI] Parsed args: episodes={args.episodes}, "
            f"early_stop={not args.no_early_stop}, "
            f"resume={args.resume}, "
            f"resume_episode={args.resume_episode}, "
            f"log_format={args.log_format}"
        )

        # Run training
        main()

    except Exception as e:
        log_error(str(e), "CLI Entrypoint")

    finally:
        # Close writer if it exists
        if "writer" in globals() and writer is not None and hasattr(writer, "close"):
            try:
                writer.close()
            except Exception as e:
                log_error(str(e), "TensorBoard Writer Cleanup")

        # Cleanup merged forecast file
        try:
            cleanup_file = os.path.join(FORECAST_OUTPUT_FOLDER, "forecast_amp_load_merged_latest.csv")
            if not args.keep_merged and os.path.exists(cleanup_file):
                os.remove(cleanup_file)
                logger.info(f"[CLEANUP] Deleted temporary merged forecast amp load: {cleanup_file}")
            elif args.keep_merged:
                logger.info(f"[CLEANUP] Skipped deletion of merged forecast file (user requested --keep-merged).")
        except Exception as cleanup_err:
            log_error(str(cleanup_err), "Cleanup Failure")

        flush_logger()
