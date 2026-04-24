import React, { useEffect, useState } from 'react';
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

function RewardPlot() {
  const [data, setData] = useState([]);

  useEffect(() => {
    const fetchRewardData = async () => {
      try {
        // Replace with actual backend endpoint if available
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/training_results.csv");
        const text = await response.text();

        // Simple CSV parser (client-side)
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",");
        const rewardIndex = headers.indexOf("Final Reward");
        const timestampIndex = headers.indexOf("timestamp");

        const rewardData = lines.slice(1).map((line, i) => {
          const cols = line.split(",");
          return {
            episode: i + 1,
            reward: parseFloat(cols[rewardIndex]),
            timestamp: cols[timestampIndex]
          };
        });

        setData(rewardData);
      } catch (error) {
        console.error("Error loading reward data:", error);
      }
    };

    fetchRewardData();
  }, []);

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-bold mb-2">RL Training Reward Progression</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="episode" label={{ value: "Episode", position: "insideBottomRight", offset: -5 }} />
          <YAxis domain={['auto', 'auto']} label={{ value: "Reward", angle: -90, position: "insideLeft" }} />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="reward" stroke="#ff7300" name="Reward" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default RewardPlot;
