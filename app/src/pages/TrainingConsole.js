import React, { useEffect, useState } from 'react';

function TrainingConsole() {
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState(null);
  const [triggerStatus, setTriggerStatus] = useState(null);

  useEffect(() => {
    const fetchLogs = async () => {
      try {
        const response = await fetch('/data/Simulated_IoT_historical/DeepQ/training_results.csv');
        const text = await response.text();

        const rows = text.trim().split('\n');
        const headers = rows[0].split(',');
        const entries = rows.slice(1).map(line => {
          const values = line.split(',');
          return Object.fromEntries(headers.map((h, i) => [h, values[i]]));
        });

        setLogs(entries);
      } catch (err) {
        setError(`Failed to load training logs: ${err.message}`);
      }
    };

    fetchLogs();
  }, []);

  const triggerTrainingPipeline = async () => {
    try {
      const res = await fetch('/run-training', { method: 'POST' });
      const result = await res.json();
      if (result.message) {
        setTriggerStatus({ success: true, msg: result.message });
      } else {
        setTriggerStatus({ success: false, msg: result.error });
      }
    } catch (err) {
      setTriggerStatus({ success: false, msg: 'Request failed: ' + err.message });
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold">Training Console</h2>

      <div>
        <button
          onClick={triggerTrainingPipeline}
          className="bg-gray-800 text-white px-4 py-2 mb-2 rounded shadow hover:bg-gray-900"
        >
          Run Training Pipeline
        </button>
        {triggerStatus && (
          <p className={`text-sm mt-1 ${triggerStatus.success ? 'text-green-700' : 'text-red-700'}`}>
            {triggerStatus.msg}
          </p>
        )}
      </div>

      {error && (
        <div className="text-red-600 bg-red-100 p-2 rounded">{error}</div>
      )}

      {logs.length > 0 ? (
        <div className="overflow-auto border rounded">
          <table className="w-full text-sm table-auto border-collapse">
            <thead>
              <tr>
                {Object.keys(logs[0]).map((key, i) => (
                  <th key={i} className="border px-2 py-1 bg-gray-100 font-medium">{key}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {logs.map((entry, idx) => (
                <tr key={idx}>
                  {Object.values(entry).map((val, i) => (
                    <td key={i} className="border px-2 py-1">{val}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="text-gray-600 text-sm">No training logs available at this time.</p>
      )}
    </div>
  );
}

export default TrainingConsole;
