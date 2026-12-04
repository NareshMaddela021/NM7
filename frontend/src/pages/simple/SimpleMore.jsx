// More simple screens (fix round, 7 Nov: items 3, 4, 5, 12), so every tile and button stays inside the easy dashboard:
//   /me/simple/myresume   what is on the resume, in plain words, with Download PDF and "Change my answers"
//   /me/simple/apps       My applications as big cards (no board, no chart)
//   /me/simple/practice   interview practice: common questions one at a time (voice or typing), and the practice
//                         for each job the person matched
//   /me/simple/fixes      the resume score's fixes in plain words, each one button to the exact place
import { useEffect, useState } from 'react';
import { Icon } from '../../components/ui';
import { http } from '../../services/http';
import { Big, WaitNote, useSay } from './SimpleApp';
import { savePrefs } from '../../lib/simple';
import { useScreen } from '../../lib/simple';
import { SayButton, SpeakField } from './voice';
import { showPhone } from '../../lib/phone';

const useGet = (path) => useScreen(path); // the last data at once, then fresh (re-test N6)
export const Wait = ({ t, err }) => <WaitNote t={t} err={err} />;
const list = (v) => (Array.isArray(v) ? v : []);
const lines = (s) => String(s || '').split('\n').map((x) => x.replace(/^[•\-*–\u25b8 ]+/, '').trim()).filter(Boolean);

/** The resume's parts in plain words (what the student told us, the same resume the full builder opens). */
export function resumeParts(d) {
  const p = d?.personal || {};
  const edu = list(d?.edu)[0] || {};
  const skills = list(d?.skillGroups).flatMap((g) => String(g.value || '').split(',')).map((x) => x.trim()).filter(Boolean);
  return {
    name: p.name || '',
    contact: [p.email, showPhone(p.phone)].filter(Boolean).join(' · '),
    studied: [[edu.degree, edu.field].filter(Boolean).join(' '), edu.institution, edu.to].filter(Boolean).join(' · '),
    skills,
    projects: list(d?.proj).filter((x) => x.title).map((x) => ({ title: x.title, lines: lines(x.description) })),
    work: list(d?.exp).filter((x) => x.role || x.company).map((x) => ({ title: [x.role, x.company].filter(Boolean).join(' · '), lines: lines(x.description) })),
    certs: list(d?.certs).map((c) => c.name).filter(Boolean),
    langs: list(d?.langs).map((x) => x.name).filter(Boolean),
  };
}

function Part({ title, children, testid }) {
  return <section className="sx-next" data-testid={testid}><h2 className="sx-h2">{title}</h2>{children}</section>;
}

export function MyResume({ t, setSay }) {
  const [rs, err] = useGet('/api/me/resumes');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const r = rs && (rs.find((x) => x.active) || rs[0]);
  const parts = r ? resumeParts(r.data) : null;
  useEffect(() => { setSay([['simple.mr.title'], parts?.name || '']); }, [parts?.name]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!rs) return <Wait t={t} err={err} />;
  if (!r) return <div className="sx-stack"><p className="sx-p">{t('simple.mr.none')}</p><Big to="/me/simple/resume" label={t('simple.next.resume.cta')} ink /></div>;
  const pdf = async () => {
    setBusy(true); setNote('');
    try {
      const { downloadResume } = await import('../me/shared'); // the PDF tools load only now (they are big)
      if (await downloadResume(r.data, 'pdf', undefined, undefined, r.id)) setNote(t('simple.mr.ready'));
    } catch (e) { setNote(e.message || t('simple.error')); } finally { setBusy(false); }
  };
  const row = (items) => (items.length ? <ul className="sx-ul">{items.map((x, i) => <li key={i}>{x}</li>)}</ul> : <p className="sx-hint">{t('simple.mr.empty')}</p>);
  return (
    <section className="sx-stack" aria-labelledby="sx-mr-h" data-testid="sx-myresume">
      <h1 id="sx-mr-h" className="sx-h1">{t('simple.mr.title')}</h1>
      <button type="button" className="sx-big sx-ink" disabled={busy} onClick={pdf} data-testid="sx-pdf"><span>{busy ? t('simple.loading') : t('simple.mr.pdf')}</span></button>
      {note && <p className="sx-note" role="status" data-testid="sx-pdf-note">{note}</p>}
      <Part title={t('simple.mr.about')} testid="sx-mr-about"><p className="sx-p"><strong>{parts.name || '—'}</strong></p><p className="sx-p">{parts.contact || t('simple.mr.empty')}</p></Part>
      <Part title={t('simple.mr.studied')}><p className="sx-p">{parts.studied || t('simple.mr.empty')}</p></Part>
      <Part title={t('simple.mr.skills')}>{row(parts.skills)}</Part>
      <Part title={t('simple.mr.projects')} testid="sx-mr-projects">{parts.projects.length ? parts.projects.map((x) => <div key={x.title} className="sx-stack" style={{ gap: 4 }}><strong className="sx-p">{x.title}</strong>{row(x.lines)}</div>) : <p className="sx-hint">{t('simple.mr.empty')}</p>}</Part>
      {parts.work.length > 0 && <Part title={t('simple.mr.work')}>{parts.work.map((x) => <div key={x.title} className="sx-stack" style={{ gap: 4 }}><strong className="sx-p">{x.title}</strong>{row(x.lines)}</div>)}</Part>}
      <Part title={t('simple.mr.certs')}>{row(parts.certs)}</Part>
      <Part title={t('simple.mr.langs')}>{row(parts.langs)}</Part>
      <Big to="/me/simple/resume?step=about" icon="edit" label={t('simple.mr.change')} testid="sx-mr-change" />
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}

export function Apps({ t, setSay }) {
  const [st, err] = useGet('/api/me/state');
  const apps = st ? [...list(st.apps)].sort((a, b) => (b.date || 0) - (a.date || 0)) : [];
  useEffect(() => { setSay([['simple.ap.title'], ['simple.ap.count', { n: apps.length }]]); }, [apps.length]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!st) return <Wait t={t} err={err} />;
  return (
    <section className="sx-stack" aria-labelledby="sx-ap-h" data-testid="sx-apps">
      <h1 id="sx-ap-h" className="sx-h1">{t('simple.ap.title')}</h1>
      {apps.length === 0 && <><p className="sx-p">{t('simple.ap.none')}</p><Big to="/me/simple/jobs" label={t('simple.next.jobs.cta')} ink /></>}
      <ul className="sx-list">
        {apps.map((a) => (
          <li key={a.id} className="sx-next" data-testid="sx-app">
            <span className="sx-cardtop"><span className="sx-match">{t(`simple.ap.status.${a.status}`)}</span><SayButton items={[a.role, a.company, [`simple.ap.status.${a.status}`]]} t={t} lang="en" label={t('simple.voice.readCard')} /></span>
            <h2 className="sx-h2">{a.role || '—'}</h2>
            <p className="sx-p"><strong>{a.company}</strong></p>
            {a.date ? <p className="sx-hint">{t('simple.ap.when', { date: new Date(a.date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) })}</p> : null}
          </li>
        ))}
      </ul>
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}

export const COMMON = ['q1', 'q2', 'q3', 'q4', 'q5'];

/** The clarity feedback on one answer, in plain words, with Read aloud (re-test N1): the same checks as the full
 * practice mode. */
function Feedback({ fb, t, lang }) {
  const rows = [['simple.pr.fb.structure', fb.structure], ['simple.pr.fb.length', fb.length], ['simple.pr.fb.filler', fb.filler], ['simple.pr.fb.result', fb.result]].filter(([, v]) => v);
  return (
    <div className="sx-next" data-testid="sx-pr-feedback" aria-live="polite">
      <span className="sx-cardtop"><h2 className="sx-h2">{t('simple.pr.fb.title')}</h2><SayButton items={[['simple.pr.fb.title'], ...rows.map(([, v]) => v), ['simple.pr.fb.better'], fb.better]} t={t} lang={lang} label={t('simple.voice.readCard')} testid="sx-pr-fb-say" /></span>
      <ul className="sx-ul">{rows.map(([k, v]) => <li key={k} data-testid={`sx-pr-fb-${k.split('.').pop()}`}><strong>{t(k)}:</strong> {v}</li>)}</ul>
      {fb.better && <><span className="sx-label">{t('simple.pr.fb.better')}</span><p className="sx-p" lang="en" data-testid="sx-pr-better">{fb.better}</p></>}
    </div>
  );
}

export function Practice({ t, lang, setSay }) {
  const [matches] = useGet('/api/me/jobs/matches');
  const [i, setI] = useState(-1); // -1: the list; 0-4: a common question
  const [answer, setAnswer] = useState('');
  const [fb, setFb] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [done, setDone] = useState(false);
  useEffect(() => { setSay(i < 0 ? [['simple.pr.title'], ['simple.pr.text']] : [[`simple.pr.${COMMON[i]}`], [`simple.pr.${COMMON[i]}tip`]]); setAnswer(''); setFb(null); setErr(''); }, [i]); // eslint-disable-line react-hooks/exhaustive-deps
  const next = () => { if (i + 1 < COMMON.length) setI(i + 1); else { setDone(true); setI(-1); } };
  const check = async () => {
    setBusy(true); setErr('');
    try { setFb((await http('/api/me/simple/practice', { method: 'POST', body: { q: COMMON[i], answer: answer.trim() } })).feedback); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  if (i >= 0) {
    const q = COMMON[i];
    return (
      <section className="sx-stack" aria-labelledby="sx-pr-q" data-testid="sx-practice-q">
        <span className="sx-label">{t('simple.r.progress', { n: i + 1, total: COMMON.length })}</span>
        <span className="sx-cardtop"><h1 id="sx-pr-q" className="sx-h1">{t(`simple.pr.${q}`)}</h1><SayButton items={[[`simple.pr.${q}`]]} t={t} lang={lang} label={t('simple.voice.readCard')} /></span>
        <p className="sx-note">{t(`simple.pr.${q}tip`)}</p>
        <SpeakField id="sx-pr-answer" label={t('simple.pr.yours')} value={answer} onChange={(v) => { setAnswer(v); setFb(null); }} t={t} lang={lang} multiline testid="sx-pr-answer" />
        <p className="sx-hint">{t('simple.pr.private')}</p>
        {err && <p className="sx-note" role="alert">{err}</p>}
        {fb && <Feedback fb={fb} t={t} lang={lang} />}
        <div className="sx-navrow">
          <button type="button" className="sx-big" onClick={() => setI(i - 1)}><span className="sx-ic"><Icon name="back" size={24} /></span><span>{t('simple.r.back')}</span></button>
          {/* first "How did I do?", then Next: feedback after every answer (N1); an empty answer can be skipped */}
          {answer.trim() && !fb
            ? <button type="button" className="sx-big sx-ink" disabled={busy} onClick={check} data-testid="sx-pr-check"><span>{busy ? t('simple.loading') : t('simple.pr.check')}</span><span className="sx-ic"><Icon name="check" size={24} /></span></button>
            : <button type="button" className="sx-big sx-ink" onClick={next} data-testid="sx-pr-next"><span>{i + 1 < COMMON.length ? t('simple.r.next') : t('simple.r.finish')}</span><span className="sx-ic"><Icon name="arrow" size={24} /></span></button>}
        </div>
      </section>
    );
  }
  const mine = list(matches).slice(0, 5);
  return (
    <section className="sx-stack" aria-labelledby="sx-pr-h" data-testid="sx-practice">
      <h1 id="sx-pr-h" className="sx-h1">{t('simple.pr.title')}</h1>
      <p className="sx-p">{t('simple.pr.text')}</p>
      {done && <p className="sx-note sx-ok" role="status" data-testid="sx-pr-done">{t('simple.pr.done')}</p>}
      <Big icon="mic" label={t('simple.pr.common')} ink onClick={() => { setDone(false); setI(0); }} testid="sx-pr-common" />
      {mine.length > 0 && <h2 className="sx-h2">{t('simple.pr.forJobs')}</h2>}
      <ul className="sx-list">{mine.map((m) => <li key={m.id}><Big to={`/me/interview/${m.id}`} label={t('simple.pr.forJob', { title: m.title || m.company || '—' })} testid="sx-pr-job" /></li>)}</ul>
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}

/** Fixes that have a simple screen of their own; the rest open the builder at the exact section. */
export const SIMPLE_FIX = {
  contact: '/me/simple/resume?step=about', linkedin: '/me/simple/resume?step=about', skills: '/me/simple/resume?step=skills',
  experience: '/me/simple/resume?step=projects', education: '/me/simple/resume?step=studied',
};
const FIX_KEYS = ['contact', 'linkedin', 'summary', 'experience', 'numbers', 'verbs', 'skills', 'education', 'layout', 'length', 'resume'];

export function Fixes({ t, setSay }) {
  const [d, err] = useGet('/api/me/auto-apply');
  const g = d?.gate;
  useEffect(() => { if (g) setSay([g.score == null ? ['simple.fx.noResume'] : ['simple.fx.score', { score: g.score, need: g.need }], ...g.fixes.map((f) => [`simple.fix.${FIX_KEYS.includes(f.key) ? f.key : 'other'}`])]); }, [g?.score]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <Wait t={t} err={err} />;
  return (
    <section className="sx-stack" aria-labelledby="sx-fx-h" data-testid="sx-fixes">
      <h1 id="sx-fx-h" className="sx-h1">{t('simple.fx.title')}</h1>
      <p className="sx-p" data-testid="sx-fx-score">{g.score == null ? t('simple.fx.noResume') : t(g.ok ? 'simple.fx.good' : 'simple.fx.score', { score: g.score, need: g.need })}</p>
      <ul className="sx-list">
        {g.fixes.map((f) => {
          const to = SIMPLE_FIX[f.key] || (f.key === 'resume' ? '/me/simple/resume' : f.path);
          return (
            <li key={f.key} className="sx-next" data-testid="sx-fix" data-key={f.key}>
              <p className="sx-p">{t(`simple.fix.${FIX_KEYS.includes(f.key) ? f.key : 'other'}`)}</p>
              <Big to={to} icon="arrow" after label={t('simple.fx.fix')} ink testid={`sx-fix-${f.key}`} />
              {!SIMPLE_FIX[f.key] && f.key !== 'resume' && <span className="sx-hint">{t('simple.fx.builder')}</span>}
            </li>
          );
        })}
      </ul>
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}

/** /me/simple/hire: "Ready to join" in plain words (Phase 5, H1). One big button: turn it on (the details form is
 * the full page), Still ready, or Resume; Pause as the second. Phone and email stay hidden until an invite is accepted. */
export function Hire({ t, lang, setSay }) {
  const [s, err, , setS] = useScreen('/api/me/hire');
  const [inv] = useScreen('/api/me/hire/invites');
  const [note, setNote] = useState('');
  const waiting = (inv || []).filter((x) => x.status === 'sent' && x.live).length;
  const date = s?.expiresAt ? new Date(s.expiresAt).toLocaleDateString(lang === 'en' ? 'en-IN' : `${lang}-IN`, { day: 'numeric', month: 'long' }) : '';
  const line = !s ? '' : !s.on ? 'simple.h.off' : s.paused ? 'simple.h.paused' : s.stale ? 'simple.h.stale' : 'simple.h.on';
  useEffect(() => { if (line) setSay([['simple.h.title'], [line, { date }], ['simple.h.private']]); }, [line, date]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!s) return <Wait t={t} err={err} />;
  const act = async (path, body, said) => {
    setNote('');
    try { setS(await http(path, { method: 'POST', body })); if (said) setNote(t(said)); } catch (e) { setNote(e.message || t('simple.error')); }
  };
  return (
    <section className="sx-stack" aria-labelledby="sx-h-h" data-testid="sx-hire">
      <h1 id="sx-h-h" className="sx-h1">{t('simple.h.title')}</h1>
      {waiting > 0 && <Big to="/me/hire#invites" label={t('simple.h.invites', { n: waiting })} ink testid="sx-hire-invites" />}
      <p className="sx-p" data-testid="sx-hire-line">{t(line, { date })}</p>
      {s.on && !s.paused && s.due && !s.stale && <p className="sx-hint">{t('simple.h.due', { date })}</p>}
      {!s.on && <Big to="/me/hire" label={t('simple.h.start')} ink testid="sx-hire-start" />}
      {s.on && !s.paused && <Big icon="check" label={t('simple.h.still')} ink onClick={() => act('/api/me/hire/confirm', undefined, 'simple.h.thanks')} testid="sx-hire-still" />}
      {s.on && <Big label={t(s.paused ? 'simple.h.resume' : 'simple.h.pause')} ink={s.paused} onClick={() => act('/api/me/hire/pause', { paused: !s.paused })} testid="sx-hire-pause" />}
      {note && <p className="sx-note" role="status" data-testid="sx-hire-note">{note}</p>}
      <p className="sx-hint">{t('simple.h.private')}</p>
      {s.on && <Big to="/me/hire" icon="edit" label={t('simple.h.change')} testid="sx-hire-change" />}
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}

/* ---------- moved here from SimpleApp.jsx (Batch C): the readiness screen and More load when opened ---------- */
// "Things left" inside the easy dashboard (item 13), not the full pages
export const READY_PATHS = { resume: '/me/simple/resume', score: '/me/simple/fixes', linkedin: '/me/simple/resume?step=about', interview: '/me/simple/practice', skills: '/me/simple/resume?step=skills', roles: '/me/simple/auto', certs: '/me/simple/resume?step=certs', feedback: '/me/simple/practice' };
// More: plain words, no icons (a list of 15 icons is decoration, not help)
export const MORE = [
  ['resumes', '/me/resumes'], ['profile', '/me/profile'], ['ats', '/me/ats'], ['auto', '/me/auto-apply/v2'],
  ['covers', '/me/covers'], ['certs', '/me/certificates'], ['orders', '/me/orders'], ['messages', '/me/messages'],
  ['share', '/me/share'], ['groups', '/me/groups'], ['payments', '/me/payments'], ['settings', '/me/settings'], ['help', '/me/help'], ['hire', '/me/simple/hire'], ['roles', '/me/simple/roles'], ['playground', '/playground'],
];


/** The score as a big ring (no image: one SVG circle), with the number in the middle. */
export function Ring({ score, size = 180 }) {
  const r = 42;
  const c = 2 * Math.PI * r;
  return (
    <svg className="sx-ring" width={size} height={size} viewBox="0 0 100 100" aria-hidden="true">
      <circle cx="50" cy="50" r={r} fill="none" stroke="var(--border2)" strokeWidth="10" />
      <circle cx="50" cy="50" r={r} fill="none" stroke="var(--success)" strokeWidth="10" strokeLinecap="round" strokeDasharray={`${(c * score) / 100} ${c}`} transform="rotate(-90 50 50)" />
      <text x="50" y="57" textAnchor="middle" fontSize="24" fontWeight="800" fill="var(--text)">{score}%</text>
    </svg>
  );
}

export function Ready({ t, lang, d, setSay }) {
  const r = d.readiness || { score: 0, left: [] };
  useSay(setSay, [['simple.ready.big', { score: r.score }], r.left.length ? ['simple.ready.left'] : ['simple.ready.done'], ...r.left.map((x) => [`simple.ready.item.${x.key}`])]);
  return (
    <section className="sx-stack" aria-labelledby="sx-ready-h" data-testid="sx-ready">
      <h1 id="sx-ready-h" className="sx-h1">{t('simple.ready.title')}</h1>
      <div className="sx-ringrow"><Ring score={r.score} /><p className="sx-h2" data-testid="sx-ready-score">{t('simple.ready.big', { score: r.score })}</p></div>
      <p className="sx-hint">{t('simple.ready.private')}</p>
      {r.left.length ? (
        <>
          <span className="sx-cardtop"><h2 className="sx-h2">{t('simple.ready.left')}</h2><SayButton items={r.left.map((x) => [`simple.ready.item.${x.key}`])} t={t} lang={lang} label={t('simple.voice.readCard')} /></span>
          <ul className="sx-list">
            {r.left.map((x) => <li key={x.key}><Big to={READY_PATHS[x.key] || x.path} icon="arrow" after label={`${t(`simple.ready.item.${x.key}`)} · ${t('simple.ready.points', { points: x.points })}`} testid={`sx-left-${x.key}`} /></li>)}
          </ul>
        </>
      ) : <p className="sx-p">{t('simple.ready.done')}</p>}
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}

export function More({ t, d, setData, setSay }) {
  useSay(setSay, [['simple.more.title'], ['simple.more.sub']]);
  const [busy, setBusy] = useState(false);
  const auto = async () => {
    setBusy(true);
    try { setData(await savePrefs({ autoRead: !d.autoRead })); } catch { /* stays as it was */ } finally { setBusy(false); }
  };
  return (
    <section className="sx-stack" aria-labelledby="sx-more-h">
      <h1 id="sx-more-h" className="sx-h1">{t('simple.more.title')}</h1>
      <p className="sx-p">{t('simple.more.sub')}</p>
      <ul className="sx-list">
        {MORE.map(([k, to]) => <li key={k}><Big to={to} label={t(`simple.more.${k}`)} testid={`sx-more-${k}`} /></li>)}
      </ul>
      <button type="button" className="sx-big sx-switch" role="switch" aria-checked={!!d.autoRead} disabled={busy} onClick={auto} data-testid="sx-autoread">
        <span className="sx-ic"><Icon name="volume" size={24} /></span><span>{t('simple.voice.auto')}</span><span className="sx-onoff" aria-hidden="true">{d.autoRead ? t('simple.voice.on') : t('simple.voice.off')}</span>
      </button>
      <Big to="/me" label={t('simple.more.full')} testid="sx-more-full" />
      <Big to="/me/simple" icon="back" label={t('simple.back')} />
    </section>
  );
}
