import React, { useEffect, useState } from 'react';

function ModelPerformancePanel() {
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    // Replace with backend endpoint or static CSV parsing logic
    const fetchMetrics = async () => {
      try {
        const response = await fetch("http://localhost:8501/model-metrics");
        const result = await response.json();
        setMetrics(result);
      } catch (error) {
        console.error("Error fetching model metrics:", error);
      }
    };

    fetchMetrics();
  }, []);

  if (!metrics) return <p className="text-sm">Loading model metrics...</p>;

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-bold mb-2">Model Performance Summary</h3>
      <ul className="text-sm text-gray-700">
        <li><strong>Model Name:</strong> {metrics.model_name}</li>
        <li><strong>Last Updated:</strong> {metrics.timestamp}</li>
        <li><strong>MSE:</strong> {metrics.mse}</li>
        <li><strong>MAE:</strong> {metrics.mae}</li>
        <li><strong>R² Score:</strong> {metrics.r2}</li>
        <li><strong>Final Reward:</strong> {metrics.reward}</li>
      </ul>
    </div>
  );
}

export default ModelPerformancePanel;
