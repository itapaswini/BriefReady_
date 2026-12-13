
import { useState } from "react";
import DeliverablesChecklist from "./DeliverablesChecklist.jsx";

const FIELD_LABELS = {
  project_overview: "Project overview",
  scope: "Pages and project scope",
  pages_or_scope: "Pages and project scope",
  core_features: "Core features",
  content_ownership: "Content ownership",
  deadline: "Deadline",
  definition_of_done: "Definition of done",
  design_constraints: "Design constraints",
};

function formatLabel(value = "") {
  return FIELD_LABELS[value] || value.replaceAll("_", " ");
}

export default function BriefOutput({ result }) {
  const [copied, setCopied] = useState(false);

  if (!result) return null;

  const entries = Object.entries(result.draft_brief || {});
  const items = result.extracted_items || [];
  const questions = result.client_questions || [];
  const checklist = result.deliverables_checklist || [];

  const confirmedItems = items.filter(
    (item) => item.status === "Confirmed"
  );

  const unclearItems = items.filter(
    (item) => item.status === "Unclear"
  );

  const clarificationItems = items.filter(
    (item) => item.source_type === "clarification_answer"
  );

  const originalItems = items.filter(
    (item) => item.source_type !== "clarification_answer"
  );

  const resolvedItems = originalItems.filter(
    (item) => Boolean(item.resolved_by)
  );

  const unresolvedItems = originalItems.filter(
    (item) => item.status === "Unclear" && !item.resolved_by
  );

  function buildMarkdown() {
    const lines = [
      "# BriefReady — Project Brief",
      "",
      "> Clarity Before Commitment",
      "",
      "## Ambiguity score",
      `${result.ambiguity_score ?? "Not available"}/100`,
      "",
      "## 1. Draft project brief",
      "",
    ];

    if (entries.length) {
      entries.forEach(([key, value]) => {
        lines.push(`### ${formatLabel(key)}`);
        lines.push(value || "Not specified");
        lines.push("");
      });
    } else {
      lines.push("No draft fields were generated.");
      lines.push("");
    }

    lines.push("## 2. Confirmed requirements");
    lines.push("");

    if (confirmedItems.length) {
      confirmedItems.forEach((item, index) => {
        lines.push(`${index + 1}. **${item.summary}**`);

        if (item.source_quote) {
          lines.push(`   - Evidence: "${item.source_quote}"`);
        }

        if (item.source_type === "clarification_answer") {
          lines.push("   - Source: Client clarification");
        }

        if (item.source_question) {
          lines.push(`   - Question: ${item.source_question}`);
        }

        if (item.resolved_by) {
          lines.push(`   - Resolved by clarification: ${item.resolved_by}`);
        }

        lines.push("");
      });
    } else {
      lines.push("No confirmed requirements.");
      lines.push("");
    }

    lines.push("## 3. Client decisions log");
    lines.push("");

    if (clarificationItems.length) {
      clarificationItems.forEach((item, index) => {
        lines.push(`${index + 1}. **${item.summary}**`);

        if (item.source_question) {
          lines.push(`   - Question: ${item.source_question}`);
        }

        if (item.source_quote) {
          lines.push(`   - Answer evidence: "${item.source_quote}"`);
        }

        lines.push(`   - Verification status: ${item.status}`);

        if (item.linked_requirement_id) {
          lines.push(
            `   - Linked requirement: ${item.linked_requirement_id}`
          );
        }

        lines.push("");
      });
    } else {
      lines.push("No clarification answers recorded.");
      lines.push("");
    }

    lines.push("## 4. Open items needing clarification");
    lines.push("");

    if (unresolvedItems.length) {
      unresolvedItems.forEach((item, index) => {
        lines.push(`${index + 1}. **${item.summary}**`);

        if (item.source_quote) {
          lines.push(`   - Original evidence: "${item.source_quote}"`);
        }

        if (item.clarification_note) {
          lines.push(`   - Reason: ${item.clarification_note}`);
        }

        lines.push("");
      });
    } else {
      lines.push("No unresolved original requirements reported.");
      lines.push("");
    }

    lines.push("## 5. Open clarification questions");
    lines.push("");

    if (questions.length) {
      questions.forEach((question, index) => {
        lines.push(`${index + 1}. ${question.question}`);

        if (question.target_dimension) {
          lines.push(
            `   - Dimension: ${formatLabel(question.target_dimension)}`
          );
        }

        lines.push("");
      });
    } else {
      lines.push("No additional questions reported.");
      lines.push("");
    }

    lines.push("## 6. Deliverables checklist");
    lines.push("");

    if (checklist.length) {
      checklist.forEach((item) => {
        lines.push(`- [ ] ${item}`);
      });
    } else {
      lines.push("No checklist items generated.");
    }

    lines.push("");
    lines.push("## Resolution summary");
    lines.push("");
    lines.push(`- Confirmed requirements: ${confirmedItems.length}`);
    lines.push(`- Unclear requirements: ${unclearItems.length}`);
    lines.push(`- Resolved original requirements: ${resolvedItems.length}`);
    lines.push(`- Clarification answers: ${clarificationItems.length}`);
    lines.push("");
    lines.push("---");
    lines.push("Generated with BriefReady — AI proposes. Python verifies.");

    return lines.join("\n");
  }

  async function copyBrief() {
    const markdown = buildMarkdown();

    try {
      await navigator.clipboard.writeText(markdown);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      window.prompt("Copy your project brief:", markdown);
    }
  }

  return (
    <section className="result-card brief-output-card">
      <div className="card-heading">
        <div>
          <span className="eyebrow">STRUCTURED OUTPUT</span>
          <h3>Your draft project brief</h3>
          <p className="muted">
            A structured starting point based on extracted and
            independently verified information.
          </p>
        </div>

        <button
          type="button"
          className="secondary-button"
          onClick={copyBrief}
        >
          {copied ? "Copied" : "Copy full brief ↗"}
        </button>
      </div>

      <div className="draft-fields">
        {entries.length ? (
          entries.map(([key, value]) => (
            <div className="draft-field" key={key}>
              <h4>{formatLabel(key)}</h4>
              <p>{value || "Not specified."}</p>
            </div>
          ))
        ) : (
          <div className="empty-inline">
            No draft brief fields were generated.
          </div>
        )}
      </div>

      <div className="brief-summary-grid">
        <div className="brief-summary-item">
          <strong>{confirmedItems.length}</strong>
          <span>Confirmed</span>
        </div>

        <div className="brief-summary-item">
          <strong>{unresolvedItems.length}</strong>
          <span>Still unclear</span>
        </div>

        <div className="brief-summary-item">
          <strong>{resolvedItems.length}</strong>
          <span>Resolved</span>
        </div>

        <div className="brief-summary-item">
          <strong>{clarificationItems.length}</strong>
          <span>Client answers</span>
        </div>
      </div>

      <div className="checklist-section">
        <div className="card-heading">
          <div>
            <span className="eyebrow">PROJECT READINESS</span>
            <h3>Deliverables checklist</h3>
          </div>
        </div>

        <DeliverablesChecklist items={checklist} />
      </div>

      <p className="brief-disclaimer">
        This is a draft for client review. Unspecified or unresolved
        details should be confirmed before project commitment.
      </p>
    </section>
  );
}
