import React, { useEffect, useState } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine
} from 'recharts';

function RewardTrendChangeDetector() {
  const [data, setData] = useState([]);
  const [avgReward, setAvgReward] = useState(null);
  const [thresholds, setThresholds] = useState({ upper: null, lower: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchRewardData = async () => {
      try {
        const response = await fetch("/data/Simulated_IoT_historical/DeepQ/training_results.csv");

        if (!response.ok) {
          throw new Error(`Error: ${response.statusText}`);
        }

        const text = await response.text();
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",");
        const rewardIndex = headers.indexOf("Final Reward");

        if (rewardIndex === -1) {
          throw new Error("Missing required 'Final Reward' column in CSV.");
        }

        const rewards = lines.slice(1).map((line, idx) => {
          const cols = line.split(",");
          return {
            episode: idx + 1,
            reward: parseFloat(cols[rewardIndex])
          };
        });

        const rewardVals = rewards.map(r => r.reward).filter(r => !isNaN(r));
        const mean = rewardVals.reduce((sum, val) => sum + val, 0) / rewardVals.length;
        const stddev = Math.sqrt(rewardVals.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / rewardVals.length);

        setData(rewards);
        setAvgReward(mean.toFixed(2));
        setThresholds({
          upper: (mean + 1.5 * stddev).toFixed(2),
          lower: (mean - 1.5 * stddev).toFixed(2)
        });
      } catch (err) {
        console.error("Error loading reward data:", err);
        setError("Failed to load reward data.");
      } finally {
        setLoading(false);
      }
    };

    fetchRewardData();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading reward trend data...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Error: {error}</p>;
  }

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2" aria-live="polite">Reward Trend Change Detector</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="episode" />
          <YAxis />
          <Tooltip />
          <Line type="monotone" dataKey="reward" stroke="#1976d2" strokeWidth={2} name="Reward" />
          {avgReward && <ReferenceLine y={parseFloat(avgReward)} stroke="gray" strokeDasharray="3 3" label="Avg" />}
          {thresholds.upper && <ReferenceLine y={parseFloat(thresholds.upper)} stroke="#388e3c" strokeDasharray="4 2" label="Upper Threshold" />}
          {thresholds.lower && <ReferenceLine y={parseFloat(thresholds.lower)} stroke="#d32f2f" strokeDasharray="4 2" label="Lower Threshold" />}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default RewardTrendChangeDetector;
