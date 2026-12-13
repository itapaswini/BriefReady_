
import AmbiguityScore from "./AmbiguityScore.jsx";
import ExtractedRequirements from "./ExtractedRequirements.jsx";
import MissingDimensions from "./MissingDimensions.jsx";

export default function AnalysisResults({
  result,
  initialScore,
  isRevised = false,
}) {
  if (!result) return null;

  const items = result.extracted_items || [];

  const confirmed = items.filter(
    (item) => item.status === "Confirmed"
  ).length;

  const unclear = items.filter(
    (item) => item.status === "Unclear"
  ).length;

  const missingCount = result.missing_dimensions?.length || 0;

  const resolvedCount = items.filter(
    (item) => item.resolved_by
  ).length;

  const answerCount = items.filter(
    (item) => item.source_type === "clarification_answer"
  ).length;

  const currentScore = Number(result.ambiguity_score) || 0;

  const hasOriginalScore =
    isRevised &&
    Number.isFinite(Number(initialScore));

  const scoreDifference = hasOriginalScore
    ? currentScore - Number(initialScore)
    : 0;

  const scoreLedger = result.score_ledger || [];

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
              ? "Client answers have been independently verified and reconciled with the original requirements."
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

      <AmbiguityScore score={currentScore} />

      {hasOriginalScore && (
        <div className="result-card score-comparison">
          <div className="card-heading">
            <div>
              <span className="eyebrow">RECONCILIATION IMPACT</span>
              <h3>Before and after clarification</h3>
            </div>
          </div>

          <div className="score-comparison-grid">
            <div>
              <span className="muted">Initial score</span>
              <strong>{Number(initialScore)}<small>/100</small></strong>
            </div>

            <div>
              <span className="muted">Revised score</span>
              <strong>{currentScore}<small>/100</small></strong>
            </div>

            <div>
              <span className="muted">Score change</span>
              <strong
                className={
                  scoreDifference < 0
                    ? "score-improved"
                    : scoreDifference > 0
                      ? "score-increased"
                      : ""
                }
              >
                {scoreDifference > 0 ? "+" : ""}
                {scoreDifference}
              </strong>
            </div>
          </div>

          <p className="muted score-note">
            {scoreDifference < 0
              ? "The ambiguity score decreased after reconciliation. Some uncertainty may still remain."
              : scoreDifference > 0
                ? "The revised analysis identified additional uncertainty that needs attention."
                : "The ambiguity score did not change. The revised brief still reflects the verified evidence."}
          </p>
        </div>
      )}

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

      {isRevised && (
        <div className="result-card reconciliation-summary">
          <div className="card-heading">
            <div>
              <span className="eyebrow">RECONCILIATION SUMMARY</span>
              <h3>What changed</h3>
            </div>
          </div>

          <div className="reconciliation-stats">
            <div>
              <strong>{resolvedCount}</strong>
              <span>Original requirements resolved</span>
            </div>

            <div>
              <strong>{answerCount}</strong>
              <span>Verified answer items recorded</span>
            </div>

            <div>
              <strong>{unclear}</strong>
              <span>Items still needing clarity</span>
            </div>
          </div>

          <p className="muted">
            Original quotations are retained. Clarification answers
            are recorded separately so the decision trail remains
            auditable.
          </p>
        </div>
      )}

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
            {Math.max(0, 5 - missingCount)} / 5 covered
          </span>
        </div>

        <MissingDimensions
          dimensions={result.missing_dimensions || []}
          evaluations={result.dimension_evaluations || []}
        />
      </div>

      {scoreLedger.length > 0 && (
        <div className="result-card">
          <div className="card-heading">
            <div>
              <span className="eyebrow">AUDIT TRAIL</span>
              <h3>Ambiguity score breakdown</h3>
            </div>

            <span className="small-count">
              {scoreLedger.length} entries
            </span>
          </div>

          <div className="score-ledger-list">
            {scoreLedger.map((entry, index) => (
              <div
                className="score-ledger-row"
                key={`${entry.rule}-${entry.item_id || index}`}
              >
                <div>
                  <strong>
                    {(entry.rule || "Scoring rule").replaceAll("_", " ")}
                  </strong>

                  <span>{entry.reason}</span>

                  {entry.dimension && (
                    <small>
                      Dimension: {entry.dimension.replaceAll("_", " ")}
                    </small>
                  )}
                </div>

                <strong className="ledger-delta">
                  {entry.delta > 0 ? "+" : ""}
                  {entry.delta}
                </strong>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
