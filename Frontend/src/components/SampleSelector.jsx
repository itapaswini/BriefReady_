
export const SAMPLES = [
  {
    id: "dental_clinic",
    label: "Dental clinic website",
    description: "A service business website",
    text: "Hi, we need a modern 5-page website for our dental clinic launched ASAP. Patients should be able to book appointments online. We have our logo ready.",
  },
  {
    id: "ecommerce",
    label: "E-commerce store",
    description: "An online shopping experience",
    text: "We want an e-commerce store with product listings, a shopping cart, secure payments, and customer accounts. The interface should be attractive and easy to use. We have not finalised the product count, payment provider, or delivery requirements. We would like it delivered quickly.",
  },
  {
    id: "fitness_app",
    label: "Fitness mobile app",
    description: "A fitness tracking product",
    text: "We need a simple mobile fitness app where users can track workouts and monitor their progress. It should send push and email notifications. We have not decided which platforms to support, what metrics to track, or how users should receive their progress reports.",
  },
];

export default function SampleSelector({
  onSelect,
  disabled = false,
  selectedId = "",
}) {
  return (
    <div className="sample-area">
      <div className="sample-heading">
        <span className="eyebrow">NEED A STARTING POINT?</span>
        <span className="sample-hint">Try a sample brief</span>
      </div>

      <div className="sample-list">
        {SAMPLES.map((sample) => {
          const isSelected = selectedId === sample.id;

          return (
            <button
              type="button"
              className={`sample-card ${
                isSelected ? "is-selected" : ""
              }`}
              key={sample.id}
              disabled={disabled}
              aria-label={`Use sample brief: ${sample.label}. ${sample.description}`}
              aria-pressed={isSelected}
              onClick={() => onSelect(sample)}
            >
              <span className="sample-card-title">
                {sample.label}
              </span>

              <span className="sample-card-description">
                {sample.description}
              </span>

              <span className="sample-arrow" aria-hidden="true">
                ↗
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
