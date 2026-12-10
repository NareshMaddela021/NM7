// nm7 Courses, Aptitude visually: one moment of an Aptitude lesson's Step through. Left, the stage: the step's scene
// (bars, wall, tank, trains, money, counting, family tree, compass, seats, charts ...; drawn by apt/scenes/*.jsx from the
// scene's compute() result, so every number shown is worked out from the lesson data). Right (below on phones): the
// Work done / values tracker and, on steps that have one, the Shortcut vs long way panel: both worked by the step's
// method, with about how many seconds each takes, and the answer both ways (the test checks they agree). New scene
// kinds are new files in apt/scenes (exporting VIEWS) and lib/lessons/apt/scenes (exporting SCENES); nothing here
// changes.
import { IcBolt, IcClock } from '../../../../components/icons';
import { sceneOf, shortcutOf } from '../../../../lib/lessons/apt';
import '../../../../styles/aptitude-course.css';

const VIEW_FILES = import.meta.glob(['./scenes/*.jsx', '!./scenes/*.test.jsx'], { eager: true });
export const VIEWS = Object.assign({}, ...Object.values(VIEW_FILES).map((m) => m.VIEWS || {}));

export function Tracker({ rows, t }) {
  if (!rows?.length) return null;
  return (
    <section className="ax-tracker" data-testid="ax-tracker" aria-live="polite">
      <h3 className="dx-h">{t('ax.tracker')}</h3>
      <dl>{rows.map(([k, v]) => <div key={k} className="ax-var"><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    </section>
  );
}

export function ShortcutPanel({ sc, t }) {
  if (!sc) return null;
  return (
    <section className="ax-short" data-testid="ax-shortcut">
      <div className="ax-way" data-way="short">
        <h3 className="dx-h"><IcBolt size={14} />{t('ax.shortcut')} <span className="ax-secs">{t('ax.aboutS', { n: sc.shortSeconds })}</span></h3>
        <ol>{sc.short.map((l) => <li key={l}>{l}</li>)}</ol>
      </div>
      <div className="ax-way" data-way="long">
        <h3 className="dx-h"><IcClock size={14} />{t('ax.longWay')} <span className="ax-secs">{t('ax.aboutS', { n: sc.longSeconds })}</span></h3>
        <ol>{sc.long.map((l) => <li key={l}>{l}</li>)}</ol>
      </div>
      <p className="ax-same" data-testid="ax-same">{t('ax.same', { a: sc.text })}</p>
    </section>
  );
}

export default function AptScene({ frame, step, t }) {
  const d = sceneOf(frame);
  const View = frame && VIEWS[frame.kind];
  const sc = shortcutOf(step);
  return (
    <div className="ax-scene" data-kind={frame?.kind} data-testid="ax-scene">
      <div className="ax-stage">{View && d ? <View d={d} v={frame} /> : null}</div>
      <div className="ax-side">
        <Tracker rows={d?.tracker} t={t} />
        <ShortcutPanel sc={sc} t={t} />
      </div>
    </div>
  );
}
