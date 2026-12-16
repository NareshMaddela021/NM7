// nm7 Courses, My notes on a lesson (PR L1): a box under every step, closed until opened. Saved to the account
// (PUT /api/me/lessons/<id>/note, app/lessons/steps.py; up to 4000 characters, empty deletes them) and listed on My
// progress. Only the student sees them.
import { useState } from 'react';
import { IcChevronDown, IcChevronRight, IcEdit } from '../../../components/icons';
import { saveNote } from '../../../lib/lessons/stepStore';

export const NOTE_MAX = 4000;

export default function LessonNotes({ lessonId, note, t, onSaved }) {
  const [open, setOpen] = useState(!!note?.text);
  const [text, setText] = useState(note?.text || '');
  const [state, setState] = useState(''); // '' | 'saving' | 'saved' | 'failed'
  const save = async () => {
    setState('saving');
    try {
      const r = await saveNote(lessonId, text.slice(0, NOTE_MAX));
      setState('saved');
      onSaved?.(r?.note || null);
    } catch { setState('failed'); }
  };
  return (
    <section className="mcard mcard-tight ls-notes" data-testid="ls-notes">
      <button type="button" className="ls-notes-toggle" aria-expanded={open} onClick={() => setOpen((v) => !v)} data-testid="ls-notes-toggle">
        <IcEdit size={16} /><span className="ls-notes-t">{t('ls.notes')}</span>{open ? <IcChevronDown size={16} /> : <IcChevronRight size={16} />}
      </button>
      {open && (
        <div className="stack g8">
          <p className="xs muted">{t('ls.notesSub')}</p>
          <label className="sr-only" htmlFor={`ls-notes-${lessonId}`}>{t('ls.notes')}</label>
          <textarea id={`ls-notes-${lessonId}`} className="ls-notes-text" rows={4} maxLength={NOTE_MAX} value={text} placeholder={t('ls.notesPlace')}
            onChange={(e) => { setText(e.target.value); if (state) setState(''); }} data-testid="ls-notes-text" />
          <div className="row g8 wrap ls-notes-bar">
            <button type="button" className="btn btn-outline" onClick={save} disabled={state === 'saving'} data-testid="ls-notes-save">{t('ls.notesSave')}</button>
            <span className="xs muted" aria-live="polite" data-testid="ls-notes-state">
              {state === 'saved' ? t('ls.notesSaved') : state === 'failed' ? t('ls.notesFailed') : t('ls.notesLeft', { n: NOTE_MAX - text.length })}
            </span>
          </div>
        </div>
      )}
    </section>
  );
}
