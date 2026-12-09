// Aptitude scenes drawn: wall (a wall of strips; each strip is coloured by the person who painted it, day by day, and
// each person has a badge with their strips a day) and tank (a tank filling from pipes while a leak drains it; badges
// say how many units each pipe adds or takes away an hour). Numbers come from compute() (lib/lessons/apt/scenes/work.js).
import { show } from '../../../../../lib/lessons/apt/num';

function Wall({ d, v }) {
  const tone = Object.fromEntries(d.workers.map((w, k) => [w.name, k]));
  return (
    <figure className="ax-stack" data-testid="ax-wall">
      <ul className="ax-badges" aria-label="Strips a day">
        {d.workers.map((w, k) => (
          <li key={w.name} className="ax-badge" data-tone={k} data-off={!d.active.includes(w.name) || undefined} data-testid={`ax-badge-${w.name}`}>
            <i />{w.name}: {show(w.rate)} {w.rate === 1 ? 'strip' : 'strips'} a day<small>alone {w.days} days</small>
          </li>
        ))}
      </ul>
      <div className="ax-wall" style={{ '--cols': Math.min(d.total, 12) }} role="img" aria-label={`${show(d.done)} of ${d.total} strips painted`}>
        {Array.from({ length: d.total }, (_, i) => <span key={i} className="ax-strip" data-tone={d.owner[i] !== undefined ? tone[d.owner[i]] : undefined} data-on={d.owner[i] !== undefined || undefined} />)}
      </div>
      {d.trap && (
        <p className="ax-trapnote" data-testid="ax-trap">
          {d.trap.name === 'average' ? `Taking the middle of ${v.workers.map((w) => w.days).join(' and ')} says ${show(d.trap.days)} days` : `Adding ${v.workers.map((w) => w.days).join(' and ')} says ${show(d.trap.days)} days`}
          {' '}but together it is {show(d.values.days)} days: faster than either one alone.
        </p>
      )}
    </figure>
  );
}

function Tank({ d }) {
  return (
    <figure className="ax-tankwrap" data-testid="ax-tank">
      <ul className="ax-badges">
        {d.pipes.map((p, k) => (
          <li key={p.name} className="ax-badge" data-tone={p.rate < 0 ? 3 : k % 3} data-off={!d.open.includes(p.name) || undefined}>
            <i />{p.name}: {p.rate < 0 ? 'drains' : 'adds'} {show(Math.abs(p.rate))} an hour<small>alone {p.hours} hours</small>
          </li>
        ))}
      </ul>
      <div className="ax-tank" role="img" aria-label={`${show(d.level)} of ${d.capacity} units full`}>
        <span className="ax-water" style={{ '--h': d.level / d.capacity }} />
        <span className="ax-tank-l">{show(d.level)} / {d.capacity}</span>
      </div>
    </figure>
  );
}

export const VIEWS = { wall: Wall, tank: Tank };
