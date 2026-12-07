const CATEGORY_LABELS = {
  deliverable: "Deliverable",
  feature: "Feature",
  constraint: "Constraint",
  deadline: "Deadline",
  responsibility: "Responsibility",
};

export default function ExtractedRequirements({ items = [] }) {
  if (!items.length) {
    return <div className="empty-inline">No requirements could be verified from this request.</div>;
  }

  return (
    <div className="requirements-list">
      {items.map((item, index) => (
        <article className="requirement-item" key={item.id || `${item.category}-${index}`}>
          <div className="requirement-marker">{String(index + 1).padStart(2, "0")}</div>
          <div className="requirement-content">
            <div className="requirement-meta">
              <span className="category-tag">{CATEGORY_LABELS[item.category] || item.category}</span>
              <span className={`verification-tag ${item.status === "Confirmed" ? "confirmed" : "unclear"}`}>
                {item.status}
              </span>
            </div>
            <p className="requirement-summary">{item.summary}</p>
            {item.source_quote && (
              <blockquote className="source-quote">“{item.source_quote}”</blockquote>
            )}
            {item.clarification_note && <p className="clarification-note">{item.clarification_note}</p>}
          </div>
        </article>
      ))}
    </div>
  );
}
