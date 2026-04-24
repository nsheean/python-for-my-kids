import React, { useEffect, useState } from 'react';

function ConfusionMatrixOverlay() {
  const [matrixData, setMatrixData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchMatrix = async () => {
      try {
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/confusion_matrix.json");

        // Handle non-200 responses gracefully
        if (!response.ok) {
          throw new Error(`Error: ${response.statusText}`);
        }

        const matrix = await response.json();
        setMatrixData(matrix);
      } catch (error) {
        console.error("Failed to load confusion matrix:", error);
        setError(error.message);
      } finally {
        setLoading(false);
      }
    };

    fetchMatrix();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading confusion matrix...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Failed to load confusion matrix: {error}</p>;
  }

  if (!matrixData || !matrixData.labels) {
    return <p className="text-sm text-gray-500">No data available for confusion matrix.</p>;
  }

  const { labels, matrix } = matrixData;

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2">Confusion Matrix</h3>
      <table className="border border-collapse text-sm w-full text-center">
        <thead>
          <tr>
            <th className="border p-1 bg-gray-100" scope="col">Actual ↓ / Predicted →</th>
            {labels.map((label, i) => (
              <th key={i} className="border p-1 bg-gray-100" scope="col">{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={i}>
              <td className="border p-1 font-semibold bg-gray-50">{labels[i]}</td>
              {row.map((val, j) => (
                <td key={j} className="border p-1">{val}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default ConfusionMatrixOverlay;
