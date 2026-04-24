import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer
} from 'recharts';

function RewardDistributionPlotter() {
  const [data, setData] = useState([]);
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

        const rewardValues = lines.slice(1).map(line => {
          const cols = line.split(",");
          return parseFloat(cols[rewardIndex]);
        });

        // Bucket rewards into histogram bins (round to nearest 5 units)
        const histogram = {};
        rewardValues.forEach(val => {
          if (!isNaN(val)) {
            const bin = Math.round(val / 5) * 5;
            histogram[bin] = (histogram[bin] || 0) + 1;
          }
        });

        const distribution = Object.entries(histogram).map(([key, count]) => ({
          reward: parseFloat(key),
          count
        }));

        setData(distribution);
      } catch (error) {
        console.error("Failed to load reward distribution:", error);
        setError(error.message);
      } finally {
        setLoading(false);
      }
    };

    fetchRewardData();
  }, []);

  if (loading) {
    return <p className="text-sm text-gray-500">Loading reward distribution data...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-500">Failed to load reward distribution data: {error}</p>;
  }

  return (
    <div className="mt-4 bg-white p-4 rounded-lg shadow">
      <h3 className="text-lg font-semibold mb-2" aria-live="polite">Reward Distribution Histogram</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="reward" label={{ value: "Reward (binned)", position: "insideBottom", offset: -5 }} />
          <YAxis label={{ value: "Frequency", angle: -90, position: "insideLeft" }} />
          <Tooltip />
          <Bar dataKey="count" fill="#7b2cbf" name="Episode Count" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default RewardDistributionPlotter;
