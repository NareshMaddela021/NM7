// Batch P1a: the job seeker's one-screen onboarding after sign-up (it replaces the step-by-step job seeker quick start;
// students and experts keep theirs). Five questions on one screen, each with a one-line "why we ask":
//   1 resume upload (read in this browser by the existing importer, lib/import, and merged into the Job Profile) or a
//     LinkedIn profile link (only the link is saved: nm7.si never opens or reads LinkedIn). Needed to finish.
//   2 target roles, up to 3: suggested from the resume just read, typeahead from our role list
//   3 cities and "Open to remote"   4 expected pay and notice period   5 work style and relocation
// Questions 2 to 5 can be left empty (they are saved as skipped). The answers go to PUT /api/me/setup/jobseeker, which
// fills the Job Profile, Ready to join and Auto Apply's rules where they are still empty (backend app/setup/store.py);
// Ready to join and Auto Apply are never turned on, Auto Apply stays on "Approve each".
// Strings: src/i18n/setup.json ("onb." keys, English / Telugu / Hindi).
import { useEffect, useRef, useState } from 'react';
import { Spinner } from '../../components/ui';
import { translate, useLang } from '../../lib/i18n';
import { flushJobProfile, reloadJobProfile, setJobProfile, useJobProfile } from '../../lib/profileStore';
import { mergeIntoProfile, resumeToProfileParts } from '../../lib/jobProfile';
import {
  CITIES, MAX_CITIES, MAX_ROLES, NOTICE, STYLES, answered, bandOfMonths, canFinish, linkedinOk, rolesFromResume, suggest,
} from '../../lib/quickStart';
import SETUP from '../../i18n/setup.json';

export const tsFor = (lang) => (key, vars) => translate(lang, key, vars, SETUP);

/** The words the role suggestions are read from: headline, summary, job titles and lines, skills. */
export function resumeWords(d = {}) {
  return [d.personal?.headline, d.summary, ...(d.exp || []).flatMap((e) => [e.title || e.role, e.description]), ...(d.skillGroups || []).map((g) => g.value)]
    .filter(Boolean).join('\n').slice(0, 30000);
}

/** Months of dated work on a read resume (0 when it shows none). */
export async function monthsOf(d = {}) {
  const { monthsBetween } = await import('../../lib/import/dates');
  return (d.exp || []).reduce((s, e) => s + monthsBetween(e.from, e.current ? '' : e.to), 0);
}

/** The PUT body for the screen: the answers given, the questions left empty as skipped. */
export function finishBody(a) {
  const answers = {
    roles: a.roles || [], cities: a.cities || [], remote: !!a.remote,
    ...(a.linkedin ? { linkedin: a.linkedin.trim() } : {}),
    ...(a.pay?.amount > 0 ? { pay: { amount: Number(a.pay.amount), unit: a.pay.unit || 'month' } } : {}),
    ...(a.notice ? { notice: a.notice } : {}),
    ...(a.style ? { style: a.style } : {}),
    ...(typeof a.relocate === 'boolean' ? { relocate: a.relocate } : {}),
  };
  const skip = ['roles', 'city', 'pay', 'style'].filter((s) => !answered(s, { ...a, ...answers }));
  return { answers, skip, step: 'results', done: true };
}

function Q({ n, id, title, why, required, ts, children }) {
  return (
    <fieldset className="onb-q stack g8" aria-labelledby={`${id}-h`} aria-describedby={`${id}-why`} data-testid={`onb-${id}`}>
      <legend className="sr-only">{title}</legend>
      <div className="row g8" style={{ alignItems: 'baseline', flexWrap: 'wrap' }}>
        <h2 id={`${id}-h`} className="onb-h"><span className="onb-n" aria-hidden="true">{n}</span>{title}</h2>
        <span className={`xs ${required ? 'onb-req' : 'muted'}`}>{required ? ts('onb.required') : ts('onb.optional')}</span>
      </div>
      <p id={`${id}-why`} className="xs muted onb-why" data-testid="onb-why">{why}</p>
      {children}
    </fieldset>
  );
}

const Pick = ({ on, children, ...p }) => <button type="button" className="qs-choice" aria-pressed={!!on} {...p}>{children}</button>;

function ResumeQ({ ts, a, set, prefilled, onRead }) {
  const pr = useJobProfile();
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [link, setLink] = useState(a.linkedin || '');
  const bad = link.trim() && !linkedinOk(link);
  const read = async (file) => {
    if (!file || !pr.data) return;
    setBusy(true); setMsg('');
    try {
      const { importResume } = await import('../../lib/import/index');
      const R = await importResume(file, 'resume', () => {});
      const { profile } = mergeIntoProfile(pr.data, resumeToProfileParts(R.data));
      setJobProfile(profile);
      await flushJobProfile(); // saved before the answers move the Job Profile's version on
      setMsg(ts('onb.q1.done', { file: file.name }));
      await onRead(R.data);
    } catch (e) { setMsg(e?.message || ts('onb.error')); } finally { setBusy(false); }
  };
  return (
    <div className="stack g8">
      {(a.resume || a.faster) && prefilled && <span className="xs muted" data-testid="onb-have">{ts('onb.q1.have')}</span>}
      {!pr.data && !pr.loading ? <span className="xs muted" role="status">{ts('onb.q1.noProfile')}</span> : (
        <label className="btn btn-outline onb-upload" style={{ cursor: 'pointer', alignSelf: 'flex-start' }}>
          {busy && <Spinner />}{busy ? ts('onb.q1.reading') : ts('onb.q1.upload')}
          <input type="file" accept=".pdf,.docx,application/pdf" className="sr-only" aria-label={ts('onb.q1.upload')} disabled={busy || !pr.data} data-testid="onb-file"
            onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; read(f); }} />
        </label>
      )}
      <span className="xs" role="status" aria-live="polite" data-testid="onb-read">{msg}</span>
      <span className="xs muted">{ts('onb.q1.or')}</span>
      <div className="field">
        <label htmlFor="onb-li" className="label">{ts('onb.q1.linkedin')}</label>
        <input id="onb-li" className="input" type="url" inputMode="url" autoComplete="url" maxLength={160} value={link} placeholder={ts('onb.q1.linkedinPh')}
          aria-invalid={bad ? 'true' : undefined} aria-describedby="onb-li-note"
          onChange={(e) => { const v = e.target.value; setLink(v); set({ linkedin: linkedinOk(v) ? v.trim() : '' }); }} />
        <span id="onb-li-note" className={`xs ${bad ? 'error' : 'muted'}`}>{bad ? ts('onb.q1.linkedinBad') : ts('onb.q1.linkedinNote')}</span>
      </div>
    </div>
  );
}

function RolesQ({ ts, a, set, ideas }) {
  const [text, setText] = useState('');
  const [items, setItems] = useState([]);
  const roles = a.roles || [];
  const full = roles.length >= MAX_ROLES;
  useEffect(() => {
    let dead = false;
    const q = text.trim();
    const t = setTimeout(() => { if (q) suggest('job', q).then((r) => { if (!dead) setItems(r.items || []); }, () => {}); else setItems([]); }, 250);
    return () => { dead = true; clearTimeout(t); };
  }, [text]);
  const add = (r) => {
    const v = r.trim();
    if (!v || full || roles.some((x) => x.toLowerCase() === v.toLowerCase())) return;
    set({ roles: [...roles, v] }); setText('');
  };
  const drop = (r) => set({ roles: roles.filter((x) => x !== r) });
  const fresh = ideas.filter((x) => !roles.some((r) => r.toLowerCase() === x.toLowerCase()));
  const typed = items.filter((x) => !roles.includes(x));
  return (
    <div className="stack g8">
      {roles.length > 0 && (
        <ul className="qs-choices onb-picked" data-testid="onb-roles">
          {roles.map((r) => <li key={r}><button type="button" className="qs-choice" aria-pressed="true" aria-label={ts('onb.q2.remove', { role: r })} onClick={() => drop(r)}>{r} ×</button></li>)}
        </ul>
      )}
      {fresh.length > 0 && !full && (
        <>
          <span className="xs muted">{ts('onb.q2.suggested')}</span>
          <div className="qs-choices" role="group" aria-label={ts('onb.q2.suggested')} data-testid="onb-ideas">
            {fresh.slice(0, 6).map((x) => <Pick key={x} onClick={() => add(x)}>{x}</Pick>)}
          </div>
        </>
      )}
      {full ? <span className="xs muted" role="status">{ts('onb.q2.full')}</span> : (
        <div className="row g8">
          <div className="field" style={{ flex: '1 1 200px', minWidth: 0 }}>
            <label htmlFor="onb-role" className="label">{ts('onb.q2.type')}</label>
            <input id="onb-role" className="input" value={text} maxLength={80} autoComplete="off" list="onb-role-list"
              onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(text); } }} />
            <datalist id="onb-role-list">{typed.slice(0, 8).map((x) => <option key={x} value={x} />)}</datalist>
          </div>
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-end', minHeight: 44 }} disabled={!text.trim()} onClick={() => add(text)}>{ts('onb.q2.add')}</button>
        </div>
      )}
      {typed.length > 0 && !full && (
        <div className="qs-choices" role="group" aria-label={ts('onb.q2.type')} data-testid="onb-typeahead">
          {typed.slice(0, 6).map((x) => <Pick key={x} onClick={() => add(x)}>{x}</Pick>)}
        </div>
      )}
    </div>
  );
}

function CitiesQ({ ts, a, set }) {
  const [other, setOther] = useState('');
  const picked = a.cities || [];
  const full = picked.length >= MAX_CITIES;
  const toggle = (c) => set({ cities: picked.includes(c) ? picked.filter((x) => x !== c) : full ? picked : [...picked, c] });
  const add = () => { const v = other.trim(); if (v && !full && !picked.some((x) => x.toLowerCase() === v.toLowerCase())) set({ cities: [...picked, v] }); setOther(''); };
  return (
    <div className="stack g8">
      <div className="qs-choices" role="group" aria-label={ts('onb.q3')}>
        {[...new Set([...CITIES, ...picked])].map((c) => <Pick key={c} on={picked.includes(c)} disabled={full && !picked.includes(c)} onClick={() => toggle(c)}>{c}</Pick>)}
        <Pick on={!!a.remote} onClick={() => set({ remote: !a.remote })} data-testid="onb-remote">{ts('onb.q3.remote')}</Pick>
      </div>
      <div className="row g8">
        <div className="field" style={{ flex: '1 1 180px', minWidth: 0 }}>
          <label htmlFor="onb-city" className="label">{ts('onb.q3.other')}</label>
          <input id="onb-city" className="input" value={other} maxLength={60} onChange={(e) => setOther(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } }} />
        </div>
        <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-end', minHeight: 44 }} disabled={!other.trim() || full} onClick={add}>{ts('onb.q2.add')}</button>
      </div>
    </div>
  );
}

function PayQ({ ts, a, set }) {
  const pay = a.pay || { amount: '', unit: 'month' };
  return (
    <div className="row g12" style={{ flexWrap: 'wrap' }}>
      <div className="field" style={{ flex: '1 1 140px' }}>
        <label htmlFor="onb-pay" className="label">{ts('onb.q4.pay')}</label>
        <input id="onb-pay" className="input" type="number" inputMode="decimal" min="0" step="any" value={pay.amount ?? ''}
          onChange={(e) => set({ pay: { ...pay, amount: e.target.value === '' ? '' : Number(e.target.value) } })} />
      </div>
      <div className="field" style={{ flex: '1 1 160px' }}>
        <label htmlFor="onb-unit" className="label">{ts('onb.q4.unit')}</label>
        <select id="onb-unit" className="input" value={pay.unit || 'month'} onChange={(e) => set({ pay: { ...pay, unit: e.target.value } })}>
          <option value="month">{ts('onb.q4.month')}</option>
          <option value="lpa">{ts('onb.q4.lpa')}</option>
        </select>
      </div>
      <div className="field" style={{ flex: '1 1 160px' }}>
        <label htmlFor="onb-notice" className="label">{ts('onb.q4.notice')}</label>
        <select id="onb-notice" className="input" value={a.notice || ''} onChange={(e) => set({ notice: e.target.value || null })}>
          <option value="">{ts('onb.q4.pick')}</option>
          {NOTICE.map((k) => <option key={k} value={k}>{ts(`onb.notice.${k}`)}</option>)}
        </select>
      </div>
    </div>
  );
}

function StyleQ({ ts, a, set }) {
  return (
    <div className="stack g8">
      <div className="qs-choices" role="group" aria-label={ts('onb.q5')}>
        {STYLES.map((k) => <Pick key={k} on={a.style === k} onClick={() => set({ style: a.style === k ? null : k })}>{ts(`onb.style.${k}`)}</Pick>)}
      </div>
      <span className="label" id="onb-move-l">{ts('onb.q5.relocate')}</span>
      <div className="qs-choices" role="group" aria-labelledby="onb-move-l">
        {[[true, 'onb.yes'], [false, 'onb.no']].map(([v, k]) => <Pick key={k} on={a.relocate === v} onClick={() => set({ relocate: a.relocate === v ? null : v })}>{ts(k)}</Pick>)}
      </div>
    </div>
  );
}

/** The screen. st: GET /api/me/setup/jobseeker; save: QuickStart's saver (one PUT at a time); onDone: open results. */
export default function Onboarding({ st, user, save, status, readOnly, onDone }) {
  const [, lang] = useLang();
  const ts = tsFor(lang);
  const [a, setA] = useState(() => ({ ...st.answers }));
  const [ideas, setIdeas] = useState([]);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const head = useRef(null);
  const set = (patch) => setA((x) => ({ ...x, ...patch }));
  useEffect(() => { head.current?.focus(); }, []);
  // roles that fit what is already in the Job Profile (an earlier upload, or data from before)
  useEffect(() => { let dead = false; if (answered('resume', st.answers)) rolesFromResume('').then((r) => { if (!dead) setIdeas(r.roles || []); }, () => {}); return () => { dead = true; }; }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const onRead = async (data) => {
    const months = await monthsOf(data);
    const band = st.answers.experience ? null : bandOfMonths(months);
    set({ resume: 'uploaded', ...(band ? { experience: band } : {}) });
    rolesFromResume(resumeWords(data)).then((r) => setIdeas(r.roles || []), () => {});
    const s = await save({ answers: { resume: 'uploaded', ...(band ? { experience: band } : {}) } });
    if (s) reloadJobProfile(); // the answers may have filled the Job Profile's basics: load the new version
  };
  const ok = canFinish('jobseeker', a);
  const finish = async (e) => {
    e.preventDefault();
    if (!ok) { setErr(ts('onb.needResume')); return; }
    setErr(''); setBusy(true);
    await flushJobProfile();
    const s = await save(finishBody(a));
    setBusy(false);
    if (s || readOnly) { reloadJobProfile(); onDone(); } else setErr(ts('onb.error'));
  };
  const pre = (k) => (st.prefilled || []).includes(k);
  return (
    <form className="qs-card stack g16 onb" noValidate onSubmit={finish} aria-labelledby="onb-title" data-testid="onb">
      <div className="stack g4">
        <h1 id="onb-title" ref={head} tabIndex={-1} className="qs-q">{ts('onb.title')}</h1>
        <p className="small muted" style={{ margin: 0 }}>{ts('onb.sub', { name: (user.name || '').split(' ')[0] })}</p>
      </div>
      <Q n={1} id="q-resume" title={ts('onb.q1')} why={ts('onb.q1.why')} required ts={ts}><ResumeQ ts={ts} a={a} set={set} prefilled={pre('resume') || pre('faster')} onRead={onRead} /></Q>
      <Q n={2} id="q-roles" title={ts('onb.q2')} why={ts('onb.q2.why')} ts={ts}><RolesQ ts={ts} a={a} set={set} ideas={ideas} /></Q>
      <Q n={3} id="q-city" title={ts('onb.q3')} why={ts('onb.q3.why')} ts={ts}><CitiesQ ts={ts} a={a} set={set} /></Q>
      <Q n={4} id="q-pay" title={ts('onb.q4')} why={ts('onb.q4.why')} ts={ts}><PayQ ts={ts} a={a} set={set} /></Q>
      <Q n={5} id="q-style" title={ts('onb.q5')} why={ts('onb.q5.why')} ts={ts}><StyleQ ts={ts} a={a} set={set} /></Q>
      <div className="stack g8">
        <span className="xs muted">{ts('onb.skipNote')}</span>
        <button type="submit" className="btn btn-ink btn-lg qs-continue" disabled={busy} aria-describedby="onb-need" data-testid="onb-finish">{busy && <Spinner />}{ts('onb.finish')}</button>
        <span id="onb-need" className={`xs ${err ? 'error' : 'muted'}`} role={err ? 'alert' : undefined} data-testid="onb-need">{err || (ok ? '' : ts('onb.needResume'))}</span>
        <span className="xs muted" aria-live="polite" data-testid="onb-saved">{status === 'saving' ? ts('onb.saving') : status === 'readonly' ? ts('onb.readonly') : ''}</span>
      </div>
    </form>
  );
}
