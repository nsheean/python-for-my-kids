import React, { useEffect, useState } from 'react';

function InputPreviewPanel({ file }) {
  const [previewData, setPreviewData] = useState([]);
  const [headers, setHeaders] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!file) return;

    const reader = new FileReader();

    reader.onload = () => {
      try {
        const text = reader.result;
        const lines = text.trim().split('\n');
        const headersLine = lines[0].split(',');

        const rows = lines.slice(1, 6).map((line) => {
          const values = line.split(',');
          return values;
        });

        setHeaders(headersLine);
        setPreviewData(rows);
      } catch (err) {
        setError(`Failed to preview file: ${err.message}`);
      }
    };

    reader.onerror = () => {
      setError('File reading error.');
    };

    reader.readAsText(file);
  }, [file]);

  return (
    <div className="border rounded p-4 bg-white shadow-sm mt-6">
      <h3 className="text-sm font-medium mb-2">CSV Input Preview (First 5 Records)</h3>

      {error && <p className="text-red-700 text-sm">{error}</p>}

      {headers.length > 0 && previewData.length > 0 ? (
        <div className="overflow-auto">
          <table className="text-sm table-auto w-full border-collapse">
            <thead>
              <tr>
                {headers.map((header, idx) => (
                  <th key={idx} className="border px-2 py-1 bg-gray-100 text-left">
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {previewData.map((row, rIdx) => (
                <tr key={rIdx}>
                  {row.map((val, cIdx) => (
                    <td key={cIdx} className="border px-2 py-1">{val}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="text-gray-600 text-sm">No preview available.</p>
      )}
    </div>
  );
}

export default InputPreviewPanel;
