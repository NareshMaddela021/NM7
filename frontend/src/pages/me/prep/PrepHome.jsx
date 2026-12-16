// Company prep (/me/prep, Learning > Company prep): one card per company prep pack with the role it prepares for,
// how many sections its test has, when nm7 last checked the pattern and my progress. A letter badge only: no company
// logos, and the "Not affiliated with these companies" note. Signed-in only (inside the dashboard), free.
// The packs come from GET /api/me/prep (backend/app/prep): the file's defaults with Admin's changes.
// PR D1: Mock company tests live here now (#mock-tests: the tests and my attempts, below the packs; each pack also
// shows its own mocks), and the page says in one line what it is for.
import { Suspense, lazy, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { Bar, Skel } from '../kit';
import { IcArrowRight, IcClock, IcInfo } from '../../../components/icons';
import { useLang } from '../../../lib/i18n';
import { listPacks, minutesText, prepAvailable } from '../../../lib/prep';
import { pt } from './prepStrings';
import '../../../styles/prep.css';

const MockTests = lazy(() => import('../practice/MockHome').then((m) => ({ default: m.MockTests })));

/** The company's letter in a plain badge (never a logo). */
export function Letter({ p }) {
  return <span className="pp-letter" aria-hidden="true">{(p.letter || p.name || '?').slice(0, 1)}</span>;
}

/** The cards (pure, for tests). */
export function PackCards({ packs, t }) {
  return (
    <ul className="pp-cards" data-testid="pp-cards">
      {packs.map((p) => (
        <li key={p.id} className="mcard pp-card" data-testid={`pp-card-${p.id}`}>
          <span className="row g12 pp-card-h">
            <Letter p={p} />
            <span className="stack g2" style={{ minWidth: 0 }}>
              <h2 className="mcard-title">{p.name}</h2>
              <span className="small muted">{p.role}</span>
            </span>
          </span>
          <span className="row g12 wrap small muted">
            <span data-testid={`pp-sections-${p.id}`}>{t('pp.sections', { n: p.sections })}</span>
            <span className="row g4"><IcClock size={14} />{minutesText(p.totalMinutes)}</span>
          </span>
          <span className="xs muted" data-testid={`pp-checked-${p.id}`}>{t('pp.checked', { month: p.checkedMonth })}</span>
          <Bar value={p.progress?.pct || 0} label={t('pp.progress')} testid={`pp-progress-${p.id}`} />
          <Link className="btn btn-outline pp-open" to={`/me/prep/${encodeURIComponent(p.id)}`} aria-label={t('pp.open', { name: p.name })} data-testid={`pp-open-${p.id}`}>{p.name}<IcArrowRight size={16} /></Link>
        </li>
      ))}
    </ul>
  );
}

export default function PrepHome() {
  const t = pt(useLang());
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    if (!prepAvailable()) return undefined;
    let on = true;
    listPacks().then((x) => on && setD(x), (e) => on && setErr(e.message || t('pp.loadError')));
    return () => { on = false; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="stack g20">
      <MeHead title={t('pp.title')} sub={t('pp.sub')} purpose />
      <p className="small muted row g8 pp-note" data-testid="pp-note"><IcInfo size={16} />{d?.note || t('pp.note')}</p>
      {!prepAvailable() ? <p className="small muted" data-testid="pp-preview">{t('pp.preview')}</p>
        : err ? <p className="px-note bad" role="alert">{t('pp.loadError')} {err}</p>
          : !d ? <Skel cards={3} />
            : d.packs.length === 0 ? <p className="small muted">{t('pp.none')}</p>
              : <PackCards packs={d.packs} t={t} />}
      <section id="mock-tests" className="stack g12" aria-labelledby="pp-mock-h" style={{ scrollMarginTop: 90 }} data-testid="pp-mock-tests">
        <h2 className="mcard-title" id="pp-mock-h">Mock company tests</h2>
        <p className="small muted" style={{ margin: 0 }}>Full timed tests in the pattern companies use for campus hiring, with a report after. Free.</p>
        <Suspense fallback={null}><MockTests /></Suspense>
      </section>
    </div>
  );
}
