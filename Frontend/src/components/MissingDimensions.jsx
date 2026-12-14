
const LABELS = {
  pages_or_scope: "Pages & project scope",
  core_features: "Core features",
  content_ownership: "Content ownership",
  deadline: "Deadline",
  definition_of_done: "Definition of done",
  design_constraints: "Design constraints",
};

export default function MissingDimensions({
  dimensions = [],
  evaluations = [],
}) {
  const missing = new Map(
    dimensions.map((item) => [item.dimension, item.reason])
  );

  const evaluated = new Map(
    evaluations.map((item) => [item.dimension, item])
  );

  return (
    <div className="dimension-list">
      {Object.entries(LABELS).map(([key, label]) => {
        const reason = missing.get(key);
        const evaluation = evaluated.get(key);

        let status = "Not evaluated";
        let description = "No evaluation details available.";
        let tone = "is-unknown";
        let marker = "—";

        if (evaluation) {
          if (evaluation.sufficiently_specified) {
            status = "Specified";
            description =
              evaluation.reason ||
              "Sufficiently specified in the request.";
            tone = "is-covered";
            marker = "✓";
          } else if (evaluation.mentioned) {
            status = "Needs detail";
            description =
              evaluation.reason ||
              "Mentioned but not sufficiently specified.";
            tone = "is-missing";
            marker = "!";
          } else {
            status = "Missing";
            description =
              evaluation.reason || "Not mentioned in the request.";
            tone = "is-missing";
            marker = "!";
          }
        } else if (reason) {
          status = "Missing";
          description = reason;
          tone = "is-missing";
          marker = "!";
        }

        return (
          <div className="dimension-row" key={key}>
            <span className={`dimension-icon ${tone}`}>
              {marker}
            </span>

            <div className="dimension-content">
              <strong>{label}</strong>
              <span>{description}</span>
            </div>

            <span className={`dimension-status ${tone}`}>
              {status}
            </span>
          </div>
        );
      })}
    </div>
  );
}
