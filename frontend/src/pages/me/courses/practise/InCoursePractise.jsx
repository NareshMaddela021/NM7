// nm7 Courses (PR L7), Coding practice inside the lesson: the lesson's practice problems as Problem 1 / 2 / 3 tabs (a
// tick on each one solved), the open one solved right here (never on a Practice page): SQL in SqlSolve.jsx (the
// question and tables on the left, the SQL practice editor with Run and Check on the right), DSA in the coding practice
// workspace (DsaSolve.jsx), Excel, Git, the web course's API tasks and the Placement aptitude questions in
// TaskSolve.jsx. Each uses the same engine and the same save as its Practice page, so a solve here counts there too
// (points, streak, readiness), once. The part is done when every problem is solved. The web lessons' extra questions
// (Networking and security) follow as Question tabs; they do not count for the part.
import { Suspense, lazy, useState } from 'react';
import { IcCheck } from '../../../../components/icons';
import { lazyRetry } from '../../../../lib/chunks';
import { practiseLink } from '../../../../lib/promptChallenges/links';

const SqlSolve = lazy(lazyRetry(() => import('./SqlSolve')));
const DsaSolve = lazy(lazyRetry(() => import('./DsaSolve')));
const task = (name) => lazy(lazyRetry(() => import('./TaskSolve').then((m) => ({ default: m[name] }))));
const ExcelSolve = task('ExcelSolve');
const GitSolve = task('GitSolve');
const WebSolve = task('WebSolve');
const AptSolve = task('AptSolve');

/** Which solver a course's practice items use. */
export const solverOf = (lesson) => {
  if (lesson.course === 'sql') return SqlSolve;
  if (lesson.course === 'dsa') return DsaSolve;
  if (lesson.course === 'excel') return ExcelSolve;
  if (lesson.course === 'git') return GitSolve;
  if (lesson.scene === 'web') return WebSolve;
  return AptSolve; // Aptitude, visually and AI basics: Placement aptitude questions
};

export default function InCoursePractise({ lesson, t, solved, onSolved, Editor }) {
  const ids = lesson.practice || [];
  const extra = lesson.scene === 'web' ? lesson.mcqs || [] : [];
  const tabs = [...ids.map((id, k) => ({ id, label: `Problem ${k + 1}`, counts: true })), ...extra.map((id, k) => ({ id, label: `Question ${k + 1}`, counts: false, apt: true }))];
  const done = new Set(solved || []);
  const firstOpen = Math.max(0, tabs.findIndex((x) => x.counts && !done.has(x.id)));
  const [at, setAt] = useState(firstOpen);
  const cur = tabs[Math.min(at, tabs.length - 1)];
  const Solver = cur?.apt ? AptSolve : solverOf(lesson);
  const solvedN = ids.filter((id) => done.has(id)).length;
  const more = practiseLink(lesson); // AI basics, "Prompting well": Prompt challenges, named (they are in Practice)
  return (
    <section className="mcard cx-practise ip" aria-labelledby="ip-h" data-testid="ip-practise">
      <div className="ls-head">
        <h2 className="mcard-title" id="ip-h">{t('cx.practise')}</h2>
        <span className="small muted" data-testid="ip-count">{solvedN} of {ids.length} solved</span>
      </div>
      <p className="small muted">Solve each problem here. The part is done when every problem is solved, and each solve counts in Practice too.</p>
      {tabs.length > 0 && (
        <div className="ip-tabs" role="tablist" aria-label="Problems">
          {tabs.map((x, k) => (
            <button key={x.id} type="button" role="tab" aria-selected={k === at} className="ip-tab" data-solved={done.has(x.id) || undefined}
              onClick={() => setAt(k)} data-testid={`ip-tab-${k + 1}`}>
              {done.has(x.id) && <IcCheck size={14} label="Solved" />}{x.label}
            </button>
          ))}
        </div>
      )}
      {cur && (
        <div role="tabpanel" aria-label={cur.label}>
          <Suspense fallback={<div className="cx-wait-part" style={{ minHeight: 320 }} aria-busy="true" />}>
            <Solver key={cur.id} id={cur.id} n={at + 1} t={t} solved={done.has(cur.id)} onSolved={onSolved} Editor={Editor} />
          </Suspense>
        </div>
      )}
      {solvedN === ids.length && ids.length > 0 && <p className="cx-feedback cx-feedback-right" data-testid="ip-all"><IcCheck size={16} /><span><strong>Every problem solved.</strong> This part is done.</span></p>}
      {more && <p className="small muted" data-testid="cx-prompt-challenges">{more.text} in Practice, Prompts: {more.line}</p>}
    </section>
  );
}
