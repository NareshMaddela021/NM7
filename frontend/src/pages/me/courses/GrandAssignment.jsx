// nm7 Courses (PR L3), a chapter's grand assignment (/me/courses/:course/grand/:chapter): one bigger task on the
// whole chapter, with its own tables. Run tries the query in this browser; Check sends it to the server, which runs
// every check (backend app/lessons/exams.py, the same SQLite, locked down) and answers pass or not per check, with my
// rows. Passed once gives 10 points, once. The task comes from the server without its solution.
// PR L7: GrandBody is the task itself, also opened inside a lesson from the playlist (ChapterParts.jsx).
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcAlert, IcArrowLeft, IcCheckCircle, IcInfo, IcUpload } from '../../../components/icons';
import { courseById } from '../../../lib/lessons';
import { useExamT } from '../../../lib/lessons/exam/pageStrings';
import { checkGrand, loadGrand } from '../../../lib/lessons/exam';
import { Rows, SqlBox, TaskTables } from './ExamParts';
import '../../../styles/courses.css';
import '../../../styles/course-exam.css';

export default function GrandAssignment() {
  const { course: id, chapter } = useParams();
  const t = useExamT();
  const course = courseById(id);
  const ch = course?.chapters.find((c) => c.id === chapter);
  const [title, setTitle] = useState('');
  const back = <Link className="px-back" to={`/me/courses/${id}`}><IcArrowLeft size={16} />{t('ex.back')}</Link>;
  const head = <MeHead title={t('ex.grandOf', { t: title || ch?.title || chapter })} sub={ch ? t('ex.chapter', { n: ch.n, t: ch.title }) : undefined} />;
  return <div className="stack g16">{back}{head}<GrandBody chapter={chapter} onTitle={setTitle} /></div>;
}

/** The grand assignment's task, tables, SQL box, Check and the checks. onPassed: told when every check passed. */
export function GrandBody({ chapter, onTitle, onPassed }) {
  const t = useExamT();
  const [g, setG] = useState(undefined);
  const [sql, setSql] = useState('');
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  useEffect(() => {
    loadGrand(chapter).then((x) => { setG(x || null); setSql(x?.mine?.sql || x?.starter || ''); if (x?.title) onTitle?.(x.title); }, (e) => { setG(null); if (e.status !== 404) setErr(e.message); });
  }, [chapter]); // eslint-disable-line react-hooks/exhaustive-deps
  const check = async () => {
    setBusy(true); setErr('');
    try {
      const r = await checkGrand(chapter, sql);
      setRes(r);
      if (r.passed) { setG((x) => ({ ...x, mine: { ...x.mine, passed: true } })); onPassed?.(); }
    } catch (e) { setErr(e.code === 'judge_busy' ? t('ex.busy') : e.message); }
    setBusy(false);
  };
  if (g === undefined) return <p className="muted" role="status">{t('ex.loading')}</p>;
  if (!g) return err ? <p className="error" role="alert">{err}</p> : <p className="mcard mcard-tight" data-testid="ga-none">{t('ex.grandNone')}</p>;
  const results = res?.results;
  const passedN = results ? results.filter((x) => x.pass).length : 0;
  return (
    <div className="stack g16" data-testid="ga-page">
      <section className="mcard stack g12" aria-label={t('ex.grand')}>
        <p className="ex-prompt" data-testid="ga-prompt">{g.prompt}</p>
        {g.mine?.passed && <p className="cx-feedback cx-feedback-right" data-testid="ga-passed"><IcCheckCircle size={18} /><span>{t('ex.grandPassed')}</span></p>}
        <TaskTables tables={g.tables} t={t} testid="ga-tables" />
        <SqlBox id="ga" tables={g.tables} value={sql} onChange={setSql} t={t} disabled={busy}>
          <button type="button" className="btn btn-signal" onClick={check} disabled={busy || !sql.trim()} data-testid="ga-check"><IcUpload size={16} />{busy ? t('ex.checking') : t('ex.check')}</button>
        </SqlBox>
        {err && <p className="error" role="alert">{err}</p>}
      </section>
      <section className="mcard stack g8" aria-labelledby="ga-checks-h" data-testid="ga-checks">
        <h2 className="mcard-title" id="ga-checks-h">{t('ex.checks')}</h2>
        <ul className="ex-checks">
          {g.checks.map((label, k) => {
            const r = results?.[k];
            return (
              <li key={label} data-pass={r ? String(r.pass) : undefined} data-testid={`ga-check-${k}`}>
                {r ? (r.pass ? <IcCheckCircle size={18} /> : <IcAlert size={18} />) : <IcInfo size={18} />}
                <span>{label}</span>
                {r && <span className="xs">{r.pass ? t('ex.pass') : t('ex.fail')}</span>}
              </li>
            );
          })}
        </ul>
        {res && (res.passed
          ? <p className="cx-feedback cx-feedback-right" role="status" data-testid="ga-all"><IcCheckCircle size={18} /><span>{t('ex.allPassed')}{res.points ? ` ${t('ex.gotPoints', { n: res.points })}` : ''}</span></p>
          : <p className="cx-feedback cx-feedback-hint" role="status" data-testid="ga-some"><IcInfo size={18} /><span>{t('ex.someFailed', { n: passedN, m: results.length })}</span></p>)}
        {res?.got && <Rows r={res.got} label={t('ex.yourRows')} testid="ga-got" t={t} />}
      </section>
    </div>
  );
}
