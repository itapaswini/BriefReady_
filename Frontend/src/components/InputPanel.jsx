
import SampleSelector from "./SampleSelector.jsx";

const MAX_LENGTH = 8000;

export default function InputPanel({
  text,
  setText,
  onAnalyze,
  loading,
  onSampleSelect,
  sampleId,
}) {
  const remaining = MAX_LENGTH - text.length;
  const isEmpty = !text.trim();
  const limitReached = remaining === 0;

  function handleClear() {
    if (loading || !text) return;
    setText("");
  }

  return (
    <section className="panel input-panel">
      <div className="section-kicker">
        <span>01</span> THE ORIGINAL REQUEST
      </div>

      <div className="panel-heading-row">
        <div>
          <h2>What does your client need?</h2>
          <p className="muted">
            Paste the project request exactly as you received it.
          </p>
        </div>

        <span className="privacy-pill">
          <span className="tiny-lock" aria-hidden="true">
            ◆
          </span>
          Private analysis
        </span>
      </div>

      <label className="sr-only" htmlFor="brief-input">
        Client project request
      </label>

      <textarea
        id="brief-input"
        className="brief-textarea"
        value={text}
        onChange={(event) =>
          setText(event.target.value.slice(0, MAX_LENGTH))
        }
        maxLength={MAX_LENGTH}
        placeholder="Example: We need a website for our business with online bookings. It should look modern and be ready soon..."
        disabled={loading}
        aria-describedby="brief-input-guidance brief-input-count"
        aria-invalid={limitReached}
      />

      <div className="input-meta">
        <span id="brief-input-guidance">
          Include requirements, expectations, deadlines and constraints.
          BriefReady will identify what's missing.
        </span>

        <span
          id="brief-input-count"
          className={limitReached ? "limit-reached" : ""}
          aria-live="polite"
        >
          {text.length.toLocaleString()} / {MAX_LENGTH.toLocaleString()}
        </span>
      </div>

      {limitReached && (
        <p className="input-limit-message" role="status">
          You've reached the 8,000-character limit.
        </p>
      )}

      <div className="input-actions">
        <button
          className="primary-button"
          type="button"
          onClick={onAnalyze}
          disabled={loading || isEmpty}
          aria-busy={loading}
        >
          {loading ? (
            <>
              <span className="spinner" aria-hidden="true" />
              Analysing request…
            </>
          ) : (
            <>
              Analyse my brief
              <span aria-hidden="true">→</span>
            </>
          )}
        </button>

        <button
          className="text-button"
          type="button"
          onClick={handleClear}
          disabled={loading || !text}
        >
          Clear
        </button>
      </div>

      <SampleSelector
        onSelect={onSampleSelect}
        disabled={loading}
        selectedId={sampleId}
      />
    </section>
  );
}
