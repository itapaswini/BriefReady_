export default function AmbiguityScore({ score }) {
  const value = Math.max(0, Math.min(100, Number(score) || 0));
  const label = value <= 30 ? "Relatively clear" : value <= 60 ? "Needs clarification" : "Highly ambiguous";
  const tone = value <= 30 ? "score-good" : value <= 60 ? "score-mid" : "score-high";

  return (
    <div className="score-card">
      <div className="score-topline">
        <span className="eyebrow">AMBIGUITY SCORE</span>
        <span className={`score-status ${tone}`}>{label}</span>
      </div>
      <div className="score-main">
        <strong>{value}<small>/100</small></strong>
        <div className="score-meter" role="meter" aria-valuenow={value} aria-valuemin="0" aria-valuemax="100" aria-label="Ambiguity score">
          <span style={{ width: `${value}%` }} />
        </div>
      </div>
      <p className="muted score-note">A higher score indicates more details need clarification before work begins.</p>
    </div>
  );
}