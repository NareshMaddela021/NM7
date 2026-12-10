// Aptitude scenes drawn (A3, chapter 10): options (a test question with its options; crossed-out ones struck through)
// and plan (a test's minutes as one bar shared by its sections or rounds, with the review time kept back). From
// compute() (lib/lessons/apt/scenes/strategy.js).
import { show } from '../../../../../lib/lessons/apt/num';
import '../../../../../styles/aptitude-a3.css';

function Options({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-options">
      <figcaption className="a3-q">{d.q}</figcaption>
      <ol className="a3-opts">
        {d.options.map((o, k) => (
          <li key={k} className="a3-opt" data-out={d.crossed.includes(k) || undefined} data-on={(d.showAnswer && k === d.answer) || undefined}>
            <b>{'ABCDE'[k]}</b><span>{o}</span>
          </li>
        ))}
      </ol>
    </figure>
  );
}

function Plan({ d }) {
  const parts = [...d.rows.map((r, k) => ({ name: r.name, minutes: r.minutes, tone: k % 3 })), ...(d.reserve ? [{ name: 'Review', minutes: d.reserve, tone: 3 }] : [])];
  return (
    <figure className="ax-stack" data-testid="ax-plan">
      <figcaption className="ax-cap">{show(d.minutes)} minutes</figcaption>
      {parts.length > 0 && (
        <div className="a3-plan" role="img" aria-label={parts.map((p) => `${p.name} ${show(p.minutes)} minutes`).join(', ')}>
          {parts.map((p) => <span key={p.name} data-tone={p.tone} style={{ flexGrow: p.minutes }}>{p.name}<small>{show(p.minutes)} min</small></span>)}
        </div>
      )}
      <span className="ax-chip" data-testid="ax-plan-per">{show(d.values.perQuestion)} s a question</span>
    </figure>
  );
}

export const VIEWS = { options: Options, plan: Plan };
