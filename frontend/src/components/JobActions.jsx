// View · Apply · Save on every job card (the job board, saved jobs, the home page's live jobs, company pages, Jobs for
// you). One row on a phone. Apply works exactly like the Apply on the job's own page:
//   - signed out: a small dialog to create a free account or sign in; both come back to /jobs/<slug>?apply=1 and the
//     job page carries on applying (the return path keeps the "apply" wish through sign-up and sign-in)
//   - a job on the company's own site: the site opens in a new tab and the job is saved as "Opened" in My applications
//     (opening a page isn't applying). Back on this tab: "Did you apply to <job>?" (useOpenedAsk below); only "Yes, I
//     applied" makes it Applied (outside Nm7). "Not yet" keeps it Opened; My applications asks again on the card
//   - a job on Nm7 (or by email): the job page's own apply step opens in a dialog (the "Send?" step, the company's
//     questions and the consent box, or the email draft) — loaded only when it is needed
//   - applied: "Applied" with a tick (disabled), here and on the job page, also after a reload (GET /api/me/applied-jobs)
//   - a job on the company's own site also gets "Make an apply kit for this job" (ApplyKit.jsx), below the row
//   - signed in: "Add to Auto Apply" hands the job to the person's Auto Apply queue (AutoAddButton below)
// The words are here (English, Telugu, Hindi) so the strings bundle on every page stays small.
import { lazy, Suspense, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Dialog } from './ui';
import ApplyKit from './ApplyKit';
import { IcCheck, IcExternal, IcRefresh, IcStar } from './icons';
import { useAuth } from '../lib/auth';
import { useLang } from '../lib/i18n';
import { useSiteFlags } from '../lib/siteFlags';
import { applyToJob, loadApplied, loadSaved, markApplied, toggleSaved, useApplied, useSaved } from '../lib/jobBoard';
import { http } from '../services/http';
import { jobTitle } from '../lib/jobTitle';

const ApplyDialog = lazy(() => import('../pages/jobs/ApplyFlow'));

const WORDS = {
  en: {
    view: 'View', apply: 'Apply', applied: 'Applied', save: 'Save', saved: 'Saved', saveError: 'Not saved. Please try again.',
    askTitle: 'Create a free account to apply', askText: 'It takes a minute. You come straight back to this job and your application goes on from there.',
    create: 'Create free account', signin: 'Sign in', notNow: 'Not now', direct: 'Or go to the company’s site without an account',
    finish: 'You’re signed in. Tap “Apply” to open the company’s site and finish.', loading: 'Loading…', error: 'This job could not be loaded. Please try again.',
    close: 'Close', track: 'See it in My applications',
    didApply: 'Did you apply to {title}?', didApplyText: 'The company’s site opened in a new tab. Tell us if you sent the application, so My applications stays right.',
    yesApplied: 'Yes, I applied', notYet: 'Not yet',
  },
  te: {
    view: 'చూడండి', apply: 'అప్లై', applied: 'అప్లై చేశారు', save: 'సేవ్', saved: 'సేవ్ అయింది', saveError: 'సేవ్ కాలేదు. మళ్లీ ప్రయత్నించండి.',
    askTitle: 'అప్లై చేయడానికి ఉచిత ఖాతా తెరవండి', askText: 'ఒక్క నిమిషం చాలు. మీరు నేరుగా ఈ ఉద్యోగానికి తిరిగి వస్తారు, అక్కడి నుంచే అప్లై కొనసాగుతుంది.',
    create: 'ఉచిత ఖాతా తెరవండి', signin: 'సైన్ ఇన్', notNow: 'ఇప్పుడు కాదు', direct: 'లేదా ఖాతా లేకుండా కంపెనీ సైట్‌కు వెళ్లండి',
    finish: 'మీరు సైన్ ఇన్ అయ్యారు. కంపెనీ సైట్ తెరిచి పూర్తి చేయడానికి “అప్లై” నొక్కండి.', loading: 'లోడ్ అవుతోంది…', error: 'ఈ ఉద్యోగం లోడ్ కాలేదు. మళ్లీ ప్రయత్నించండి.',
    close: 'మూసివేయండి', track: 'నా అప్లికేషన్లలో చూడండి',
    didApply: '{title} కు అప్లై చేశారా?', didApplyText: 'కంపెనీ సైట్ కొత్త ట్యాబ్‌లో తెరుచుకుంది. మీరు అప్లికేషన్ పంపారో లేదో చెప్పండి, అప్పుడు నా అప్లికేషన్లు సరిగ్గా ఉంటాయి.',
    yesApplied: 'అవును, అప్లై చేశాను', notYet: 'ఇంకా లేదు',
  },
  hi: {
    view: 'देखें', apply: 'आवेदन करें', applied: 'आवेदन किया', save: 'सेव करें', saved: 'सेव किया', saveError: 'सेव नहीं हुआ। फिर से कोशिश करें।',
    askTitle: 'आवेदन के लिए मुफ़्त खाता बनाएं', askText: 'बस एक मिनट लगेगा। आप सीधे इसी नौकरी पर लौटेंगे और आवेदन वहीं से आगे बढ़ेगा।',
    create: 'मुफ़्त खाता बनाएं', signin: 'साइन इन', notNow: 'अभी नहीं', direct: 'या बिना खाते के कंपनी की साइट पर जाएं',
    finish: 'आप साइन इन हैं। कंपनी की साइट खोलकर पूरा करने के लिए “आवेदन करें” दबाएं।', loading: 'लोड हो रहा है…', error: 'यह नौकरी लोड नहीं हुई। फिर से कोशिश करें।',
    close: 'बंद करें', track: 'मेरे आवेदनों में देखें',
    didApply: 'क्या आपने {title} के लिए आवेदन किया?', didApplyText: 'कंपनी की साइट नए टैब में खुली। बताएं कि आपने आवेदन भेजा या नहीं, ताकि मेरे आवेदन सही रहें।',
    yesApplied: 'हां, आवेदन किया', notYet: 'अभी नहीं',
  },
};

/** The words in the page's language. */
export function useWords() {
  const [, lang] = useLang();
  return WORDS[lang] || WORDS.en;
}

/** /jobs/<slug>?apply=1: where sign-up and sign-in send the person back to, to carry on applying. */
export const applyPath = (slug) => `/jobs/${slug}?apply=1`;
const isCustomer = (user) => user?.role === 'customer';
const linkJob = (job) => job.apply?.method === 'link' && !!job.apply?.url;

/** Signed out: create a free account or sign in, then back to the job to carry on applying. */
export function AuthAsk({ job, onClose, returnTo }) {
  const w = useWords();
  const next = encodeURIComponent(applyPath(job.slug));
  return (
    <Dialog title={w.askTitle} showTitle onClose={onClose} returnTo={returnTo}>
      <div className="stack g12" data-testid="apply-ask">
        <p className="small" style={{ margin: 0 }}>{w.askText}</p>
        <div className="row g8" style={{ flexWrap: 'wrap' }}>
          <Link className="btn btn-ink" to={`/signup?next=${next}`} data-testid="apply-ask-signup">{w.create}</Link>
          <Link className="btn btn-outline" to={`/login?next=${next}`} data-testid="apply-ask-login">{w.signin}</Link>
          <button type="button" className="btn btn-ghost" onClick={onClose}>{w.notNow}</button>
        </div>
        {linkJob(job) && (
          <a className="xs" href={job.apply.url} target="_blank" rel="noopener noreferrer nofollow" style={{ minHeight: 44, display: 'inline-flex', alignItems: 'center' }} data-testid="apply-ask-direct">{w.direct} <IcExternal size={14} /></a>
        )}
      </div>
    </Dialog>
  );
}

/* ---------- Opened, not applied: "Did you apply?" when the person comes back to this tab ---------- */

const DAY = 864e5;
/** The tracker key of a job-board application (the API's app_key). */
export const appKey = (jobId) => `j${String(jobId).replace(/-/g, '').slice(0, 39)}`;
/** The job's name for people (a cleaned-up display title when there is one). */
export const jobName = (job) => job.displayTitle || job.display_title || job.title;

/** "Yes, I applied": Applied (outside Nm7) from now; the follow-up week starts today. */
export async function confirmApplied(jobId) {
  const t = Date.now();
  await http(`/api/me/applications/${encodeURIComponent(appKey(jobId))}`, { method: 'PATCH', body: { status: 'applied', date: t, next: t + 7 * DAY } });
  markApplied(jobId, 'applied');
  import('../lib/customerStore').then((m) => m.reloadMe?.()).catch(() => {});
}

/** The question, in a small dialog: Yes moves it to Applied; Not yet (or Escape) keeps it Opened. */
export function OpenedAsk({ job, returnTo, onClose }) {
  const w = useWords();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const yes = async () => {
    setBusy(true); setErr('');
    try {
      await confirmApplied(job.id);
      const view = returnTo?.closest?.('.job-actions')?.querySelector('[data-testid="card-view"]');
      onClose();
      setTimeout(() => { if (returnTo && !returnTo.isConnected) view?.focus(); }, 0); // Apply became "Applied"
    } catch (e) { setErr(e.message); setBusy(false); }
  };
  return (
    <Dialog title={w.didApply.replace('{title}', jobName(job))} showTitle onClose={onClose} returnTo={returnTo}>
      <div className="stack g12" data-testid="opened-ask">
        <p className="small" style={{ margin: 0 }}>{w.didApplyText}</p>
        <div className="row g8" style={{ flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-ink" disabled={busy} onClick={yes} data-testid="opened-yes">{w.yesApplied}</button>
          <button type="button" className="btn btn-outline" disabled={busy} onClick={onClose} data-testid="opened-not-yet">{w.notYet}</button>
        </div>
        {err && <p role="alert" className="xs" style={{ color: 'var(--danger)', margin: 0 }}>{err}</p>}
      </div>
    </Dialog>
  );
}

/** After Apply opened the company's site: arm(applyLink) waits until the person leaves this tab and comes back
 *  (visibilitychange, or blur then focus), then shows the question once. -> [arm, prompt] */
export function useOpenedAsk(job) {
  const [armed, setArmed] = useState(null); // the Apply link (focus goes back to it)
  const [ask, setAsk] = useState(null);
  useEffect(() => {
    if (!armed) return undefined;
    let away = document.visibilityState === 'hidden';
    const leave = () => { away = true; };
    const back = () => { if (away && document.visibilityState !== 'hidden') { setAsk(armed); setArmed(null); } };
    const vis = () => (document.visibilityState === 'hidden' ? leave() : back());
    document.addEventListener('visibilitychange', vis);
    window.addEventListener('blur', leave);
    window.addEventListener('focus', back);
    return () => { document.removeEventListener('visibilitychange', vis); window.removeEventListener('blur', leave); window.removeEventListener('focus', back); };
  }, [armed]);
  const prompt = ask && <OpenedAsk job={job} returnTo={ask} onClose={() => setAsk(null)} />;
  return [(el) => setArmed(() => el), prompt];
}

/** Save / Saved (signed out: sign in first, then back here). */
export function SaveButton({ job, testid }) {
  const [t] = useLang();
  const { user } = useAuth();
  const saved = useSaved();
  const nav = useNavigate();
  const { pathname, search } = useLocation();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const on = saved.has(job.id);
  const click = async () => {
    if (!user) { nav(`/login?next=${encodeURIComponent(pathname + search)}`); return; }
    setBusy(true); setErr('');
    try { await toggleSaved(job.id); } catch { setErr(t('jobs.save.error')); } finally { setBusy(false); }
  };
  return (
    <>
      <button type="button" className="btn btn-outline" aria-pressed={on} disabled={busy} onClick={click} aria-label={`${on ? t('jobs.saved') : t('jobs.save')}: ${jobTitle(job)}`} data-testid={testid}>
        <IcStar size={16} fill={on ? 'currentColor' : 'none'} /> {on ? t('jobs.saved') : t('jobs.save')}
      </button>
      {err && <span role="alert" className="xs" style={{ color: 'var(--danger)' }}>{err}</span>}
    </>
  );
}

/** "Applied" with a tick (disabled) once this person applied to the job. */
export function AppliedButton({ testid = 'card-applied' }) {
  const w = useWords();
  return <button type="button" className="btn btn-outline job-applied" disabled data-testid={testid}><IcCheck size={16} />{w.applied}</button>;
}

/** Apply on a card: the same as the job page's Apply (see the top of this file). */
export function ApplyAction({ job, desc }) {
  const w = useWords();
  const { user } = useAuth();
  const applied = useApplied();
  const [ask, setAsk] = useState(null); // the button that opened the dialog (focus goes back to it)
  const [flow, setFlow] = useState(null);
  const [err, setErr] = useState('');
  const [arm, prompt] = useOpenedAsk(job);
  // the apply steps stay open after sending (they say "Applied" and where to see it), while the card already says so
  const closeFlow = () => {
    const view = flow?.closest('.job-actions')?.querySelector('[data-testid="card-view"]');
    setFlow(null);
    setTimeout(() => { if (flow && !flow.isConnected) view?.focus(); }, 0); // Apply became "Applied": focus View
  };
  const steps = flow && (
    <Suspense fallback={null}>
      <ApplyDialog slug={job.slug} title={jobTitle(job)} onClose={closeFlow} returnTo={flow} />
    </Suspense>
  );
  // only opened the company's site: Apply stays (it can be opened again), never "Applied"
  if (isCustomer(user) && applied.has(job.id) && applied.status(job.id) !== 'opened') return <><AppliedButton />{steps}{prompt}</>;
  if (!isCustomer(user)) {
    return (
      <>
        <button type="button" className="btn btn-ink" aria-describedby={desc} onClick={(e) => setAsk(e.currentTarget)} data-testid="card-apply">{w.apply}</button>
        {ask && <AuthAsk job={job} onClose={() => setAsk(null)} returnTo={ask} />}
      </>
    );
  }
  if (linkJob(job)) {
    // the company's site opens straight away (no pop-up blocker); it is saved alongside as Opened, like the job page,
    // and back on this tab the person is asked whether they applied
    const record = (e) => {
      setErr('');
      arm(e.currentTarget);
      applyToJob(job.id).then((r) => {
        markApplied(job.id, r.application?.status);
        import('../lib/customerStore').then((m) => m.reloadMe?.()).catch(() => {});
      }, (x) => { arm(null); setErr(x.message); });
    };
    return (
      <>
        <a className="btn btn-ink" href={job.apply.url} target="_blank" rel="noopener noreferrer nofollow" aria-describedby={desc} onClick={record} data-testid="card-apply">{w.apply} <IcExternal size={14} /></a>
        {err && <span role="alert" className="xs" style={{ color: 'var(--danger)', flexBasis: '100%' }}>{err}</span>}
        {prompt}
      </>
    );
  }
  return (
    <>
      <button type="button" className="btn btn-ink" aria-describedby={desc} onClick={(e) => setFlow(e.currentTarget)} data-testid="card-apply">{w.apply}</button>
      {steps}
    </>
  );
}

/* ---------- PR J: Add to Auto Apply ---------- */

/** The Auto Apply lists changed (pages/me/AutoSummaryCard.jsx AA_CHANGED, written out here so the job board doesn't
 * load the dashboard's styles): the dashboard's Auto Apply numbers reload. */
export const AA_CHANGED_EVENT = 'nm7-auto-apply-changed';
/** What the toast-like line says after "Add to Auto Apply", by where the job went in the queue. */
export const ADDED_SAY = { waiting_approval: 'aa.add.waiting', applied: 'aa.add.sent', sent: 'aa.add.sent', needs_answer: 'aa.add.needs', ready: 'aa.add.ready', queued: 'aa.add.queued', form_queued: 'aa.add.queued' };

/** "Add to Auto Apply" on a job card (signed-in job seekers and students): hands this one job to the existing Auto
 * Apply queue (POST /api/me/auto-apply/v2/add/<id>). Where it goes is the person's own approval mode: Approve (the
 * default) puts it in their Approve list, nothing is sent until they approve; weekly digest likewise; full auto sends
 * it. A job on a company's own site only waits in Jobs ready for their own tap. Auto Apply off or paused: it says so,
 * with a link to turn it on. Nothing here signs in anywhere, fills a form or ticks a box. */
export function AutoAddButton({ job }) {
  const [t] = useLang();
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(''); // the state the job went to
  const [err, setErr] = useState(null); // { text, turnOn }
  const add = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await http(`/api/me/auto-apply/v2/add/${encodeURIComponent(job.id)}`, { method: 'POST' });
      setDone(r.state || 'waiting_approval');
      try { window.dispatchEvent(new Event(AA_CHANGED_EVENT)); } catch { /* no window */ }
    } catch (e) {
      if (e?.code === 'already') setDone('already');
      else if (e?.status === 404 && e?.code === 'not_found' && /^not found\.?$/i.test(e?.message || '')) setErr({ text: t('aa.add.notOpen') });
      else setErr({ text: e?.message || t('aa.why.other'), turnOn: ['not_set_up', 'paused', 'gate'].includes(e?.code) });
    } finally { setBusy(false); }
  };
  if (done) {
    return (
      <>
        <button type="button" className="btn btn-outline" disabled data-testid="card-auto-in"><IcCheck size={16} />{t('aa.add.in')}</button>
        {done !== 'already' && <span role="status" className="xs" style={{ flexBasis: '100%' }} data-testid="card-auto-said">{t(ADDED_SAY[done] || 'aa.add.queued')}</span>}
      </>
    );
  }
  return (
    <>
      <button type="button" className="btn btn-outline" disabled={busy} onClick={add} aria-label={`${t('aa.add.button')}: ${jobTitle(job)}`} data-testid="card-auto-add"><IcRefresh size={16} />{t('aa.add.button')}</button>
      {err && (
        <span role="alert" className="xs" style={{ flexBasis: '100%', color: 'var(--danger)' }} data-testid="card-auto-err">
          {err.text}{err.turnOn && <> <Link to="/me/auto-apply/v2" data-testid="card-auto-turn-on">{t('aa.add.turnOn')}</Link></>}
        </span>
      )}
    </>
  );
}

/** View · Apply · Save. Closed jobs: View only. */
/** titleId: the card's title element, which describes View and Apply to screen readers ("View, QA Trainee"). */
/** auto: "Add to Auto Apply" for signed-in job seekers and students (not after they applied, not on demo jobs, not
 * while Admin's Auto Apply switch is off). */
export default function JobActions({ job, save = true, titleId, auto = true }) {
  const w = useWords();
  const { user } = useAuth();
  const applied = useApplied();
  const autoOn = useSiteFlags().autoApply;
  const desc = titleId;
  useEffect(() => { if (isCustomer(user)) { loadApplied(user.id); loadSaved(); } }, [user]);
  const open = job.status == null || job.status === 'active';
  const sent = applied.has(job.id) && applied.status(job.id) !== 'opened';
  return (
    <div className="job-actions" data-testid="job-actions">
      <Link className="btn btn-outline" to={`/jobs/${job.slug}`} aria-describedby={desc} data-testid="card-view">{w.view}</Link>
      {open && <ApplyAction job={job} desc={desc} />}
      {open && save && <SaveButton job={job} testid="card-save" />}
      {open && auto && autoOn && isCustomer(user) && !job.demo && !sent && <AutoAddButton job={job} />}
      {open && <ApplyKit job={job} />}
    </div>
  );
}
