// Write an essay (/me/practice/aptitude/essay/topic/:topicId): the topic and its prompt, a 20-minute timer, the essay
// box (EssayEditor: live word count, paragraph hints; paste is allowed in practice) and Send for feedback. The server
// checks it with AI when one of today's 3 checks is left, else saves it with the basic checks; the result shows here.
// When the timer ends the essay can still be sent (practice); the time taken is kept with it.
import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcSpark } from '../../../components/icons';
import { MINUTES, clock, wordCount } from '../../../lib/essay';
import { essayAvailable, listEssays, sendEssay } from '../../../lib/essay/api';
import { TestTimer } from './aptitude/parts';
import EssayEditor from './essay/EssayEditor';
import { EssayNotAvailable, Quota } from './EssayHome';
import { EssayResult } from './EssayView';
import '../../../styles/practice.css';
import '../../../styles/essay.css';

/** Seconds left of `total` since `start`, ticking every second. */
export function useCountdown(total, now = Date.now) {
  const start = useRef(now());
  const [left, setLeft] = useState(total);
  useEffect(() => {
    const tick = () => setLeft(Math.max(0, total - Math.floor((now() - start.current) / 1000)));
    tick();
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [total, now]);
  return { left, used: () => Math.min(6 * 3600, Math.floor((now() - start.current) / 1000)) };
}

export default function EssayWrite() {
  const { topicId } = useParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const timer = useCountdown(MINUTES * 60);
  useEffect(() => {
    if (!essayAvailable()) return undefined;
    let on = true;
    listEssays().then((r) => on && setData(r), (e) => on && setErr(e.message || 'The topic did not load. Check your connection.'));
    return () => { on = false; };
  }, []);
  const topic = data?.topics?.find((t) => t.id === topicId);
  const send = async () => {
    setBusy(true); setErr('');
    try { setResult(await sendEssay({ topicId, text, seconds: timer.used() })); } catch (e) { setErr(e.message || 'Your essay was not sent. Check your connection and try again.'); } finally { setBusy(false); }
  };
  const back = <Link className="px-back" to="/me/practice/aptitude/essay"><IcArrowLeft size={16} />Written English</Link>;
  if (!essayAvailable()) return <div className="stack g16">{back}<MeHead title="Written English" /><EssayNotAvailable /></div>;
  if (result) {
    return (
      <div className="stack g16">
        {back}
        <MeHead title="Your feedback" sub="Your essays and their feedback are only for you." />
        <EssayResult essay={result} onChange={setResult} />
        <div className="px-actions"><Link className="btn btn-outline" to="/me/practice/aptitude/essay">Write another essay</Link></div>
      </div>
    );
  }
  return (
    <div className="stack g16">
      {back}
      <MeHead title={topic?.title || 'Written English'} sub={topic?.prompt || ''} />
      {err && <p className="px-note bad" role="alert">{err}</p>}
      {!data && !err && <p className="muted" role="status">Loading the topic...</p>}
      {data && !topic && <p className="px-note bad" role="alert">This topic isn't here. Pick another one.</p>}
      {topic && (
        <>
          <div className="es-bar">
            <TestTimer left={timer.left} testid="es-left-time" />
            <Quota data={data} />
          </div>
          {timer.left === 0 && <p className="px-note" role="status" data-testid="es-time-up">Time is up ({clock(MINUTES * 60)}). In a real test your essay would be sent now. You can still send it.</p>}
          <EssayEditor value={text} onChange={setText} />
          <div className="px-actions">
            <button type="button" className="btn btn-signal" onClick={send} disabled={busy || !wordCount(text)} data-testid="es-send"><IcSpark size={16} />{busy ? 'Checking your essay...' : 'Send for feedback'}</button>
          </div>
        </>
      )}
    </div>
  );
}
