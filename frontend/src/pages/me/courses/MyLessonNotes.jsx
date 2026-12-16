// nm7 Courses, My notes listed on My progress (PR L1): every lesson note I wrote (LessonNotes.jsx), newest first, with
// the course and lesson and a link back to the lesson. Only I see them (GET /api/me/lessons/notes). Its own chunk:
// My progress loads it after its own numbers. Shows nothing when there are no notes and nothing could be loaded.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcEdit } from '../../../components/icons';
import { courseById, lessonPath } from '../../../lib/lessons';
import { loadNotes } from '../../../lib/lessons/stepStore';
import { useStepT } from '../../../lib/lessons/stepStrings';

const day = (ms) => (ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '');

export default function MyLessonNotes() {
  const t = useStepT();
  const [notes, setNotes] = useState(null);
  useEffect(() => {
    let on = true;
    loadNotes().then((n) => on && setNotes(n), () => on && setNotes([]));
    return () => { on = false; };
  }, []);
  if (!notes) return null;
  return (
    <section className="mcard" aria-labelledby="ls-mynotes-h" data-testid="pr-lesson-notes">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcEdit /></span>
        <span className="mcard-ht"><h2 className="mcard-title" id="ls-mynotes-h">{t('ls.myNotes')}</h2><span className="mcard-sub">{t('ls.myNotesSub')}</span></span>
      </header>
      {notes.length === 0 ? <p className="small muted" data-testid="pr-notes-none">{t('ls.myNotesNone')}</p> : (
        <ul className="ls-mynotes">
          {notes.map((n) => {
            const c = courseById(n.course);
            const l = c?.lessons.find((x) => x.id === n.lesson);
            return (
              <li key={n.lesson} data-testid={`pr-note-${n.lesson}`}>
                <span className="small muted">{c?.title || n.course} · {day(n.updatedAt)}</span>
                <strong>{l?.title || n.lesson}</strong>
                <p className="small">{n.text}</p>
                {l?.live && <Link className="small row g4" to={lessonPath(c.id, l.id)}>{t('ls.openLesson')}<IcArrowRight size={14} /></Link>}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
