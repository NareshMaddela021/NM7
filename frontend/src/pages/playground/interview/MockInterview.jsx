// Code playground STEP D: /playground/interview, the mock interview and "My coding rounds". Pick one problem and a
// time limit; the timer starts on the server; hints are off; a self-review report comes at the end. The list below
// shows every timed round of mine (mock interviews, company coding tests, college practice and drive-day rounds).
// While the code sandbox is not set up (GET /api/runner/status not ready, or Start answers "sandbox_down"), there is
// no Start button that would only fail: a calm "Mock interviews open soon" with the way to the browser playground.
// Strings: src/i18n/rounds.json (this page's own chunk).
import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { translate, useLang } from '../../../lib/i18n';
import { LIVE, useAuth } from '../../../lib/auth';
import * as R from '../../../lib/playground/rounds';
import RD from '../../../i18n/rounds.json';
import '../../../styles/playground.css';
import '../../../styles/rounds.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

export const MINUTES = [15, 30, 45, 60];

export function RoundList({ rounds, t }) {
  const pg = usePgPath();
  if (!rounds?.length) return <p className="small muted">{t('rd.none')}</p>;
  return (
    <ul className="rd-list stack g8" data-testid="rd-rounds">
      {rounds.map((r) => (
        <li key={r.id} className="pg-pane row g8">
          <Link to={pg(`/round/${r.id}`)}><strong>{r.title}</strong></Link>
          <span className="small muted">{t(`rd.kind.${r.kind}`)}{r.label ? ` · ${r.label}` : ''}</span>
          <span className="small">{r.status === 'done' ? t('rd.line', { passed: r.passed, total: r.total }) : t(`rd.status.${r.status}`)}</span>
        </li>
      ))}
    </ul>
  );
}

/** The setup card: the pickers and Start when coding rounds can run (ready), else "open soon" (no hooks: tested). */
export function MockSetup({ ready, list, pick, onPick, minutes, onMinutes, busy, onStart, msg, practice, t }) {
  if (ready === false) {
    return (
      <section className="pg-pane stack g8" aria-label={t('rd.soonTitle')} data-testid="rd-soon">
        <h2 className="pg-pane-title">{t('rd.soonTitle')}</h2>
        <p className="small">{t('rd.soonText')}</p>
        {practice}
      </section>
    );
  }
  return (
    <section className="pg-pane stack g8" aria-label={t('rd.mockTitle')}>
      <ul className="small rd-list">
        <li>{t('rd.rule1')}</li>
        <li>{t('rd.rule2')}</li>
        <li>{t('rd.rule3')}</li>
      </ul>
      <div className="row g8 pg-actions">
        <label className="pg-field small">{t('rd.problem')}
          <select className="input pg-select" value={pick} onChange={(e) => onPick(e.target.value)} data-testid="rd-problem">
            {(list || []).map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
          </select>
        </label>
        <label className="pg-field small">{t('rd.minutes')}
          <select className="input pg-select" value={minutes} onChange={(e) => onMinutes(Number(e.target.value))} data-testid="rd-minutes">
            {MINUTES.map((m) => <option key={m} value={m}>{t('rd.nMinutes', { n: m })}</option>)}
          </select>
        </label>
        <button type="button" className="btn btn-signal" disabled={busy || !pick || ready !== true} onClick={onStart} data-testid="rd-start">{t('rd.start')}</button>
      </div>
      {msg && <p className="error" role="alert">{msg}</p>}
    </section>
  );
}

export default function MockInterview() {
  const pg = usePgPath();
  const [t0, lang] = useLang();
  const t = useCallback((k, v) => translate(lang, k, v, RD), [lang]);
  const { user } = useAuth();
  const navigate = useNavigate();
  const [list, setList] = useState(null);
  const [rounds, setRounds] = useState(null);
  const [pick, setPick] = useState('');
  const [minutes, setMinutes] = useState(30);
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(null); // null: still asking; true / false: can coding rounds run now
  const can = LIVE && !!user;

  useEffect(() => {
    if (!can) return;
    R.problems().then((r) => { setList(r.problems); setPick(r.problems[0]?.id || ''); }, (e) => setMsg(e.message));
    R.myRounds().then(setRounds, () => setRounds([]));
    R.sandboxReady().then(setReady, () => setReady(true)); // can't tell: let the server decide at Start
  }, [can]);

  const start = async () => {
    if (!pick) return;
    setBusy(true); setMsg('');
    try { const r = await R.startMock(pick, minutes); navigate(pg(`/round/${r.id}`)); } catch (e) { if (e.code === 'sandbox_down') setReady(false); else setMsg(e.message); setBusy(false); }
  };

  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain className="pg-page stack g16" data-testid="rd-mock">
        <div className="pg-head rd-head">
          <h1 className="pg-title">{t('rd.mockTitle')}</h1>
          <p className="pg-intro small">{t('rd.mockIntro')}</p>
          <p className="small"><Link to={pg('')}>{t('rd.toPlayground')}</Link></p>
        </div>
        {!can ? (
          <p className="pg-banner small" data-testid="rd-signin">{t('rd.signIn')} <Link to="/login?next=/playground/interview">{t('rd.signInLink')}</Link></p>
        ) : (
          <MockSetup ready={ready} list={list} pick={pick} onPick={setPick} minutes={minutes} onMinutes={setMinutes} busy={busy}
            onStart={start} msg={msg} t={t} practice={<p className="small"><Link to={pg('')} data-testid="rd-practice">{t('rd.soonLink')}</Link></p>} />
        )}
        {can && (
          <section className="stack g8" aria-label={t('rd.myRounds')}>
            <h2 className="pg-pane-title">{t('rd.myRounds')}</h2>
            <RoundList rounds={rounds} t={t} />
          </section>
        )}
      </PgMain>
    </>
  );
}
