// nm7 Courses, Excel for data analysts: Try it, one small task on the live sheet (LiveSheet.jsx): the lesson's tryIt
// (its own sheet, or the lesson's), the cell with the starter formula holding the classic mistake, the fill, the right
// formula. Every result cell is checked; right opens Practise.
import { useMemo } from 'react';
import LiveSheet from './LiveSheet';

export default function ExcelTryIt({ lesson, t, onSolved, solved }) {
  const task = useMemo(() => ({ ...lesson.tryIt, sheet: lesson.tryIt.sheet || lesson.sheet, sheets: lesson.tryIt.sheets || lesson.sheets }), [lesson]);
  return (
    <section className="mcard cx-try" aria-labelledby="xl-try-h" data-testid="xl-try">
      <h2 className="mcard-title" id="xl-try-h">{t('cx.try')}</h2>
      <p className="small" data-testid="xl-task">{task.task}</p>
      <LiveSheet task={task} t={t} solved={solved} rightKey="xl.correctTry" onRight={(tries) => onSolved(tries)} file={`${lesson.id}-try-it`} />
    </section>
  );
}
