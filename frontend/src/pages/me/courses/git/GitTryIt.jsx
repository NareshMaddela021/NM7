// nm7 Courses, Git and GitHub basics, Try it: the lesson's task in the safe practice terminal (GitTerminal.jsx). Every
// goal reached tells the page (onSolved with the number of commands typed), which opens Practise.
import GitTerminal from './GitTerminal';

export default function GitTryIt({ lesson, t, onSolved, solved }) {
  const task = lesson.tryIt;
  return (
    <section className="mcard cx-try gx-try" aria-labelledby="gx-try-h" data-testid="gx-try">
      <h2 className="mcard-title" id="gx-try-h">{t('cx.try')}</h2>
      <p className="small" data-testid="gx-try-task">{task.text}</p>
      <GitTerminal task={task} t={t} solvedBefore={solved} onSolved={(n) => onSolved?.(n)} />
      {solved && <p className="small muted" data-testid="gx-try-next">{t('gx.tryDone')}</p>}
    </section>
  );
}
