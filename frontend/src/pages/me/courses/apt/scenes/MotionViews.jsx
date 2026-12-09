// Aptitude scene drawn: move (trains, boats or people on a straight track; their places come from compute(),
// lib/lessons/apt/scenes/motion.js). Each mover slides along the track with CSS between values of t.
import { show } from '../../../../../lib/lessons/apt/num';

function Move({ d, v }) {
  const width = (len) => `${Math.max(6, Math.min(40, (100 * len) / d.track))}%`;
  return (
    <figure className="ax-stack" data-testid="ax-move">
      <div className="ax-track" data-mode={d.mode} role="img" aria-label={`${d.a.name}${d.b ? ` and ${d.b.name}` : ''}, closing at ${show(d.rel)} ${d.unit}`}>
        {d.mode === 'boat' && <span className="ax-stream">stream {show(v.stream)} {d.unit}, {v.dir === 'up' ? 'against the boat' : 'with the boat'}</span>}
        <span className="ax-mover" data-tone="0" style={{ '--x': d.ax, width: width(d.a.length || d.track * 0.08) }}>{d.a.name}</span>
        {d.b && <span className="ax-mover" data-tone="1" style={{ '--x': d.bx, width: width(d.b.length || d.track * 0.08) }}>{d.b.name}</span>}
      </div>
      <div className="ax-chips"><span className="ax-chip">{show(d.rel)} {d.unit}</span>{d.distance > 0 && <span className="ax-chip">{show(d.distance)}{v.kmh ? ' m' : ''} to cover</span>}</div>
    </figure>
  );
}

export const VIEWS = { move: Move };
