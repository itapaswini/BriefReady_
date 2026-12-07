const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export async function analyzeBrief(text, sampleId = null) {
  if (!text || !text.trim()) {
    throw new Error("Please enter a project request.");
  }

  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      text: text.trim(),
      ...(sampleId ? { sample_id: sampleId } : {}),
    }),
  });

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error(
      "The server returned an invalid response. Please try again."
    );
  }

  if (!response.ok) {
    const message =
      typeof data?.detail === "string"
        ? data.detail
        : "Analysis failed. Please try again.";

    throw new Error(message);
  }

  return data;
}
