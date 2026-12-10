// Aptitude scene drawn: count (a counting tree level by level, two dice as a 6 by 6 grid, a pack of 52 cards, or
// coins). The wanted outcomes are marked; compute() (lib/lessons/apt/scenes/count.js) listed and counted them.
function Count({ d }) {
  if (d.mode === 'tree') {
    return (
      <figure className="ax-tree" data-testid="ax-tree">
        {d.levels.slice(0, d.depth).map((lv, k) => (
          <div key={lv.name} className="ax-tree-lv">
            <span className="ax-cap">{lv.name}</span>
            <ol className="ax-nums">{lv.items.map((x) => <li key={x} className="ax-num" data-tone={k % 4}>{x}</li>)}</ol>
          </div>
        ))}
        {d.depth >= d.levels.length && (
          <ol className="ax-leaves" aria-label={`${d.all.length} ways`}>{d.all.map((o) => <li key={o.label} className="ax-leaf" data-on={o.good || undefined}>{o.label}</li>)}</ol>
        )}
      </figure>
    );
  }
  if (d.mode === 'dice') {
    return (
      <figure className="ax-dice" data-testid="ax-dice" role="img" aria-label={`${d.fav} of ${d.all.length} rolls wanted`}>
        {d.all.map((o) => <span key={o.label} className="ax-die" data-on={o.good || undefined}>{o.label}</span>)}
      </figure>
    );
  }
  if (d.mode === 'cards') {
    return (
      <figure className="ax-cards" data-testid="ax-cards" role="img" aria-label={`${d.fav} of 52 cards wanted`}>
        {d.all.map((o) => <span key={o.label} className="ax-card" data-color={o.color} data-on={o.good || undefined} title={o.label}>{o.rank}</span>)}
      </figure>
    );
  }
  return (
    <figure className="ax-leaves" data-testid="ax-coins">{d.all.map((o) => <span key={o.label} className="ax-leaf" data-on={o.good || undefined}>{o.label}</span>)}</figure>
  );
}

export const VIEWS = { count: Count };
