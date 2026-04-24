import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

function ModelPerformancePlots() {
  const [metricsData, setMetricsData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/training_results.csv");

        if (!response.ok) {
          throw new Error(`Error: ${response.statusText}`);
        }

        const text = await response.text();
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",");

        // Ensure the required columns are present
        const mseIndex = headers.indexOf("MSE");
        const maeIndex = headers.indexOf("MAE");
        const r2Index = headers.indexOf("R2");
        const modelIndex = headers.indexOf("Model Type");

        if (mseIndex === -1 || maeIndex === -1 || r2Index === -1 || modelIndex === -1) {
          throw new Error("Missing required columns in CSV: 'MSE', 'MAE', 'R2', and/or 'Model Type'");
        }

        const rows = lines.slice(1).map((line) => {
          const cols = line.split(",");
          return {
            model: cols[modelIndex] || "Unknown",
            mse: parseFloat(cols[mseIndex]),
            mae: parseFloat(cols[maeIndex]),
            r2: parseFloat(cols[r2Index]),
          };
        });

        setMetricsData(rows);
      } catch (error) {
        console.error("Error loading model performance data:", error);
        setError(error.message);
      } finally {
        setLoading(false);
      }
    };

    fetchMetrics();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading model performance data...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Failed to load model performance data: {error}</p>;
  }

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2" aria-live="polite">Model Performance Comparison</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={metricsData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="model" />
          <YAxis />
          <Tooltip />
          <Legend />
          <Bar dataKey="mse" fill="#8884d8" name="MSE" />
          <Bar dataKey="mae" fill="#82ca9d" name="MAE" />
          <Bar dataKey="r2" fill="#ffc658" name="R²" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default ModelPerformancePlots;
