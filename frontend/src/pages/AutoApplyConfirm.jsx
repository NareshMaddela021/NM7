// /auto-apply/confirm#t=…: the one-tap Approve / Skip link from an Auto Apply email (later WhatsApp). The token is in
// the address fragment, so it never reaches server logs. Opening the page only READS (mail scanners open links): it
// shows the job and what will be sent, and nothing changes until the person taps Confirm (a POST). Signed out works
// too, for this one action only; no sign-in is made. Expired / used links get a plain message and a Jobs ready link.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Header from '../components/Header';
import APPROVE from '../i18n/approve.json';
import { translate, useLang } from '../lib/i18n';
import { http } from '../services/http';

export const tokenOf = (hash) => (/(?:^#|&)t=([A-Za-z0-9._-]{20,600})/.exec(hash || '') || [])[1] || '';
/** t for this page's strings (src/i18n/approve.json, all three languages, in this page's own chunk). */
export const taFor = (lang) => (key, vars) => translate(lang, key, vars, APPROVE);
export const JOBS_READY = '/me/auto-apply/v2?tab=ready';
const API = '/api/public/auto-apply/link';
const DONE = { applied: 'aa.link.done.applied', sent: 'aa.link.done.applied', queued: 'aa.link.done.queued', skipped: 'aa.link.done.skipped' };
const STOP = { expired: 'aa.link.expired', used: 'aa.link.used', invalid: 'aa.link.invalid', done: 'aa.link.already', wrong_user: 'aa.link.wrongUser' };

/** The status a confirm error means (link_used -> used), or '' for any other error (shown as its message). */
export const stopOf = (e) => { const s = String(e?.code || '').replace(/^link_/, ''); return STOP[s] ? s : ''; };

/** The page, drawn from what the server said. v: the view (null while loading); st: { busy, done, error, stop }. */
export function ConfirmView({ t, token, v, st, onConfirm }) {
  const stop = !token ? 'invalid' : st.stop || (v && v.status !== 'ok' ? v.status : '');
  const action = v?.action === 'skip' ? 'skip' : 'approve';
  const jobsReady = <Link to={JOBS_READY} className="btn btn-ghost" style={{ alignSelf: 'flex-start' }} data-testid="aa-link-ready">{t('aa.link.jobsReady')}</Link>;
  if (st.done) {
    return (<><h1 className="display h2">{t('aa.link.doneTitle')}</h1><p data-testid="aa-link-done">{t(DONE[st.done] || 'aa.link.done.other')}</p>{jobsReady}</>);
  }
  if (stop) {
    return (<><h1 className="display h2">{t('aa.link.stopTitle')}</h1><p data-testid="aa-link-stop">{t(STOP[stop] || STOP.invalid)}</p>{jobsReady}</>);
  }
  if (!v) return <p className="muted">{t('aa.link.loading')}</p>;
  return (
    <>
      <h1 className="display h2">{t(`aa.link.title.${action}`)}</h1>
      <p><strong data-testid="aa-link-job">{t('aa.link.job', { title: v.job?.title || '', company: v.job?.company || '' })}</strong></p>
      <p className="muted">{t(action === 'skip' ? 'aa.link.askSkip' : 'aa.link.askApprove')}</p>
      {action === 'approve' && (
        <section className="stack g8" aria-labelledby="aa-link-what">
          <h2 id="aa-link-what" className="h4">{t('aa.link.what')}</h2>
          {v.resumeName && <p>{t('aa.link.resume', { name: v.resumeName })}</p>}
          {v.coverNote?.length > 0 && (<><h3 className="h5">{t('aa.link.cover')}</h3>{v.coverNote.map((line, i) => <p key={i} className="muted">{line}</p>)}</>)}
          {v.answers?.length > 0 && (
            <><h3 className="h5">{t('aa.link.answers')}</h3>
              <ul>{v.answers.map((a, i) => <li key={i}><strong>{a.question}</strong> {a.answer}</li>)}</ul></>
          )}
        </section>
      )}
      <p className="muted small">{t('aa.link.once')}</p>
      {st.error && <p role="alert" className="error">{st.error}</p>}
      <button type="button" className="btn btn-ink" style={{ alignSelf: 'flex-start' }} disabled={st.busy} onClick={onConfirm} data-testid="aa-link-confirm">{t(`aa.link.confirm.${action}`)}</button>
      {jobsReady}
    </>
  );
}

export default function AutoApplyConfirm() {
  const [, lang] = useLang();
  const t = taFor(lang);
  const [token] = useState(() => tokenOf(typeof window !== 'undefined' ? window.location.hash : ''));
  const [v, setV] = useState(null);
  const [st, setSt] = useState({});
  useEffect(() => {
    if (!token) return undefined;
    let live = true;
    http(`${API}/view`, { method: 'POST', body: { token } })
      .then((r) => { if (live) setV(r); })
      .catch((e) => { if (live) setSt({ stop: stopOf(e) || 'invalid' }); });
    return () => { live = false; };
  }, [token]);
  const confirm = async () => {
    setSt({ busy: true });
    try {
      const r = await http(`${API}/confirm`, { method: 'POST', body: { token } });
      setSt({ done: r.state || 'other' });
    } catch (e) {
      const stop = stopOf(e);
      setSt(stop ? { stop } : { error: e.message });
    }
  };
  return (
    <>
      <Header />
      <main id="main" className="container stack g16" style={{ maxWidth: 560, padding: '48px 16px' }}>
        <ConfirmView t={t} token={token} v={v} st={st} onConfirm={confirm} />
      </main>
    </>
  );
}
