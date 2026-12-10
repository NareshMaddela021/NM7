// Aptitude scenes drawn: family (a family tree, a row per generation, couples joined and lines down to children; the
// two people asked about are lit), compass (the walk drawn to scale with N, E, S and W around it, and a dashed line
// straight back to the start), seats (a row or a round table; the person asked about and the answer are lit). Places
// come from compute() (lib/lessons/apt/scenes/reasoning.js).
import { show } from '../../../../../lib/lessons/apt/num';

function Family({ d }) {
  const W = 100;
  const rowH = 34;
  const pos = {};
  d.rows.forEach((row, r) => row.forEach((p, k) => { pos[p.id] = [((k + 0.5) * W) / row.length, 16 + r * rowH]; }));
  const H = 16 + (d.rows.length - 1) * rowH + 18;
  const coupleOf = (id) => d.couples.find((c) => c.includes(id));
  const drawn = new Set();
  const kidLines = [];
  for (const [parent, child] of d.kids) {
    const c = coupleOf(parent);
    const key = `${c ? c.join('+') : parent}>${child}`;
    if (drawn.has(key) || !pos[child] || !pos[parent]) continue;
    drawn.add(key);
    const from = c && pos[c[0]] && pos[c[1]] ? [(pos[c[0]][0] + pos[c[1]][0]) / 2, pos[c[0]][1]] : pos[parent];
    kidLines.push([key, from, pos[child]]);
  }
  return (
    <figure className="ax-family" data-testid="ax-family">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Family tree of ${d.rows.flat().length} people`}>
        {d.couples.filter((c) => pos[c[0]] && pos[c[1]]).map((c) => <line key={c.join('+')} className="ax-fam-couple" x1={pos[c[0]][0]} y1={pos[c[0]][1]} x2={pos[c[1]][0]} y2={pos[c[1]][1]} />)}
        {kidLines.map(([key, a, b]) => <line key={key} className="ax-fam-kid" x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} />)}
        {d.rows.flat().map((p) => (
          <g key={p.id} className="ax-fam-person" data-sex={p.sex} data-on={d.lit.includes(p.id) || undefined} transform={`translate(${pos[p.id][0]} ${pos[p.id][1]})`}>
            <rect x="-11" y="-6" width="22" height="12" rx="4" />
            <text y="2">{p.name}</text>
          </g>
        ))}
      </svg>
    </figure>
  );
}

function Compass({ d }) {
  const xs = d.points.map((p) => p[0]);
  const ys = d.points.map((p) => p[1]);
  const span = Math.max(1, Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
  const k = 70 / span;
  const cx = (Math.max(...xs) + Math.min(...xs)) / 2;
  const cy = (Math.max(...ys) + Math.min(...ys)) / 2;
  const P = ([x, y]) => [50 + (x - cx) * k, 50 - (y - cy) * k];
  const pts = d.points.map(P);
  const end = pts[pts.length - 1];
  return (
    <figure className="ax-compass" data-testid="ax-compass">
      <svg viewBox="-8 -8 116 116" role="img" aria-label={`Walk ending ${show(d.values.distance)} km from the start, ${d.values.from}`}>
        <text className="ax-cmp-l" x="50" y="-1">N</text><text className="ax-cmp-l" x="50" y="107">S</text>
        <text className="ax-cmp-l" x="105" y="53">E</text><text className="ax-cmp-l" x="-5" y="53">W</text>
        <polyline className="ax-cmp-path" points={pts.map((p) => p.join(',')).join(' ')} />
        {pts.length > 1 && <line className="ax-cmp-back" x1={pts[0][0]} y1={pts[0][1]} x2={end[0]} y2={end[1]} />}
        <circle className="ax-cmp-start" cx={pts[0][0]} cy={pts[0][1]} r="3" />
        <circle className="ax-cmp-end" cx={end[0]} cy={end[1]} r="3.4" />
      </svg>
    </figure>
  );
}

function Seats({ d }) {
  if (d.shape === 'round') {
    const n = d.shown.length;
    return (
      <figure className="ax-round" data-testid="ax-seats" aria-label={`Round table, facing the ${d.facing}`}>
        <span className="ax-table" />
        {d.shown.map((name, i) => (
          <span key={i} className="ax-seat" data-on={(name && d.lit.includes(name)) || undefined} style={{ left: `${50 + 42 * Math.sin((2 * Math.PI * i) / n)}%`, top: `${50 - 42 * Math.cos((2 * Math.PI * i) / n)}%` }}>{name || '?'}</span>
        ))}
      </figure>
    );
  }
  return (
    <figure className="ax-stack" data-testid="ax-seats">
      <figcaption className="ax-cap">{d.facing === 'south' ? 'Facing you' : 'Facing away from you'}</figcaption>
      <ol className="ax-row">{d.shown.map((name, i) => <li key={i} className="ax-seat" data-on={(name && d.lit.includes(name)) || undefined}>{name || '?'}</li>)}</ol>
    </figure>
  );
}

export const VIEWS = { family: Family, compass: Compass, seats: Seats };
