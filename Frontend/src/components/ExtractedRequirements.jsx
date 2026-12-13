
const CATEGORY_LABELS = {
  deliverable: "Deliverable",
  feature: "Feature",
  constraint: "Constraint",
  deadline: "Deadline",
  responsibility: "Responsibility",
};

export default function ExtractedRequirements({ items = [] }) {
  if (!items.length) {
    return (
      <div className="empty-inline">
        No requirements could be verified from this request.
      </div>
    );
  }

  const clarificationItems = items.filter(
    (item) => item.source_type === "clarification_answer"
  );

  const originalItems = items.filter(
    (item) => item.source_type !== "clarification_answer"
  );

  const clarificationById = new Map(
    clarificationItems.map((item) => [item.id, item])
  );

  const clarificationByRequirementId = new Map();

  clarificationItems.forEach((item) => {
    if (item.linked_requirement_id) {
      const existing =
        clarificationByRequirementId.get(item.linked_requirement_id) || [];

      existing.push(item);
      clarificationByRequirementId.set(
        item.linked_requirement_id,
        existing
      );
    }
  });

  function renderRequirement(item, index, showLinkedAnswer = true) {
    const linkedAnswers = [
      ...(clarificationByRequirementId.get(item.id) || []),
    ];

    const legacyLinkedAnswer = item.resolved_by
      ? clarificationById.get(item.resolved_by)
      : null;

    if (
      legacyLinkedAnswer &&
      !linkedAnswers.some((answer) => answer.id === legacyLinkedAnswer.id)
    ) {
      linkedAnswers.push(legacyLinkedAnswer);
    }

    const isClarification =
      item.source_type === "clarification_answer";

    return (
      <article
        className={`requirement-item ${
          isClarification ? "clarification-requirement" : ""
        }`}
        key={item.id || `${item.category}-${index}`}
      >
        <div className="requirement-marker">
          {String(index + 1).padStart(2, "0")}
        </div>

        <div className="requirement-content">
          <div className="requirement-meta">
            <span className="category-tag">
              {CATEGORY_LABELS[item.category] || item.category}
            </span>

            <span
              className={`verification-tag ${
                item.status === "Confirmed" ? "confirmed" : "unclear"
              }`}
            >
              {item.status || "Unclear"}
            </span>

            {item.resolved_by && (
              <span className="verification-tag confirmed">
                Resolved
              </span>
            )}

            {isClarification && (
              <span className="category-tag">
                Client clarification
              </span>
            )}
          </div>

          <p className="requirement-summary">{item.summary}</p>

          {item.source_quote && (
            <blockquote className="source-quote">
              “{item.source_quote}”
            </blockquote>
          )}

          {item.source_question && (
            <p className="clarification-note">
              <strong>Question asked:</strong> {item.source_question}
            </p>
          )}

          {item.clarification_note && (
            <p className="clarification-note">
              {item.clarification_note}
            </p>
          )}

          {showLinkedAnswer && linkedAnswers.length > 0 && (
            <div className="linked-evidence">
              <strong>Linked client answer</strong>

              {linkedAnswers.map((answer, answerIndex) => (
                <blockquote
                  className="source-quote"
                  key={answer.id || answerIndex}
                >
                  “{answer.source_quote || answer.summary}”
                </blockquote>
              ))}
            </div>
          )}

          {isClarification && item.linked_requirement_id && (
            <p className="clarification-note">
              <strong>Linked requirement:</strong>{" "}
              {item.linked_requirement_id}
            </p>
          )}

          {item.vague_terms?.length > 0 && (
            <p className="clarification-note">
              <strong>Vague terms detected:</strong>{" "}
              {item.vague_terms.join(", ")}
            </p>
          )}

          {!isClarification && item.status !== "Confirmed" && (
            <p className="clarification-note">
              <strong>Still needs clarification:</strong>{" "}
              {linkedAnswers.length > 0
                ? "A client answer is linked, but this requirement remains unverified."
                : "This requirement has not been fully verified."}
            </p>
          )}
        </div>
      </article>
    );
  }

  return (
    <div className="requirements-list">
      {originalItems.length > 0 && (
        <>
          {originalItems.map((item, index) =>
            renderRequirement(item, index)
          )}
        </>
      )}

      {clarificationItems.length > 0 && (
        <div className="clarification-evidence-section">
          <div className="card-heading">
            <div>
              <span className="eyebrow">CLIENT DECISIONS</span>
              <h3>Clarification evidence</h3>
            </div>

            <span className="small-count">
              {clarificationItems.length} answers
            </span>
          </div>

          {clarificationItems.map((item, index) =>
            renderRequirement(
              item,
              originalItems.length + index,
              false
            )
          )}
        </div>
      )}
    </div>
  );
}
