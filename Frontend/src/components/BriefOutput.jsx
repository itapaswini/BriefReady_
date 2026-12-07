import DeliverablesChecklist from "./DeliverablesChecklist.jsx";

const FIELD_LABELS = {
  project_overview: "Project overview",
  scope: "Scope",
  core_features: "Core features",
  content_ownership: "Content ownership",
  deadline: "Deadline",
  definition_of_done: "Definition of done",
};

export default function BriefOutput({ result }) {
  if (!result) return null;
  const entries = Object.entries(result.draft_brief || {});

  async function copyBrief() {
    const text = entries.map(([key, value]) => `${FIELD_LABELS[key] || key.replaceAll("_", " ")}\n${value}`).join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      window.prompt("Copy your draft brief:", text);
    }
  }

  return (
    <section className="result-card brief-output-card">
      <div className="card-heading">
        <div><span className="eyebrow">READY-TO-REFINE OUTPUT</span><h3>Draft project brief</h3></div>
        <button className="outline-button" type="button" onClick={copyBrief}>Copy brief ↗</button>
      </div>
      <div className="draft-fields">
        {entries.map(([key, value]) => (
          <div className="draft-field" key={key}>
            <h4>{FIELD_LABELS[key] || key.replaceAll("_", " ")}</h4>
            <p>{value}</p>
          </div>
        ))}
      </div>
      <div className="checklist-section">
        <div className="eyebrow">DELIVERABLES CHECKLIST</div>
        <DeliverablesChecklist items={result.deliverables_checklist || []} />
      </div>
    </section>
  );
}