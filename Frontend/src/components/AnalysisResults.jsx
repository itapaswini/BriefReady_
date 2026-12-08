
import AmbiguityScore from "./AmbiguityScore.jsx";
import ExtractedRequirements from "./ExtractedRequirements.jsx";
import MissingDimensions from "./MissingDimensions.jsx";

export default function AnalysisResults({ result }) {
  if (!result) return null;

  const items = result.extracted_items || [];
  const confirmed = items.filter(
    (item) => item.status === "Confirmed"
  ).length;
  const unclear = items.filter(
    (item) => item.status === "Unclear"
  ).length;
  const missingCount = result.missing_dimensions?.length || 0;

  // Resolved original requirements indicate a revised analysis.
  const isRevised = items.some((item) => item.resolved_by);

  return (
    <section className="results-section" id="analysis-results">
      <div className="results-title-row">
        <div>
          <div className="section-kicker">
            <span>02</span> ANALYSIS REPORT
          </div>

          <h2>
            {isRevised
              ? "Here's your revised brief."
              : "Here's what we found."}
          </h2>

          <p className="muted">
            {isRevised
              ? "Client clarifications have been processed and reconciled with the original requirements."
              : "Your client's request, broken down into actionable information."}
          </p>
        </div>

        <span
          className={`analysis-badge ${
            result.used_fallback ? "sample-badge" : ""
          }`}
        >
          {result.used_fallback
            ? "Sample analysis"
            : isRevised
              ? "Revised analysis"
              : "AI analysis complete"}
        </span>
      </div>

      <AmbiguityScore score={result.ambiguity_score} />

      <div className="stat-strip">
        <div>
          <strong>{items.length}</strong>
          <span>Extracted items</span>
        </div>

        <div>
          <strong>{confirmed}</strong>
          <span>Confirmed</span>
        </div>

        <div>
          <strong>{unclear}</strong>
          <span>Need clarity</span>
        </div>

        <div>
          <strong>{missingCount}</strong>
          <span>Missing areas</span>
        </div>
      </div>

      <div className="result-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">REQUIREMENT EXTRACTION</span>
            <h3>What the client actually said</h3>
          </div>

          <span className="small-count">
            {items.length} items
          </span>
        </div>

        <ExtractedRequirements items={items} />
      </div>

      <div className="result-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">COMPLETENESS CHECK</span>
            <h3>Five dimensions of a clear brief</h3>
          </div>

          <span className="small-count">
            {5 - missingCount} / 5 covered
          </span>
        </div>

        <MissingDimensions
          dimensions={result.missing_dimensions || []}
        />
      </div>
    </section>
  );
}
