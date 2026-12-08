// The contest rating on the Job Profile: the "Show my contest rating" switch (privacy.contestRating, off by default),
// my own rating and badges under it (the profile area; only once I have a rated contest or a badge), and the card
// others see while the switch is on (the expert's view of a shared Job Profile gets it from
// GET /api/work/<order>/profile only with the switch on: the rating, rated contests and badge counts, nothing else).
import { IcChart } from '../../components/icons';
import { earned, useContestRecord } from '../../lib/contestRecord';
import { BadgeChip, RatingSummary } from './practice/ContestRecord';

/** What a shared Job Profile shows: { rating, contests, best, badges: {top10, top100, streak4} }. */
export function ContestRatingView({ rating, testid = 'contest-rating' }) {
  if (!rating || !rating.contests) return null;
  const got = earned(rating.badges);
  return (
    <section className="card stack g8" aria-label="Contest rating" data-testid={testid}>
      <strong className="row g8"><IcChart size={16} />Contest rating {rating.rating}</strong>
      <span className="small">After {rating.contests} rated Nm7 {rating.contests === 1 ? 'contest' : 'contests'}{rating.best ? `, best ${rating.best}` : ''}.</span>
      {got.length > 0 && <span className="row g8" style={{ flexWrap: 'wrap' }}>{got.map(([k, , n]) => <BadgeChip key={k} k={k} count={n} />)}</span>}
      <span className="xs muted">Timed practice contests on Nm7, not a verified skill check.</span>
    </section>
  );
}

/** My own rating and badges in the profile area: nothing before a first rated contest or badge. */
export function MyContestRecord() {
  const [st] = useContestRecord();
  const d = st.data;
  if (!d || (!d.rating?.rated && !earned(d.counts).length)) return null;
  return <RatingSummary record={d} compact />;
}

/** The Job Profile switch, saved with the other privacy switches. */
export function ShowContestRating({ on, onChange, children }) {
  return (
    <>
      <label className="sh-check"><input type="checkbox" role="switch" checked={!!on} onChange={(e) => onChange(e.target.checked)} data-testid="pf-show-contest-rating" />Show my contest rating on my Job Profile</label>
      <span className="xs muted" style={{ paddingLeft: 28 }} data-testid="pf-contest-rating-consent">Off unless you turn it on. Shows your contest rating, how many rated contests you took and your contest badge counts (no contest names or ranks), wherever your Job Profile is shown, once you have a rating.</span>
      {children}
    </>
  );
}
