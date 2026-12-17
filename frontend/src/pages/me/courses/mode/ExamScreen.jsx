// SQL course mode (PR CM1), screen f) Course exam: the course exam page (CourseExam.jsx, PR L3), which shows the
// locked page while the server says so (PR #593: how many chapters are complete and the next item to finish). Without
// a server (the preview build) the same lock is shown from this browser's progress: the chapters complete and the
// first item not done.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcLock } from '../../../../components/icons';
import { loadExam } from '../../../../lib/lessons/exam';
import CourseExam from '../CourseExam';
import { firstOpen } from './items';

export default function ExamScreen({ course, items, progress }) {
  const [server, setServer] = useState(undefined); // the exam from the server, or null (none: the preview build)
  useEffect(() => { let on = true; loadExam(course.id).then((x) => on && setServer(x || null), () => on && setServer(true)); return () => { on = false; }; }, [course.id]);
  if (server === undefined) return <div className="cm-wait" aria-busy="true" />;
  if (server) return <div className="cm-reading-wide" data-testid="cm-exam"><CourseExam courseId={course.id} /></div>;
  const ex = progress.exam;
  const next = firstOpen(items, progress.isDone);
  return (
    <div className="cm-card cm-reading" data-testid="cm-exam">
      {ex.locked
        ? (
          <div className="stack g8" data-testid="ex-locked">
            <strong className="row g8"><IcLock size={18} />Locked: finish all chapters to open the exam</strong>
            <span className="small muted">Every lesson with all its steps, every grand assignment and every chapter quiz opens the exam.</span>
            <span className="small" data-testid="ex-locked-progress">{ex.chapters_done} of {ex.chapters_total} chapters complete</span>
            <progress className="ex-lock-bar" max={ex.chapters_total || 1} value={ex.chapters_done} aria-label={`${ex.chapters_done} of ${ex.chapters_total} chapters complete`} />
            {next && next.kind !== 'exam' && <span className="small">Next to finish: <Link to={next.path} data-testid="ex-locked-next">{next.lessonTitle ? `${next.display} ${next.lessonTitle}: ${next.title}` : next.title}</Link></span>}
          </div>
        )
        : <p data-testid="ex-open-local">Every chapter is complete. The course exam opens on your account once you are signed in.</p>}
    </div>
  );
}
