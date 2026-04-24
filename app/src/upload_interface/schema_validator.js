export async function validateCSVSchema(file) {
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://localhost:8501/validate-csv", {
        method: "POST",
        body: formData,
      });

      const result = await response.json();
      return result;
    } catch (error) {
      console.error("Schema validation failed:", error);
      return { success: false, message: "Validation error occurred." };
    }
  }
