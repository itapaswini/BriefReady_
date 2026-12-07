import SampleSelector from "./SampleSelector.jsx";

const MAX_LENGTH = 8000;

export default function InputPanel({
  text,
  setText,
  onAnalyze,
  loading,
  onSampleSelect,
}) {
  return (
    <section className="panel input-panel">
      <div className="section-kicker"><span>01</span> THE ORIGINAL REQUEST</div>
      <div className="panel-heading-row">
        <div>
          <h2>What does your client need?</h2>
          <p className="muted">Paste the project request exactly as you received it.</p>
        </div>
        <span className="privacy-pill"><span className="tiny-lock">◆</span> Private analysis</span>
      </div>

      <label className="sr-only" htmlFor="brief-input">Client project request</label>
      <textarea
        id="brief-input"
        className="brief-textarea"
        value={text}
        onChange={(event) => setText(event.target.value.slice(0, MAX_LENGTH))}
        maxLength={MAX_LENGTH}
        placeholder="Example: We need a website for our business with online bookings. It should look modern and be ready soon..."
        disabled={loading}
      />
      <div className="input-meta">
        <span>Be as detailed as you can. BriefReady will identify what's missing.</span>
        <span className={text.length >= MAX_LENGTH ? "limit-reached" : ""}>{text.length.toLocaleString()} / 8,000</span>
      </div>

      <div className="input-actions">
        <button
          className="primary-button"
          type="button"
          onClick={onAnalyze}
          disabled={loading || !text.trim()}
        >
          {loading ? <><span className="spinner" /> Analysing request…</> : <>Analyse my brief <span aria-hidden="true">→</span></>}
        </button>
        <button className="text-button" type="button" onClick={() => setText("")} disabled={loading || !text}>
          Clear
        </button>
      </div>

      <SampleSelector onSelect={onSampleSelect} disabled={loading} />
    </section>
  );
}
