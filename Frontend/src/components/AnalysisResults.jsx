import AmbiguityScore from "./AmbiguityScore.jsx";
import ExtractedRequirements from "./ExtractedRequirements.jsx";
import MissingDimensions from "./MissingDimensions.jsx";

export default function AnalysisResults({ result }) {
  if (!result) return null;

  const confirmed = result.extracted_items?.filter((item) => item.status === "Confirmed").length || 0;
  const unclear = result.extracted_items?.filter((item) => item.status === "Unclear").length || 0;

  return (
    <section className="results-section" id="analysis-results">
      <div className="results-title-row">
        <div>
          <div className="section-kicker"><span>02</span> ANALYSIS REPORT</div>
          <h2>Here's what we found.</h2>
          <p className="muted">Your client's request, broken down into actionable information.</p>
        </div>
        <span className={`analysis-badge ${result.used_fallback ? "sample-badge" : ""}`}>
          {result.used_fallback ? "Sample analysis" : "AI analysis complete"}
        </span>
      </div>

      <AmbiguityScore score={result.ambiguity_score} />

      <div className="stat-strip">
        <div><strong>{result.extracted_items?.length || 0}</strong><span>Extracted items</span></div>
        <div><strong>{confirmed}</strong><span>Confirmed</span></div>
        <div><strong>{unclear}</strong><span>Need clarity</span></div>
        <div><strong>{result.missing_dimensions?.length || 0}</strong><span>Missing areas</span></div>
      </div>

      <div className="result-card">
        <div className="card-heading">
          <div><span className="eyebrow">REQUIREMENT EXTRACTION</span><h3>What the client actually said</h3></div>
          <span className="small-count">{result.extracted_items?.length || 0} items</span>
        </div>
        <ExtractedRequirements items={result.extracted_items || []} />
      </div>

      <div className="result-card">
        <div className="card-heading">
          <div><span className="eyebrow">COMPLETENESS CHECK</span><h3>Five dimensions of a clear brief</h3></div>
          <span className="small-count">{5 - (result.missing_dimensions?.length || 0)} / 5 covered</span>
        </div>
        <MissingDimensions dimensions={result.missing_dimensions || []} />
      </div>
    </section>
  );
}