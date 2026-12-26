// Aptitude scene drawn (PR APT-L, lesson 3.2): quad. One number line: the roots of x above it, the roots of y below it,
// each a dot with its value; with `pairs` shown, every x-y pair with its sign and the answer. A wrong root (the
// flipped-sign mistake) is a crossed-out mark. From compute() (lib/lessons/apt/scenes/quad.js).
import '../../../../../styles/aptitude-a3.css';

const W = 100;
function Line({ d }) {
  const at = (v) => 6 + ((v - d.lo) / (d.hi - d.lo)) * (W - 12);
  const ticks = [];
  for (let t = d.lo; t <= d.hi; t += 1) ticks.push(t);
  const every = ticks.length > 16 ? 2 : 1;
  return (
    <svg className="ax-quad-line" viewBox="0 0 100 35" role="img" aria-label={`Number line from ${d.lo} to ${d.hi}${d.show.includes('x') ? `, x at ${d.xText.join(' and ')}` : ''}${d.show.includes('y') ? `, y at ${d.yText.join(' and ')}` : ''}`}>
      <line x1={4} y1={17} x2={96} y2={17} className="ax-quad-axis" />
      {ticks.map((t) => (
        <g key={t}>
          <line x1={at(t)} y1={15.5} x2={at(t)} y2={18.5} className="ax-quad-tick" />
          {t % every === 0 && <text x={at(t)} y={33.5} className="ax-quad-num">{t}</text>}
        </g>
      ))}
      {d.show.includes('x') && d.xs.map((v, k) => <g key={`x${k}`} data-testid="ax-quad-x"><circle cx={at(v)} cy={11} r={1.8} data-tone={0} /><text x={at(v)} y={6} className="ax-quad-lab" data-tone={0}>x = {d.xText[k]}</text></g>)}
      {d.show.includes('y') && d.ys.map((v, k) => <g key={`y${k}`} data-testid="ax-quad-y"><circle cx={at(v)} cy={23} r={1.8} data-tone={1} /><text x={at(v)} y={29} className="ax-quad-lab" data-tone={1}>y = {d.yText[k]}</text></g>)}
      {d.wrong.map((w) => <g key={`w${w.at}`} className="ax-quad-wrong"><line x1={at(w.at) - 1.6} y1={9.4} x2={at(w.at) + 1.6} y2={12.6} /><line x1={at(w.at) - 1.6} y1={12.6} x2={at(w.at) + 1.6} y2={9.4} /></g>)}
    </svg>
  );
}

function Quad({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-quad">
      <div className="ax-quad-eqs">
        <span data-tone={0}>I. {d.eqX}</span>
        <span data-tone={1}>II. {d.eqY}</span>
      </div>
      <Line d={d} />
      {d.show.includes('pairs') && (
        <ul className="ax-quad-pairs" data-testid="ax-quad-pairs">
          {d.pairs.map((p) => <li key={`${p.x}${p.y}`} data-sign={p.sign} aria-label={`x ${p.x} ${p.sign} y ${p.y}`}>{p.x} {p.sign} {p.y}</li>)}
        </ul>
      )}
      <span className="xs muted">x above the line, y below it. A cross: a root with the wrong sign.</span>
    </figure>
  );
}

export const VIEWS = { quad: Quad };
