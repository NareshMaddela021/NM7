// The 10-minute check on the job page (data analyst, customer support and sales jobs; only when the server sends
// `job.quickCheck`, i.e. the vetting engine is on for this person). Never blocks applying. No tag yet: "Take a
// 10-minute check to add a Verified tag" (opens /me/skill-checks?quick=<slug>&next=<this job>). A tag: the
// "Add my Verified tag to this application" box, unticked; only a tick shares it (the person's consent). English,
// Telugu and Hindi (jobs.quick.*).
import { Link } from 'react-router-dom';
import { IcCheck } from '../../components/icons';
import { useQuickT } from './quickWords';

export function QuickCheck({ job, share, onShare }) {
  const t = useQuickT();
  const q = job.quickCheck;
  if (!q || !['nm7', 'email'].includes(job.apply?.method)) return null;
  const tag = q.tag;
  if (tag?.status === 'verified') {
    return (
      <label className="row g8 small" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }} data-testid="quick-share">
        <input type="checkbox" checked={share} onChange={(e) => onShare(e.target.checked)} style={{ marginTop: 3 }} data-testid="quick-share-tick" />
        <span><strong><IcCheck size={14} /> {t('jobs.quick.share')}</strong>
          <span className="xs muted" style={{ display: 'block' }}>{t('jobs.quick.shareHint', { company: job.company.name, role: q.role, score: tag.score })}</span></span>
      </label>
    );
  }
  if (tag?.status === 'review') return <p className="xs muted" style={{ margin: 0 }} data-testid="quick-review">{t('jobs.quick.review')}</p>;
  if (tag?.status === 'held') return null;
  const next = encodeURIComponent(`/jobs/${job.slug}`);
  return (
    <div className="card-sm stack g4" data-testid="quick-prompt">
      <strong className="small">{t('jobs.quick.title')}</strong>
      <span className="xs muted">{t('jobs.quick.text', { questions: q.questions, role: q.role })}</span>
      <Link className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} to={`/me/skill-checks?quick=${encodeURIComponent(q.slug)}&next=${next}`} data-testid="quick-go">{t('jobs.quick.go')}</Link>
    </div>
  );
}

/** For the company: the Verified tag on an application the person chose to add it to. */
export function VerifiedTagChip({ v }) {
  const t = useQuickT();
  if (!v) return null;
  return (
    <span className="row g8 xs" style={{ flexWrap: 'wrap', alignItems: 'center' }} data-testid="co-ap-verified">
      <strong className="badge b-success"><IcCheck size={12} /> {t('co.ap.verified', { role: v.role, score: v.score })}</strong>
      <a href={v.url} target="_blank" rel="noopener noreferrer">{t('co.ap.verifiedCheck')}</a>
    </span>
  );
}
