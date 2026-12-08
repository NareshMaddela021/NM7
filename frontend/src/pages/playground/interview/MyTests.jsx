// Code playground STEP D: /playground/tests, "My coding tests": tests companies sent me from Hire now, and my
// college's practice sets and drive-day coding rounds. Start opens the timed round (/playground/round/:id); the timer
// starts then (a drive-day round only inside its window, and it ends when the window closes). For a company test I
// choose whether that company may see my final code and the replay of my typing; it always sees my score. The choice
// is off until I turn it on, and I can turn it off any time. Strings: src/i18n/rounds.json.
import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { translate, useLang } from '../../../lib/i18n';
import { LIVE, useAuth } from '../../../lib/auth';
import { http } from '../../../services/http';
import RD from '../../../i18n/rounds.json';
import '../../../styles/playground.css';
import '../../../styles/rounds.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

const enc = encodeURIComponent;
const when = (ms, lang) => (ms ? new Date(ms).toLocaleString(lang === 'en' ? 'en-IN' : `${lang}-IN`, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '');

export function TestRow({ x, t, lang, onStart, onShare }) {
  const pg = usePgPath();
  const started = !!x.roundId;
  return (
    <li className="pg-pane stack g8" data-testid="rd-test">
      <strong>{x.title}</strong>
      <span className="small muted">{t('rd.from', { by: x.by })} · {x.problem} · {t('rd.nMinutes', { n: x.minutes })}{x.kind === 'drive' ? ` · ${t('rd.window', { opens: when(x.opensAt, lang), closes: when(x.closesAt, lang) })}` : ''}</span>
      <span className="small">{t(`rd.kind.${x.kind}`)} · {x.state === 'not_started' ? t('rd.notStarted') : t(`rd.status.${x.state}`)}</span>
      {x.kind === 'company' && started && (
        <label className="small row g8 rd-share">
          <input type="checkbox" checked={!!x.share?.on} onChange={(e) => onShare(x, e.target.checked)} data-testid="rd-share" />
          <span>{t('rd.share', { company: x.by })}</span>
        </label>
      )}
      <div className="row g8">
        {started
          ? <Link className="btn btn-outline" to={pg(`/round/${x.roundId}`)}>{t('rd.open')}</Link>
          : <button type="button" className="btn btn-signal" onClick={() => onStart(x)} data-testid="rd-start-test">{t('rd.startTest')}</button>}
      </div>
    </li>
  );
}

export default function MyTests() {
  const pg = usePgPath();
  const [t0, lang] = useLang();
  const t = useCallback((k, v) => translate(lang, k, v, RD), [lang]);
  const { user } = useAuth();
  const navigate = useNavigate();
  const [d, setD] = useState(null);
  const [msg, setMsg] = useState('');
  const can = LIVE && !!user;
  const load = useCallback(() => http('/api/me/playground/tests').then(setD, (e) => setMsg(e.message)), []);
  useEffect(() => { if (can) load(); }, [can, load]);

  const start = async (x) => {
    if (!window.confirm(t('rd.startConfirm', { n: x.minutes }))) return;
    setMsg('');
    const url = x.kind === 'company' ? `/api/me/playground/tests/${enc(x.id)}/start` : `/api/me/playground/sets/${enc(x.id)}/start`;
    try { const r = await http(url, { method: 'POST' }); navigate(pg(`/round/${r.id}`)); } catch (e) { setMsg(e.message); }
  };
  const share = async (x, on) => {
    try { await http(`/api/me/playground/tests/${enc(x.id)}/share`, { method: 'PUT', body: { on } }); setMsg(on ? t('rd.shareOn') : t('rd.shareOff')); load(); } catch (e) { setMsg(e.message); }
  };
  const all = d ? [...d.company, ...d.college] : null;
  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain className="pg-page stack g16" data-testid="rd-tests">
        <div className="pg-head">
          <h1 className="pg-title">{t('rd.testsTitle')}</h1>
          <p className="pg-intro small">{t('rd.testsIntro')}</p>
          <p className="small"><Link to={pg('/interview')}>{t('rd.mockTitle')}</Link></p>
        </div>
        {!can && <p className="pg-banner small">{t('rd.signInTests')} <Link to="/login?next=/playground/tests">{t('rd.signInLink')}</Link></p>}
        {msg && <p className="small" role="status">{msg}</p>}
        {all && !all.length && <p className="small muted">{t('rd.noTests')}</p>}
        {all?.length > 0 && <ul className="rd-list stack g8">{all.map((x) => <TestRow key={`${x.kind}-${x.id}`} x={x} t={t} lang={lang} onStart={start} onShare={share} />)}</ul>}
      </PgMain>
    </>
  );
}
