import React, { useEffect, useState } from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer
} from 'recharts';

function ForecastDriftTracker() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchErrorData = async () => {
      try {
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/forecast_error_log.csv");

        // Handle non-200 responses gracefully
        if (!response.ok) {
          throw new Error(`Error: ${response.statusText}`);
        }

        const text = await response.text();
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",");

        // Ensure required columns exist
        const timestampIndex = headers.indexOf("timestamp");
        const errorIndex = headers.indexOf("error");

        if (timestampIndex === -1 || errorIndex === -1) {
          throw new Error("Missing required columns in CSV: 'timestamp' and/or 'error'");
        }

        const driftData = lines.slice(1).map((line) => {
          const cols = line.split(",");
          return {
            timestamp: cols[timestampIndex],
            error: parseFloat(cols[errorIndex])
          };
        });

        setData(driftData);
      } catch (err) {
        console.error("Forecast drift data error:", err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchErrorData();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading forecast drift data...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Failed to load forecast drift data: {error}</p>;
  }

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2" aria-live="polite">Forecast Error Drift Over Time</h3>
      <ResponsiveContainer width="100%" height={300}>
        <AreaChart data={data}>
          <defs>
            <linearGradient id="colorError" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ff7300" stopOpacity={0.8} />
              <stop offset="95%" stopColor="#ff7300" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="timestamp" />
          <YAxis />
          <Tooltip />
          <Area
            type="monotone"
            dataKey="error"
            stroke="#ff7300"
            fillOpacity={1}
            fill="url(#colorError)"
            name="Prediction Error"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export default ForecastDriftTracker;
