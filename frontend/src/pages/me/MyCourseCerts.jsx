// nm7 Courses (PR L3): "My course certificates" on My progress and the Job Profile page: each certificate I earned,
// with its date, the exam score and verify code (Copy link, the public verify page) for one earned by a course exam,
// and whether it is shown on my Job Profile ("Show my course certificates", off by default; others see it only then).
// Reads GET /api/me/lessons (certificates); nothing in the preview build (no API).
import { useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';
import { IcCap } from '../../components/icons';
import { CertLink, TITLES, when } from './CourseCertCard';

export default function MyCourseCerts({ showOn, hideEmpty = false, testid = 'my-course-certs' }) {
  const [certs, setCerts] = useState(null);
  useEffect(() => {
    if (!LIVE) return undefined;
    let live = true;
    http('/api/me/lessons').then((r) => live && setCerts(r.certificates || {}), () => live && setCerts({}));
    return () => { live = false; };
  }, []);
  if (!certs) return null;
  const list = Object.entries(certs).filter(([, c]) => c?.earned);
  if (!list.length && hideEmpty) return null;
  const shown = showOn ?? list.some(([, c]) => c.showOnJobProfile);
  return (
    <section className="mcard stack g12" aria-labelledby={`${testid}-h`} data-testid={testid}>
      <h2 className="mcard-title row g8" id={`${testid}-h`}><IcCap size={18} />My course certificates</h2>
      {!list.length && <p className="small muted" style={{ margin: 0 }}>No course certificate yet. Finish a course (and pass its exam, where it has one) to get one.</p>}
      {list.map(([id, c]) => (
        <div key={id} className="stack g4" data-testid={`${testid}-${id}`}>
          <strong>{TITLES[id] || id}{c.at ? `, ${when(c.at)}` : ''}</strong>
          {c.code
            ? <><span className="small">Passed the course exam with {c.percent}%.</span><CertLink code={c.code} url={c.verifyUrl} testid={`${testid}-${id}-verify`} /></>
            : <span className="small">Finished every lesson and chapter quiz.</span>}
        </div>
      ))}
      {list.length > 0 && <span className="xs muted">{shown ? 'Shown on your Job Profile.' : 'Not shown on your Job Profile. Turn on "Show my course certificates" in Job Profile to show them.'}</span>}
    </section>
  );
}
