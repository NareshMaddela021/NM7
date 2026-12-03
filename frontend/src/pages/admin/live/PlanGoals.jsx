// Admin -> Daily report -> "Plan goals": the plan's ten numbers (from today's snapshot), each with its plain definition
// behind a "?" button (and as the tile's hover text). A goal whose base is under 5 says "Not enough data" instead of a
// misleading number; a goal whose records started this week says "Collecting since <day>". Backend:
// app/admin/plan_goals.py. Its own chunk; the tiles reuse the report's stylesheet.
import { useId, useState } from 'react';
import { squadLines } from './dailyReportText';

const num = (v, digits = 0) => Number(v).toLocaleString('en-IN', { maximumFractionDigits: digits });

/** The goal's value in words: "42 minutes", "38%", "1.4 per person", "₹0.85". */
export function goalValue(g) {
  if (g.value == null) return null;
  if (g.unit === '%') return `${num(g.value, 1)}%`;
  if (g.unit === '₹') return `₹${num(g.value, 2)}`;
  if (g.unit === 'minutes') return `${num(g.value)} min`;
  if (g.unit === 'per person') return num(g.value, 2);
  return num(g.value);
}

/** "29 Nov 2026" for an ISO day. */
export function dayText(iso) {
  const [y, m, d] = String(iso || '').split('-').map(Number);
  if (!y || !m || !d) return iso || '';
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
}

function Goal({ g }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const v = goalValue(g);
  return (
    <div className="dr-tile" data-testid={`pg-${g.key}`} title={g.definition}>
      <span className="pg-head">
        <span className="dr-tile-l">{g.label}</span>
        <button type="button" className="pg-tip-btn" aria-expanded={open} aria-controls={id} aria-label={`What "${g.label}" means`} onClick={() => setOpen((o) => !o)}>?</button>
      </span>
      <span className="dr-tile-v">{v == null ? <span className="dr-tile-none" data-testid="pg-none">Not enough data</span> : v}</span>
      {g.note && <span className="xs muted">{g.note}</span>}
      {g.parts && <span className="xs muted" data-testid="pg-parts">{squadLines(g.parts).map((l) => <span key={l} style={{ display: 'block' }}>{l}</span>)}</span>}
      {g.collectingSince && <span className="xs muted" data-testid="pg-collecting">Collecting since {dayText(g.collectingSince)}</span>}
      <span id={id} role="note" className="xs pg-tip" hidden={!open}>{g.definition}</span>
    </div>
  );
}

export default function PlanGoals({ p }) {
  if (!p || !(p.goals || []).length) return <span className="small muted" data-testid="pg-empty">No numbers yet: press Refresh now.</span>;
  return (
    <div className="dr-tiles" data-testid="pg-goals">
      {p.goals.map((g) => <Goal key={g.key} g={g} />)}
    </div>
  );
}
