// "Ready to join" (Phase 5, H1): the candidate says they can start a job now — when, where, the salary they expect,
// their notice period and the kinds of job — and agrees that companies hiring now may see their profile and invite
// them. It lasts 7 days (Admin can change it); one tap on "Still ready" starts the days again. Pause keeps
// everything. Phone and email are never shown to a company until the candidate accepts an invite. Invites from
// companies (H2) show at the top: Accept, or Not interested with a reason.
import { useVettingOn } from '../../lib/vettingAccess';
import { Suspense, lazy, useEffect, useState } from 'react';
import { trustOn, useTrustOn } from '../../lib/trustAccess';
import { useToast } from '../../components/ui';
import { API_BASE, http } from '../../services/http';
import { MeHead } from './MeLayout';
import { Bar, Empty, FieldGroup, MeCard, Skel, StickyBar, useHashScroll } from './kit';
import '../../styles/me-jobs.css';
import { fmtDay } from '../../lib/format';
import { IcBolt, IcCheck, IcCheckCircle, IcClock, IcLock, IcMail, IcMinus, IcPause, IcStar } from '../../components/icons';

const FaceCheck = lazy(() => import('./trust/FaceCheck')); // Vetting Trust T3: the joining-day "same person" check
const HireSafety = lazy(() => import('./trust/HireSafety')); // Vetting Trust T4: employer badge, Never pay, Report fraud
const ReliabilityCard = lazy(() => import('./trust/ReliabilityCard')); // Vetting Trust T15: the reliability record

const TYPES = [['full_time', 'Full-time'], ['internship', 'Internship'], ['part_time', 'Part-time'], ['contract', 'Contract']];
const day = (ms) => new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
const toForm = (s) => ({
  joinDate: s.joinDate || '', cities: (s.cities || []).join(', '), remote: !!s.remote,
  returner: !!s.returner, hideFrom: (s.hideFrom || []).join(', '),
  amount: s.salary ? String(s.salary.amount) : '', unit: s.salary?.unit || 'month', noticeDays: String(s.noticeDays || 0),
  jobTypes: s.jobTypes || [], consent: !!s.consent,
});

/** One line for the card and the page: visible until …, paused, needs a tap, or off. */
export function hireLine(s) {
  if (!s?.on) return 'Off: companies hiring now don’t see you.';
  if (s.paused) return 'Paused: companies hiring now don’t see you until you resume.';
  if (s.stale) return 'Not visible any more: tap Still ready to show companies you can join.';
  if (s.due) return `Visible to companies hiring now until ${day(s.expiresAt)}. Tap Still ready to keep it.`;
  return `Visible to companies hiring now until ${day(s.expiresAt)}.`;
}

/** Phase 6 S4: what fresher jobs in the person's role pay, from Nm7's own jobs (only with enough of them). */
function PayHint({ cities }) {
  const city = (cities || '').split(',')[0].trim();
  const [h, setH] = useState(null);
  useEffect(() => {
    const id = setTimeout(() => { http(`/api/me/salary-hint${city ? `?city=${encodeURIComponent(city)}` : ''}`).then(setH, () => setH(null)); }, 400);
    return () => clearTimeout(id);
  }, [city]);
  if (!h?.role) return null;
  const r = h.range;
  return (
    <span className="xs muted" data-testid="hj-pay">
      {r ? `Most fresher jobs for ${h.role.title} ${r.city ? `in ${r.city}` : 'across India'} on Nm7 pay ₹${r.min.toLocaleString('en-IN')}–₹${r.max.toLocaleString('en-IN')} a month (based on ${r.jobs} jobs in the last ${r.days} days).` : `Salary guide for ${h.role.title}: not enough data yet.`}
    </span>
  );
}

export default function MeHire() {
  const vet = useVettingOn(); // Vetting V2 wording only for people who get it (Admin -> Skill checks -> Launch)
  const toast = useToast();
  const [s, setS] = useState(null);
  const [f, setF] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const load = (x) => { setS(x); setF(toForm(x)); };
  useEffect(() => { http('/api/me/hire').then(load, (e) => setErr(e.message)); }, []);
  useHashScroll(!!s); // the setup step "Add your job preferences" opens at #hire-prefs (Batch C item 21)
  const run = async (fn, said) => { setBusy(true); setErr(''); try { const x = await fn(); setS(x); if (said) toast(said); return x; } catch (e) { setErr(e.message); } finally { setBusy(false); } };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });
  // Batch C item 14: "Save" keeps the details without showing you to companies; "Turn on" is its own button
  const save = (on, said) => run(async () => {
    const body = {
      on, consent: f.consent, joinDate: f.joinDate, cities: f.cities.split(',').map((x) => x.trim()).filter(Boolean), remote: f.remote,
      returner: f.returner, hideFrom: f.hideFrom.split(',').map((x) => x.trim()).filter(Boolean),
      salary: f.amount ? { amount: Number(f.amount), unit: f.unit } : null, noticeDays: Number(f.noticeDays || 0), jobTypes: f.jobTypes,
    };
    const x = await http('/api/me/hire', { method: 'PUT', body });
    setF(toForm(x));
    return x;
  }, said || (on ? 'Saved: you are ready to join' : 'Turned off'));
  if (!s) return err ? <p className="error" role="alert">{err}</p> : <Skel cards={2} label="Loading" />;
  if (!s.siteOn && !s.on) return <><MeHead title="Ready to join" /><Empty shape="handshake" title="Hiring now is switched off" action={<a href="/me/find-jobs" className="btn btn-signal">Find a job</a>}>Hiring now is switched off for the moment.</Empty></>;
  const tone = s.available ? 'b-success' : s.on ? 'b-warning' : 'b-neutral';
  const ring = s.available ? '' : s.on ? 'warn' : 'off';
  const ready = [
    ['When you can start', !!f.joinDate],
    ['Cities or remote', !!f.cities.trim() || f.remote],
    ['Salary you expect', !!f.amount],
    ['Types of job chosen', f.jobTypes.length > 0],
    ['Companies may see your profile', f.consent],
  ];
  return (
    <>
      <MeHead title="Ready to join" sub="Tell companies hiring now that you can start, and they can invite you to an interview." />
      <section className="mcard mcard-accent" aria-labelledby="hire-status-h" data-testid="hire-status">
        <div className="mhire-status">
          <span className={`mhire-badge ${ring}`} aria-hidden="true">{s.available ? <IcCheck size={22} /> : s.on ? (s.paused ? <IcPause size={22} /> : '!') : <IcMinus size={22} />}</span>
          <div className="stack g8" style={{ minWidth: 0 }}>
            <div className="mrow"><h2 id="hire-status-h" className="mcard-title">Status</h2><span className={`badge ${tone}`} data-testid="hire-badge">{s.available ? 'Visible' : s.on ? (s.paused ? 'Paused' : 'Not visible') : 'Off'}</span></div>
            <p className="mhire-line" data-testid="hire-line">{hireLine(s)}</p>
            {s.on && (
              <div className="row g8" style={{ flexWrap: 'wrap' }}>
                {!s.paused && <button type="button" className="btn btn-signal" disabled={busy} onClick={() => run(() => http('/api/me/hire/confirm', { method: 'POST' }), 'Thanks: visible for another week')} data-testid="hire-still">Still ready</button>}
                <button type="button" className="btn btn-outline" disabled={busy} onClick={() => run(() => http('/api/me/hire/pause', { method: 'POST', body: { paused: !s.paused } }), s.paused ? 'Resumed' : 'Paused')} data-testid="hire-pause">{s.paused ? 'Resume' : 'Pause'}</button>
              </div>
            )}
          </div>
        </div>
        <div className="mgrid" style={{ gap: 12 }}>
          <p className="xs muted" style={{ margin: 0 }}><IcLock size={14} /> Your phone number and email are never shown to a company until you accept its invite.</p>
          {vet
            ? <p className="small" style={{ margin: 0 }}>Stand out: <a href="/me/skill-checks" data-testid="hire-skill-link">get a skill verified</a> (a 15-minute test and a short practical task). Companies hiring now see the badge.</p>
            : <p className="small" style={{ margin: 0 }}>Stand out: take a 10-minute <a href="/me/skill-checks" data-testid="hire-skill-link">skill check</a> and choose to show the score.</p>}
        </div>
      </section>
      <Offers />
      <Invites />
      <Slots />
      <TrustReliability />
      <div className="mgrid-2">
        <form className="mcard" onSubmit={(e) => { e.preventDefault(); save(true); }} aria-label="Ready to join details" data-testid="hire-form">
          <h2 id="hire-prefs" className="mcard-title" tabIndex={-1}>Your job preferences</h2>
          <FieldGroup title="When you can start">
            <div className="field"><label className="label" htmlFor="hj-date">Earliest join date</label><input id="hj-date" type="date" className="input" value={f.joinDate} onChange={set('joinDate')} /></div>
            <div className="field"><label className="label" htmlFor="hj-notice">Notice period (days)</label><input id="hj-notice" className="input" inputMode="numeric" value={f.noticeDays} onChange={(e) => setF({ ...f, noticeDays: e.target.value.replace(/\D/g, '').slice(0, 3) })} /></div>
          </FieldGroup>
          <FieldGroup title="Where and what">
            <div className="field full"><label className="label" htmlFor="hj-cities">Cities you can work in (comma between)</label><input id="hj-cities" className="input" placeholder="Hyderabad, Pune" value={f.cities} onChange={set('cities')} /></div>
            <label className="mjobs-toggle full"><input type="checkbox" value="remote" checked={f.remote} onChange={set('remote')} /> Remote is fine</label>
            <fieldset className="stack g8 full" style={{ border: 0, padding: 0, margin: 0 }}>
              <legend className="label">Kinds of job</legend>
              <div className="maa-checks">
                {TYPES.map(([k, l]) => <label key={k}><input type="checkbox" value={k} checked={f.jobTypes.includes(k)} onChange={(e) => setF({ ...f, jobTypes: e.target.checked ? [...f.jobTypes, k] : f.jobTypes.filter((x) => x !== k) })} /> {l}</label>)}
              </div>
            </fieldset>
          </FieldGroup>
          <FieldGroup title="Pay" help="What you expect. Companies see it before they invite you.">
            <div className="field"><label className="label" htmlFor="hj-sal">Expected salary</label><input id="hj-sal" className="input" inputMode="decimal" placeholder={f.unit === 'lpa' ? '3.5' : '25000'} value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value.replace(/[^\d.]/g, '').slice(0, 9) })} /></div>
            <div className="field"><label className="label" htmlFor="hj-unit">Per</label><select id="hj-unit" className="input" value={f.unit} onChange={set('unit')}><option value="month">₹ a month</option><option value="lpa">Lakhs a year (LPA)</option></select></div>
            <span className="full"><PayHint cities={f.cities} /></span>
          </FieldGroup>
          <FieldGroup title="Privacy">
            <label className="mjobs-toggle full"><input type="checkbox" checked={f.returner} onChange={(e) => setF({ ...f, returner: e.target.checked })} data-testid="hj-returner" /> I'm returning to work after a break</label>
            <div className="field full"><label className="label" htmlFor="hj-hide">Hide me from these companies (my current employer…)</label><input id="hj-hide" className="input" maxLength={600} placeholder="Company name or website, comma between" value={f.hideFrom} onChange={(e) => setF({ ...f, hideFrom: e.target.value })} data-testid="hj-hide" /><span className="xs muted">They won't see you in Hire now or in their applicant lists.</span></div>
            <label className="maa-consent full"><input type="checkbox" value="consent" checked={f.consent} onChange={set('consent')} data-testid="hire-consent" /> <span>Companies hiring now can see my profile and invite me. (Not my phone or email: those only after I accept an invite.)</span></label>
          </FieldGroup>
          {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
          <StickyBar label="Save Ready to join">
            <button type="submit" className="btn btn-signal" disabled={busy} data-testid="hire-save">{s.on ? 'Save' : 'Turn on Ready to join'}</button>
            {!s.on && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => save(false, 'Saved. Companies don’t see you until you turn on Ready to join.')} data-testid="hire-save-only">Save</button>}
            {s.on && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => save(false)} data-testid="hire-off">Turn off</button>}
          </StickyBar>
        </form>
        <div className="mstack">
          <MeCard title="Your checklist" sub="What companies hiring now look at first." icon={<IcCheckCircle />} tone="flat">
            <ul className="mhire-check" aria-label="Your checklist">
              {ready.map(([l, ok]) => <li key={l}><span className={`ok ${ok ? '' : 'no'}`} aria-hidden="true">{ok ? <IcCheck size={14} /> : '·'}</span>{l}<span className="sr-only">{ok ? ': done' : ': not yet'}</span></li>)}
            </ul>
            <Bar label="Ready" value={ready.filter((x) => x[1]).length} max={ready.length} tone="ok" />
          </MeCard>
          <Reliability />
          {s.on && (
            <label className="mcard mcard-tight mjobs-toggle" style={{ flexDirection: 'row', flexWrap: 'nowrap' }}>
              <input type="checkbox" value="emails" checked={s.emails} onChange={(e) => run(() => http('/api/me/hire/emails', { method: 'PUT', body: { on: e.target.checked } }))} data-testid="hire-emails" />
              Email me a day before it ends, with a one-tap Still ready
            </label>
          )}
        </div>
      </div>
    </>
  );
}

const REASONS = [['salary', 'The salary is too low'], ['place', 'The place doesn’t suit me'], ['role', 'The role doesn’t suit me'], ['timing', 'I can’t join that soon'], ['joined', 'I already got a job'], ['other', 'Another reason']];
const STATE = { sent: 'Waiting for your answer', accepted: 'Accepted: the company can see your email and phone', declined: 'Not interested', expired: 'Expired' };

/** Invites from companies hiring now (H2): Accept shares the email and phone with that company; Not interested asks
 * for a reason (no pop-up: the reasons open under the invite). */
function TrustReliability() {
  const trust = useTrustOn();
  return trust ? <Suspense fallback={null}><ReliabilityCard /></Suspense> : null;
}

export function Invites() {
  const toast = useToast();
  const [list, setList] = useState(null);
  const [why, setWhy] = useState({});
  const [err, setErr] = useState('');
  const trust = useTrustOn();
  useEffect(() => { http('/api/me/hire/invites').then(setList, () => setList([])); }, []);
  if (!list || !list.length) return null;
  const answer = async (i, a, reason) => {
    setErr('');
    try {
      const x = await http(`/api/me/hire/invites/${i.id}`, { method: 'POST', body: { answer: a, reason } });
      setList(list.map((y) => (y.id === i.id ? { ...y, ...x } : y)));
      setWhy({ ...why, [i.id]: undefined });
      toast(a === 'accept' ? 'Accepted: the company will contact you' : 'Thanks, we told the company');
    } catch (e) { setErr(e.message); }
  };
  return (
    <section id="invites" className="mcard" aria-labelledby="hire-inv-h" data-testid="hire-invites">
      <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcMail /></span><span className="mcard-ht"><h2 id="hire-inv-h" className="mcard-title">Invites from companies hiring now</h2><span className="mcard-sub">Accept to share your email and phone with that company only.</span></span></header>
      {trust && <Suspense fallback={null}><HireSafety promise /></Suspense>}
      {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
      <ul className="mgrid" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
        {list.map((i) => (
          <li key={i.id} className="mhire-offer" data-testid="hire-invite">
            <span className="mjob-top"><span className="mavatar" aria-hidden="true">{(i.company || '?').slice(0, 1).toUpperCase()}</span><strong style={{ overflowWrap: 'anywhere' }}>{i.role} · {i.company}</strong></span>
            <span className="small">{[i.where, i.salary && (i.salary.min || i.salary.max) ? `₹${(i.salary.min || i.salary.max).toLocaleString('en-IN')}${i.salary.max && i.salary.min ? `–${i.salary.max.toLocaleString('en-IN')}` : ''} ${i.salary.period === 'monthly' ? 'a month' : 'a year'}` : ''].filter(Boolean).join(' · ')}</span>
            {i.note && <span className="small">“{i.note}”</span>}
            {i.jobUrl && <a href={i.jobUrl} className="small">See the job</a>}
            {i.status === 'sent' && i.live ? (
              why[i.id] ? (
                <fieldset className="mhire-why" style={{ border: 0, padding: 0, margin: 0 }}>
                  <legend className="label">Why not? The company sees only this reason.</legend>
                  {REASONS.map(([k, l]) => <button key={k} type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => answer(i, 'decline', k)} data-testid={`hire-why-${k}`}>{l}</button>)}
                  <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => setWhy({ ...why, [i.id]: false })}>Back</button>
                </fieldset>
              ) : (
                <span className="row g8" style={{ flexWrap: 'wrap' }}>
                  <button type="button" className="btn btn-signal" onClick={() => answer(i, 'accept')} data-testid="hire-accept">Accept</button>
                  <button type="button" className="btn btn-outline" onClick={() => setWhy({ ...why, [i.id]: true })} data-testid="hire-decline">Not interested</button>
                </span>
              )
            ) : <span className={`mchip ${i.status === 'accepted' ? 'mchip-ok' : 'mchip-neutral'}`} style={{ alignSelf: 'flex-start', maxWidth: '100%', whiteSpace: 'normal' }} data-testid="hire-invite-state">{i.status === 'sent' ? 'This job is closed' : STATE[i.status]}</span>}
            {i.status === 'sent' && <span className="xs muted">Accepting shares your email and phone with {i.company} only.</span>}
            {trust && <Suspense fallback={null}><HireSafety context="invite" id={i.id} companyId={i.companyId} /></Suspense>}
          </li>
        ))}
      </ul>
    </section>
  );
}

const at = (ms) => new Date(ms).toLocaleString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' });

/** Interview times (H5): for each job where I accepted an invite, the company's open times; one tap books, another
 * time moves it (with a reason), Cancel needs a reason. A calendar file comes by email and can be downloaded here. */
export function Slots() {
  const toast = useToast();
  const [list, setList] = useState(null);
  const [why, setWhy] = useState({});
  const [err, setErr] = useState('');
  const load = () => http('/api/me/hire/slots').then(setList, () => setList([]));
  useEffect(() => { load(); }, []);
  if (!list || !list.length) return null;
  const go = async (path, body, said) => {
    setErr('');
    try { await http(path, { method: 'POST', body }); toast(said); setWhy({}); await load(); } catch (e) { setErr(e.message); }
  };
  return (
    <section className="mcard" aria-labelledby="hire-slots-h" data-testid="hire-slots">
      <header className="mcard-h"><span className="mcard-ic blue" aria-hidden="true"><IcClock /></span><span className="mcard-ht"><h2 id="hire-slots-h" className="mcard-title">Pick your interview time</h2><span className="mcard-sub">Reminders come 1 day and 1 hour before. Times are India time (IST).</span></span></header>
      {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
      {list.map((j) => (
        <div key={j.jobId} className="mhire-offer" data-testid="hire-slot-job">
          <strong className="small">{j.role} · {j.company}</strong>
          {j.mine && (
            <div className="stack g4" data-testid="hire-slot-mine">
              <span className="small">Booked: <strong>{at(j.mine.at)}</strong> ({j.mine.minutes} min){j.mine.place ? ` · ${j.mine.place}` : ''}{j.mine.link ? ' · online' : ''}</span>
              {j.mine.link && <a className="small" href={j.mine.link} target="_blank" rel="noopener noreferrer">Join link</a>}
              <span className="row g8" style={{ flexWrap: 'wrap' }}>
                <a className="btn btn-ghost btn-sm" href={`${API_BASE}/api/me/hire/slots/${j.mine.id}/ics`} download="interview.ics">Calendar file</a>
                {why[j.jobId] === undefined && <button type="button" className="btn btn-outline btn-sm" onClick={() => setWhy({ [j.jobId]: '' })} data-testid="hire-slot-change">Reschedule or cancel</button>}
              </span>
            </div>
          )}
          {why[j.jobId] !== undefined && (
            <label className="field"><span className="label">Why? (the company sees this)</span><input className="input" maxLength={300} value={why[j.jobId]} onChange={(e) => setWhy({ [j.jobId]: e.target.value })} data-testid="hire-slot-reason" /></label>
          )}
          {(!j.mine || why[j.jobId] !== undefined) && (
            <div className="mhire-slots">
              {j.open.length === 0 && <span className="small muted">No open times yet. You will see them here.</span>}
              {j.open.map((s) => <button key={s.id} type="button" className="btn btn-outline btn-sm" onClick={() => go(`/api/me/hire/slots/${s.id}/book`, { reason: why[j.jobId] || '' }, j.mine ? 'Moved: both of you got the new time' : 'Booked: the calendar file is in your email')} data-testid="hire-slot-pick">{at(s.at)}</button>)}
              {j.mine && <button type="button" className="btn btn-ghost btn-sm" onClick={() => go(`/api/me/hire/slots/${j.mine.id}/cancel`, { reason: why[j.jobId] || '' }, 'Cancelled: the company was told')} data-testid="hire-slot-cancel">Cancel the interview</button>}
            </div>
          )}
        </div>
      ))}
    </section>
  );
}

const OFFER_STATE = { accepted: 'Accepted', joined: 'Joined', declined: 'Declined', dropped: 'Not joining', expired: 'Expired' };

/** Offers (H6): read the letter, accept by typing your name and ticking the box (a record of your answer, not a legal
 * e-signature) or decline; download the PDF; the joining check-in ("still joining?") and Joined. */
export function Offers() {
  const toast = useToast();
  const [list, setList] = useState(null);
  const [f, setF] = useState({});
  const [err, setErr] = useState('');
  const load = () => http('/api/me/hire/offers').then(setList, () => setList([]));
  const [face, setFace] = useState(null); // Vetting Trust T3: joining-day check state (only when Trust is on)
  const [faceFor, setFaceFor] = useState(null);
  const trust = useTrustOn(); // Vetting Trust T4
  const loadFace = () => trustOn().then((on) => (on ? http('/api/me/trust/face').then(setFace, () => setFace(null)) : null));
  useEffect(() => { load(); loadFace(); }, []);
  if (!list || !list.length) return null;
  const v = (id) => f[id] || { name: '', agree: false, reason: '', mode: '' };
  const put = (id, x) => setF({ ...f, [id]: { ...v(id), ...x } });
  const go = async (path, body, said) => {
    setErr('');
    try { await http(path, { method: 'POST', body }); toast(said); setF({}); await load(); } catch (e) { setErr(e.message); }
  };
  const today = new Date().toISOString().slice(0, 10);
  return (
    <section id="offers" className="mcard mcard-ok" aria-labelledby="hire-offers-h" data-testid="hire-offers">
      <header className="mcard-h"><span className="mcard-ic teal" aria-hidden="true"><IcStar /></span><span className="mcard-ht"><h2 id="hire-offers-h" className="mcard-title">Your offers</h2><span className="mcard-sub">Read the letter, then accept or decline. The company is told at once.</span></span></header>
      {trust && <Suspense fallback={null}><HireSafety promise /></Suspense>}
      {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
      {list.map((o) => (
        <article key={o.id} className="mhire-offer" data-testid="hire-offer">
          <div className="mhire-offer-top"><span className="mjob-top"><span className="mavatar" aria-hidden="true">{(o.company || '?').slice(0, 1).toUpperCase()}</span><strong style={{ overflowWrap: 'anywhere' }}>{o.title} · {o.company}</strong></span>{o.status !== 'sent' && <span className={`mchip ${['accepted', 'joined'].includes(o.status) ? 'mchip-ok' : 'mchip-neutral'}`} data-testid="hire-offer-state">{OFFER_STATE[o.status]}</span>}</div>
          <p className="mhire-letter" data-testid="hire-offer-letter">{o.letter}</p>
          <a className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} href={`${API_BASE}/api/me/hire/offers/${o.id}/pdf`} download="offer.pdf">Download PDF</a>
          {trust && <Suspense fallback={null}><HireSafety context="offer" id={o.id} companyId={o.companyId} /></Suspense>}
          {o.status === 'sent' && (v(o.id).mode === 'decline' ? (
            <div className="stack g8">
              <label className="field"><span className="label">Why not? (optional, the company sees it)</span><input className="input" maxLength={300} value={v(o.id).reason} onChange={(e) => put(o.id, { reason: e.target.value })} /></label>
              <span className="row g8"><button type="button" className="btn btn-outline" onClick={() => go(`/api/me/hire/offers/${o.id}/answer`, { answer: 'decline', reason: v(o.id).reason }, 'Declined: the company was told')} data-testid="hire-offer-decline-ok">Decline the offer</button><button type="button" className="btn btn-ghost" onClick={() => put(o.id, { mode: '' })}>Back</button></span>
            </div>
          ) : (
            <div className="stack g8">
              <label className="field"><span className="label">Type your full name to accept</span><input className="input" maxLength={120} autoComplete="name" value={v(o.id).name} onChange={(e) => put(o.id, { name: e.target.value })} data-testid="hire-offer-name" /></label>
              <label className="row g8 small" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}><input type="checkbox" checked={v(o.id).agree} onChange={(e) => put(o.id, { agree: e.target.checked })} style={{ marginTop: 3 }} data-testid="hire-offer-agree" /><span>I accept this offer and plan to join on {fmtDay(o.joinDate)}.</span></label>
              <span className="row g8" style={{ flexWrap: 'wrap' }}>
                <button type="button" className="btn btn-signal" onClick={() => go(`/api/me/hire/offers/${o.id}/answer`, { answer: 'accept', typedName: v(o.id).name, agree: v(o.id).agree }, 'Accepted: the company was told')} data-testid="hire-offer-accept">Accept</button>
                <button type="button" className="btn btn-outline" onClick={() => put(o.id, { mode: 'decline' })} data-testid="hire-offer-decline">Decline</button>
              </span>
              <span className="xs muted">{o.notESign}</span>
            </div>
          ))}
          {face?.provider?.ready && face.joining.some((j) => j.offerId === o.id) && (face.state.continuity?.offerId === o.id && face.state.continuity.status === 'same'
            ? <span className="mchip mchip-ok" style={{ alignSelf: 'flex-start' }} data-testid="hire-offer-same"><IcCheck size={14} /> Same person at joining: confirmed</span>
            : (
              <span className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <button type="button" className="btn btn-outline btn-sm" style={{ minHeight: 44 }} onClick={() => setFaceFor(o.id)} data-testid="hire-offer-face">Joining-day selfie check</button>
                <span className="xs muted">A quick live selfie to confirm it’s the same person who did the interview. Your photos aren’t kept.</span>
              </span>
            ))}
          {o.status === 'accepted' && (v(o.id).mode === 'drop' ? (
            <div className="stack g8">
              <label className="field"><span className="label">Why can’t you join? (the company sees it)</span><input className="input" maxLength={300} value={v(o.id).reason} onChange={(e) => put(o.id, { reason: e.target.value })} data-testid="hire-offer-drop-reason" /></label>
              <span className="row g8"><button type="button" className="btn btn-outline" onClick={() => go(`/api/me/hire/offers/${o.id}/joining`, { joining: false, reason: v(o.id).reason }, 'Thanks for telling them early')}>Tell the company</button><button type="button" className="btn btn-ghost" onClick={() => put(o.id, { mode: '' })}>Back</button></span>
            </div>
          ) : (
            <span className="row g8" style={{ flexWrap: 'wrap' }}>
              {o.joinDate <= today
                ? <button type="button" className="btn btn-signal btn-sm" onClick={() => go(`/api/me/hire/offers/${o.id}/joined`, { joined: true }, 'Congratulations on joining!')} data-testid="hire-offer-joined">I joined</button>
                : <button type="button" className="btn btn-outline btn-sm" onClick={() => go(`/api/me/hire/offers/${o.id}/joining`, { joining: true }, 'Thanks: see you on your first day')} data-testid="hire-offer-still">Still joining on {fmtDay(o.joinDate)}</button>}
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => put(o.id, { mode: 'drop' })}>I can’t join</button>
            </span>
          ))}
        </article>
      ))}
      {faceFor && <Suspense fallback={null}><FaceCheck mode="joining" offerId={faceFor} onClose={() => { setFaceFor(null); loadFace(); }} onDone={() => { setFaceFor(null); loadFace(); }} /></Suspense>}
    </section>
  );
}

/** My reliability (H4): from real events only (invite replies, interviews, offers); new people show "New - no history
 * yet" and are never ranked lower. */
export function Reliability() {
  const [r, setR] = useState(null);
  useEffect(() => { http('/api/me/hire/reliability').then(setR, () => {}); }, []);
  if (!r) return null;
  return (
    <section className="mcard" aria-labelledby="hire-rel-h" data-testid="hire-reliability">
      <div className="mspread"><h2 id="hire-rel-h" className="mcard-title">Your reliability</h2><span className="mchip mchip-accent" data-testid="hire-rel-label">{r.score == null ? r.label : `${r.label} · ${r.score}%`}</span></div>
      {r.lines.length > 0 && <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>{r.lines.map((l) => <li key={l}>{l}</li>)}</ul>}
      <span className="small">How to keep it high: {r.tips.join(' ')}</span>
      <span className="xs muted">Companies hiring now see this label and these lines, never which company marked what.</span>
    </section>
  );
}

/** The small card on My dashboard. */
export function HireCard() {
  const [s, setS] = useState(null);
  useEffect(() => { http('/api/me/hire').then(setS, () => {}); }, []);
  if (!s || (!s.siteOn && !s.on)) return null;
  const still = async () => { try { setS(await http('/api/me/hire/confirm', { method: 'POST' })); } catch { /* stays */ } };
  return (
    <section className="mcard" style={{ flex: '1 1 300px' }} aria-labelledby="hire-card-h" data-testid="hire-card">
      <header className="mcard-h"><span className="mcard-ic teal" aria-hidden="true"><IcBolt /></span><span className="mcard-ht"><h2 id="hire-card-h" className="mcard-title">Ready to join</h2></span></header>
      <span className="small" data-testid="hire-card-line">{hireLine(s)}</span>
      <span className="row g8" style={{ flexWrap: 'wrap' }}>
        {s.on && !s.paused && (s.due || s.stale) && <button type="button" className="btn btn-signal" onClick={still} data-testid="hire-card-still">Still ready</button>}
        <a href="/me/hire" className="btn btn-outline">{s.on ? 'Change' : 'I can join now'}</a>
      </span>
    </section>
  );
}
