// A Programming basics checkpoint (/me/practice/basics/checkpoint/:topic): 5 questions (predict the output, spot the
// bug), answered together. 4 right passes: the topic badge and +10 points the first time (the server marks the
// answers again, app/seek/basics.py). After sending: right or wrong per question, with why. Try again any time.
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcCheck, IcStar, IcX } from '../../../components/icons';
import { BASICS_BASE, PASS_MARK, basicsTopicById, checkpointLang, checkpointOf, useBasicsLangs } from '../../../lib/basics';
import { BASICS_LANGS } from '../../../lib/coding/langs';
import { usePracticePrefs } from '../../../lib/practicePrefs';
import { submitCheckpoint } from '../../../lib/basicsStore';
import { CHECKPOINT_NOTE } from './problem/BasicsParts';
import '../../../styles/practice.css';

const LETTERS = ['A', 'B', 'C', 'D'];

/** The code of a question with line numbers (spot the bug questions talk about lines). */
export function NumberedCode({ code }) {
  return (
    <pre className="px-pre px-code pb-numbered" data-testid="pb-cp-code">
      {String(code).split('\n').map((line, k) => <span key={k} className="pb-line"><span className="pb-ln" aria-hidden="true">{k + 1}</span>{line || ' '}{'\n'}</span>)}
    </pre>
  );
}

export function Question({ q, k, pick, setPick, result }) {
  return (
    <fieldset className="px-card pb-cp-q" data-testid={`pb-cp-q-${k}`}>
      <legend className="small muted">Question {k + 1} of 5 · {q.kind === 'predict' ? 'Predict the output' : 'Spot the bug'}</legend>
      <strong>{q.q}</strong>
      <NumberedCode code={q.code} />
      <div className="stack g8" role="radiogroup" aria-label={`Question ${k + 1}`}>
        {q.options.map((o, j) => {
          const mark = result ? (j === q.answer ? 'ok' : j === pick ? 'bad' : '') : '';
          return (
            <label key={j} className={`pb-opt ${mark}`}>
              <input type="radio" name={`q${k}`} checked={pick === j} disabled={!!result} onChange={() => setPick(j)} data-testid={`pb-cp-${k}-${j}`} />
              <span className="pb-letter">{LETTERS[j]}</span>
              <pre className="pb-opt-text">{o}</pre>
              {mark === 'ok' && <IcCheck size={14} label="Right answer" />}
              {mark === 'bad' && <IcX size={14} label="Your answer" />}
            </label>
          );
        })}
      </div>
      {result && <p className={`px-note ${result === 'ok' ? 'ok' : 'bad'}`}>{result === 'ok' ? 'Right. ' : 'Not this time. '}{q.why}</p>}
    </fieldset>
  );
}

export default function BasicsCheckpoint() {
  const { topic: tid } = useParams();
  const t = basicsTopicById(tid);
  const [prefs, setPrefs] = usePracticePrefs();
  useBasicsLangs(t ? t.id : null); // the questions in C, C++, Java and JavaScript load now
  const langs = BASICS_LANGS.filter((l) => t?.checkpoint?.[l.id]);
  const lang = checkpointLang(t, prefs.lang);
  const qs = checkpointOf(t, lang);
  const [picks, setPicks] = useState(() => qs.map(() => -1));
  const [res, setRes] = useState(null);
  const [shownLang, setShownLang] = useState(lang);
  if (shownLang !== lang) { setShownLang(lang); setPicks(qs.map(() => -1)); setRes(null); } // new language: new questions
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  if (!t || !qs.length) {
    return (
      <div className="stack g16">
        <Link className="px-back" to={BASICS_BASE}><IcArrowLeft size={16} />Programming basics</Link>
        <MeHead title="Checkpoint not found" sub="Pick a topic from the list." />
      </div>
    );
  }
  const ready = picks.every((x) => x >= 0);
  const send = async () => {
    setBusy(true); setError('');
    try { setRes(await submitCheckpoint(t.id, lang, picks)); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };
  const again = () => { setPicks(qs.map(() => -1)); setRes(null); };
  return (
    <div className="stack g20">
      <Link className="px-back" to={`${BASICS_BASE}?topic=${t.id}`}><IcArrowLeft size={16} />{t.name}</Link>
      <MeHead title={`Checkpoint: ${t.name}`} sub={CHECKPOINT_NOTE} />
      {langs.length > 1 && (
        <label className="row g8 small">
          <span>Language</span>
          <select className="input" value={lang} onChange={(e) => setPrefs({ lang: e.target.value })} data-testid="pb-cp-lang">
            {langs.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
          </select>
        </label>
      )}
      {qs.map((q, k) => <Question key={`${k}-${res ? 1 : 0}`} q={q} k={k} pick={picks[k]} setPick={(j) => setPicks(picks.map((x, i) => (i === k ? j : x)))} result={res ? (res.results[k] ? 'ok' : 'bad') : null} />)}
      {error && <p className="error" role="alert">{error}</p>}
      {res ? (
        <section className="px-card" data-testid="pb-cp-result" role="status">
          <strong className="px-card-title">{res.right} of {res.total} right</strong>
          {res.passed
            ? <p className="px-note ok" data-testid="pb-cp-passed"><IcStar size={16} /> Passed. {res.firstPass ? `You earned the ${t.name} badge${res.points ? ` and ${res.points} points` : ''}.` : 'You already have this badge.'}{res.certificate ? ' That was the last one: you earned the Programming basics certificate.' : ''}</p>
            : <p className="px-note bad" data-testid="pb-cp-failed">You need {PASS_MARK} right to pass. Read the answers above, then try again.</p>}
          <span className="row g8 wrap">
            <button type="button" className="btn btn-outline" onClick={again} data-testid="pb-cp-again">Try again</button>
            <Link className="btn btn-ink" to={`${BASICS_BASE}?topic=${t.id}`}>Back to {t.name}</Link>
          </span>
        </section>
      ) : <button type="button" className="btn btn-signal pp-self" disabled={!ready || busy} onClick={send} data-testid="pb-cp-send">{busy ? 'Checking...' : ready ? 'Check my answers' : 'Answer all 5 to check'}</button>}
    </div>
  );
}
