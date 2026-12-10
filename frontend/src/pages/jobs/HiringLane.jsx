// "Companies hiring on Nm7": a horizontal lane of open jobs that companies posted on Nm7 themselves (apply on Nm7),
// best match first, shown first in a signed-in job seeker's My dashboard and on the jobs page. Each card shows
// "Usually replies in N days" only when the company has enough real first actions (the server sends none otherwise).
// Hidden when there are no such jobs. English, Telugu and Hindi (pages.json, jobs.lane.*).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import JobActions from '../../components/JobActions';
import { useLang } from '../../lib/i18n';
import { hiringOnNm7, placeText } from '../../lib/jobBoard';
import { jobTitle } from '../../lib/jobTitle';
import { useJobsBase } from '../../lib/dashPaths';
import { ReplyBadge } from './Trust';

export default function HiringLane() {
  const [t] = useLang();
  const base = useJobsBase(); // inside the dashboard the job opens at /me/find-jobs/<slug> (PR G)
  const [items, setItems] = useState([]);
  useEffect(() => {
    let off = false;
    hiringOnNm7().then((r) => { if (!off) setItems(r?.items || []); }, () => { if (!off) setItems([]); });
    return () => { off = true; };
  }, []);
  if (!items.length) return null;
  return (
    <section className="card stack g12" style={{ minWidth: 0 }} aria-labelledby="lane-h" data-testid="hiring-lane">
      <div className="stack g2">
        <strong id="lane-h">{t('jobs.lane.title')}</strong>
        <span className="xs muted">{t('jobs.lane.sub')}</span>
      </div>
      {/* the lane scrolls sideways on its own (never the page); keyboard users can scroll it after a Tab */}
      <ul role="list" tabIndex={0} aria-labelledby="lane-h" className="row g12"
        style={{ listStyle: 'none', margin: 0, padding: '2px 2px 8px', flexWrap: 'nowrap', overflowX: 'auto', scrollSnapType: 'x mandatory', alignItems: 'stretch' }}>
        {items.map((j) => (
          <li key={j.id} className="card-sm stack g4" style={{ flex: '0 0 min(260px, 80vw)', scrollSnapAlign: 'start', minWidth: 0 }} data-testid="lane-job">
            {j.match && <span className="badge b-signal" style={{ alignSelf: 'flex-start' }}>{t('jobs.match.pct', { n: j.match.score })}</span>}
            <Link to={j.demo ? base : `${base}/${j.slug}`} id={`lane-${j.id}`} style={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{jobTitle(j)}</Link>
            <span className="xs muted" style={{ overflowWrap: 'anywhere' }}>{j.company.name}{placeText(j, t) ? ` · ${placeText(j, t)}` : ''}</span>
            <span className="row"><ReplyBadge days={j.replyDays} t={t} /></span>
            {!j.demo && <JobActions job={j} titleId={`lane-${j.id}`} />}
          </li>
        ))}
      </ul>
    </section>
  );
}
