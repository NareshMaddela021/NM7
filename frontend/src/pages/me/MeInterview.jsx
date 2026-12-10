// Interview prep for one job match (Phase 3): 10 questions with model answers from the resume (STAR for the situation
// question) and "make it yours" tips, "Tell me about yourself" in 60 seconds and 2 minutes, weak spots with honest
// answers, 5 questions to ask, a homework checklist, and practice mode: one question at a time, typed or spoken
// (Speak), with feedback and saved progress. Free: the first 3 questions. The Interview pack unlocks the rest.
import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Icon, Spinner, useToast } from '../../components/ui';
import { getInterview, getMatch, jobAccess, makeInterview, practise } from '../../lib/jobs';
import { KEYBOARD_TIP, speechLanguages, appendSpeech, defaultSpeechLang, rememberSpeechLang, useSpeech } from '../../lib/summary/speech';
import { readLangs, canRead, readAloud, stopReading } from '../../lib/readAloud';
import { MeHead } from './MeLayout';
import { PackOffer } from './JobMatch';
import { Bar, Chip, Empty, MeCard, Skel } from './kit';
import '../../styles/me-work.css';
import { IcAlert, IcCheckCircle, IcVolume } from '../../components/icons';
const AiPlaceLesson = lazy(() => import('./courses/AiLinks')); // nm7 Courses I2: Interview practice lesson (AI basics)

const STAR = [['situation', 'Situation'], ['task', 'Task'], ['action', 'Action'], ['result', 'Result']];
const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
const homeKey = (id) => `nm7.homework.${id}`;

/** [gaps] in an answer stand out, so people fill them with what really happened. */
function Gaps({ text }) {
  return text.split(/(\[[^\]]+\])/).map((part, i) => (part.startsWith('[') ? <mark key={i} className="gap">{part}</mark> : part));
}

function Answer({ q }) {
  if (q.star) {
    return (
      <dl className="stack g4 small" style={{ margin: 0 }}>
        {STAR.map(([k, l]) => <div key={k} className="row g8" style={{ alignItems: 'baseline' }}><dt style={{ minWidth: 72 }}><strong>{l}</strong></dt><dd style={{ margin: 0 }}><Gaps text={q.star[k]} /></dd></div>)}
      </dl>
    );
  }
  return <p className="small" style={{ margin: 0, lineHeight: 1.6 }}><Gaps text={q.answer} /></p>;
}

function Question({ q, n, groups, onPractise }) {
  const [open, setOpen] = useState(n === 1);
  return (
    <article className={`wk-q ${open ? 'open' : ''}`} data-testid="iv-q">
      <button type="button" className="wk-q-btn" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span className="wk-q-n" aria-hidden="true">{n}</span>
        <span className="stack g4" style={{ flex: 1, minWidth: 0 }}><span className="mkicker">{n}. {groups[q.group]}</span><strong className="wk-q-t">{q.q}</strong></span>
        <span className="row g8" style={{ alignItems: 'center', flex: 'none' }}>{q.practised && <Chip tone="ok">Practised</Chip>}<span className="wk-q-pm" aria-hidden="true">{open ? '−' : '+'}</span></span>
      </button>
      {open && (
        <div className="stack g8 wk-q-body">
          <span className="xs muted">Model answer, from your resume{q.source === 'ai' ? ' (AI, checked)' : ''}:</span>
          <Answer q={q} />
          {q.tips?.length > 0 && <div className="well stack g4"><strong className="xs">Make it yours</strong><ul className="small" style={{ margin: 0, paddingLeft: 18 }}>{q.tips.map((t) => <li key={t}>{t}</li>)}</ul></div>}
          <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => onPractise(q.id)}>Practise this question</button>
        </div>
      )}
    </article>
  );
}

function Feedback({ fb }) {
  const rows = [['Length', fb.length], ...(fb.pace ? [['Speaking pace', fb.pace.text]] : []), ['Filler words', fb.filler], ['Structure', fb.structure], ['Result', fb.result]];
  return (
    <div className="mcard mcard-tight mcard-accent" data-testid="iv-feedback" aria-live="polite">
      <strong className="small">Clarity feedback{fb.source === 'ai' ? ' (AI, checked)' : ''}</strong>
      <span className="xs muted">About how clear your answer is: length, pace, filler words and structure. Nothing about your feelings or confidence is read from your voice.</span>
      <dl className="wk-fbrows">{rows.map(([k, v]) => <div key={k} className="wk-fbrow" data-testid={`iv-fb-${k.split(' ')[0].toLowerCase()}`}><dt>{k}: </dt><dd>{v}</dd></div>)}</dl>
      {fb.note && <span className="xs muted">{fb.note}</span>}
      <div className="stack g4"><strong className="small">A better version</strong><p className="small" style={{ margin: 0, lineHeight: 1.6 }} data-testid="iv-better"><Gaps text={fb.better} /></p></div>
    </div>
  );
}

function Practice({ id, pack, start, onSaved, onClose }) {
  const toast = useToast();
  const qs = pack.questions;
  const [i, setI] = useState(Math.max(0, qs.findIndex((q) => q.id === start)));
  const q = qs[i];
  const [text, setText] = useState('');
  const [fb, setFb] = useState(q.practised?.feedback || null);
  const [busy, setBusy] = useState(false);
  const [lang, setLang] = useState(defaultSpeechLang);
  const [readLang, setReadLang] = useState('en-IN');
  const [autoRead, setAutoRead] = useState(() => { try { return localStorage.getItem('nm7.readQuestions') === '1'; } catch { return false; } });
  const [readNote, setReadNote] = useState('');
  const spoken = useRef(0); // seconds actually spoken for this answer (for the pace)
  const now = useRef('');
  now.current = text;
  const speech = useSpeech({ lang, onText: (w) => setText(appendSpeech(now.current, w).slice(0, 4000)) });
  const last = useRef(0);
  useEffect(() => { // add up the speaking time of each Speak session
    if (speech.listening) last.current = 0;
    else spoken.current += last.current;
  }, [speech.listening]);
  useEffect(() => { if (speech.listening) last.current = speech.seconds; }, [speech.seconds, speech.listening]);
  const read = async () => {
    setReadNote('');
    const r = await readAloud(q.q, readLang);
    if (!r.ok) setReadNote(r.reason === 'no_voice' ? 'This phone has no voice for that language. Read the question on screen, or pick English.' : 'Reading aloud isn’t available on this device. The question is on screen.');
  };
  useEffect(() => {
    setText(''); setFb(qs[i].practised?.feedback || null); spoken.current = 0;
    if (autoRead && canRead()) read();
    return () => stopReading();
  }, [i]); // eslint-disable-line react-hooks/exhaustive-deps
  const send = async () => {
    if (speech.listening) speech.stop();
    setBusy(true);
    const secs = Math.round(spoken.current + (speech.listening ? speech.seconds : 0));
    try {
      const r = await practise(id, { qid: q.id, answer: text, ...(secs >= 3 ? { spokenSeconds: secs } : {}) });
      setFb(r.feedback); onSaved(q.id, text, r);
    } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  const toggleAuto = (on) => { setAutoRead(on); try { localStorage.setItem('nm7.readQuestions', on ? '1' : '0'); } catch { /* not remembered */ } };
  return (
    <section className="mcard mcard-accent wk-practice" aria-label="Practice" data-testid="iv-practice">
      <Bar value={i + 1} max={qs.length} label="Practice" showValue={false} />
      <span className="row between g8"><span className="mkicker">Question {i + 1} of {qs.length}{pack.locked.length ? ` (${pack.locked.length} more in the Interview pack)` : ''}</span><button type="button" className="link-btn xs" onClick={() => { stopReading(); onClose(); }}>Close practice</button></span>
      <strong className="wk-practice-q" data-testid="iv-practice-q">{q.q}</strong>
      {canRead() && (
        <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
          <button type="button" className="btn btn-outline" style={{ minHeight: 40 }} onClick={read} data-testid="iv-read"><IcVolume size={16} /> Read the question</button>
          <label className="xs row g4" style={{ alignItems: 'center' }}>Voice
            <select className="input" style={{ height: 32, width: 'auto' }} value={readLang} onChange={(e) => setReadLang(e.target.value)} data-testid="iv-read-lang">
              {readLangs().map(([c, l]) => <option key={c} value={c}>{l}</option>)}
            </select>
          </label>
          <label className="xs row g4" style={{ alignItems: 'center' }}><input type="checkbox" checked={autoRead} onChange={(e) => toggleAuto(e.target.checked)} /> Read each question aloud</label>
        </div>
      )}
      {readNote && <span className="xs muted" role="status" data-testid="iv-read-note">{readNote}</span>}
      <div className="field">
        <label htmlFor="iv-answer" className="label">Your answer (type it, or tap Speak and say it)</label>
        <textarea id="iv-answer" className="input" rows={6} value={text} onChange={(e) => setText(e.target.value)} maxLength={4000} data-testid="iv-answer" />
        {speech.interim && <span className="xs muted" style={{ fontStyle: 'italic' }} data-testid="iv-interim">{speech.interim}…</span>}
      </div>
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        {speech.supported ? (
          <>
            <button type="button" className={`btn ${speech.listening ? 'btn-ink' : 'btn-outline'}`} aria-pressed={speech.listening} data-testid="iv-speak" onClick={() => (speech.listening ? speech.stop() : (stopReading(), speech.start()))}>
              {speech.listening ? <span className="pulse-dot" aria-hidden="true" /> : <Icon name="mic" size={18} />}{speech.listening ? `Stop ${mmss(speech.seconds)}` : 'Speak'}
            </button>
            <select className="input" aria-label="Speaking language" style={{ height: 36, width: 'auto' }} value={lang} disabled={speech.listening} onChange={(e) => { setLang(e.target.value); rememberSpeechLang(e.target.value); }}>
              {speechLanguages().map(([c, l]) => <option key={c} value={c}>{l}</option>)}
            </select>
          </>
        ) : <span className="xs muted">{KEYBOARD_TIP}</span>}
        <button type="button" className="btn btn-signal" data-testid="iv-send" disabled={busy || !text.trim()} onClick={send}>{busy && <Spinner />}{busy ? 'Checking…' : 'Get feedback'}</button>
      </div>
      {speech.error && <span className="small" role="alert" style={{ color: 'var(--danger)' }} data-testid="iv-mic-error">{speech.error} You can type your answer instead.</span>}
      {fb && <Feedback fb={fb} />}
      <div className="row between g8">
        <button type="button" className="btn btn-outline" disabled={i === 0} onClick={() => setI(i - 1)}>Previous</button>
        <button type="button" className="btn btn-outline" data-testid="iv-next" disabled={i === qs.length - 1} onClick={() => setI(i + 1)}>Next question</button>
      </div>
    </section>
  );
}

function Homework({ id, items }) {
  const [done, setDone] = useState(() => { try { return JSON.parse(localStorage.getItem(homeKey(id)) || '[]'); } catch { return []; } });
  const toggle = (k) => {
    const next = done.includes(k) ? done.filter((x) => x !== k) : [...done, k];
    setDone(next);
    try { localStorage.setItem(homeKey(id), JSON.stringify(next)); } catch { /* storage blocked */ }
  };
  return (
    <ul className="mlist" data-testid="iv-homework">
      {items.map((t) => <li key={t}><label className={`wk-item ${done.includes(t) ? 'on' : ''}`}><input type="checkbox" checked={done.includes(t)} onChange={() => toggle(t)} /><span>{t}</span></label></li>)}
    </ul>
  );
}

export default function MeInterview() {
  const { id } = useParams();
  const toast = useToast();
  const [m, setM] = useState(null);
  const [pack, setPack] = useState(undefined);
  const [acc, setAcc] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [intro, setIntro] = useState('sec60');
  const [practice, setPractice] = useState(null);
  const load = () => {
    jobAccess().then(setAcc);
    getMatch(id).then(setM).catch((e) => setErr(e.message));
    getInterview(id).then(setPack).catch((e) => (e.status === 404 ? setPack(null) : setErr(e.message)));
  };
  useEffect(load, [id]);
  const make = async () => {
    setBusy(true);
    try { setPack(await makeInterview(id)); } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  const saved = (qid, answer, r) => setPack((p) => ({ ...p, progress: r.progress, questions: p.questions.map((q) => (q.id === qid ? { ...q, practised: { answer, feedback: r.feedback, at: Date.now() } } : q)) }));
  const lockedGroups = useMemo(() => {
    if (!pack?.locked?.length) return '';
    const counts = {};
    pack.locked.forEach((q) => { counts[q.group] = (counts[q.group] || 0) + 1; });
    return Object.entries(counts).map(([g, n]) => `${n} × ${pack.groups[g]}`).join(' · ');
  }, [pack]);
  if (err) return <div className="mcard mcard-bad"><p role="alert" className="error" style={{ margin: 0 }}>{err}</p><Link to="/me/ats">Back to job match</Link></div>;
  if (!m || pack === undefined || !acc) return <Skel cards={2} label="Loading interview prep" />;
  const job = `${m.title || 'Job'}${m.company ? ` · ${m.company}` : ''}`;
  return (
    <>
      <MeHead title="Interview prep" sub={job} right={<Link className="btn btn-outline" to="/me/ats">Back to job match</Link>} />
      <Suspense fallback={null}><AiPlaceLesson place="interview" /></Suspense>
      {!pack ? (
        <section data-testid="iv-start">
          <Empty shape="handshake" tint="seeker" title={`Get ready for the ${m.title || 'interview'}`}
            action={<div className="stack g8" style={{ alignItems: 'center' }}><button type="button" className="btn btn-signal" data-testid="iv-make" disabled={busy} onClick={make}>{busy && <Spinner />}{busy ? 'Making your pack…' : 'Make my interview pack'}</button>{!acc.interview && <span className="xs muted">Free: the first 3 questions, with practice.</span>}</div>}>
            10 likely questions with answers built from your resume, “Tell me about yourself”, honest answers for your weak spots, questions to ask them, and practice with feedback.
          </Empty>
        </section>
      ) : (
        <div className="mgrid-2">
          <div className="mstack">
            <section className="mcard wk-ivtop">
              <div className="mspread">
                <span className="stack g4" style={{ minWidth: 0 }}><span className="mkicker">Your practice</span><strong className="wk-ivprog" data-testid="iv-progress">{pack.progress.done} of {pack.progress.total} practised</strong></span>
                {!practice && <button type="button" className="btn btn-signal" data-testid="iv-practise" onClick={() => setPractice(pack.questions.find((q) => !q.practised)?.id || pack.questions[0].id)}>Practise one question at a time</button>}
              </div>
              <Bar value={pack.progress.done} max={pack.progress.total || 1} label="Questions practised" showValue={false} tone="ok" />
              {pack.note && <span className="xs muted" role="note">{pack.note}</span>}
              <span className="xs muted"><mark className="gap">[Brackets]</mark> are gaps for you to fill with what really happened. Never add something you didn’t do.</span>
            </section>
            {practice && <Practice key={practice} id={id} pack={pack} start={practice} onSaved={saved} onClose={() => setPractice(null)} />}
            <section className="stack g8" aria-label="Questions">
              <h2 className="wk-h2">Likely questions</h2>
              {pack.questions.map((q, i) => <Question key={q.id} q={q} n={i + 1} groups={pack.groups} onPractise={(qid) => { setPractice(qid); window.scrollTo({ top: 0, behavior: 'smooth' }); }} />)}
              {pack.locked.length > 0 && (
                <div className="mcard mcard-accent" data-testid="iv-locked">
                  <strong className="small">{pack.locked.length} more questions in the Interview pack</strong>
                  <span className="xs muted">{lockedGroups}. Also: “Tell me about yourself” in 2 minutes, your weak spots, questions to ask, and the homework checklist.</span>
                  <PackOffer kind="interview" acc={acc} onBought={load} />
                </div>
              )}
            </section>
          </div>
          <div className="mstack">
            <section className="mcard" aria-label="Tell me about yourself" data-testid="iv-intro">
              <div className="mspread">
                <h2 className="mcard-title">Tell me about yourself</h2>
                <span className="segmented" role="tablist" aria-label="Intro length">
                  <button type="button" role="tab" aria-selected={intro === 'sec60'} onClick={() => setIntro('sec60')}>60 seconds</button>
                  <button type="button" role="tab" aria-selected={intro === 'min2'} disabled={!pack.intro.min2} onClick={() => setIntro('min2')}>2 minutes</button>
                </span>
              </div>
              <p className="wk-intro" data-testid="iv-intro-text">{pack.intro[intro] || pack.intro.sec60}</p>
            </section>
            {pack.unlocked && (
              <>
                <MeCard title="Weak spots: honest answers" icon={<IcAlert />} label="Weak spots" testid="iv-weak">
                  {pack.weak.map((w) => <div key={w.q} className="wk-weak"><strong className="small">{w.q}</strong><p className="small" style={{ margin: 0 }}><Gaps text={w.answer} /></p>{w.tip && <span className="xs muted">{w.tip}</span>}</div>)}
                </MeCard>
                <MeCard title="5 questions to ask them" icon="?" label="Questions to ask" testid="iv-ask">
                  <ol className="wk-ask">{pack.ask.map((a) => <li key={a}>{a}</li>)}</ol>
                </MeCard>
                <MeCard title="Company homework" icon={<IcCheckCircle />} label="Company homework">
                  <Homework id={id} items={pack.homework} />
                </MeCard>
              </>
            )}
            <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={make}>{busy && <Spinner />}Make the pack again (your practice is kept)</button>
          </div>
        </div>
      )}
    </>
  );
}
