// Practice points and the activity grid: the dashboard Home card, also shown on the Job Profile (a preview of what
// others see, only with "Show my activity" on) and in the expert's view of a shared Job Profile. The "Activity streak"
// counts days with at least one practice activity; it is not the Daily practice streak (all 5 items done), which
// stays on the Daily practice page. Nothing while loading, on an error or in the preview build.
import { useLinkOff } from './menuContext';
import { Link } from 'react-router-dom';
import ActivityGrid from '../../components/ActivityGrid';
import { IcSpark } from '../../components/icons';
import { POINTS_RULES, plural, usePoints } from '../../lib/points';
import SharePrompt from '../../components/SharePrompt';

/** The five numbers: total points, this week, activity streak, best activity streak, activities in the last year. */
export function ActivityStats({ stats }) {
  const tiles = [
    ['total', 'Total points', stats.total],
    ['week', 'This week', plural(stats.week, 'point')],
    ['streak', 'Activity streak', plural(stats.currentStreak, 'day')],
    ['best', 'Best activity streak', plural(stats.bestStreak, 'day')],
    ['year', 'Activities in the last year', stats.activitiesYear],
  ];
  return (
    <div className="ac-stats">
      {tiles.map(([k, label, v]) => (
        <span key={k} className="ac-stat"><span className="xs muted">{label}</span><strong className="ac-num" data-testid={`ac-${k}`}>{v}</strong></span>
      ))}
    </div>
  );
}

/** How points are earned (the server's table, app/seek/points_rules.py). */
export function HowPoints({ cap = 300 }) {
  return (
    <details className="small" data-testid="ac-how">
      <summary><strong>How points work</strong></summary>
      <ul className="stack g4" style={{ margin: '8px 0 0', paddingLeft: 18 }}>
        {POINTS_RULES.map(([what, pts]) => <li key={what}>{what}: {pts}</li>)}
        <li>Up to {cap} points a day (India time). Solving the same thing again earns no more points.</li>
        <li>Activity streak: days in a row with at least one of these. Your Daily practice streak (all 5 done) is on the Daily practice page.</li>
      </ul>
    </details>
  );
}

/** The card: stats, the grid with tap details, how points work. `compact` drops the practice link and the rules. */
export function ActivityCardView({ d, title = 'My practice activity', compact = false, testid = 'home-activity' }) {
  const linkOff = useLinkOff(); // PR D1: no Practice link while Admin has Practice Off
  if (!d?.stats || !d?.grid) return null;
  return (
    <section className="card stack g12" aria-label={title} data-testid={testid}>
      <div className="row between g8">
        <strong className="row g8"><IcSpark size={16} />{title}</strong>
        {!compact && !linkOff('/me/practice') && <Link to="/me/practice" className="small">Practice</Link>}
      </div>
      <ActivityStats stats={d.stats} />
      <ActivityGrid grid={d.grid} />
      {!compact && <HowPoints cap={d.cap} />}
    </section>
  );
}

export default function ActivityCard() {
  const { data } = usePoints();
  if (!data?.stats) return null;
  return (
    <>
      <ActivityCardView d={data} />
      {data.stats.currentStreak > 0 && <SharePrompt what={{ kind: 'streak' }} label="Share my streak" testid="home-share" />}
    </>
  );
}

/** The Job Profile's preview of what others see with "Show my activity" on (loads only then). */
export function ProfileActivity() {
  const { data, loading, error } = usePoints();
  if (loading) return <span className="small muted" role="status">Loading your activity…</span>;
  if (error) return <span className="small muted">{error}</span>;
  return <ActivityCardView d={data} title="My practice activity (shown on my Job Profile)" compact testid="profile-activity" />;
}

/** The Job Profile's "Show my activity" switch (privacy.activity, off by default) with, while on, `children`: the
 * preview of what others see. Saved with the other Job Profile privacy switches. */
export function ShowActivity({ on, onChange, children }) {
  return (
    <>
      <label className="sh-check"><input type="checkbox" role="switch" checked={!!on} onChange={(e) => onChange(e.target.checked)} data-testid="pf-show-activity" />Show my activity: my practice points and activity grid on my Job Profile</label>
      <span className="xs muted" style={{ paddingLeft: 28 }}>Off unless you turn it on. Shown wherever your Job Profile is shown (today: your expert, when you let them see it).</span>
      {on && children}
    </>
  );
}
