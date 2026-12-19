// DSA course mode (PLAN DSA-BEGINNER), screens d) Coding practice and the Assignment: the lesson's 10 problems (4
// Easy, 4 Medium, 2 Hard; content/dsacourse/lessons/<id>.json, loaded with the lesson) in the list, each opening in
// the course workspace (DsaWorkspace.jsx); the Assignment is one more problem in the same workspace. A problem's
// address is its number (?part=practise&q=1.1.3, the assignment's 1.1.a), as on SQL. The server records each pass
// (POST /api/me/dsacourse/questions/<id>/result) and completes Coding practice once all 10 are passed, the Assignment
// once it is passed; the list shows what is solved (on the account, and in this browser).
import { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { IcArrowRight } from '../../../../../components/icons';
import { lazyRetry } from '../../../../../lib/chunks';
import { loadMine, sendResult } from '../../../../../lib/dsacourse/api';
import { questionOf, questionPath, questionSlug } from '../items';
import { rememberQuestions } from '../progress';
import { storeOf } from '../localStore';
import { Soon, chapterLangs, useItemLang } from './shared';

const DsaWorkspace = lazy(lazyRetry(() => import('./DsaWorkspace')));
const STORE = storeOf('dsa');
const Wait = () => <div className="cm-wait" aria-busy="true" />;

function List({ item, list, solved }) {
  return (
    <div className="cm-coding" data-testid="cm-coding-list">
      <div className="cm-table-wrap">
        <table className="cm-qt">
          <thead><tr><th scope="col">Problem</th><th scope="col">Difficulty</th><th scope="col">Status</th><td className="cm-qt-go" aria-hidden="true" /></tr></thead>
          <tbody>
            {list.map((qq) => {
              const s = solved(qq.id);
              return (
                <tr key={qq.id} data-testid={`cm-qrow-${qq.id}`}>
                  <td><Link to={questionPath(item, qq)} className="cm-qlink"><span className="cm-mut">{qq.display} </span>{qq.title}</Link></td>
                  <td><span className={`cm-diff cm-diff-${String(qq.level || 'easy').toLowerCase()}`}>{qq.level}</span></td>
                  <td><span className={`cm-pill ${s === 'solved' ? 'cm-pill-g' : s === 'tried' ? 'cm-pill-a' : 'cm-pill-n'}`} data-testid={`cm-qrow-${qq.id}-status`}>{s === 'solved' ? 'Solved' : s === 'tried' ? 'Attempted' : 'Not started'}</span></td>
                  <td><Link to={questionPath(item, qq)} className="cm-go" aria-label={`Open problem ${qq.display} ${qq.title}`} data-testid={`cm-qrow-${qq.id}-open`}><IcArrowRight size={14} /></Link></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function DsaCodingScreen({ item, items, order, progress, lr, q }) {
  const local = STORE.useLocalCourse();
  const [mine, setMine] = useState(null); // the account's solves: { questions: { id: { solved, tries } } }
  const [lang, setLang] = useItemLang(order, item);
  const langs = chapterLangs(order, item.chapter);
  const file = lr?.data?.course || null;
  const questions = useMemo(() => file?.questions || [], [file]);
  useEffect(() => {
    if (!file) return undefined;
    rememberQuestions(item.lessonId, questions);
    progress?.refresh?.();
    let on = true;
    loadMine(item.lessonId).then((x) => on && setMine(x));
    return () => { on = false; };
  }, [file]); // eslint-disable-line react-hooks/exhaustive-deps
  const solved = useCallback((id) => {
    if (mine?.questions?.[id]?.solved || local.q[id]?.solved) return 'solved';
    return mine?.questions?.[id]?.tries || local.q[id]?.subs?.length ? 'tried' : 'todo';
  }, [mine, local]);
  const report = useCallback(async (qid, body) => {
    const r = await sendResult(qid, body).catch(() => null);
    if (r?.progress) setMine(r.progress);
    if (body.passed) { progress?.markLocal?.(item.lessonId, item.part); progress?.reload?.(); }
    return r;
  }, [item.lessonId, item.part, progress]);
  if (lr?.data === undefined) return <Wait />;
  if (!lr.data?.lesson && !file) return <Soon>This lesson is coming soon.</Soon>;
  const practice = questions.filter((x) => x.kind === 'practice');
  const assignment = questions.find((x) => x.kind === 'assignment') || null;
  const listItem = items.find((i) => i.lessonId === item.lessonId && i.part === 'practise') || item;
  const byNumber = (x) => (q && x && q !== questionSlug(x) ? <Navigate to={questionPath(item, x)} replace /> : null);
  const open = (x, list) => {
    const k = list.findIndex((y) => y.id === x.id);
    const back = item.part === 'assignment' ? { path: item.path, title: item.title } : { path: listItem.path, title: `Coding Practice ${item.display}` };
    return (
      <Suspense fallback={<Wait />}>
        <DsaWorkspace key={x.id} q={x} langs={langs} lang={lang} setLang={setLang} back={back}
          prev={k > 0 ? questionPath(item, list[k - 1]) : null} next={k >= 0 && k < list.length - 1 ? questionPath(item, list[k + 1]) : null}
          solved={solved(x.id) === 'solved'} onResult={(body) => report(x.id, body)} />
      </Suspense>
    );
  };
  if (item.part === 'assignment') {
    if (!assignment) return <Soon>The assignment for this lesson is coming soon. You can carry on with Next unit.</Soon>;
    if (!questionOf([assignment], q)) {
      return (
        <div className="cm-card cm-read" data-testid="cm-asg-card">
          <h1>{item.title}</h1>
          <p>{assignment.prompt}</p>
          <Link className="cm-btn cm-btn-p" to={questionPath(item, assignment)} data-testid="cm-asg-open">Open the assignment<IcArrowRight size={15} /></Link>
        </div>
      );
    }
    return byNumber(assignment) || open(assignment, [assignment]);
  }
  if (!practice.length) return <Soon>The coding problems for this lesson are coming soon. You can carry on with Next unit.</Soon>;
  const x = questionOf(practice, q);
  if (x) return byNumber(x) || open(x, practice);
  return <List item={item} list={practice} solved={solved} />;
}
