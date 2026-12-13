
import { useState } from "react";

import Header from "./components/Header.jsx";
import InputPanel from "./components/InputPanel.jsx";
import AnalysisResults from "./components/AnalysisResults.jsx";
import BriefOutput from "./components/BriefOutput.jsx";
import ClientQuestions from "./components/ClientQuestions.jsx";

import {
  analyzeBrief,
  reconcileBrief,
} from "./services/api.js";

export default function App() {
  const [text, setText] = useState("");
  const [sampleId, setSampleId] = useState(null);

  const [result, setResult] = useState(null);
  const [reconciliationResult, setReconciliationResult] = useState(null);

  const [loading, setLoading] = useState(false);
  const [reconciling, setReconciling] = useState(false);

  const [error, setError] = useState("");
  const [reconciliationError, setReconciliationError] = useState("");

  const [reconciliationVersion, setReconciliationVersion] = useState(0);

  const displayedResult =
    reconciliationResult?.revised_analysis || result;

  function handleTextChange(value) {
    setText(value);
    setSampleId(null);
  }

  function handleSampleSelect(sample) {
    setText(sample.text);
    setSampleId(sample.id);

    setResult(null);
    setReconciliationResult(null);

    setError("");
    setReconciliationError("");
  }

  async function handleAnalyze() {
    if (!text.trim()) {
      setError("Enter a project request before starting the analysis.");
      return;
    }

    setLoading(true);
    setError("");
    setReconciliationError("");

    setResult(null);
    setReconciliationResult(null);

    try {
      const data = await analyzeBrief(text.trim(), sampleId);

      setResult(data);
      setReconciliationVersion((previous) => previous + 1);

      window.setTimeout(() => {
        document.getElementById("analysis-results")?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }, 100);
    } catch (err) {
      setError(err.message || "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function handleReconcile(answers) {
    if (!result) {
      const message = "The original analysis is unavailable.";
      setReconciliationError(message);
      throw new Error(message);
    }

    setReconciling(true);
    setReconciliationError("");

    try {
      const data = await reconcileBrief(result.original_text, answers);

      setReconciliationResult(data);
      setReconciliationVersion((previous) => previous + 1);

      window.setTimeout(() => {
        document.getElementById("analysis-results")?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }, 100);

      return data;
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Unknown reconciliation error.";

      setReconciliationError(message);

      // Pass the real error back to ClientQuestions.
      throw err;
    } finally {
      setReconciling(false);
    }
  }

  return (
    <div className="app-shell">
      <Header />

      <main className="main-content">
        <section className="hero">
          <div className="hero-copy">
            <span className="hero-overline">
              <span className="hero-line" />
              CLARITY BEFORE COMMITMENT
            </span>

            <h1>
              Every great project
              <br />
              starts with a <em>clear brief.</em>
            </h1>

            <p>
              Turn scattered client requests into structured
              requirements, spot what’s missing, and ask the right
              questions before work begins.
            </p>
          </div>

          <div className="hero-stamp">
            <span className="stamp-icon">B.</span>
            <span>
              THE BRIEF
              <br />
              CLARITY TOOL
            </span>
          </div>
        </section>

        <div className="workspace-grid">
          <div className="workspace-main">
            <InputPanel
              text={text}
              setText={handleTextChange}
              onAnalyze={handleAnalyze}
              loading={loading || reconciling}
              onSampleSelect={handleSampleSelect}
              sampleId={sampleId}
            />

            {error && (
              <div className="error-banner" role="alert">
                <span className="error-icon">!</span>
                <div>
                  <strong>We couldn't analyse that request.</strong>
                  <p>{error}</p>
                </div>
                <button
                  type="button"
                  onClick={() => setError("")}
                  aria-label="Dismiss error"
                >
                  ×
                </button>
              </div>
            )}

            {loading && (
              <div className="loading-panel" role="status">
                <span className="loading-orbit" />
                <div>
                  <strong>Making sense of the brief…</strong>
                  <p>
                    Extracting requirements and checking what needs
                    clarification.
                  </p>
                </div>
              </div>
            )}

            {reconciliationError && (
              <div className="error-banner" role="alert">
                <span className="error-icon">!</span>
                <div>
                  <strong>We couldn't revise the brief.</strong>
                  <p>{reconciliationError}</p>
                </div>
                <button
                  type="button"
                  onClick={() => setReconciliationError("")}
                  aria-label="Dismiss error"
                >
                  ×
                </button>
              </div>
            )}

            {reconciling && (
              <div className="loading-panel" role="status">
                <span className="loading-orbit" />
                <div>
                  <strong>Revising your project brief…</strong>
                  <p>
                    Verifying client answers and updating the
                    requirements.
                  </p>
                </div>
              </div>
            )}

            {reconciliationResult && (
              <div className="success-banner" role="status">
                <strong>Brief successfully revised.</strong>
                <p>
                  {reconciliationResult.answered_questions} client
                  answer(s) processed. Verified requirements and
                  unresolved items are shown below.
                </p>
              </div>
            )}

            <AnalysisResults
              result={displayedResult}
              initialScore={result?.ambiguity_score}
              isRevised={Boolean(reconciliationResult)}
            />

            {displayedResult && (
              <BriefOutput result={displayedResult} />
            )}

            {displayedResult && (
              <ClientQuestions
                key={reconciliationVersion}
                questions={displayedResult.client_questions || []}
                onSubmitAnswers={handleReconcile}
                loading={reconciling}
              />
            )}
          </div>

          <aside className="side-note">
            <div className="side-note-mark">“</div>
            <span className="eyebrow">WHY BRIEFREADY?</span>

            <h3>
              Less guessing.
              <br />
              Better projects.
            </h3>

            <p>
              Unclear expectations create avoidable rework. BriefReady
              helps you find the gaps before they become problems.
            </p>

            <div className="side-note-divider" />

            <div className="principle">
              <span className="principle-number">01</span>
              <div>
                <strong>Extract</strong>
                <span>Find the requirements in the request.</span>
              </div>
            </div>

            <div className="principle">
              <span className="principle-number">02</span>
              <div>
                <strong>Verify</strong>
                <span>Keep evidence tied to the client's words.</span>
              </div>
            </div>

            <div className="principle">
              <span className="principle-number">03</span>
              <div>
                <strong>Clarify</strong>
                <span>Know what to ask before you commit.</span>
              </div>
            </div>

            <div className="side-note-footer">
              AI proposes. Python verifies.
            </div>
          </aside>
        </div>
      </main>

      <footer className="footer">
        <span>© 2026 BriefReady</span>
        <span>Built for clearer project conversations.</span>
      </footer>
    </div>
  );
}
