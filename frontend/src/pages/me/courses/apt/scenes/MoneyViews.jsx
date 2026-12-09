// Aptitude scene drawn: money (two bars a year: simple interest grows by the same step, compound grows on itself;
// amounts from compute(), lib/lessons/apt/scenes/money.js). Years not reached yet are faint.
import { rupees } from '../../../../../lib/lessons/apt/num';

function Money({ d }) {
  return (
    <figure className="ax-stack" data-testid="ax-money">
      <ul className="ax-legend">
        {d.shown.includes('si') && <li data-tone="0"><i />Simple</li>}
        {d.shown.includes('ci') && <li data-tone="1"><i />Compound</li>}
      </ul>
      <div className="ax-years">
        {d.rows.map((r) => (
          <div key={r.year} className="ax-year" data-on={r.on || undefined}>
            <div className="ax-pair">
              {d.shown.includes('si') && <span className="ax-mbar" data-tone="0" style={{ '--h': r.si / d.max }} title={rupees(r.si)} />}
              {d.shown.includes('ci') && <span className="ax-mbar" data-tone="1" style={{ '--h': r.ci / d.max }} title={rupees(r.ci)} />}
            </div>
            <span className="ax-col-l">Year {r.year}</span>
          </div>
        ))}
      </div>
    </figure>
  );
}

export const VIEWS = { money: Money };
