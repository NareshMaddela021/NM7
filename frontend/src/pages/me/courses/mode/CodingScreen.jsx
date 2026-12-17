// SQL course mode (PR CM1), screen d) Coding practice: the lesson's course coding questions (CM4's separate set, never
// Practice's problems) as a table: question, difficulty, checks passed x/3, score x/10, status and an open arrow, with
// the chapter's database(s) above it. A row opens screen e), the question in the SQL practice workspace (Workspace.jsx);
// the Assignment opens straight in the same workspace. Solving every practice question records the lesson's Coding
// practice step, solving the assignment its Assignment step (the course's existing rules decide the rest).
// Until CM4's questions are in the app, the lesson's existing in-course practice and assignment show here (Try it and
// practise/InCoursePractise.jsx, Assignment.jsx), solved inside the course as before.
import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcChevronRight, IcCheck } from '../../../../components/icons';
import { lazyRetry } from '../../../../lib/chunks';
import { useStepT } from '../../../../lib/lessons/stepStrings';
import { useCoding } from '../../../../lib/codingStore';
import { setMark } from '../../../../lib/lessons/marks';
import { DB_NAMES, chapterDbs, loadCourseQuestions, loadDatabase } from './sources';
import { questionPath } from './items';
import { questionState, useLocalCourse } from './localStore';
import { rememberQuestions } from './progress';

const Workspace = lazy(lazyRetry(() => import('./Workspace')));
const TryIt = lazy(lazyRetry(() => import('../TryIt')));
const InCoursePractise = lazy(lazyRetry(() => import('../practise/InCoursePractise')));
const Assignment = lazy(lazyRetry(() => import('../Assignment')));

const Wait = () => <div className="cm-wait" aria-busy="true" />;

/** A question's status from what is saved here. */
export function statusOf(st) {
  if (st.solved) return { key: 'solved', label: 'Solved' };
  if (st.subs?.length) return { key: 'tried', label: 'Attempted' };
  return { key: 'todo', label: 'Not started' };
}

/** The chapter's databases as names ("College, Company"), from CM2's meta titles when they are in the app. */
function useDbLine(chapter, fromOrder) {
  const [names, setNames] = useState(() => (fromOrder || []).map((d) => DB_NAMES[d] || d));
  useEffect(() => {
    let on = true;
    chapterDbs(chapter, fromOrder).then((ids) => Promise.all(ids.map((d) => loadDatabase(d).then((x) => x?.meta?.title || DB_NAMES[d] || d)))).then((n) => on && setNames(n));
    return () => { on = false; };
  }, [chapter, fromOrder]);
  return names.join(', ');
}

export function CodingList({ item, list, local, dbLine }) {
  return (
    <div className="cm-coding" data-testid="cm-coding-list">
      <p className="cm-dbline" data-testid="cm-dbline">Database: <strong>{dbLine || 'to be added'}</strong></p>
      <div className="cm-table-wrap">
        <table className="cm-table cm-qtable">
          <thead><tr><th scope="col">Question</th><th scope="col">Difficulty</th><th scope="col">Checks passed</th><th scope="col">Score</th><th scope="col">Status</th><th scope="col"><span className="sr-only">Open</span></th></tr></thead>
          <tbody>
            {list.map((qq) => {
              const st = questionState(local, qq.id);
              const s = statusOf(st);
              return (
                <tr key={qq.id} data-testid={`cm-qrow-${qq.id}`}>
                  <td><Link to={questionPath(item, qq.id)} className="cm-qlink"><span className="cm-qnum">{qq.display}</span>{qq.title}</Link></td>
                  <td><span className={`px-lv px-lv-${String(qq.level || 'easy').toLowerCase()}`}>{qq.level}</span></td>
                  <td data-testid={`cm-qrow-${qq.id}-checks`}>{st.best?.checks ?? 0}/3</td>
                  <td data-testid={`cm-qrow-${qq.id}-score`}>{st.best?.score ?? 0}/10</td>
                  <td><span className={`cm-status cm-status-${s.key}`} data-testid={`cm-qrow-${qq.id}-status`}>{s.key === 'solved' && <IcCheck size={13} />}{s.label}</span></td>
                  <td><Link to={questionPath(item, qq.id)} className="cm-open" aria-label={`Open ${qq.display} ${qq.title}`} data-testid={`cm-qrow-${qq.id}-open`}><IcChevronRight size={16} /></Link></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="xs muted">Each question is checked 3 ways on a fresh copy of the database: the columns, the number of rows and the exact rows. Solve every question to complete this part.</p>
    </div>
  );
}

/** The existing in-course practice (before CM4's questions): Try it and the lesson's practice problems. */
function OldPractise({ lr, t }) {
  const coding = useCoding();
  const [now, setNow] = useState([]);
  const lesson = lr.data.lesson;
  const solved = [...(coding.solved || []), ...now];
  const all = (lesson.practice || []).length > 0 && lesson.practice.every((id) => solved.includes(id));
  const sent = useRef(false);
  useEffect(() => { if (all && !sent.current && !lr.state.steps.includes('practise')) { sent.current = true; lr.record('practise'); } }, [all]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="cm-reading-wide stack g16" data-testid="cm-old-practise">
      {lesson.tryIt && <Suspense fallback={<Wait />}><TryIt lesson={lesson} t={t} solved={false} onSolved={(n) => setMark(lesson.id, { tried: true, tries: n })} /></Suspense>}
      <Suspense fallback={<Wait />}><InCoursePractise lesson={lesson} t={t} solved={solved} onSolved={(id) => setNow((l) => (l.includes(id) ? l : [...l, id]))} /></Suspense>
    </div>
  );
}

function OldAssignment({ lr, t, done }) {
  const task = lr.data?.extras?.assignment;
  if (!task) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">The assignment for this lesson is coming soon.</div>;
  return (
    <div className="cm-reading-wide" data-testid="cm-old-assignment">
      <Suspense fallback={<Wait />}>
        <Assignment lesson={lr.data.lesson} task={task} t={t} passed={done} lastResults={lr.state.assignment?.results} onChecked={(results) => lr.record('assignment', { results })} />
      </Suspense>
    </div>
  );
}

export default function CodingScreen({ item, items, order, progress, lr, q, phone, done }) {
  const t = useStepT();
  const local = useLocalCourse();
  const [set, setSet] = useState(undefined); // CM4's questions for this lesson, or null
  useEffect(() => {
    let on = true;
    setSet(undefined);
    loadCourseQuestions(item.lessonId).then((x) => {
      if (!on) return;
      if (x) { rememberQuestions(item.lessonId, x.questions); progress?.refresh?.(); }
      setSet(x);
    });
    return () => { on = false; };
  }, [item.lessonId]); // eslint-disable-line react-hooks/exhaustive-deps
  const ch = order.chapters.find((c) => c.n === item.chapter);
  const dbLine = useDbLine(item.chapter, ch?.db);
  const practice = useMemo(() => (set?.questions || []).filter((x) => x.kind !== 'assignment'), [set]);
  const assignment = useMemo(() => (set?.questions || []).find((x) => x.kind === 'assignment') || null, [set]);
  // the lesson's steps once its course questions are solved here
  const allPractice = practice.length > 0 && practice.every((x) => questionState(local, x.id).solved);
  const assignmentSolved = !!assignment && !!questionState(local, assignment.id).solved;
  const sent = useRef({});
  useEffect(() => {
    if (!lr?.data?.lesson || lr.state.loading) return;
    if (allPractice && !sent.current.practise && !lr.state.steps.includes('practise')) { sent.current.practise = true; lr.record('practise'); }
    const checks = lr.data.extras?.assignment?.checks;
    if (assignmentSolved && Array.isArray(checks) && checks.length && !sent.current.assignment && !lr.state.steps.includes('assignment')) {
      sent.current.assignment = true;
      lr.record('assignment', { results: checks.map(() => true) });
    }
  }, [allPractice, assignmentSolved, lr?.data, lr?.state?.loading]); // eslint-disable-line react-hooks/exhaustive-deps
  if (set === undefined || lr?.data === undefined) return <Wait />;
  if (!lr.data?.lesson) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">This lesson is coming soon.</div>;
  const listItem = items.find((i) => i.lessonId === item.lessonId && i.part === 'practise') || item;
  if (item.part === 'assignment') {
    if (!assignment) return <OldAssignment lr={lr} t={t} done={done} />;
    return <Suspense fallback={<Wait />}><Workspace key={assignment.id} question={assignment} list={[assignment]} item={item} listItem={listItem} phone={phone} assignment /></Suspense>;
  }
  if (!set || !practice.length) return <OldPractise lr={lr} t={t} />;
  const open = q ? practice.find((x) => x.id === q) : null;
  if (open) return <Suspense fallback={<Wait />}><Workspace key={open.id} question={open} list={practice} item={item} listItem={listItem} phone={phone} /></Suspense>;
  return <CodingList item={item} list={practice} local={local} dbLine={dbLine} />;
}
