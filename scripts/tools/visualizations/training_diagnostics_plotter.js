import React, { useEffect, useState } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend
} from 'recharts';

function TrainingDiagnosticsPlotter() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchTrainingData = async () => {
      try {
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/training_results.csv");

        if (!response.ok) {
          throw new Error(`Error: ${response.statusText}`);
        }

        const text = await response.text();
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",");

        const epochIndex = headers.indexOf("Epoch");
        const lossIndex = headers.indexOf("Loss");
        const accuracyIndex = headers.indexOf("Accuracy");

        if (epochIndex === -1 || lossIndex === -1 || accuracyIndex === -1) {
          throw new Error("Missing required columns in CSV.");
        }

        const trainingStats = lines.slice(1).map((line) => {
          const cols = line.split(",");
          return {
            epoch: parseInt(cols[epochIndex], 10),
            loss: parseFloat(cols[lossIndex]),
            accuracy: parseFloat(cols[accuracyIndex]),
          };
        });

        setData(trainingStats);
      } catch (error) {
        console.error("Error loading training diagnostics data:", error);
        setError("Failed to load training diagnostics data.");
      } finally {
        setLoading(false);
      }
    };

    fetchTrainingData();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading training diagnostics...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Error: {error}</p>;
  }

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2" aria-live="polite">Training Diagnostics: Loss and Accuracy</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="epoch" />
          <YAxis />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="loss" stroke="#8884d8" name="Loss" strokeWidth={2} />
          <Line type="monotone" dataKey="accuracy" stroke="#82ca9d" name="Accuracy" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default TrainingDiagnosticsPlotter;
