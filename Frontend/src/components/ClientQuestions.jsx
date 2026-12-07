export default function ClientQuestions({ questions = [] }) {
  if (!questions.length) {
    return <section className="result-card"><h3>Client clarification questions</h3><p className="muted">No additional questions were generated.</p></section>;
  }

  return (
    <section className="result-card">
      <div className="card-heading">
        <div><span className="eyebrow">NEXT CONVERSATION</span><h3>Questions to ask your client</h3></div>
        <span className="small-count">{questions.length} questions</span>
      </div>
      <div className="questions-list">
        {questions.map((item, index) => (
          <article className="question-item" key={`${item.priority}-${index}`}>
            <div className="priority-number">{String(item.priority).padStart(2, "0")}</div>
            <div>
              <span className="question-topic">{item.related_to}</span>
              <p>{item.question}</p>
            </div>
            <span className={`priority-label priority-${item.priority}`}>P{item.priority}</span>
          </article>
        ))}
      </div>
    </section>
  );
}
