// SQL course mode (PR CM1): a chapter's Grand assignment (GrandAssignment.jsx GrandBody: the task, its tables, the SQL
// box and Check, judged on the server, 10 points once) and its Chapter quiz (Quiz.jsx QuizBody: 5 questions marked on
// the server, 4 of 5 passes, 10 points once), each on its own screen, as before inside the lesson page (PR L7).
import { useStepT } from '../../../../lib/lessons/stepStrings';
import { GrandBody } from '../GrandAssignment';
import { QuizBody } from '../Quiz';
import '../../../../styles/course-exam.css';

export default function ChapterScreen({ item, course, progress }) {
  const t = useStepT();
  if (item.kind === 'grand') {
    return (
      <div className="cm-reading-wide" data-testid="cm-grand">
        <GrandBody chapter={item.chapterId} onPassed={() => { progress?.markGrand?.(item.chapter); progress?.reload?.(); }} />
      </div>
    );
  }
  return (
    <div className="cm-reading-wide" data-testid="cm-chquiz">
      <section className="mcard stack g12">
        {item.quizId ? <QuizBody course={course.id} quizId={item.quizId} t={t} onDone={() => progress?.reload?.()} /> : <p className="small muted">{t('cx.quizSoon')}</p>}
      </section>
    </div>
  );
}
