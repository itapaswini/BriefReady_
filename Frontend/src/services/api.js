
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

const REQUEST_TIMEOUT = 60000;

async function apiRequest(endpoint, payload, fallbackMessage) {
  const controller = new AbortController();

  const timeoutId = window.setTimeout(() => {
    controller.abort();
  }, REQUEST_TIMEOUT);

  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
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
          : fallbackMessage;

      throw new Error(message);
    }

    return data;
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error(
        "The request took too long. Please try again."
      );
    }

    if (error instanceof TypeError) {
      throw new Error(
        "Unable to connect to the server. Please check your connection and try again."
      );
    }

    throw error;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export async function analyzeBrief(text, sampleId = null) {
  if (!text || !text.trim()) {
    throw new Error("Please enter a project request.");
  }

  return apiRequest(
    "/api/analyze",
    {
      text: text.trim(),
      ...(sampleId ? { sample_id: sampleId } : {}),
    },
    "Analysis failed. Please try again."
  );
}

export async function reconcileBrief(
  originalText,
  answers,
  previousAnalysis = null
) {
  if (!originalText || !originalText.trim()) {
    throw new Error("The original project request is missing.");
  }

  if (!Array.isArray(answers) || answers.length === 0) {
    throw new Error("Please answer at least one clarification question.");
  }

  return apiRequest(
    "/api/reconcile",
    {
      original_text: originalText.trim(),
      answers,
      previous_analysis: previousAnalysis,
    },
    "Reconciliation failed. Please try again."
  );
}
