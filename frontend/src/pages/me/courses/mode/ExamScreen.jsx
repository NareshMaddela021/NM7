// SQL course mode (PR CM1), screen f) Course exam: while the exam is locked (PR #593's lock fields: how many chapters
// are complete), the mock's locked card with the next item to finish; once open, the course exam page (CourseExam.jsx). Without
// a server (the preview build) the same lock is shown from this browser's progress: the chapters complete and the
// first item not done.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcLock } from '../../../../components/icons';
import { loadExam } from '../../../../lib/lessons/exam';
import CourseExam from '../CourseExam';
import { firstOpen } from './items';

export default function ExamScreen({ course, items, progress }) {
  const [server, setServer] = useState(undefined); // the exam from the server, or null (none: the preview build)
  useEffect(() => { let on = true; loadExam(course.id).then((x) => on && setServer(x || null), () => on && setServer(true)); return () => { on = false; }; }, [course.id]);
  if (server === undefined) return <div className="cm-wait" aria-busy="true" />;
  // with a server, its exam page decides (#593's lock fields); without one (the preview build), this browser's progress
  const ex = server ? (typeof server === 'object' ? server : {}) : progress.exam;
  const next = firstOpen(items, progress.isDone);
  if (ex?.locked && !ex?.passed) {
    return (
      <div className="cm-card cm-read cm-exam-lock" data-testid="cm-exam">
        <div data-testid="ex-locked">
          <IcLock size={44} className="cm-exam-ic" />
          <h1>Course exam is locked</h1>
          <p>Finish every lesson, grand assignment and chapter quiz to open it.</p>
          <p><b data-testid="ex-locked-progress">{ex.chapters_done ?? 0} of {ex.chapters_total ?? 10} chapters complete</b></p>
          {next && next.kind !== 'exam' && <Link className="cm-btn cm-btn-p" to={next.path} data-testid="ex-locked-next">Next to finish: {next.title}<IcArrowRight size={15} /></Link>}
        </div>
      </div>
    );
  }
  if (server) return <div className="cm-reading-wide" data-testid="cm-exam"><CourseExam courseId={course.id} /></div>;
  return <div className="cm-card cm-read" data-testid="cm-exam"><p data-testid="ex-open-local">Every chapter is complete. The course exam opens on your account once you are signed in.</p></div>;
}
