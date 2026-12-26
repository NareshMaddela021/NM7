// Excel course (slug excel, PR EXCEL-L), screens d) Practice tasks and the Assignment. An upgraded lesson (a course
// file in content/excelcourse/lessons, like 6.4) is the code courses' screen (DsaCodingScreen: its 10 tasks and the
// assignment, each a formula in XlWorkspace). A lesson of the first Excel course not upgraded yet keeps what it had:
// its Try it warm-up (the live sheet) and its 3 old Practise tasks (content/excel/tasks), each in the same workspace,
// saved to the account as before (PUT /api/me/excel/<task>, excel_tasks), so a task solved before shows Solved and
// Practise is done once one of them is solved (the old rule, router.solved_practice). Its Assignment is coming soon.
import { Suspense, lazy, useCallback, useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { IcArrowRight } from '../../../../../components/icons';
import { lazyRetry } from '../../../../../lib/chunks';
import { kitOf } from '../../../../../lib/dsacourse/kits';
import { loadTask } from '../../../../../lib/excel/tasks';
import { saveTask, useExcel } from '../../../../../lib/excel/store';
import { useCourseT } from '../../../../../lib/lessons/strings';
import { questionNav, questionOf, questionPath, questionSlug } from '../items';
import DsaCodingScreen from './DsaCodingScreen';
import { Soon } from './shared';

const XlWorkspace = lazy(lazyRetry(() => import('./XlWorkspace')));
const LiveSheet = lazy(lazyRetry(() => import('../../LiveSheet')));
const Wait = () => <div className="cm-wait" aria-busy="true" />;
const LEVEL = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };

/** An old Excel practice task in the course's task shape (no hidden checks: the old tasks are judged as before). */
export const oldTask = (task, display) => ({
  id: task.id, display, kind: 'practice', level: LEVEL[task.level] || 'Easy', type: 'sheet', title: task.title, prompt: task.text,
  sheet: task.sheet, cell: task.cell, fill: task.fill || null, solution: task.solution, starter: task.starter || '', needs: task.needs || [],
  checks: [], examples: [], hints: { idea: task.hint || '' }, fixes: task.hints || [], tutorial: null, mistake: null, old: true,
});

function OldTasks({ item, items, lr, q, progress }) {
  const t = useCourseT();
  const lesson = lr.data.lesson;
  const xl = useExcel();
  const [tasks, setTasks] = useState(null);
  useEffect(() => {
    let on = true;
    Promise.all((lesson.practice || []).map((id) => loadTask(id).catch(() => null)))
      .then((list) => on && setTasks(list.filter(Boolean).map((x, k) => oldTask(x, `${item.display}.${k + 1}`))));
    return () => { on = false; };
  }, [lesson, item.display]);
  const report = useCallback(async (x, body) => {
    const r = await saveTask(x.id, { formula: body.formula, passed: body.passed }).catch(() => null);
    xl.reload();
    if (body.passed) { await lr.record('practise'); progress?.reload?.(); }
    return r;
  }, [xl, lr, progress]);
  if (!tasks) return <Wait />;
  if (!tasks.length) return <Soon>The practice tasks for this lesson are coming soon. You can carry on with Next unit.</Soon>;
  const x = questionOf(tasks, q);
  if (x) {
    if (q !== questionSlug(x)) return <Navigate to={questionPath(item, x)} replace />;
    const k = tasks.findIndex((y) => y.id === x.id);
    const nav = questionNav(items, item, tasks, k);
    return (
      <Suspense fallback={<Wait />}>
        <XlWorkspace key={x.id} kit={kitOf('excel')} q={x} back={{ path: item.path, title: `Practice tasks ${item.display}` }} prev={nav.prev} next={nav.next}
          solved={xl.solved.includes(x.id)} onResult={(body) => report(x, body)} />
      </Suspense>
    );
  }
  const tryIt = lesson.tryIt ? { ...lesson.tryIt, sheet: lesson.tryIt.sheet || lesson.sheet, sheets: lesson.sheets } : null;
  return (
    <div className="cm-coding" data-testid="cm-coding-list">
      <p className="cm-mut">Solve at least one of these tasks to finish this part. Each is a formula on a small live sheet.</p>
      <div className="cm-table-wrap">
        <table className="cm-qt">
          <thead><tr><th scope="col">Task</th><th scope="col">Difficulty</th><th scope="col">Status</th><td className="cm-qt-go" aria-hidden="true" /></tr></thead>
          <tbody>
            {tasks.map((qq) => {
              const s = xl.solved.includes(qq.id) ? 'solved' : xl.tasks[qq.id]?.tries ? 'tried' : 'todo';
              return (
                <tr key={qq.id} data-testid={`cm-qrow-${qq.id}`}>
                  <td><Link to={questionPath(item, qq)} className="cm-qlink"><span className="cm-mut">{qq.display} </span>{qq.title}</Link></td>
                  <td><span className={`cm-diff cm-diff-${qq.level.toLowerCase()}`}>{qq.level}</span></td>
                  <td><span className={`cm-pill ${s === 'solved' ? 'cm-pill-g' : s === 'tried' ? 'cm-pill-a' : 'cm-pill-n'}`} data-testid={`cm-qrow-${qq.id}-status`}>{s === 'solved' ? 'Solved' : s === 'tried' ? 'Attempted' : 'Not started'}</span></td>
                  <td><Link to={questionPath(item, qq)} className="cm-go" aria-label={`Open task ${qq.display} ${qq.title}`}><IcArrowRight size={14} /></Link></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {tryIt && (
        <section className="cm-card" data-testid="xl-tryit">
          <h2 className="cm-h2">Warm-up: try it</h2>
          <p>{tryIt.task}</p>
          <Suspense fallback={<Wait />}><LiveSheet task={tryIt} t={t} file={lesson.id} /></Suspense>
        </section>
      )}
    </div>
  );
}

export default function XlCodingScreen(props) {
  const { item, lr } = props;
  if (lr?.data === undefined) return <Wait />;
  if (lr.data?.course || !lr.data?.lesson) return <DsaCodingScreen {...props} />;
  if (item.part === 'assignment') return <Soon>The assignment for this lesson is coming soon. You can carry on with Next unit.</Soon>;
  return <OldTasks {...props} />;
}
