// One of my essays (/me/practice/aptitude/essay/:id): the topic, what I wrote and its feedback (EssayFeedback). A
// saved essay that was not checked offers "Check now" when an AI check is left today, else "Check tomorrow" (the
// server then checks it the next time it is opened on a day with a check left). A queued essay is checked by the
// server when this page opens, if a check is left.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcCalendar, IcSpark } from '../../../components/icons';
import { FALLBACK } from '../../../lib/essay';
import { checkEssay, essayAvailable, getEssay, queueEssay } from '../../../lib/essay/api';
import EssayFeedback from './essay/EssayFeedback';
import SharePrompt from '../../../components/SharePrompt';
import { EssayNotAvailable, Quota } from './EssayHome';
import '../../../styles/practice.css';
import '../../../styles/essay.css';

/** The essay and its feedback, with Check now / Check tomorrow for a saved one. `onChange(essay)` after an action.
 *  Once the AI checked it (live only): Share my score (a card to friends inside nm7, or a public card). */
export function EssayResult({ essay, onChange }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const act = async (fn) => {
    setBusy(true); setErr('');
    try { onChange(await fn(essay.id)); } catch (e) { setErr(e.message || 'That did not work. Try again.'); } finally { setBusy(false); }
  };
  const canCheck = essay.aiOn !== false && essay.left > 0;
  const waiting = essay.state === 'queued' || essay.state === 'saved';
  return (
    <div className="stack g16" data-testid="es-result">
      <section className="px-card stack g8">
        <strong className="px-card-title">{essay.topic?.title}</strong>
        {essay.topic?.prompt && <p className="small muted es-prompt">{essay.topic.prompt}</p>}
        <p className="es-text" data-testid="es-text">{essay.text}</p>
        <Quota data={essay} />
      </section>
      {essay.state === 'saved' && (
        <div className="px-actions" data-testid="es-actions">
          {canCheck
            ? <button type="button" className="btn btn-signal" onClick={() => act(checkEssay)} disabled={busy} data-testid="es-check-now"><IcSpark size={16} />{busy ? 'Checking...' : 'Check now'}</button>
            : <button type="button" className="btn btn-outline" onClick={() => act(queueEssay)} disabled={busy} data-testid="es-check-tomorrow"><IcCalendar size={16} />Check tomorrow</button>}
        </div>
      )}
      {err && <p className="px-note bad" role="alert">{err}</p>}
      <EssayFeedback feedback={essay.feedback} basic={essay.basic} note={essay.note || (waiting && essay.aiOn === false ? FALLBACK : '')} waiting={waiting} />
      {essay.state === 'checked' && essay.overall != null && <SharePrompt what={{ kind: 'essay', item: essay.id }} label="Share my score" testid="es-share" />}
    </div>
  );
}

export default function EssayView() {
  const { id } = useParams();
  const [essay, setEssay] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    if (!essayAvailable()) return undefined;
    let on = true;
    setEssay(null); setErr('');
    getEssay(id).then((r) => on && setEssay(r), (e) => on && setErr(e.message || 'The essay did not load.'));
    return () => { on = false; };
  }, [id]);
  return (
    <div className="stack g16">
      <Link className="px-back" to="/me/practice/aptitude/essay"><IcArrowLeft size={16} />Written English</Link>
      <MeHead title="Your essay" sub="Your essays and their feedback are only for you." />
      {!essayAvailable() ? <EssayNotAvailable />
        : err ? <p className="px-note bad" role="alert">{err}</p>
          : !essay ? <p className="muted" role="status">Loading your essay...</p>
            : <EssayResult essay={essay} onChange={setEssay} />}
    </div>
  );
}
