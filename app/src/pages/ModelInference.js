import React, { useState } from 'react';

function ModelInference() {
  const [inputData, setInputData] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleInputChange = (e) => {
    setInputData(e.target.value);
    setResult(null);
    setError(null);
  };

  const handleInference = async () => {
    try {
      const parsed = JSON.parse(inputData);
      if (!Array.isArray(parsed)) {
        throw new Error('Input must be a valid JSON array.');
      }

      const response = await fetch('/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ inputs: parsed }),
      });

      const data = await response.json();
      if (data.predictions) {
        setResult(data.predictions);
      } else if (data.error) {
        setError(data.error);
      }
    } catch (err) {
      setError(`Invalid input or prediction failed: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold">Model Inference Panel</h2>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Enter JSON-formatted input array
        </label>
        <textarea
          value={inputData}
          onChange={handleInputChange}
          rows={6}
          className="w-full border rounded p-2 text-sm font-mono"
          placeholder='Example: [[0.25, 1.4, 0.75, 0.9], [0.6, 1.2, 0.8, 0.7]]'
        />
      </div>

      <button
        onClick={handleInference}
        className="bg-gray-800 text-white px-4 py-2 rounded hover:bg-gray-900"
      >
        Run Inference
      </button>

      {result && (
        <div className="mt-4 text-sm bg-gray-100 p-4 rounded border">
          <h3 className="font-medium mb-2">Predictions</h3>
          <pre className="whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}

      {error && (
        <div className="mt-4 text-sm text-red-700 bg-red-100 p-3 rounded border">
          {error}
        </div>
      )}
    </div>
  );
}

export default ModelInference;
