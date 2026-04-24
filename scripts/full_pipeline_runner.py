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
Title: BIMv3 Training Pipeline Orchestrator (v{version})
Author: Nathanael Sheean
Date: 28 March 2025
Location: scripts/modeling/reinforcement_learning/train_pipeline_orchestrator.py

Description:
    Manual training pipeline orchestrator to execute the full modeling loop:
    1. Schema Validation
    2. Sensor EDA Cleaning
    3. State Vector Preprocessing
    4. Forecast Model Training
    5. Double DQN Training
    6. Post-Training Diagnostics and Summary

    Logs all stages and outcomes into logs/pipeline_run_summary.csv.
    Ensures transparency, reproducibility, and manual control.
===============================================================================
""".format(version=__version__)

import os
from datetime import datetime

import pandas as pd

from config.env_config import DATA_FOLDER, DQN_OUTPUT_FOLDER

from scripts.modeling.reinforcement_learning.train_dqn import \
    main as train_dqn_main
from scripts.modeling.utils.logger import flush_logger, log, log_error
from scripts.modeling.utils.validate_input_schema import validate_input_schema

# ------------------------------------------------------------------------------
# 1) Path Setup
# ------------------------------------------------------------------------------
LOGS_FOLDER = os.path.join(os.getcwd(), "logs")
os.makedirs(LOGS_FOLDER, exist_ok=True)

SUMMARY_LOG = os.path.join(LOGS_FOLDER, "pipeline_run_summary.csv")
DIAGNOSTICS_FOLDER = os.path.join(LOGS_FOLDER, "diagnostics")
os.makedirs(DIAGNOSTICS_FOLDER, exist_ok=True)


# ------------------------------------------------------------------------------
# 2) Logging Helper
# ------------------------------------------------------------------------------
def log_pipeline_run(stage: str, status: str, notes: str = "") -> None:
    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = {"timestamp": now, "stage": stage, "status": status, "notes": notes}

        if os.path.exists(SUMMARY_LOG):
            df = pd.read_csv(SUMMARY_LOG)
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        else:
            df = pd.DataFrame([row])

        df.to_csv(SUMMARY_LOG, index=False)
        log(f"Pipeline stage '{stage}' logged with status: {status}")
    except Exception as e:
        log_error(str(e), f"Failed to log pipeline stage '{stage}'")


# ------------------------------------------------------------------------------
# 3) Post-Training Diagnostics
# ------------------------------------------------------------------------------
def run_post_training_diagnostics(
    results_dict: dict,
    rewards_list: list,
    q_values: list,
    true_labels: list = None,
    predicted_labels: list = None,
) -> None:
    try:
        from scripts.modeling.reinforcement_learning.reward_anomaly_detector import (
            detect_reward_anomalies, plot_reward_anomalies,
            save_anomaly_report)
        from scripts.modeling.utils.metrics import save_training_summary
        from scripts.tools.visualizations.confusion_matrix_overlay import \
            plot_confusion_matrix
        from scripts.tools.visualizations.reward_trend_change_detector import \
            detect_reward_trends
        from scripts.tools.visualizations.training_diagnostics_plotter import (
            plot_epsilon_decay, plot_reward_progression)

        summary_csv_path = os.path.join(DIAGNOSTICS_FOLDER, "training_results.csv")
        save_training_summary(results_dict, summary_csv_path)

        if rewards_list:
            plot_reward_progression(
                pd.DataFrame(
                    {
                        "episode": list(range(len(rewards_list))),
                        "total_reward": rewards_list,
                    }
                ),
                output_dir=DIAGNOSTICS_FOLDER,
            )

            if "epsilon_final" in results_dict:
                plot_epsilon_decay(
                    pd.DataFrame(
                        {
                            "episode": list(range(len(rewards_list))),
                            "epsilon": [results_dict["epsilon_final"]]
                            * len(rewards_list),
                        }
                    ),
                    output_dir=DIAGNOSTICS_FOLDER,
                )

            detect_reward_trends(
                reward_series=rewards_list,
                window=10,
                min_delta=5.0,
                plot_only=False,
                save_path=os.path.join(
                    DIAGNOSTICS_FOLDER, "reward_trend_change_detection.png"
                ),
            )

            anomaly_df = detect_reward_anomalies(
                reward_series=rewards_list, window=10, z_thresh=2.5
            )
            save_anomaly_report(
                anomaly_df,
                output_path=os.path.join(
                    DIAGNOSTICS_FOLDER, "reward_anomaly_report.csv"
                ),
            )
            plot_reward_anomalies(
                anomaly_df,
                output_path=os.path.join(
                    DIAGNOSTICS_FOLDER, "reward_anomalies_plot.png"
                ),
            )

        if true_labels is not None and predicted_labels is not None:
            plot_confusion_matrix(
                predictions=predicted_labels,
                actuals=true_labels,
                class_labels=None,
                title="Post-Training Confusion Matrix",
                plot_only=False,
                save_path=os.path.join(DIAGNOSTICS_FOLDER, "confusion_matrix.png"),
            )

        log("Post-training diagnostics and summary completed successfully.")
        log(f"Saved training summary to: {summary_csv_path}")

    except Exception as e:
        log_error(str(e), "Error during post-training diagnostics")


# ------------------------------------------------------------------------------
# 4) Run Full Pipeline
# ------------------------------------------------------------------------------
def run_pipeline() -> None:
    log("Starting BIMv3 full training pipeline execution...")

    # [NEW] Schema validation step
    try:
        log("[PRECHECK] Validating uploaded input schema...")
        schema_path = os.path.join(
            os.getcwd(), "config", "state_vector_input_schema.json"
        )
        from glob import glob

        enhanced_files = sorted(
            glob(os.path.join(DQN_OUTPUT_FOLDER, "Enhanced_Sensor_Data_*.csv")),
            key=os.path.getmtime,
            reverse=True,
        )
        if not enhanced_files:
            raise FileNotFoundError("No Enhanced Sensor Data CSVs found for validation.")
        sensor_data_path = enhanced_files[0]

        validation_result = validate_input_schema(sensor_data_path, schema_path)

        if not validation_result.get("valid", False):
            log_pipeline_run("Schema Validation", "Failed", str(validation_result))
            return

        log_pipeline_run("Schema Validation", "Success")

    except Exception as e:
        log_error(str(e), "Schema validation step failed")
        log_pipeline_run("Schema Validation", "Failed", str(e))
        return

    try:
        log("[STEP 1] Running EDA Cleaning...")
        from scripts.preprocessing import eda_cleaning

        log_pipeline_run("EDA Cleaning", "Success")
    except Exception as e:
        log_error(str(e), "EDA Cleaning failed")
        log_pipeline_run("EDA Cleaning", "Failed", str(e))
        return

    try:
        log("[STEP 2] Running State Vector Preprocessing...")
        from scripts.preprocessing import state_vector_preprocessing

        state_vector_preprocessing.main()
        log_pipeline_run("State Vector Preprocessing", "Success")
    except Exception as e:
        log_error(str(e), "State Vector Preprocessing failed")
        log_pipeline_run("State Vector Preprocessing", "Failed", str(e))
        return

    try:
        log("[STEP 3] Running Forecast Training...")
        from scripts.modeling.forecasting import train_forecaster

        train_forecaster.main()
        log_pipeline_run("Forecast Training", "Success")
    except Exception as e:
        log_error(str(e), "Forecast Training failed")
        log_pipeline_run("Forecast Training", "Failed", str(e))
        return

    try:
        log("[STEP 4] Running Double DQN Training...")
        train_outputs = train_dqn_main()
        if not train_outputs or len(train_outputs) != 7:
            raise ValueError(
                "Unexpected output from train_dqn.main(). Expected 7 values."
            )

        (
            total_episodes,
            rewards_list,
            q_value_log,
            final_epsilon,
            training_duration,
            true_sensor_classes,
            predicted_sensor_classes,
        ) = train_outputs or (0, [], [], 1.0, 0.0, [], [])

        log_pipeline_run("Double DQN Training", "Success")

    except Exception as e:
        log_error(str(e), "Double DQN Training failed")
        log_pipeline_run("Double DQN Training", "Failed", str(e))
        return

    try:
        log("[STEP 5] Running Post-training Diagnostics...")

        results_dict = {
            "episodes": total_episodes,
            "avg_reward": sum(rewards_list) / len(rewards_list) if rewards_list else 0,
            "max_reward": max(rewards_list) if rewards_list else 0,
            "min_reward": min(rewards_list) if rewards_list else 0,
            "epsilon_final": final_epsilon,
            "training_duration_min": (
                round(training_duration / 60, 2) if training_duration else 0
            ),
        }

        run_post_training_diagnostics(
            results_dict=results_dict,
            rewards_list=rewards_list or [],
            q_values=q_value_log or [],
            true_labels=true_sensor_classes or [],
            predicted_labels=predicted_sensor_classes or [],
        )
        log_pipeline_run("Post-training Diagnostics", "Success")
    except Exception as e:
        log_error(str(e), "Post-training Diagnostics failed")
        log_pipeline_run("Post-training Diagnostics", "Failed", str(e))
        return

    log("BIMv3 full training pipeline completed successfully.")
    flush_logger()


# ------------------------------------------------------------------------------
# 5) CLI Entry Point
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    run_pipeline()
