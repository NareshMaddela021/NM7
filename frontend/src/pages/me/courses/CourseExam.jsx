// nm7 Courses (PR L3), the course exam (/me/courses/:course/exam). Before a try: how it works (questions, minutes,
// the 85% pass mark, 3 tries 24 hours apart), my earlier tries with the chapters to revise, the certificate once passed,
// and Start. During a try: the time left (the server's deadline and clock, never this device's), every question on one
// page, multiple choice saved as it is picked and practical queries saved with Save (Run tries one on the question's
// tables in this browser; leaving the box saves it too). At 0:00 it submits by itself; the server would refuse a later answer anyway. After: the score,
// passed or not, the chapters to revise. The questions come from the server without their answers
// (lib/lessons/exam, backend app/lessons/exams.py).
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcAlert, IcArrowLeft, IcCap, IcCheckCircle, IcClock, IcInfo, IcLock, IcUpload } from '../../../components/icons';
import { courseById } from '../../../lib/lessons';
import { useExamT } from '../../../lib/lessons/exam/pageStrings';
import {
  answeredCount, clockOffset, clockText, loadExam, lockedNext, lowTime, msLeft, reviseChapters, saveAnswer, startExam, submitExam, whenText,
} from '../../../lib/lessons/exam';
import { SqlBox, TaskTables } from './ExamParts';
import { CertLink } from '../CourseCertCard';
import '../../../styles/courses.css';
import '../../../styles/course-exam.css';

export default function CourseExam({ courseId }) {
  const { course: param } = useParams();
  const id = courseId || param; // the SQL course mode passes its course (PR CM1); the other courses' route gives it
  const t = useExamT();
  const course = courseById(id);
  const [d, setD] = useState(undefined); // the server's view; null: no exam
  const [err, setErr] = useState('');
  const [note, setNote] = useState('');
  const load = useCallback(() => loadExam(id).then((r) => setD(r || null), (e) => { if (e.status === 404) setD(null); else setErr(e.message); }), [id]);
  useEffect(() => { setD(undefined); setErr(''); load(); }, [load]);
  const back = <Link className="px-back" to={`/me/courses/${id}`}><IcArrowLeft size={16} />{t('ex.back')}</Link>;
  const title = t('ex.examOf', { c: course?.title || d?.title || id });
  if (d === undefined && !err) return <div className="stack g16">{back}<MeHead title={title} /><p className="muted" role="status">{t('ex.loading')}</p></div>;
  if (err && !d) return <div className="stack g16">{back}<MeHead title={title} /><p className="error" role="alert">{err}</p></div>;
  if (!d) return <div className="stack g16">{back}<MeHead title={title} /><p className="mcard mcard-tight" data-testid="ex-none">{t('ex.none')}</p></div>;
  return (
    <div className="stack g16" data-testid="ex-page">
      {back}
      <MeHead title={title} />
      {d.paper
        ? <Paper key={d.paper.n} course={id} d={d} t={t} onDone={(r, msg) => { setNote(msg || ''); setD(r); }} onGone={load} />
        : <Before course={course} d={d} t={t} note={note} onStarted={(r) => { setNote(''); setD(r); }} />}
    </div>
  );
}

/** The start screen: the rules, my tries, the certificate, Start. */
function Before({ course, d, t, note, onStarted }) {
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const start = async () => {
    setBusy(true); setErr('');
    try { onStarted(await startExam(d.course)); } catch (e) { setErr(e.message); setBusy(false); }
  };
  const last = d.last;
  return (
    <>
      {note && <p className="cx-feedback cx-feedback-hint" role="status" data-testid="ex-note"><IcInfo size={18} /><span>{note}</span></p>}
      {last && <Result course={course} r={last} passMark={d.passMark} t={t} />}
      {d.certificate && (
        <section className="mcard stack g8" data-testid="ex-cert">
          <span className="row g8"><IcCap size={18} /><strong>{t('cx.cert')}</strong></span>
          <span className="small">{t('ex.certByExam', { p: d.certificate.percent })}</span>
          <CertLink code={d.certificate.code} url={d.certificate.verifyUrl} t={t} />
        </section>
      )}
      <section className="mcard stack g12" aria-labelledby="ex-rules-h" data-testid="ex-rules">
        <h2 className="mcard-title" id="ex-rules-h">{t('ex.rules')}</h2>
        <ul className="ex-rules">
          <li>{t('ex.ruleCount', { n: d.count })}</li>
          <li>{t('ex.ruleTime', { m: d.minutes })}</li>
          <li>{t('ex.rulePass', { p: d.passMark, k: d.practicalMarks })}</li>
          <li>{t('ex.ruleTries', { n: d.tries, h: d.waitHours })}</li>
          <li>{t('ex.ruleSave')}</li>
          <li>{t('ex.ruleCert')}</li>
        </ul>
        {d.locked && <Locked course={course} d={d} t={t} />}
        {d.canStart && !d.locked && (
          <div className="stack g8">
            <label className="sh-check"><input type="checkbox" checked={ready} onChange={(e) => setReady(e.target.checked)} data-testid="ex-ready" />{t('ex.ready')}</label>
            <button type="button" className="btn btn-signal ex-self" onClick={start} disabled={!ready || busy} data-testid="ex-start">{busy ? t('ex.starting') : t('ex.start', { n: d.used + 1, m: d.tries })}</button>
          </div>
        )}
        {!d.canStart && d.why === 'wait' && <p className="small" data-testid="ex-wait"><IcClock size={16} /> {t('ex.wait', { d: whenText(d.nextAt) })}</p>}
        {!d.canStart && d.why === 'no_tries' && <p className="small" data-testid="ex-no-tries">{t('ex.noTries', { n: d.tries })}</p>}
        {!d.canStart && d.why === 'passed' && <p className="small" data-testid="ex-passed-already">{t('ex.passedAlready')}</p>}
        {err && <p className="error" role="alert">{err}</p>}
      </section>
      {d.results?.length > 1 && (
        <section className="mcard stack g8" data-testid="ex-tries">
          <h2 className="mcard-title">{t('ex.earlier')}</h2>
          <ul className="ex-rules">{d.results.map((r) => <li key={r.n}>{t('ex.result', { n: r.n, p: r.percent })}, {r.passed ? t('ex.passed').toLowerCase() : t('ex.failed').toLowerCase()}</li>)}</ul>
        </section>
      )}
    </>
  );
}

/** The exam is locked until every chapter is complete (the server refuses Start too): how many are, and the next item. */
function Locked({ course, d, t }) {
  const done = d.chapters_done || 0;
  const total = d.chapters_total || 0;
  const next = lockedNext(course, d.next);
  const label = next && (next.kind === 'grand' ? t('ex.nextGrand', { n: next.n, t: next.title })
    : next.kind === 'quiz' ? t('ex.nextQuiz', { n: next.n, t: next.title }) : t('ex.nextLesson', { t: next.title }));
  return (
    <div className="stack g8" data-testid="ex-locked">
      <strong className="row g8"><IcLock size={18} />{t('ex.locked')}</strong>
      <span className="small muted">{t('ex.lockedLine')}</span>
      <span className="small" data-testid="ex-locked-progress">{t('ex.lockedProgress', { d: done, n: total })}</span>
      <progress className="ex-lock-bar" max={total || 1} value={done} aria-label={t('ex.lockedProgress', { d: done, n: total })} />
      {next && <span className="small">{t('ex.lockedNext')}: <Link to={next.path} data-testid="ex-locked-next">{label}</Link></span>}
      <button type="button" className="btn btn-signal ex-self" disabled data-testid="ex-start">{t('ex.start', { n: d.used + 1, m: d.tries })}</button>
    </div>
  );
}

/** A finished try: score, passed or not, the chapters to revise. */
function Result({ course, r, passMark, t }) {
  const revise = reviseChapters(course, r.revise);
  return (
    <section className="mcard stack g8" data-testid="ex-result" data-passed={r.passed || undefined}>
      <span className="row g8 wrap"><strong className="row g8">{r.passed ? <IcCheckCircle size={20} /> : <IcAlert size={20} />}{t('ex.result', { n: r.n, p: r.percent })}</strong><span className={`mchip ${r.passed ? 'mchip-accent' : ''}`}>{r.passed ? t('ex.passed') : t('ex.failed')}</span></span>
      <span className="small">{t('ex.marks', { e: r.earned, t: r.total })}{r.passed ? '' : `. ${t('ex.needed', { p: passMark })}`}</span>
      {r.auto && <span className="xs muted">{t('ex.autoSubmitted')}</span>}
      {!r.passed && revise.length > 0 && (
        <div className="stack g4" data-testid="ex-revise">
          <strong className="small">{t('ex.revise')}</strong>
          <span className="xs muted">{t('ex.reviseNote')}</span>
          <ul className="ex-rules">{revise.map((c) => <li key={c.id}><Link to={`/me/courses/${course?.id}`}>{t('ex.chapter', { n: c.n, t: c.title })}</Link></li>)}</ul>
        </div>
      )}
    </section>
  );
}

/** The running try. */
function Paper({ course, d, t, onDone, onGone }) {
  const p = d.paper;
  const [answers, setAnswers] = useState(p.answers || {});
  const [state, setState] = useState({}); // qid -> 'saving' | 'saved' | 'error'
  const [left, setLeft] = useState(() => msLeft(p.deadline, clockOffset(p.serverNow)));
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const offset = useRef(clockOffset(p.serverNow));
  const sent = useRef(false);
  const finish = useCallback(async (auto) => {
    if (sent.current) return;
    sent.current = true;
    setBusy(true); setErr('');
    try { onDone(await submitExam(course), auto ? t('ex.timeUp') : ''); } catch (e) {
      if (e.code === 'not_open') { onGone(); return; } // submitted already (another tab, or by the server)
      sent.current = false; setBusy(false); setErr(e.message);
    }
  }, [course, onDone, onGone, t]);
  useEffect(() => {
    const tick = () => {
      const ms = msLeft(p.deadline, offset.current);
      setLeft(ms);
      if (ms <= 0) finish(true);
    };
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [p.deadline, finish]);
  const save = async (q, value) => {
    setState((s) => ({ ...s, [q.id]: 'saving' }));
    try {
      const r = await saveAnswer(course, q.type === 'mcq' ? { id: q.id, choice: value } : { id: q.id, sql: value });
      offset.current = clockOffset(r.serverNow);
      setState((s) => ({ ...s, [q.id]: 'saved' }));
    } catch (e) {
      if (e.code === 'time_up') { onGone(); return; }
      setState((s) => ({ ...s, [q.id]: 'error' }));
    }
  };
  const pick = (q, k) => { setAnswers((a) => ({ ...a, [q.id]: k })); save(q, k); };
  const n = p.questions.length;
  return (
    <>
      <div className="ex-bar" data-low={lowTime(left) || undefined} data-testid="ex-bar">
        <span className="ex-clock" role="timer" aria-label={t('ex.timeLeft')}><IcClock size={18} /><strong data-testid="ex-clock">{clockText(left)}</strong></span>
        <span className="small" data-testid="ex-answered">{t('ex.answered', { a: answeredCount(p.questions, answers), n })}</span>
        <button type="button" className="btn btn-signal btn-sm" onClick={() => setConfirm(true)} disabled={busy} data-testid="ex-submit"><IcUpload size={16} />{t('ex.submit')}</button>
      </div>
      {confirm && !busy && (
        <div className="mcard mcard-tight stack g8" role="alertdialog" aria-label={t('ex.submit')} data-testid="ex-confirm">
          <span>{t('ex.submitSure')}</span>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-signal" onClick={() => finish(false)} data-testid="ex-submit-yes">{t('ex.submitYes')}</button>
            <button type="button" className="btn btn-outline" onClick={() => setConfirm(false)}>{t('ex.submitNo')}</button>
          </div>
        </div>
      )}
      {busy && <p className="muted" role="status" data-testid="ex-marking">{t('ex.submitting')}</p>}
      {err && <p className="error" role="alert">{err}</p>}
      <ol className="ex-questions">
        {p.questions.map((q, k) => (
          <li key={q.id} className="mcard stack g12" data-testid={`ex-q-${k + 1}`}>
            <span className="row g8 wrap"><strong>{t('ex.question', { n: k + 1 })}</strong>{q.type === 'practical' && <span className="mchip">{t('ex.practical')}</span>}<SaveState s={state[q.id]} t={t} /></span>
            {q.type === 'mcq'
              ? (
                <fieldset className="ex-options">
                  <legend>{q.q}</legend>
                  {q.options.map((o, j) => (
                    <label key={j} className="ex-option" data-on={answers[q.id] === j || undefined}>
                      <input type="radio" name={q.id} checked={answers[q.id] === j} onChange={() => pick(q, j)} disabled={busy} data-testid={`ex-q-${k + 1}-o${j}`} />
                      <span>{o}</span>
                    </label>
                  ))}
                </fieldset>
              )
              : <Practical q={q} k={k} value={answers[q.id] ?? q.starter} t={t} disabled={busy}
                onChange={(v) => setAnswers((a) => ({ ...a, [q.id]: v }))} onSave={(v) => save(q, v)} />}
          </li>
        ))}
      </ol>
    </>
  );
}

function SaveState({ s, t }) {
  if (!s) return null;
  if (s === 'error') return <span className="xs ex-unsaved" role="alert">{t('ex.notSaved')}</span>;
  return <span className="xs muted" role="status">{s === 'saving' ? t('ex.saving') : t('ex.saved')}</span>;
}

function Practical({ q, k, value, onChange, onSave, t, disabled }) {
  return (
    <div className="stack g12">
      <p className="ex-prompt">{q.prompt}</p>
      <TaskTables tables={q.tables} t={t} testid={`ex-q-${k + 1}-tables`} />
      <div className="stack g4">
        <strong className="small">{t('ex.checked')}</strong>
        <ul className="ex-rules xs">{q.checks.map((c) => <li key={c}>{c}</li>)}</ul>
      </div>
      <SqlBox id={`ex-q-${k + 1}`} tables={q.tables} value={value} onChange={onChange} onBlur={() => value.trim() && onSave(value)} t={t} disabled={disabled}>
        <button type="button" className="btn btn-signal" onClick={() => onSave(value)} disabled={disabled || !value.trim()} data-testid={`ex-q-${k + 1}-save`}>{t('ex.saveQuery')}</button>
      </SqlBox>
      <span className="xs muted">{t('ex.runNote')}</span>
    </div>
  );
}
