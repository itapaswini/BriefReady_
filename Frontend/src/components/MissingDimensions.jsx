const LABELS = {
  pages_or_scope: "Pages & project scope",
  core_features: "Core features",
  content_ownership: "Content ownership",
  deadline: "Deadline",
  definition_of_done: "Definition of done",
};

export default function MissingDimensions({ dimensions = [] }) {
  const missing = new Map(dimensions.map((item) => [item.dimension, item.reason]));
  const all = Object.keys(LABELS);

  return (
    <div className="dimension-list">
      {all.map((key) => {
        const reason = missing.get(key);
        return (
          <div className="dimension-row" key={key}>
            <span className={`dimension-icon ${reason ? "is-missing" : "is-covered"}`}>{reason ? "!" : "✓"}</span>
            <div className="dimension-copy">
              <strong>{LABELS[key]}</strong>
              <span>{reason || "Addressed in the request"}</span>
            </div>
            <span className={`dimension-state ${reason ? "missing" : "covered"}`}>{reason ? "Missing" : "Covered"}</span>
          </div>
        );
      })}
    </div>
  );
}
