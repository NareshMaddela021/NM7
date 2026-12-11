// nm7 Courses certificates on the Job Profile: the "Show my course certificates" switch (privacy.courseCert, off by
// default) and the card others see while it is on (the expert's view of a shared Job Profile gets them from
// GET /api/work/<order>/profile only with the switch on, and only certificates that are earned: every lesson and chapter
// quiz of a course). Kept small: no content imports.
import { IcCap } from '../../components/icons';

const TITLES = { sql: 'SQL, step by step', dsa: 'DSA, visually', excel: 'Excel for data analysts', web: 'How the web works and APIs', aptitude: 'Aptitude, visually', ai: 'AI basics for everyone', git: 'Git and GitHub basics' }; // content/courses/<id>/course.json title
const when = (ms) => { try { return ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; } catch { return ''; } };

/** The certificate cards: { course: { earned, at, lessons, quizzes } }. Nothing for a course not earned. */
export function CourseCertView({ certs, testid = 'course-certs' }) {
  const list = Object.entries(certs || {}).filter(([, c]) => c?.earned);
  if (!list.length) return null;
  return (
    <div className="stack g8" data-testid={testid}>
      {list.map(([id, c]) => (
        <section key={id} className="card stack g8" aria-label={`${TITLES[id] || id} certificate`}>
          <strong className="row g8"><IcCap size={16} />{TITLES[id] || id} certificate</strong>
          <span className="small">Finished all {c.lessons} lessons and {c.quizzes} chapter quizzes of nm7 Courses{c.at ? `, ${when(c.at)}` : ''}.</span>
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
      <span className="xs muted" style={{ paddingLeft: 28 }}>Off unless you turn it on. A course certificate is shown only once you earn it (every lesson and chapter quiz of a course), wherever your Job Profile is shown.</span>
    </>
  );
}
