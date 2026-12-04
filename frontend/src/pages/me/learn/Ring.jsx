// A progress ring: the % in the middle, an accessible label.
export default function Ring({ pct = 0, size = 44, stroke = 5, label, children }) {
  const r = (size - stroke) / 2; const c = 2 * Math.PI * r; const p = Math.max(0, Math.min(100, pct));
  return (
    <span className="lp-ring" style={{ width: size, height: size }} role="img" aria-label={label || `${p}% done`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--line, #e5e5e5)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--signal, #16a34a)" strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - p / 100)} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      </svg>
      <span className="lp-ring-text" aria-hidden="true">{children ?? `${p}%`}</span>
    </span>
  );
}
