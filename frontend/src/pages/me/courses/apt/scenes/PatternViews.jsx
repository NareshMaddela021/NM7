// Aptitude scenes drawn (A3, chapter 8): series (the terms in a row with the gaps, the gaps of the gaps or the
// multiples under them; a question mark until the next term is revealed) and code (the word over its code, letter by
// letter with each letter's place). Numbers come from compute() (lib/lessons/apt/scenes/patterns.js).
import { show } from '../../../../../lib/lessons/apt/num';
import '../../../../../styles/aptitude-a3.css';

const signed = (x) => (x >= 0 ? `+${show(x)}` : show(x));

function Series({ d }) {
  const shown = d.terms.slice(0, d.upto);
  const lastGap = d.gaps[d.gaps.length - 1];
  return (
    <figure className="ax-stack" data-testid="ax-series">
      <ol className="ax-nums a3-terms" aria-label="Terms">
        {shown.map((x, i) => <li key={i} className="ax-num">{d.letters && <small>{d.nums[i]}</small>}{x}</li>)}
        {d.ask && d.upto === d.terms.length && <li className="ax-num" data-on={d.reveal || undefined} data-testid="ax-series-next">{d.reveal ? d.next : '?'}</li>}
      </ol>
      {d.show !== 'none' && (
        <ol className="a3-gaps" aria-label="Gaps">
          {(d.show === 'ratio' ? d.nums.slice(1).map((x, k) => `x${show(x / d.nums[k])}`) : d.gaps.map(signed)).slice(0, Math.max(0, d.upto - 1)).map((g, i) => <li key={i}>{g}</li>)}
        </ol>
      )}
      {d.show === 'gaps2' && d.upto === d.terms.length && <ol className="a3-gaps a3-gaps2" aria-label="Gaps of the gaps">{d.gaps2.map((g, i) => <li key={i}>{signed(g)}</li>)}</ol>}
      {d.trap && <p className="ax-trapnote" data-testid="ax-trap">The same gap again would say {show(d.nums[d.nums.length - 1] + lastGap)}, but the rule that fits every term says {show(d.next)}.</p>}
    </figure>
  );
}

function Code({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-code">
      <table className="a3-code">
        <tbody>
          <tr><th scope="row">Word</th>{d.letters.map((l, i) => <td key={i}><b>{l.from}</b><small>{l.place}</small></td>)}</tr>
          <tr><th scope="row">Code</th>{d.letters.map((l, i) => <td key={i} data-on={i < d.upto || undefined}>{i < d.upto ? <><b>{l.to}</b>{d.rule !== 'number' && <small>{l.toPlace}</small>}</> : '?'}</td>)}</tr>
        </tbody>
      </table>
    </figure>
  );
}

export const VIEWS = { series: Series, code: Code };
