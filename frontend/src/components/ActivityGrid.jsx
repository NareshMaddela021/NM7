// The practice activity grid (like GitHub's): 53 weeks x 7 days, Monday first, month labels on top, 5 shades of the
// brand purple by the day's number of activities (0, 1-2, 3-5, 6-9, 10+). The server sends the layout (app/seek/
// points_rules.py `grid`), so the weeks, the days after today and the month labels are the same everywhere (B's share
// card uses the same layout). Phones scroll it sideways; it opens scrolled to today. Tap a square, or move with the
// arrow keys and press Enter, to see that day: the date, the activities by kind and the points.
// Light only, like the rest of the app (styles/tokens.css has no dark mode).
import { useEffect, useMemo, useRef, useState } from 'react';
import { SOURCE_NAME, cellLabel, longDay, plural } from '../lib/points';
import '../styles/activity.css';

const ROW_NAMES = ['Mon', '', 'Wed', '', 'Fri', '', ''];
const MOVES = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

/** The details of one day, read out when it changes. */
export function DayDetail({ cell }) {
  if (!cell) return <p className="xs muted ag-detail" aria-live="polite" data-testid="ag-detail">Tap a square to see that day.</p>;
  return (
    <div className="ag-detail" aria-live="polite" data-testid="ag-detail">
      <strong className="small">{longDay(cell.date)}</strong>
      <span className="small" data-testid="ag-detail-total">{cell.count ? `${plural(cell.count, 'activity', 'activities')}, ${plural(cell.points, 'point')}` : 'No activity'}</span>
      {cell.count > 0 && (
        <ul className="ag-sources">
          {(cell.sources || []).map((s) => (
            <li key={s.source} data-testid={`ag-src-${s.source}`}><span>{SOURCE_NAME[s.source] || s.source}: {s.count}</span><span className="muted">{plural(s.points, 'point')}</span></li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function ActivityGrid({ grid, label = 'Practice activity in the last year' }) {
  const weeks = useMemo(() => grid?.weeks || [], [grid]);
  const byDate = useMemo(() => {
    const m = new Map();
    weeks.forEach((w, wi) => w.forEach((c, di) => c && m.set(c.date, { ...c, wi, di })));
    return m;
  }, [weeks]);
  const last = grid?.end || '';
  const [sel, setSel] = useState(null);
  const [focus, setFocus] = useState(last);
  const scroller = useRef(null);
  const buttons = useRef(new Map());

  useEffect(() => { setFocus(last); }, [last]);
  useEffect(() => { const el = scroller.current; if (el) el.scrollLeft = el.scrollWidth; }, [weeks]);

  const move = (e, c) => {
    const step = MOVES[e.key];
    if (!step) return;
    e.preventDefault();
    const wi = c.wi + step[0];
    const di = c.di + step[1];
    const next = weeks[wi]?.[di];
    if (!next) return;
    setFocus(next.date);
    buttons.current.get(next.date)?.focus();
  };

  if (!weeks.length) return null;
  const n = weeks.length;
  return (
    <div className="ag-wrap stack g8">
      <div className="ag-scroll" ref={scroller}>
        <div className="ag" role="group" aria-label={label} style={{ '--ag-weeks': n }} data-testid="activity-grid">
          {(grid.months || []).map((m) => (
            <span key={`${m.week}-${m.label}`} className="ag-month" aria-hidden="true" style={{ gridColumn: `${m.week + 2} / span 3`, gridRow: 1 }}>{m.label}</span>
          ))}
          {ROW_NAMES.map((d, i) => d && <span key={d} className="ag-rowname" aria-hidden="true" style={{ gridColumn: 1, gridRow: i + 2 }}>{d}</span>)}
          {weeks.map((w, wi) => w.map((c, di) => {
            if (!c) return null;
            const info = byDate.get(c.date);
            return (
              <button key={c.date} type="button" className="ag-cell" data-level={c.level} data-date={c.date}
                style={{ gridColumn: wi + 2, gridRow: di + 2 }}
                ref={(el) => { if (el) buttons.current.set(c.date, el); else buttons.current.delete(c.date); }}
                tabIndex={c.date === focus ? 0 : -1} aria-label={cellLabel(c)} aria-pressed={sel === c.date}
                onClick={() => { setSel(c.date); setFocus(c.date); }} onKeyDown={(e) => move(e, info)} />
            );
          }))}
        </div>
      </div>
      <div className="row between g8 ag-foot">
        <DayDetail cell={sel ? byDate.get(sel) : null} />
        <span className="xs muted ag-legend" aria-hidden="true">Less{[0, 1, 2, 3, 4].map((l) => <span key={l} className="ag-cell ag-key" data-level={l} />)}More</span>
      </div>
    </div>
  );
}
