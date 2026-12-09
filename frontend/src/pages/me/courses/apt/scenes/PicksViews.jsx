// Aptitude scene drawn: picks (every ordered pick of r things from a list; with group on, the picks holding the same
// things sit together in one box). Lists come from compute() (lib/lessons/apt/scenes/picks.js).
import '../../../../../styles/aptitude-a2.css';

function Picks({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-picks">
      <ol className="ax-nums" aria-label="Things to pick from">{d.items.map((x, k) => <li key={x} className="ax-num" data-tone={k % 3}>{x}</li>)}</ol>
      {d.group ? (
        <ol className="a2-groups" aria-label={`${d.groups.length} groups`}>
          {d.groups.map((g) => (
            <li key={g.key} className="a2-group">
              <b>{g.label}</b>
              <span className="ax-leaves">{g.picks.map((p) => <span key={p} className="ax-leaf">{p}</span>)}</span>
            </li>
          ))}
        </ol>
      ) : (
        <ol className="ax-leaves" aria-label={`${d.list.length} picks in order`}>{d.list.map((o) => <li key={o.label} className="ax-leaf">{o.label}</li>)}</ol>
      )}
    </figure>
  );
}

export const VIEWS = { picks: Picks };
