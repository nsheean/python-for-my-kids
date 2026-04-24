import React, { useEffect, useState } from 'react';

function SchemaValidator({ file }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!file) return;

    const validateSchema = async () => {
      const formData = new FormData();
      formData.append('file', file);

      try {
        const response = await fetch('/validate-csv', {
          method: 'POST',
          body: formData,
        });

        const data = await response.json();
        if (data.success) {
          setResult({ valid: true, message: data.message });
        } else {
          setResult({
            valid: false,
            missing: data.missing_fields || [],
            mismatches: data.type_mismatches || [],
          });
        }
      } catch (err) {
        setError(`Validation failed: ${err.message}`);
      }
    };

    validateSchema();
  }, [file]);

  return (
    <div className="border rounded p-4 bg-white shadow-sm">
      <h3 className="text-sm font-medium mb-2">Schema Validation Results</h3>

      {error && <p className="text-red-700 text-sm">{error}</p>}

      {result && result.valid && (
        <p className="text-green-700 text-sm">{result.message}</p>
      )}

      {result && !result.valid && (
        <div className="text-sm space-y-2">
          {result.missing.length > 0 && (
            <div>
              <p className="font-semibold text-red-700">Missing Fields:</p>
              <ul className="list-disc list-inside text-gray-700">
                {result.missing.map((field, idx) => (
                  <li key={idx}>{field}</li>
                ))}
              </ul>
            </div>
          )}
          {result.mismatches.length > 0 && (
            <div>
              <p className="font-semibold text-red-700">Type Mismatches:</p>
              <ul className="list-disc list-inside text-gray-700">
                {result.mismatches.map((msg, idx) => (
                  <li key={idx}>{msg}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default SchemaValidator;
