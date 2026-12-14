export default function StatBadge({ label, value, variant = "" }) {
  return (
    <span className={`pill ${variant}`}>
      {label}: <strong>{value}</strong>
    </span>
  );
}
