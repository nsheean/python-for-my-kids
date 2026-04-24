import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
  ResponsiveContainer
} from 'recharts';

function ForecastChart() {
  const [data, setData] = useState([]);

  useEffect(() => {
    // Simulated static forecast data for placeholder
    const exampleData = [
      { timestamp: "10:00", actual: 0.82, predicted: 0.78 },
      { timestamp: "11:00", actual: 0.86, predicted: 0.81 },
      { timestamp: "12:00", actual: 0.91, predicted: 0.88 },
      { timestamp: "13:00", actual: 0.89, predicted: 0.87 },
      { timestamp: "14:00", actual: 0.84, predicted: 0.83 }
    ];
    setData(exampleData);
  }, []);

  return (
    <div className="p-2 bg-white rounded-xl shadow-md">
      <h2 className="text-lg font-semibold mb-2">Forecast vs Actual Load</h2>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="timestamp" />
          <YAxis domain={['auto', 'auto']} />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="actual" stroke="#8884d8" strokeWidth={2} name="Actual Load" />
          <Line type="monotone" dataKey="predicted" stroke="#82ca9d" strokeWidth={2} name="Predicted Load" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default ForecastChart;
