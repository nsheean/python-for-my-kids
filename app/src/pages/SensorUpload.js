import React, { useState } from 'react';
import SchemaValidator from '../components/SchemaValidator';
import InputPreviewPanel from '../components/InputPreviewPanel';

function SensorUpload() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadResult, setUploadResult] = useState(null);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    setSelectedFile(file);
    setUploadResult(null);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const res = await fetch('/upload-csv', {
        method: 'POST',
        body: formData,
      });
      const result = await res.json();
      setUploadResult(result);
    } catch (err) {
      setUploadResult({ error: 'Upload failed: ' + err.message });
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold">Sensor Data Upload</h2>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Select CSV File
        </label>
        <input
          type="file"
          accept=".csv"
          onChange={handleFileChange}
          className="mb-3 border rounded p-2 w-full text-sm"
        />
        <button
          onClick={handleUpload}
          className="bg-gray-800 text-white px-4 py-2 rounded shadow hover:bg-gray-900"
        >
          Upload File
        </button>
      </div>

      {uploadResult && (
        <div className="mt-4 text-sm text-gray-800 bg-gray-100 p-3 rounded border">
          {uploadResult.message ? (
            <p className="text-green-700 font-medium">{uploadResult.message}</p>
          ) : (
            <p className="text-red-700 font-medium">{uploadResult.error}</p>
          )}
        </div>
      )}

      {selectedFile && (
        <div className="space-y-4 mt-6">
          <SchemaValidator file={selectedFile} />
          <InputPreviewPanel file={selectedFile} />
        </div>
      )}
    </div>
  );
}

export default SensorUpload;
