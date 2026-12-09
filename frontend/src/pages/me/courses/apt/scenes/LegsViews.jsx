// Aptitude scene drawn: legs (a trip in stretches; each bar is as long as the time the stretch takes, so the slow
// stretch is plainly the long one). Numbers come from compute() (lib/lessons/apt/scenes/legs.js).
import { show } from '../../../../../lib/lessons/apt/num';
import '../../../../../styles/aptitude-a2.css';

function Legs({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-legs">
      <ol className="a2-legs">
        {d.legs.map((l, k) => (
          <li key={l.label} className="a2-leg" data-on={k < d.upto || undefined}>
            <span className="a2-leg-l">{l.label}: {show(l.km)} km at {show(l.speed)} km/h</span>
            <span className="a2-leg-bar" data-tone={k % 3} style={{ '--w': l.hours / d.maxHours }}>{show(l.hours)} h</span>
          </li>
        ))}
      </ol>
    </figure>
  );
}

export const VIEWS = { legs: Legs };
