
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

async function handleResponse(response, fallbackMessage) {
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
        : fallbackMessage;

    throw new Error(message);
  }

  return data;
}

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

  return handleResponse(
    response,
    "Analysis failed. Please try again."
  );
}

export async function reconcileBrief(originalText, answers) {
  if (!originalText || !originalText.trim()) {
    throw new Error("The original project request is missing.");
  }

  if (!Array.isArray(answers) || answers.length === 0) {
    throw new Error("Please answer at least one clarification question.");
  }

  const response = await fetch(`${API_BASE_URL}/api/reconcile`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      original_text: originalText.trim(),
      answers,
    }),
  });

  return handleResponse(
    response,
    "Reconciliation failed. Please try again."
  );
}
