// SQL course mode (PR CM1), screen d) Coding practice: the lesson's course coding questions (CM4's separate set, never
// Practice's problems) as a table: question, difficulty, checks passed x/3, score x/10, status and an open arrow, with
// the chapter's database(s) above it. A row opens screen e), the question in the SQL practice workspace (Workspace.jsx);
// the Assignment opens straight in the same workspace. Solving every practice question records the lesson's Coding
// practice step, solving the assignment its Assignment step (the course's existing rules decide the rest).
// A lesson without course questions shows a clean "coming soon" card in the same layout: the course mode never shows
// the old Try it and Practise page.
import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight } from '../../../../components/icons';
import { lazyRetry } from '../../../../lib/chunks';
import { DB_NAMES, chapterDbs, loadCourseQuestions, loadDatabase } from './sources';
import { questionPath } from './items';
import { questionState, useQuestionStore as useLocalCourse } from './questionStore';
import { rememberQuestions } from './progress';

// The workspace's chunk (with the shared editor) starts loading while the list is open, and the editor itself (Monaco)
// when a row is pointed at or focused, so a question opens at once. Nothing here loads on any other page.
const loadWorkspace = () => import('./Workspace');
const Workspace = lazy(lazyRetry(loadWorkspace));
export const preloadWorkspace = () => loadWorkspace().catch(() => null);
let editorAsked = null;
const preloadEditor = () => { editorAsked ||= preloadWorkspace().then((m) => m?.preloadEditor?.()); };

const Wait = () => <div className="cm-wait" aria-busy="true" />;

/** While a question's workspace loads: one clear line (what is loading) over a light outline of the workspace. */
export function WsLoading({ db }) {
  return (
    <div className="cm-wsload" aria-busy="true" data-testid="cm-ws-loading">
      <p className="cm-wsload-line" role="status">Loading the SQL editor and the {db ? `${db} database` : 'sample database'}...</p>
      <div className="cm-wsload-grid" aria-hidden="true">
        <div className="cm-wsload-box"><i /><i /><i /><i /></div>
        <div className="cm-wsload-box cm-wsload-ed"><i /><i /><i /></div>
      </div>
    </div>
  );
}

/** A question's status from what is saved here. */
export function statusOf(st) {
  if (st.solved) return { key: 'solved', label: 'Solved' };
  if (st.subs?.length) return { key: 'tried', label: 'Attempted' };
  return { key: 'todo', label: 'Not started' };
}

/** The chapter's databases: [{ id, name, tables }] (names and tables from CM2's meta when it is in the app). */
function useChapterDbs(chapter, fromOrder) {
  const [dbs, setDbs] = useState(() => (fromOrder || []).map((d) => ({ id: d, name: DB_NAMES[d] || d, tables: [] })));
  useEffect(() => {
    let on = true;
    chapterDbs(chapter, fromOrder)
      .then((ids) => Promise.all(ids.map((d) => loadDatabase(d).then((x) => ({ id: d, name: x?.meta?.title || DB_NAMES[d] || d, tables: (x?.meta?.tables || []).map((t) => t.name).filter(Boolean) })))))
      .then((n) => on && setDbs(n));
    return () => { on = false; };
  }, [chapter, fromOrder]);
  return dbs;
}

/** A small progress bar under "x/3" and "x/10". */
const Mini = ({ v }) => <span className="cm-mini" aria-hidden="true"><i style={{ width: `${Math.max(0, Math.min(100, v * 100))}%` }} /></span>;

export function CodingList({ item, list, local, dbs }) {
  useEffect(() => { preloadWorkspace(); }, []);
  return (
    <div className="cm-coding" data-testid="cm-coding-list">
      <div className="cm-dbchip" data-testid="cm-dbline">
        Databases in this chapter: {dbs.length ? dbs.map((d, k) => (
          <span key={d.id}>{k > 0 && <> &middot; </>}<b>{d.name}</b>{d.tables.length > 0 && <span className="cm-mut"> ({d.tables.join(', ')})</span>}</span>
        )) : <span className="cm-mut">to be added</span>}
      </div>
      <div className="cm-table-wrap" onPointerOver={preloadEditor} onFocus={preloadEditor}>
        <table className="cm-qt">
          <thead><tr><th scope="col">Question</th><th scope="col">Difficulty</th><th scope="col">Checks passed</th><th scope="col">Score</th><th scope="col">Status</th><th scope="col"><span className="sr-only">Open</span></th></tr></thead>
          <tbody>
            {list.map((qq) => {
              const st = questionState(local, qq.id);
              const s = statusOf(st);
              const checks = st.best?.checks ?? 0;
              const score = st.best?.score ?? 0;
              return (
                <tr key={qq.id} data-testid={`cm-qrow-${qq.id}`}>
                  <td><Link to={questionPath(item, qq.id)} className="cm-qlink"><span className="sr-only">{qq.display} </span>{qq.title}</Link></td>
                  <td><span className={`cm-diff cm-diff-${String(qq.level || 'easy').toLowerCase()}`}>{qq.level}</span></td>
                  <td><span data-testid={`cm-qrow-${qq.id}-checks`}><b>{checks}</b>/3</span><Mini v={checks / 3} /></td>
                  <td><span data-testid={`cm-qrow-${qq.id}-score`}><b>{score}</b>/10</span><Mini v={score / 10} /></td>
                  <td><span className={`cm-pill ${s.key === 'solved' ? 'cm-pill-g' : s.key === 'tried' ? 'cm-pill-a' : 'cm-pill-n'}`} data-testid={`cm-qrow-${qq.id}-status`}>{s.label}</span></td>
                  <td><Link to={questionPath(item, qq.id)} className="cm-go" aria-label={`Open ${qq.display} ${qq.title}`} data-testid={`cm-qrow-${qq.id}-open`}><IcArrowRight size={14} /></Link></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="cm-mut cm-coding-note">Open a question to solve it in the editor. You stay inside the course: Back returns here, Next unit moves on.</p>
    </div>
  );
}

/** The Assignment before it opens: its task and Open the assignment (the same workspace as the coding questions). */
function AssignmentCard({ item, question }) {
  return (
    <div className="cm-card cm-read" data-testid="cm-asg-card">
      <h1>{item.title}</h1>
      <p>{question.prompt}</p>
      <p className="cm-mut">Opens in the same full-screen editor as coding questions, with Submit and each check shown as passed or failed.</p>
      <Link className="cm-btn cm-btn-p" to={questionPath(item, question.id)} data-testid="cm-asg-open">Open the assignment<IcArrowRight size={15} /></Link>
    </div>
  );
}

/** No course questions for this lesson (yet): a clean "coming soon" card in the course layout, never the old Try it and
 *  Practise page. */
function QuestionsSoon({ kind, dbs }) {
  return (
    <div className="cm-coding" data-testid="cm-q-soon">
      {dbs?.length > 0 && <div className="cm-dbchip">Databases in this chapter: {dbs.map((d, k) => <span key={d.id}>{k > 0 && ' · '}<b>{d.name}</b></span>)}</div>}
      <div className="cm-card cm-read" role="status">
        <h1>{kind === 'assignment' ? 'Assignment' : 'Coding Practice'}</h1>
        <p>{kind === 'assignment' ? 'The assignment for this lesson is coming soon.' : 'The coding questions for this lesson are coming soon.'} You can carry on with Next unit.</p>
      </div>
    </div>
  );
}

export default function CodingScreen({ item, items, order, progress, lr, q, phone }) {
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
  const dbs = useChapterDbs(item.chapter, ch?.db);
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
  // the database the open question (or the assignment) runs on, for the loading line
  const dbName = (x) => DB_NAMES[x?.db] || dbs[0]?.name || null;
  if (set === undefined || lr?.data === undefined) return q ? <WsLoading db={dbs[0]?.name} /> : <Wait />;
  if (!lr.data?.lesson) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">This lesson is coming soon.</div>;
  const listItem = items.find((i) => i.lessonId === item.lessonId && i.part === 'practise') || item;
  if (item.part === 'assignment') {
    if (!assignment) return <QuestionsSoon kind="assignment" dbs={dbs} />;
    if (q !== assignment.id) return <AssignmentCard item={item} question={assignment} />;
    return <Suspense fallback={<WsLoading db={dbName(assignment)} />}><Workspace key={assignment.id} question={assignment} list={[assignment]} item={item} listItem={listItem} phone={phone} assignment /></Suspense>;
  }
  if (!set || !practice.length) return <QuestionsSoon kind="practise" dbs={dbs} />;
  const open = q ? practice.find((x) => x.id === q) : null;
  if (open) return <Suspense fallback={<WsLoading db={dbName(open)} />}><Workspace key={open.id} question={open} list={practice} item={item} listItem={listItem} phone={phone} /></Suspense>;
  return <CodingList item={item} list={practice} local={local} dbs={dbs} />;
}
