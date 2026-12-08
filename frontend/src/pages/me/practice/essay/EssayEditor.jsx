// The essay box shared by Written English practice and the mock tests' essay section: plain text, a live word count
// against the 200 to 300 word target, and hints for paragraphs (required), bullets (discouraged) and very long
// sentences. `noPaste` (the mock test) stops pasting into the box and says why; practice allows paste. The timer is the
// caller's (practice: its own 20 minutes; the mock test: the section's server clock).
import { useState } from 'react';
import { IcInfo } from '../../../../components/icons';
import { MAX_CHARS, PASTE_OFF, editorHints, wordsLine, wordCount } from '../../../../lib/essay';
import '../../../../styles/essay.css';

export default function EssayEditor({ value, onChange, noPaste = false, disabled = false, label = 'Your essay', testid = 'es-box' }) {
  const [pasteNote, setPasteNote] = useState(false);
  const n = wordCount(value);
  const line = wordsLine(n);
  const hints = editorHints(value);
  const onPaste = noPaste ? (e) => { e.preventDefault(); setPasteNote(true); } : undefined;
  return (
    <div className="stack g8 es-editor">
      <label className="small" htmlFor={testid}><strong>{label}</strong></label>
      <textarea
        id={testid}
        className="es-box"
        value={value}
        onChange={(e) => onChange(e.target.value.slice(0, MAX_CHARS))}
        onPaste={onPaste}
        disabled={disabled}
        rows={14}
        spellCheck={!noPaste}
        autoComplete="off"
        placeholder="Write in paragraphs. Leave a line between them."
        data-testid={testid}
        aria-describedby={`${testid}-count`}
      />
      <span id={`${testid}-count`} className="small" data-ok={line.ok || undefined} data-testid={`${testid}-count`} aria-live="polite">{line.text}</span>
      {pasteNote && <p className="px-note" role="status" data-testid={`${testid}-paste`}><IcInfo size={16} /> {PASTE_OFF}</p>}
      {hints.length > 0 && (
        <ul className="es-hints" data-testid={`${testid}-hints`}>
          {hints.map((h) => <li key={h} className="xs muted">{h}</li>)}
        </ul>
      )}
    </div>
  );
}
