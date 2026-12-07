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
    text: "We want an e-commerce store with payments, customer accounts, and an attractive interface delivered quickly.",
  },
  {
    id: "fitness_app",
    label: "Fitness mobile app",
    description: "A fitness tracking product",
    text: "Looking to build a simple mobile fitness app with progress tracking and push/email notifications.",
  },
];

export default function SampleSelector({ onSelect, disabled }) {
  return (
    <div className="sample-area">
      <div className="sample-heading">
        <span className="eyebrow">NEED A STARTING POINT?</span>
        <span className="sample-hint">Try a sample brief</span>
      </div>
      <div className="sample-list">
        {SAMPLES.map((sample) => (
          <button
            type="button"
            className="sample-card"
            key={sample.id}
            disabled={disabled}
            onClick={() => onSelect(sample)}
          >
            <span className="sample-card-title">{sample.label}</span>
            <span className="sample-card-description">{sample.description}</span>
            <span className="sample-arrow" aria-hidden="true">↗</span>
          </button>
        ))}
      </div>
    </div>
  );
}
