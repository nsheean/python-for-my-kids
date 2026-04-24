import React from 'react';

function InputPreviewPanel({ fileData }) {
  if (!fileData || fileData.length === 0) return null;

  const headers = Object.keys(fileData[0]);

  return (
    <div className="mt-4 bg-white border rounded p-2">
      <h3 className="text-sm font-semibold mb-1">CSV Data Preview</h3>
      <div className="overflow-x-auto max-h-60 overflow-y-auto text-sm">
        <table className="min-w-full border text-left">
          <thead>
            <tr>
              {headers.map((h, i) => (
                <th key={i} className="border px-2 py-1 bg-gray-100">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {fileData.slice(0, 5).map((row, rowIndex) => (
              <tr key={rowIndex}>
                {headers.map((h, i) => (
                  <td key={i} className="border px-2 py-1">{row[h]}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs mt-2 text-gray-600">Showing first 5 records only</p>
    </div>
  );
}

export default InputPreviewPanel;
