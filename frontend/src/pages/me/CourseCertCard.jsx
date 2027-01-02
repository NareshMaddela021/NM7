// nm7 Courses certificates on the Job Profile: the "Show my course certificates" switch (privacy.courseCert, off by
// default) and the card others see while it is on (the expert's view of a shared Job Profile gets them from
// GET /api/work/<order>/profile only with the switch on, and only certificates that are earned: every lesson and chapter
// quiz of a course; PR L3: passing the course exam, for a course with one, then with its verify code). Kept small: no
// content imports.
import { useState } from 'react';
import { IcCap, IcCopy, IcExternal } from '../../components/icons';

export const TITLES = { sql: 'SQL, step by step', dsa: 'DSA, visually', excel: 'Excel for data analysts', web: 'How the web works and APIs', aptitude: 'Aptitude, visually', ai: 'AI basics for everyone', git: 'Git and GitHub basics', py: 'Python, step by step', js: 'JavaScript, step by step', pe: 'Prompt engineering, step by step', ge: 'GenAI engineering, step by step', ag: 'Agentic AI, step by step', pm: 'AI product management, step by step', da: 'Data analysis with Python, step by step', st: 'Statistics, step by step', pb: 'Power BI, step by step', ml: 'Machine learning, step by step', dl: 'Deep learning, step by step', nl: 'NLP, step by step', mlops: 'MLOps, step by step' }; // content/courses/<id>/course.json title
export const when = (ms) => { try { return ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; } catch { return ''; } };

const EN = { 'ex.verifyCode': 'Verify code {c}', 'ex.copyLink': 'Copy the verify link', 'ex.copied': 'Link copied', 'ex.openVerify': 'Open the verify page' };
const en = (k, v) => (EN[k] || k).replace(/\{(\w+)\}/g, (m, x) => (v && x in v ? String(v[x]) : m));

/** PR L3: a course certificate earned by its exam has a verify code: the code, Copy link (the public /verify/<code>
 *  page, app/seek/programs.py) and a link to that page. t: the Courses words (English when left out). */
export function CertLink({ code, url, t = en, testid = 'ex-cert-link' }) {
  const [copied, setCopied] = useState(false);
  const link = url || `${typeof window === 'undefined' ? '' : window.location.origin}/verify/${code}`;
  const copy = async () => {
    try { await navigator.clipboard.writeText(link); setCopied(true); } catch { setCopied(false); }
  };
  return (
    <div className="stack g8" data-testid={testid}>
      <span className="small">{t('ex.verifyCode', { c: code })}</span>
      <div className="row g8 wrap">
        <button type="button" className="btn btn-outline btn-sm" onClick={copy} data-testid={`${testid}-copy`}><IcCopy size={16} />{copied ? t('ex.copied') : t('ex.copyLink')}</button>
        <a className="btn btn-ghost btn-sm" href={`/verify/${encodeURIComponent(code)}`} target="_blank" rel="noopener noreferrer"><IcExternal size={16} />{t('ex.openVerify')}</a>
      </div>
    </div>
  );
}

/** The certificate cards: { course: { earned, at, lessons, quizzes, code?, percent? } }. Nothing for a course not
 *  earned. One earned by the course exam (PR L3) says so and shows its verify code; a role certificate (key
 *  "program:<id>", kind "program", backend app/roleprograms) has its own title and verify code. */
export function CourseCertView({ certs, testid = 'course-certs' }) {
  const list = Object.entries(certs || {}).filter(([, c]) => c?.earned);
  if (!list.length) return null;
  return (
    <div className="stack g8" data-testid={testid}>
      {list.map(([id, c]) => (
        <section key={id} className="card stack g8" aria-label={`${c.title || TITLES[id] || id} certificate`}>
          <strong className="row g8"><IcCap size={16} />{c.title || TITLES[id] || id} certificate</strong>
          {c.kind === 'program'
            ? <span className="small">Finished every course of this nm7 role program and its final project{c.at ? `, ${when(c.at)}` : ''}.</span>
            : c.code
            ? <span className="small">Passed the nm7 Courses exam with {c.percent}%{c.at ? `, ${when(c.at)}` : ''}.</span>
            : <span className="small">Finished all {c.lessons} lessons and {c.quizzes} chapter quizzes of nm7 Courses{c.at ? `, ${when(c.at)}` : ''}.</span>}
          {c.code && <CertLink code={c.code} url={c.verifyUrl} testid={`${testid}-${id}-verify`} />}
          <span className="xs muted">Learning on nm7, not a verified skill check.</span>
        </section>
      ))}
    </div>
  );
}

/** The Job Profile switch, saved with the other privacy switches. */
export function ShowCourseCert({ on, onChange }) {
  return (
    <>
      <label className="sh-check"><input type="checkbox" role="switch" checked={!!on} onChange={(e) => onChange(e.target.checked)} data-testid="pf-show-course-cert" />Show my course certificates on my Job Profile</label>
      <span className="xs muted" style={{ paddingLeft: 28 }}>Off unless you turn it on. A course certificate is shown only once you earn it (every lesson and chapter quiz of a course, or its course exam where it has one), wherever your Job Profile is shown.</span>
    </>
  );
}
