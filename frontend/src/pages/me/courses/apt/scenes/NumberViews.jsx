// Aptitude scenes drawn: bars (shaded parts), ratio (one bar split per person), change (a value after percent
// changes), numbers (multiples, factors, groups, unit digit cycle, digit sum, area model, dot square), levels
// (averages), ages and alligation. `d` is the scene's compute() result (lib/lessons/apt/scenes/numbers.js): every
// number drawn comes from it. Cells and columns change with CSS transitions (off with reduced motion).
import { show } from '../../../../../lib/lessons/apt/num';

const TONES = 4;
const cols = (n) => (n > 20 ? 10 : n);

function Bars({ d }) {
  return (
    <div className="ax-stack">
      {d.rows.map((r, k) => (
        <figure key={k} className="ax-barrow" data-testid="ax-bar">
          {r.label && <figcaption className="ax-cap">{r.label}</figcaption>}
          <div className="ax-cells" style={{ '--cols': cols(r.parts) }} role="img" aria-label={`${r.shaded} of ${r.parts} parts shaded`}>
            {Array.from({ length: r.parts }, (_, i) => <span key={i} className="ax-cell" data-on={i < r.shaded || undefined} data-tone={k % TONES} />)}
          </div>
          <div className="ax-chips">
            {d.shown.filter((s) => r[s] !== undefined).map((s) => <span key={s} className="ax-chip" data-kind={s}>{s === 'percent' ? `${r.percent}%` : r[s]}</span>)}
          </div>
        </figure>
      ))}
    </div>
  );
}

function Ratio({ d, v }) {
  const cells = d.people.flatMap((p, k) => Array.from({ length: p.parts }, () => ({ k, name: p.name })));
  return (
    <figure className="ax-stack" data-testid="ax-ratio">
      <div className="ax-cells ax-ratio" style={{ '--cols': Math.min(cells.length, 12) }} role="img" aria-label={d.people.map((p) => `${p.name} ${p.parts} parts`).join(', ')}>
        {cells.map((c, i) => <span key={i} className="ax-cell" data-on data-tone={c.k % TONES}>{v.stage !== 'parts' && d.one !== undefined ? show(d.one) : ''}</span>)}
      </div>
      <ul className="ax-legend">
        {d.people.map((p, k) => <li key={p.name} data-tone={k % TONES}><i />{p.name}: {p.parts} parts{v.stage !== 'parts' && p.share !== undefined ? ` = ${v.unit || ''}${show(p.share)}` : ''}</li>)}
      </ul>
    </figure>
  );
}

function Change({ d, v }) {
  return (
    <figure className="ax-columns" data-testid="ax-change" role="img" aria-label={d.points.map((p) => `${p.label} ${show(p.value)}`).join(', ')}>
      {d.points.map((p, k) => (
        <div key={k} className="ax-col" style={{ '--h': p.value / d.max }} data-tone={k ? (p.pct >= 0 ? 1 : 3) : 0}>
          <span className="ax-col-v">{v.unit || ''}{show(p.value)}</span>
          <span className="ax-col-bar" />
          <span className="ax-col-l">{p.label}</span>
        </div>
      ))}
    </figure>
  );
}

function Chips({ items, lit, testid }) {
  return <ol className="ax-nums" data-testid={testid}>{items.map((x, i) => <li key={`${i}:${x}`} className="ax-num" data-on={lit?.includes(x) || undefined}>{x}</li>)}</ol>;
}

function Numbers({ d, v }) {
  if (d.mode === 'multiples' || d.mode === 'factors') {
    return (
      <div className="ax-stack" data-testid={`ax-${d.mode}`}>
        {d.rows.map((r) => <div key={r.n} className="ax-numrow"><span className="ax-cap">{d.mode === 'factors' ? `Splits ${r.n}` : `${r.n} x 1, 2, 3...`}</span><Chips items={r.items} lit={d.lit} /></div>)}
      </div>
    );
  }
  if (d.mode === 'groups') {
    const groups = Array.from({ length: d.q }, (_, g) => g);
    return (
      <figure className="ax-groups" data-testid="ax-groups" role="img" aria-label={`${v.n} in groups of ${v.size}: ${d.q} groups, ${d.r} left over`}>
        {groups.map((g) => <span key={g} className="ax-group">{Array.from({ length: v.size }, (_, i) => <i key={i} className="ax-dot" />)}</span>)}
        {d.r > 0 && <span className="ax-group ax-left">{Array.from({ length: d.r }, (_, i) => <i key={i} className="ax-dot" data-left />)}</span>}
      </figure>
    );
  }
  if (d.mode === 'cycle') {
    return (
      <figure className="ax-stack" data-testid="ax-cycle">
        <ol className="ax-nums ax-cycle">{d.cyc.map((x, i) => <li key={i} className="ax-num" data-on={i === d.at || undefined}><small>{i + 1}</small>{x}</li>)}</ol>
      </figure>
    );
  }
  if (d.mode === 'digits') {
    return (
      <figure className="ax-digits" data-testid="ax-digits">
        {d.digits.map((x, i) => <span key={i} className="ax-num">{x}</span>)}
        <span className="ax-eq">=</span><span className="ax-num" data-on>{d.sum}</span>
        <span className="ax-chip" data-kind={d.ok ? 'ok' : 'bad'}>{d.ok ? `splits into ${v.by}s` : `not into ${v.by}s`}</span>
      </figure>
    );
  }
  if (d.mode === 'area') {
    return (
      <figure className="ax-area" data-testid="ax-area" style={{ gridTemplateColumns: `34px minmax(0, ${d.a1}fr) minmax(0, ${Math.max(d.a2, 1)}fr)` }}>
        <span className="ax-area-side">{v.b}</span>
        <span className="ax-area-part" data-tone="0"><b>{d.a1} x {v.b}</b>{d.p1}</span>
        <span className="ax-area-part" data-tone="1"><b>{d.a2} x {v.b}</b>{d.p2}</span>
      </figure>
    );
  }
  return (
    <figure className="ax-dotgrid" data-testid="ax-grid" style={{ '--n': v.n }} role="img" aria-label={`${v.n} rows of ${v.n} dots`}>
      {Array.from({ length: v.n * v.n }, (_, i) => <i key={i} className="ax-dot" />)}
    </figure>
  );
}

function Levels({ d }) {
  return (
    <figure className="ax-columns" data-testid="ax-levels" role="img" aria-label={d.items.map((x) => `${x.label} ${x.v}`).join(', ')}>
      {d.level && <span className="ax-avgline" style={{ '--h': d.avg / d.max }}><b>{show(d.avg)}</b></span>}
      {d.items.map((x, k) => (
        <div key={k} className="ax-col" style={{ '--h': (d.level ? d.avg : x.v) / d.max }} data-tone={k % TONES}>
          <span className="ax-col-v">{d.level ? show(d.avg) : show(x.v)}</span>
          <span className="ax-col-bar" />
          <span className="ax-col-l">{x.label}</span>
        </div>
      ))}
    </figure>
  );
}

function Ages({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-ages">
      <figcaption className="ax-cap">{d.when}</figcaption>
      {d.people.map((p, k) => (
        <div key={p.name} className="ax-agerow" data-tone={k % TONES}>
          <span className="ax-agename">{p.name}</span>
          <span className="ax-agebar"><span style={{ width: `${(100 * p.at) / Math.max(1, d.max)}%` }} /></span>
          <b>{p.at}</b>
        </div>
      ))}
    </figure>
  );
}

function Alligation({ d, v }) {
  return (
    <figure className="ax-cross" data-testid="ax-alligation" role="img" aria-label={`${v.a.label} ${v.a.v}, ${v.b.label} ${v.b.v}, mix at ${v.mean}: ${show(d.values.partsA)} to ${show(d.values.partsB)}`}>
      <span className="ax-num" data-tone="0">{v.a.label}<b>{show(v.a.v)}</b></span>
      <span />
      <span className="ax-num" data-tone="1">{v.b.label}<b>{show(v.b.v)}</b></span>
      <span />
      <span className="ax-num" data-on>Mix<b>{show(v.mean)}</b></span>
      <span />
      <span className="ax-num" data-tone="0">{show(d.da)} parts</span>
      <span />
      <span className="ax-num" data-tone="1">{show(d.db)} parts</span>
      <svg className="ax-cross-lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="18" y1="22" x2="82" y2="78" /><line x1="82" y1="22" x2="18" y2="78" /></svg>
    </figure>
  );
}

export const VIEWS = { bars: Bars, ratio: Ratio, change: Change, numbers: Numbers, levels: Levels, ages: Ages, alligation: Alligation };
