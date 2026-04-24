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
# ==================================================================================
# Title: IoT Sensor Data Dashboard Server   (v{version})
# Author: Nathanael Sheean
# Date: March 2025
#
# Description:
#     A Flask-based web server that serves a dashboard for visualizing IoT sensor data.
#     The server provides an API endpoint to fetch the latest sensor data from CSV files
#     stored in a specified directory. The dashboard frontend is served from a static HTML file.
#
# Usage:
#     - Run the script to start the Flask server.
#     - Access the dashboard at http://localhost:5001/.
#     - The API endpoint for latest data is available at http://localhost:5001/api/latest.
#
# ==================================================================================
""".format(version=__version__)

from flask import Flask, jsonify, send_from_directory
import pandas as pd
from pathlib import Path

app = Flask(__name__)
STREAM_DIR = Path("data/Streamed_IoT_historical")

@app.route("/")
def index():
    return send_from_directory("static", "dashboard_frontend.html")

@app.route("/api/latest")
def latest_data():
    files = sorted(STREAM_DIR.glob("Sensor_Stream_*.csv"), reverse=True)
    for f in files:
        try:
            df = pd.read_csv(f)
            latest = df.sort_values("timestamp").tail(100)
            return jsonify(latest.to_dict(orient="records"))
        except Exception:
            continue
    return jsonify([])

if __name__ == "__main__":
    app.run(debug=True, port=5001)
