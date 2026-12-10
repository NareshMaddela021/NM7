// Aptitude scene drawn: shifts (a wall of strips painted day by day while the people working change; each strip is
// coloured by who painted it, a row of phase chips says who works for how many days, and with pay each person's share
// shows). Numbers come from compute() (lib/lessons/apt/scenes/shifts.js).
import { rupees, show } from '../../../../../lib/lessons/apt/num';
import '../../../../../styles/aptitude-a2.css';

function Shifts({ d }) {
  const tone = Object.fromEntries(d.workers.map((w, k) => [w.name, k]));
  return (
    <figure className="ax-stack" data-testid="ax-shifts">
      <ul className="ax-badges" aria-label="Strips a day">
        {d.workers.map((w, k) => (
          <li key={w.name} className="ax-badge" data-tone={k} data-off={!d.active.includes(w.name) || undefined} data-testid={`ax-shift-badge-${w.name}`}>
            <i />{w.name}: {show(w.rate)} {w.rate === 1 ? 'strip' : 'strips'} a day<small>alone {w.days} days</small>
          </li>
        ))}
      </ul>
      <ol className="a2-phases" aria-label="Who works when">
        {d.phases.map((p, k) => (
          <li key={k} className="ax-chip" data-on={d.active === p.who || undefined}>{p.who.join(' + ')}: {show(p.days)} {p.days === 1 ? 'day' : 'days'}</li>
        ))}
      </ol>
      <div className="ax-wall" style={{ '--cols': Math.min(d.total, 12) }} role="img" aria-label={`${show(d.values.done)} of ${d.total} strips painted`}>
        {Array.from({ length: d.total }, (_, i) => <span key={i} className="ax-strip" data-tone={d.owner[i] !== undefined ? tone[d.owner[i]] : undefined} data-on={d.owner[i] !== undefined || undefined} />)}
      </div>
      {d.pay > 0 && (
        <ul className="ax-legend" data-testid="ax-shift-pay">
          {d.workers.map((w, k) => <li key={w.name} data-tone={k}><i />{w.name}: {show(d.values[`units.${w.name}`])} units, {rupees(d.values[`pay.${w.name}`])}</li>)}
        </ul>
      )}
    </figure>
  );
}

export const VIEWS = { shifts: Shifts };
