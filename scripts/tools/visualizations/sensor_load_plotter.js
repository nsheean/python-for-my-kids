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

function SensorLoadPlotter() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchSensorData = async () => {
      try {
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/Enhanced_Sensor_Data_latest.csv");

        if (!response.ok) {
          throw new Error(`Error: ${response.statusText}`);
        }

        const text = await response.text();
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",");

        const timeIndex = headers.indexOf("timestamp");
        const ampIndex = headers.indexOf("amp_load");
        const tempIndex = headers.indexOf("temperature_value");

        if (timeIndex === -1 || ampIndex === -1 || tempIndex === -1) {
          throw new Error("Missing required columns in CSV.");
        }

        const timeSeries = lines.slice(1).map((line) => {
          const cols = line.split(",");
          return {
            timestamp: cols[timeIndex],
            amp_load: parseFloat(cols[ampIndex]),
            temperature: parseFloat(cols[tempIndex]),
          };
        });

        setData(timeSeries);
      } catch (error) {
        console.error("Error loading sensor data:", error);
        setError("Failed to load sensor data.");
      } finally {
        setLoading(false);
      }
    };

    fetchSensorData();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading sensor data...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Error: {error}</p>;
  }

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2" aria-live="polite">Sensor Load and Temperature Over Time</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="timestamp" />
          <YAxis />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="amp_load" stroke="#1976d2" name="Amp Load" strokeWidth={2} />
          <Line type="monotone" dataKey="temperature" stroke="#e91e63" name="Temperature (°C)" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default SensorLoadPlotter;
