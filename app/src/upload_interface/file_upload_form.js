import React, { useState } from 'react';

function FileUploadForm() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadMessage, setUploadMessage] = useState("");

  const handleFileChange = (event) => {
    const file = event.target.files[0];
    setSelectedFile(file);
    setUploadMessage("");
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setUploadMessage("Please select a CSV file before uploading.");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      // Replace with actual endpoint (e.g., /upload-csv or /validate)
      const response = await fetch("http://localhost:8501/upload-csv", {
        method: "POST",
        body: formData,
      });

      if (response.ok) {
        setUploadMessage("File uploaded successfully.");
      } else {
        setUploadMessage("Upload failed. Please check file format or try again.");
      }
    } catch (error) {
      console.error("Upload error:", error);
      setUploadMessage("An error occurred during upload.");
    }
  };

  return (
    <div className="p-4 mt-4 bg-white rounded-xl shadow-sm">
      <h2 className="text-lg font-semibold mb-2">Upload Enhanced Sensor CSV</h2>
      <input
        type="file"
        accept=".csv"
        onChange={handleFileChange}
        className="mb-2"
      />
      <button
        onClick={handleUpload}
        className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition"
      >
        Upload File
      </button>
      {uploadMessage && (
        <p className="mt-2 text-sm text-gray-700">{uploadMessage}</p>
      )}
    </div>
  );
}

export default FileUploadForm;
