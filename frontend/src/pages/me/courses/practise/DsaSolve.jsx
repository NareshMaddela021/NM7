// nm7 Courses (PR L7), Coding practice inside the lesson, DSA, visually: one of the lesson's coding problems in the
// coding practice workspace itself (practice/Problem.jsx Workspace, in its inCourse mode: no links out to Practice).
// Its Submit is the same submission as on the problem page, so a solve here counts in Practice too, once. The coding
// problems (several MB) load only here, as they did for the old Solve links.
import { useEffect, useState } from 'react';
import { Workspace } from '../../practice/Problem';
import '../../../../styles/practice.css';

export default function DsaSolve({ id, n, t, onSolved }) {
  const [p, setP] = useState(undefined);
  useEffect(() => {
    let on = true;
    setP(undefined);
    import('../../../../lib/coding').then((m) => on && setP(m.problemById(id) || null), () => on && setP(null));
    return () => { on = false; };
  }, [id]);
  if (p === undefined) return <p className="muted" role="status">{t('cx.loadingProblems')}</p>;
  if (!p) return <p className="mcard mcard-tight" role="alert">This problem is not here yet.</p>;
  return <div className="ip-solve ip-solve-one ip-dsa" data-testid={`ip-solve-${n}`}><Workspace key={p.id} p={p} inCourse onPassed={onSolved} /></div>;
}
