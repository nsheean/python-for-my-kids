import React, { useEffect, useState } from 'react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
    BarChart, Bar
} from 'recharts';

function SimulationDiagnosticsPlotter({ panelId = null }) {
    const [data, setData] = useState([]);
    const [ampPanelData, setAmpPanelData] = useState([]);
    const [temperatureData, setTemperatureData] = useState([]);
    const [faultFrequency, setFaultFrequency] = useState([]);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchCSV = async () => {
            try {
                const response = await fetch("/data/Simulated_IoT_historical/Sensor_Data_latest.csv");
                if (!response.ok) throw new Error("Failed to fetch CSV file");

                const text = await response.text();
                const lines = text.trim().split("\n");
                const headers = lines[0].split(",");

                const index = {
                    timestamp: headers.indexOf("timestamp"),
                    panel_id: headers.indexOf("panel_id"),
                    amp_load: headers.indexOf("amp_load"),
                    temperature_value: headers.indexOf("temperature_value"),
                    fault_active: headers.indexOf("fault_active"),
                    panel_type: headers.indexOf("panel_type"),
                };

                if (Object.values(index).some(i => i === -1)) {
                    throw new Error("Missing required columns in CSV.");
                }

                const rows = lines.slice(1).map(line => {
                    const cols = line.split(",");
                    return {
                        timestamp: cols[index.timestamp],
                        panel_id: cols[index.panel_id],
                        amp_load: parseFloat(cols[index.amp_load]),
                        temperature_value: parseFloat(cols[index.temperature_value]),
                        fault_active: cols[index.fault_active] === "True",
                        panel_type: cols[index.panel_type]
                    };
                });

                setData(rows);

                // Filter amp load by panel if provided
                const ampFiltered = panelId
                    ? rows.filter(d => d.panel_id === panelId)
                    : [];
                setAmpPanelData(ampFiltered);

                // Temp over time — all data
                setTemperatureData(rows);

                // Fault frequency by panel type
                const faultMap = {};
                rows.forEach(row => {
                    if (row.fault_active) {
                        faultMap[row.panel_type] = (faultMap[row.panel_type] || 0) + 1;
                    }
                });
                const faultFreqArray = Object.entries(faultMap).map(([panel_type, count]) => ({
                    panel_type,
                    faults: count
                }));
                setFaultFrequency(faultFreqArray);

            } catch (err) {
                console.error(err);
                setError("Failed to load or process CSV.");
            }
        };

        fetchCSV();
    }, [panelId]);

    if (error) return <p className="text-red-600">{error}</p>;

    return (
        <div className="space-y-6 mt-4">
            {panelId && (
                <div className="bg-white p-4 rounded shadow">
                    <h3 className="text-lg font-semibold mb-2">Amp Load — Panel {panelId}</h3>
                    <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={ampPanelData}>
                            <CartesianGrid strokeDasharray="3 3" />
                            <XAxis dataKey="timestamp" />
                            <YAxis />
                            <Tooltip />
                            <Legend />
                            <Line type="monotone" dataKey="amp_load" stroke="#1976d2" strokeWidth={2} />
                        </LineChart>
                    </ResponsiveContainer>
                </div>
            )}

            <div className="bg-white p-4 rounded shadow">
                <h3 className="text-lg font-semibold mb-2">Temperature Over Time</h3>
                <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={temperatureData}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="timestamp" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="temperature_value" stroke="#e91e63" strokeWidth={2} />
                    </LineChart>
                </ResponsiveContainer>
            </div>

            <div className="bg-white p-4 rounded shadow">
                <h3 className="text-lg font-semibold mb-2">Fault Frequency by Panel Type</h3>
                <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={faultFrequency} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis type="number" />
                        <YAxis dataKey="panel_type" type="category" />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="faults" fill="#d32f2f" name="Fault Events" />
                    </BarChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
}

export default SimulationDiagnosticsPlotter;
