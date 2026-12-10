// Aptitude scene drawn (A3, chapter 8): venn. Two or three circles, one per group; a dot marks a part with members in
// the picture shown, and a part that is empty in every picture that fits the statements is shaded. From compute()
// (lib/lessons/apt/scenes/venn.js).
import '../../../../../styles/aptitude-a3.css';

const C3 = [[35, 40], [65, 40], [50, 64]];
const C2 = [[38, 50], [62, 50]];
const DOT3 = { 1: [22, 32], 2: [78, 32], 3: [50, 30], 4: [50, 80], 5: [35, 58], 6: [65, 58], 7: [50, 48] };
const DOT2 = { 1: [24, 50], 2: [76, 50], 3: [50, 50] };

function Venn({ d }) {
  const three = d.sets.length === 3;
  const C = three ? C3 : C2;
  const DOT = three ? DOT3 : DOT2;
  const label = three ? [[16, 14], [84, 14], [50, 97]] : [[20, 22], [80, 22]];
  return (
    <figure className="ax-stack" data-testid="ax-venn">
      <svg className="a3-venn" viewBox="0 0 100 100" role="img" aria-label={`Circles for ${d.sets.join(', ')}`}>
        {C.map(([x, y], k) => <circle key={k} cx={x} cy={y} r={24} data-tone={k} />)}
        {d.never.map((r) => <g key={`n${r}`} className="a3-empty"><line x1={DOT[r][0] - 3} y1={DOT[r][1] - 3} x2={DOT[r][0] + 3} y2={DOT[r][1] + 3} /><line x1={DOT[r][0] - 3} y1={DOT[r][1] + 3} x2={DOT[r][0] + 3} y2={DOT[r][1] - 3} /></g>)}
        {d.shown.map((r) => <circle key={`d${r}`} className="a3-dot" cx={DOT[r][0]} cy={DOT[r][1]} r={2.6} />)}
        {d.sets.map((s, k) => <text key={s} x={label[k][0]} y={label[k][1]} data-tone={k}>{s}</text>)}
      </svg>
      <span className="xs muted">A dot: someone is in that part in this picture. A cross: nobody can be there.</span>
    </figure>
  );
}

export const VIEWS = { venn: Venn };
