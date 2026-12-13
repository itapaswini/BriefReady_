
import { useEffect, useState } from "react";

function getQuestionDimension(item) {
  return item.target_dimension || item.related_to || "";
}

function getSuggestions(item) {
  const dimension = getQuestionDimension(item);
  const question =
    `${dimension} ${item.question || ""} ${item.related_item || ""}`
      .toLowerCase();

  if (
    dimension === "deadline" ||
    /deadline|timeline|launch date|milestone/.test(question)
  ) {
    return [
      {
        label: "Within 6 weeks",
        value: "The project must be completed within 6 weeks of the project start date.",
      },
      {
        label: "Fixed launch date",
        value: "We will confirm a specific launch date before development begins.",
      },
      {
        label: "Not decided yet",
        value: "We have not decided on a fixed launch date yet.",
      },
    ];
  }

  if (/image|photo|photograph|visual asset/.test(question)) {
    return [
      {
        label: "Client provides images",
        value: "The client will provide all required images and photographs.",
      },
      {
        label: "Team sources images",
        value: "The development team will source suitable, properly licensed images.",
      },
      {
        label: "Use stock images",
        value: "The development team will use licensed stock images, subject to client approval.",
      },
    ];
  }

  if (/copy|website text|written content|written material/.test(question)) {
    return [
      {
        label: "Client provides text",
        value: "The client will provide all website text and written content.",
      },
      {
        label: "Team creates text",
        value: "The development team will write all required website copy.",
      },
      {
        label: "Shared responsibility",
        value: "The client will provide initial content and the development team will edit and refine it.",
      },
    ];
  }

  if (dimension === "content_ownership") {
    return [
      {
        label: "Client supplies content",
        value: "The client will provide all text, images, logo, and brand assets.",
      },
      {
        label: "Team creates content",
        value: "The development team will create the copy and source suitable licensed images. The client will provide the logo.",
      },
      {
        label: "Shared responsibility",
        value: "The client and development team will share responsibility for preparing the required content and assets.",
      },
    ];
  }

  if (
    dimension === "pages_or_scope" ||
    /scope|screens|platform|mobile app|fitness app/.test(question)
  ) {
    if (/fitness|mobile app|application|ios|android/.test(question)) {
      return [
        {
          label: "Core fitness screens",
          value: "The app should include onboarding, user profile, workout plans, progress tracking, and settings screens.",
        },
        {
          label: "iOS and Android",
          value: "The fitness app must support both iOS and Android devices.",
        },
        {
          label: "MVP first",
          value: "We want a minimum viable fitness app with user registration, workout tracking, and progress tracking. Additional features can be planned later.",
        },
      ];
    }

    if (/products|catalogue|catalog|inventory/.test(question)) {
      return [
        {
          label: "Up to 50 products",
          value: "We plan to launch with up to 50 products.",
        },
        {
          label: "51–200 products",
          value: "We plan to launch with 51–200 products.",
        },
        {
          label: "Final list pending",
          value: "The final product count and categories are not decided yet.",
        },
      ];
    }

    return [
      {
        label: "Five named pages",
        value: "The website will include Home, About, Services, Contact, and FAQ pages.",
      },
      {
        label: "Client provides page list",
        value: "The client will provide the final list of required pages before development begins.",
      },
      {
        label: "MVP scope first",
        value: "We want the essential pages and features delivered first, with additional scope agreed separately.",
      },
    ];
  }

  if (
    /modern|design|visual|aesthetic|layout|ui|ux|clean|minimal|readable|typography/.test(
      question
    )
  ) {
    return [
      {
        label: "Follow brand guidelines",
        value: "Follow the existing brand guidelines, including colours, typography, and logo usage.",
      },
      {
        label: "Use references",
        value: "We will provide reference designs or websites to guide the visual style.",
      },
      {
        label: "Specific design standards",
        value: "Use a minimal, responsive design with consistent spacing, readable typography, accessible colour contrast, and clear navigation.",
      },
    ];
  }

  if (/payment|gateway|currency/.test(question)) {
    return [
      {
        label: "Razorpay + UPI",
        value: "We need Razorpay integration supporting UPI, cards, and net banking, with payments in INR.",
      },
      {
        label: "Stripe + multiple currencies",
        value: "We need Stripe integration supporting international card payments and multiple currencies.",
      },
      {
        label: "Recommend a solution",
        value: "Please recommend a suitable payment gateway based on our business needs.",
      },
    ];
  }

  if (/booking|appointment|schedule/.test(question)) {
    return [
      {
        label: "Clinic email",
        value: "Booking requests should be sent to the clinic's email.",
      },
      {
        label: "Existing booking system",
        value: "Appointments should sync with our existing online booking system.",
      },
      {
        label: "Manual confirmation",
        value: "Patients should submit booking requests, and staff will confirm appointments manually.",
      },
    ];
  }

  if (
    dimension === "definition_of_done" ||
    /acceptance|sign.off|completion|deployment|testing/.test(question)
  ) {
    return [
      {
        label: "Testing and approval",
        value: "The project is complete when all agreed features pass testing and the client approves the result.",
      },
      {
        label: "Deployment and handover",
        value: "The project must be deployed to the approved environment, tested, and handed over with administrator access.",
      },
      {
        label: "Formal sign-off",
        value: "Completion requires functional testing, no critical bugs, client approval, and written sign-off.",
      },
    ];
  }

  return [
    {
      label: "Client will confirm",
      value: "The client will provide the exact requirement in writing before development begins.",
    },
    {
      label: "Recommend an approach",
      value: "The development team should recommend a suitable approach for client approval.",
    },
    {
      label: "Not decided yet",
      value: "This requirement has not been finalised and needs further discussion.",
    },
  ];
}

function isUnresolvedSuggestion(suggestion) {
  return /not decided|pending|not finalised|not finalized|not decided yet/i.test(
    `${suggestion.label} ${suggestion.value}`
  );
}

function formatTopic(value = "") {
  return value.replaceAll("_", " ");
}

export default function ClientQuestions({
  questions = [],
  onSubmitAnswers,
  loading = false,
}) {
  const [answers, setAnswers] = useState({});
  const [selected, setSelected] = useState({});
  const [otherOpen, setOtherOpen] = useState({});
  const [error, setError] = useState("");

  const questionSignature = questions
    .map((item) => `${getQuestionDimension(item)}:${item.question}`)
    .join("|");

  useEffect(() => {
    setAnswers({});
    setSelected({});
    setOtherOpen({});
    setError("");
  }, [questionSignature]);

  function chooseSuggestion(index, suggestion) {
    setSelected((previous) => ({
      ...previous,
      [index]: suggestion.label,
    }));

    setAnswers((previous) => ({
      ...previous,
      [index]: suggestion.value,
    }));

    setOtherOpen((previous) => ({
      ...previous,
      [index]: false,
    }));

    setError("");
  }

  function chooseOther(index) {
    setSelected((previous) => ({
      ...previous,
      [index]: "other",
    }));

    setOtherOpen((previous) => ({
      ...previous,
      [index]: true,
    }));

    setAnswers((previous) => ({
      ...previous,
      [index]: "",
    }));

    setError("");
  }

  function handleAnswerChange(index, value) {
    setAnswers((previous) => ({
      ...previous,
      [index]: value,
    }));

    setError("");
  }

  function handleCompleteDemo() {
    const demoAnswers = {};
    const demoSelected = {};

    questions.forEach((item, index) => {
      const suggestions = getSuggestions(item);
      let chosen = suggestions[0];

      if (index === questions.length - 1) {
        const unresolvedSuggestion = suggestions.find(
          isUnresolvedSuggestion
        );

        if (unresolvedSuggestion) {
          chosen = unresolvedSuggestion;
        }
      }

      demoAnswers[index] = chosen.value;
      demoSelected[index] = chosen.label;
    });

    setAnswers(demoAnswers);
    setSelected(demoSelected);
    setOtherOpen({});
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (loading) return;

    const submittedAnswers = questions
      .map((item, index) => ({
        question: item.question,
        answer: (answers[index] || "").trim(),
      }))
      .filter((item) => item.answer.length > 0);

    if (!submittedAnswers.length) {
      setError("Please select an answer or choose Other.");
      return;
    }

    if (typeof onSubmitAnswers !== "function") {
      setError("The reconciliation handler is unavailable. Please refresh the page.");
      return;
    }

    setError("");

    try {
      await onSubmitAnswers(submittedAnswers);
    } catch (err) {
      setError(
        err?.message ||
          "Reconciliation failed. Please check the backend connection."
      );
    }
  }

  if (!questions.length) {
    return (
      <section className="result-card">
        <h3>Client clarification questions</h3>
        <p className="muted">
          No additional questions were generated. The current brief
          has no outstanding clarification questions.
        </p>
      </section>
    );
  }

  return (
    <section className="result-card">
      <div className="card-heading">
        <div>
          <span className="eyebrow">NEXT CONVERSATION</span>
          <h3>Questions to ask your client</h3>
        </div>

        <span className="small-count">
          {questions.length} questions
        </span>
      </div>

      <div className="demo-controls">
        <div>
          <strong>Short on time?</strong>
          <p className="muted">
            Fill the questions with sample client answers. One
            unresolved decision may remain to demonstrate the
            reconciliation process.
          </p>
        </div>

        <button
          type="button"
          className="demo-button"
          onClick={handleCompleteDemo}
          disabled={loading}
        >
          Fill sample answers
        </button>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="questions-list">
          {questions.map((item, index) => {
            const suggestions = getSuggestions(item);
            const priority = item.priority ?? index + 1;

            return (
              <article
                className="question-item"
                key={`${item.priority}-${index}`}
              >
                <div className="priority-number">
                  {String(priority).padStart(2, "0")}
                </div>

                <div className="question-content">
                  <span className="question-topic">
                    {formatTopic(getQuestionDimension(item))}
                  </span>

                  <p>{item.question}</p>

                  <span className="answer-label">
                    Choose the client's answer
                  </span>

                  <div className="suggestion-list">
                    {suggestions.map((suggestion) => (
                      <button
                        key={suggestion.label}
                        type="button"
                        className={`suggestion-button ${
                          selected[index] === suggestion.label
                            ? "selected"
                            : ""
                        }`}
                        onClick={() =>
                          chooseSuggestion(index, suggestion)
                        }
                        disabled={loading}
                      >
                        {suggestion.label}

                        {selected[index] === suggestion.label && (
                          <span className="suggestion-check">✓</span>
                        )}
                      </button>
                    ))}

                    <button
                      type="button"
                      className={`suggestion-button other-button ${
                        selected[index] === "other" ? "selected" : ""
                      }`}
                      onClick={() => chooseOther(index)}
                      disabled={loading}
                    >
                      + Other

                      {selected[index] === "other" && (
                        <span className="suggestion-check">✓</span>
                      )}
                    </button>
                  </div>

                  {selected[index] &&
                    selected[index] !== "other" && (
                      <div className="selected-answer">
                        <span>Selected answer</span>
                        <p>{answers[index]}</p>
                      </div>
                    )}

                  {otherOpen[index] && (
                    <div className="other-answer">
                      <label
                        className="answer-label"
                        htmlFor={`answer-${index}`}
                      >
                        Write your own answer
                      </label>

                      <textarea
                        id={`answer-${index}`}
                        className="answer-textarea"
                        value={answers[index] || ""}
                        onChange={(event) =>
                          handleAnswerChange(index, event.target.value)
                        }
                        placeholder="Type the client's answer here..."
                        maxLength={2000}
                        rows={3}
                        disabled={loading}
                        autoFocus
                      />

                      <span className="answer-character-count">
                        {(answers[index] || "").length}/2000
                      </span>
                    </div>
                  )}
                </div>

                <span
                  className={`priority-label priority-${priority}`}
                >
                  P{priority}
                </span>
              </article>
            );
          })}
        </div>

        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}

        <button
          type="submit"
          className="reconcile-button"
          disabled={loading}
        >
          {loading
            ? "Revising your brief..."
            : "Submit answers & revise brief"}
        </button>
      </form>
    </section>
  );
}

