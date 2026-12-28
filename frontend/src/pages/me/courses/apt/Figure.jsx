// Aptitude course (part 2): one figure drawn from its data (lib/aptitudecourse/fig.js). It draws exactly the plain
// shapes flatten() gives, the ones a script compares to check a mirror image or counts to check "how many triangles",
// so what a student sees is what was checked. Used by the step-through's "fig" scene, a question's visuals and
// options, and its worked solution.
import { useId } from 'react';
import { flatten } from '../../../../lib/aptitudecourse/fig';

const FILL = { none: 'none', black: 'currentColor', grey: '#9aa0a6', white: 'var(--bg, #fff)', tint1: 'rgba(37, 99, 235, .22)', tint2: 'rgba(234, 88, 12, .22)', tint3: 'rgba(22, 163, 74, .22)' };
const n2 = (x) => Math.round(x * 100) / 100;
const pts = (list) => list.map((p) => `${n2(p[0])},${n2(p[1])}`).join(' ');

function arcPath(s) {
  const [a, m, b] = s.pts;
  const ang = (p) => Math.atan2(p[1] - s.c[1], p[0] - s.c[0]);
  const cross = (a[0] - s.c[0]) * (m[1] - s.c[1]) - (a[1] - s.c[1]) * (m[0] - s.c[0]);
  let half = Math.abs(ang(m) - ang(a));
  if (half > Math.PI) half = 2 * Math.PI - half;
  const large = 2 * half > Math.PI ? 1 : 0;
  return `M ${n2(a[0])} ${n2(a[1])} A ${n2(s.r)} ${n2(s.r)} 0 ${large} ${cross > 0 ? 1 : 0} ${n2(b[0])} ${n2(b[1])}`;
}

/** A figure as an SVG picture. `size` is its width on screen in pixels (it keeps its shape); `inline` draws it in a
 *  span (inside an option's label). */
export default function Figure({ fig, size, label, inline = false, testid = 'apt-figure' }) {
  const Tag = inline ? 'span' : 'figure';
  const id = useId().replace(/:/g, '');
  const w = fig.w ?? 100;
  const h = fig.h ?? 100;
  const shapes = flatten(fig);
  const fill = (st) => (st.fill === 'hatch' ? `url(#h${id})` : FILL[st.fill || 'none']);
  const stroke = (st) => ({ stroke: 'currentColor', strokeWidth: st.bold ? 2.4 : 1.2, strokeDasharray: st.dash ? '3 2' : undefined, fill: fill(st), markerEnd: st.arrow ? `url(#a${id})` : undefined });
  return (
    <Tag className="apt-fig" style={size ? { width: size } : undefined} data-testid={testid}>
      <svg viewBox={`-2 -2 ${w + 4} ${h + 4}`} role="img" aria-label={label || fig.caption || 'Figure'} strokeLinecap="round" strokeLinejoin="round">
        <defs>
          <pattern id={`h${id}`} width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="4" stroke="currentColor" strokeWidth="1" /></pattern>
          <marker id={`a${id}`} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="currentColor" /></marker>
        </defs>
        {shapes.map((s, k) => {
          const st = s.style || {};
          const key = `${s.shape}${k}`;
          if (s.shape === 'line' || s.shape === 'path') return <polyline key={key} points={pts(s.pts)} {...stroke({ ...st, fill: 'none' })} />;
          if (s.shape === 'poly') return <polygon key={key} points={pts(s.pts)} {...stroke(st)} />;
          if (s.shape === 'circle') return <circle key={key} cx={n2(s.pts[0][0])} cy={n2(s.pts[0][1])} r={n2(s.r)} {...stroke(st)} />;
          if (s.shape === 'dot') return <circle key={key} cx={n2(s.pts[0][0])} cy={n2(s.pts[0][1])} r="1.8" fill="currentColor" />;
          if (s.shape === 'arc') return <path key={key} d={arcPath(s)} {...stroke({ ...st, fill: 'none' })} />;
          const [a, b, c, d] = s.m.map(n2);
          return (
            <text key={key} transform={`matrix(${a} ${b} ${c} ${d} ${n2(s.pts[0][0])} ${n2(s.pts[0][1])})`} textAnchor="middle" dominantBaseline="central" fontSize={st.size || 10} fontWeight={st.bold ? 700 : 500}>{s.text}</text>
          );
        })}
      </svg>
      {fig.caption && (inline ? <span className="cm-small">{fig.caption}</span> : <figcaption>{fig.caption}</figcaption>)}
    </Tag>
  );
}
