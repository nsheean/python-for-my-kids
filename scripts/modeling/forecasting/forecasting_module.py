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
Title: Forecasting Model Utility Module (LSTM / RF Contextual) (v{version})
Author: Nathanael Sheean
Date: April 2025
Location: scripts/modeling/forecasting/forecasting_module.py

Description:
    Provides reusable forecasting functions using contextual state vectors.
    Supports LSTM and Random Forest-based forecasts for IoT sensor systems.

    Explicitly uses BIMv3-standard forecasting input windows (17 features),
    ensuring compatibility with inference, drift tracking, and RL integration.
===============================================================================
""".format(version=__version__)

import numpy as np
import pandas as pd
from typing import Optional

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

try:
    from tensorflow.keras.layers import LSTM, Dense, Input
    from tensorflow.keras.models import Sequential
except ImportError as e:
    raise ImportError("TensorFlow 2.15.0 is required. Use: pip install tensorflow==2.15.0") from e

from scripts.modeling.utils.logger import log_error, setup_logger, flush_logger
from config.env_config import FORECAST_FEATURES, FORECAST_TARGET

logger = setup_logger("forecasting_module")


# ------------------------------------------------------------------------------
# 1. Forecast Dispatcher
# ------------------------------------------------------------------------------
def run_forecast(data: pd.DataFrame, target_column: str, features: Optional[list[str]] = None):
    try:
        if target_column not in data.columns:
            logger.warning(f"[FORECAST] Target column '{target_column}' not found. Skipping.")
            return None, None, None, None

        data = data.sort_values("timestamp").copy()
        data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce")

        if features is not None:
            missing = [f for f in features if f not in data.columns]
            if missing:
                log_error(f"Missing forecast features: {missing}", context="run_forecast")
                return None, None, None, None

            selected_cols = ["timestamp", target_column] + features
            data = data[selected_cols]

        # Use LSTM for Amp_Load and Temperature
        if target_column.lower() in {"amp_load", "temperature_value"}:
            return _run_lstm_model(data, target_column)
        else:
            return _run_rf_model(data, target_column)

    except Exception as e:
        log_error(str(e), context=f"Dispatch error for target: {target_column}")
        return None, None, None, None


# ------------------------------------------------------------------------------
# 2. LSTM Forecast Implementation (uses BIMv3 contextual window)
# ------------------------------------------------------------------------------
def _run_lstm_model(data: pd.DataFrame, target_column: str):
    try:
        logger.info(f"[LSTM] Forecasting using 17-feature contextual window")

        input_features = [f for f in FORECAST_FEATURES if f != target_column]
        window_size = 10

        base_columns = input_features + [target_column, "timestamp"]
        df = data.loc[:, ~data.columns.duplicated()].copy()
        df = df[base_columns].dropna().reset_index(drop=True)

        X, y, timestamps = [], [], []
        for i in range(len(df) - window_size):
            window = df.iloc[i:i + window_size]
            X_window = window[input_features].values
            y_target = window[target_column].values[-1]
            ts_point = pd.to_datetime(window["timestamp"].values[-1])

            if X_window.shape != (window_size, len(input_features)):
                continue

            X.append(X_window)
            y.append(y_target)
            timestamps.append(ts_point)

        if not X:
            logger.warning("[LSTM] No valid windows constructed.")
            return None, None, None, None

        X = np.array(X, dtype=np.float32)
        y = np.array(y, dtype=np.float32).flatten()
        timestamps = pd.Series(timestamps).astype(str)

        logger.info(f"[LSTM] {len(X)} valid windows. Final input shape: {X.shape}")
        assert len(X) == len(y)

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
        ts_test = timestamps[len(X_train):].reset_index(drop=True)

        logger.info(f"[LSTM] Test set range: {ts_test.iloc[0]} → {ts_test.iloc[-1]}")

        model = Sequential([
            Input(shape=(window_size, len(input_features))),
            LSTM(64, activation="relu"),
            Dense(1)
        ])
        model.compile(optimizer="adam", loss="mse")
        model.fit(X_train, y_train, epochs=10, verbose=0)

        model._feature_names = input_features

        predictions = model.predict(X_test, verbose=0).flatten()
        min_len = min(len(ts_test), len(y_test), len(predictions))

        result_df = pd.DataFrame({
            "timestamp": ts_test.iloc[:min_len],
            "y_true": y_test[:min_len],
            "y_pred": predictions[:min_len]
        })

        return model, result_df, y_test[:min_len], predictions[:min_len]

    except Exception as e:
        log_error(str(e), context="LSTM forecast error")
        return None, None, None, None


# ------------------------------------------------------------------------------
# 3. Random Forest Forecast (Legacy Single-Step Model)
# ------------------------------------------------------------------------------
def _run_rf_model(data: pd.DataFrame, target_column: str):
    try:
        logger.info(f"[RF] Forecasting {target_column} using lag features")

        data["value_lag1"] = data[target_column].shift(1)
        data.dropna(inplace=True)

        X = data[["value_lag1"]].values
        y = data[target_column].values

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
        model = RandomForestRegressor(n_estimators=100)
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        result_df = pd.DataFrame({
            "timestamp": data["timestamp"].values[-len(predictions):],
            "y_true": y_test,
            "y_pred": predictions
        })

        return model, result_df, y_test, predictions

    except Exception as e:
        log_error(str(e), context=f"RF forecast error: {target_column}")
        return None, None, None, None


# ------------------------------------------------------------------------------
# 4. Flush Logger
# ------------------------------------------------------------------------------
flush_logger()
