// The essay section of a mock company test (Infosys- and Wipro-style): the topic and its prompt, the essay box
// (EssayEditor) with paste turned off, as in a real test, and Submit section with a confirm. The text autosaves to the
// server a moment after typing stops, and before Submit or when the time is up (the page's flushers). The time is the
// section's server clock in the bar above. The AI feedback comes in the report, once the test is over.
import { useEffect, useRef, useState } from 'react';
import { wordCount } from '../../../../lib/essay';
import EssayEditor from '../essay/EssayEditor';
import useFlusher from './useFlusher';
import '../../../../styles/essay.css';

const SAVE_AFTER_MS = 1500;

export default function EssaySection({ section, onSave, onSubmit, last, busy, flushers }) {
  const es = section.essay || {};
  const [text, setText] = useState(es.text || '');
  const [confirm, setConfirm] = useState(false);
  const timer = useRef(null);
  const pending = useRef(null);
  const flush = () => { if (pending.current !== null) { clearTimeout(timer.current); onSave({ text: pending.current }); pending.current = null; } };
  useEffect(() => () => flush(), []); // eslint-disable-line react-hooks/exhaustive-deps
  useFlusher(flushers, flush);
  const change = (t) => {
    setText(t);
    pending.current = t;
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, SAVE_AFTER_MS);
  };
  const n = wordCount(text);
  return (
    <div className="stack g12" data-testid="mk-essay">
      <section className="px-card stack g8">
        <span className="small muted">Essay · {es.target ? `${es.target[0]} to ${es.target[1]} words` : '200 to 300 words'} · in paragraphs</span>
        <strong className="px-card-title" data-testid="mk-essay-topic">{es.topic?.title}</strong>
        {es.topic?.prompt && <p className="small es-prompt">{es.topic.prompt}</p>}
      </section>
      <EssayEditor value={text} onChange={change} noPaste testid="mk-essay-box" />
      {confirm ? (
        <div className="pp-confirm" role="alertdialog" aria-label={`Submit ${section.name}?`} data-testid="mk-confirm">
          <p><strong>Submit {section.name} now?</strong> Your essay has {n} {n === 1 ? 'word' : 'words'}. You cannot come back to this section. {last ? 'This ends the test.' : 'The next section starts right away.'}</p>
          <div className="px-actions">
            <button type="button" className="btn btn-signal" onClick={() => { flush(); onSubmit(); }} disabled={busy} data-testid="mk-confirm-yes">{busy ? 'Submitting...' : 'Yes, submit'}</button>
            <button type="button" className="btn btn-outline" onClick={() => setConfirm(false)}>Keep going</button>
          </div>
        </div>
      ) : (
        <div className="px-actions">
          <button type="button" className="btn btn-outline" onClick={() => setConfirm(true)} disabled={busy} data-testid="mk-submit">Submit section</button>
        </div>
      )}
    </div>
  );
}
