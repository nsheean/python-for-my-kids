import React, { useEffect, useState } from 'react';

function ModelPerformance() {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const response = await fetch('/model-metrics');
        const data = await response.json();

        if (data.error) {
          setError(data.error);
        } else {
          setMetrics(data);
        }
      } catch (err) {
        setError(`Failed to fetch model metrics: ${err.message}`);
      }
    };

    fetchMetrics();
  }, []);

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold">Model Performance Summary</h2>

      {error && (
        <div className="text-red-600 bg-red-100 p-2 rounded">{error}</div>
      )}

      {metrics ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="border p-4 rounded bg-gray-50">
            <p className="text-sm text-gray-600">Model Name</p>
            <p className="font-medium text-gray-900">{metrics.model_name}</p>
          </div>
          <div className="border p-4 rounded bg-gray-50">
            <p className="text-sm text-gray-600">Timestamp</p>
            <p className="font-medium text-gray-900">{metrics.timestamp}</p>
          </div>
          <div className="border p-4 rounded bg-gray-50">
            <p className="text-sm text-gray-600">Mean Squared Error (MSE)</p>
            <p className="font-medium text-gray-900">{metrics.mse}</p>
          </div>
          <div className="border p-4 rounded bg-gray-50">
            <p className="text-sm text-gray-600">Mean Absolute Error (MAE)</p>
            <p className="font-medium text-gray-900">{metrics.mae}</p>
          </div>
          <div className="border p-4 rounded bg-gray-50">
            <p className="text-sm text-gray-600">R² Score</p>
            <p className="font-medium text-gray-900">{metrics.r2}</p>
          </div>
          <div className="border p-4 rounded bg-gray-50">
            <p className="text-sm text-gray-600">Final RL Reward</p>
            <p className="font-medium text-gray-900">{metrics.reward}</p>
          </div>
        </div>
      ) : (
        <p className="text-sm text-gray-600">Metrics not available at this time.</p>
      )}
    </div>
  );
}

export default ModelPerformance;
