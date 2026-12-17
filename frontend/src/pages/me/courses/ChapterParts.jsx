// nm7 Courses (PR L7): the chapter's two parts opened inside the lesson page from the playlist, never on another
// page: the Grand assignment (GrandAssignment.jsx GrandBody: the task, its tables, the SQL box and Check, judged on the
// server, 10 points once) and the Chapter quiz (Quiz.jsx QuizBody: 5 questions marked on the server, 4 of 5 passes, 10
// points once). Their own chunk, loaded when one of them opens.
import { chapterOf } from '../../../lib/lessons';
import { GrandBody } from './GrandAssignment';
import { QuizBody } from './Quiz';
import '../../../styles/course-exam.css';

export default function ChapterPart({ part, course, lesson, t, onDone }) {
  const ch = chapterOf(course, lesson.chapter);
  if (!ch) return null;
  if (part === 'grand') {
    return (
      <section className="mcard stack g12 ls-chpart" aria-labelledby="ls-grand-h" data-testid="ls-grand">
        <h2 className="mcard-title" id="ls-grand-h">Grand assignment: chapter {ch.n}, {ch.title}</h2>
        <GrandBody chapter={ch.id} onPassed={() => onDone?.({ grand: true })} />
      </section>
    );
  }
  return (
    <section className="mcard stack g12 ls-chpart" aria-labelledby="ls-chquiz-h" data-testid="ls-chquiz">
      <h2 className="mcard-title" id="ls-chquiz-h">Chapter quiz {ch.n}: {ch.title}</h2>
      {ch.quiz ? <QuizBody course={course.id} quizId={ch.quiz} t={t} onDone={(r) => onDone?.({ quiz: r })} /> : <p className="small muted">{t('cx.quizSoon')}</p>}
    </section>
  );
}
