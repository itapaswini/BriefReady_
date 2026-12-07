export default function DeliverablesChecklist({ items = [] }) {
  if (!items.length) return <p className="muted">No deliverables checklist was generated.</p>;
  return (
    <ul className="checklist">
      {items.map((item, index) => (
        <li key={`${index}-${item}`}>
          <span className="checklist-box" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}