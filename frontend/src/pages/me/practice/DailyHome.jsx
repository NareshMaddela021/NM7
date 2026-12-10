// Daily practice (/me/practice/daily): today's 5 items (2 aptitude, 1 pseudocode, 1 SQL, 1 coding), the same for
// everyone and picked by the server at 00:00 IST, with "N of 5 done". Each item opens its normal practice page with a
// "Back to today's set" link. An item is done when it is solved today: an aptitude or pseudocode answer right (after any
// number of tries), an SQL or coding problem accepted. Below: my current and best streak (days in a row with all 5
// done; one freeze a week covers a missed day by itself) and the last 30 days. Data: lib/daily.js. For a student in a
// course (nm7 Courses K3), Today's lesson under the set: the server picks it (lesson), an extra outside the 5.
// Plan C (C3): under it, today's task of a plan from the student's college (MyPlans.jsx), when they have one, and
// today's task of any drive prep sprint my college gave me (SprintPlans.jsx, Plan C C4).
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCalendar, IcCheck, IcClock } from '../../../components/icons';
import { KIND_NAME, itemLink, useDaily } from '../../../lib/daily';
import { aptTopicById } from '../../../lib/aptitude';
import { problemById } from '../../../lib/coding';
import { sqlTopicById, topicOfId as sqlTopicOfId } from '../../../lib/sql';
import { countOf } from '../../../lib/format';
import { STREAKS } from '../../../lib/practiceCards';
import { Level } from './PracticeHome';
import SharePrompt from '../../../components/SharePrompt';
import { TodayLesson } from '../courses/LessonLinks';
import PlanToday from '../MyPlans';
import { SprintToday } from '../SprintPlans';
import '../../../styles/practice.css';

const STATE_NAME = { done: 'all 5 done', frozen: 'covered by a freeze', today: 'today', missed: 'not done' };

/** A short name for an item: the coding problem's title, else its topic. */
export function itemTitle(item) {
  if (item.kind === 'coding' || item.kind === 'basics') return problemById(item.id)?.title || item.id;
  if (item.kind === 'sql') return sqlTopicById(item.topic || sqlTopicOfId(item.id))?.name || 'SQL problem';
  return aptTopicById(item.topic)?.name || item.topic;
}

/** "Tue 8 Dec" for a YYYY-MM-DD day (read as a calendar day, not a time). */
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export function dayName(day) {
  const d = new Date(`${day}T00:00:00Z`);
  return `${WEEKDAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
}

function Items({ items }) {
  return (
    <ol className="dp-items" data-testid="dp-items">
      {items.map((x) => (
        <li key={x.id}>
          <Link className="px-row dp-item" to={itemLink(x)} data-testid={`dp-item-${x.id}`} data-done={x.done || undefined}>
            <span className="px-id">{KIND_NAME[x.kind] || x.kind}</span>
            <span style={{ minWidth: 0 }}>{itemTitle(x)}</span>
            <Level level={x.level} />
            {x.done ? <span className="px-solved"><IcCheck size={14} />Done</span> : <span className="lp-go row g4 small">Start<IcArrowRight size={14} /></span>}
          </Link>
        </li>
      ))}
    </ol>
  );
}

function Calendar({ days }) {
  return (
    <div className="stack g8">
      <span className="small muted row g8"><IcCalendar size={16} />Last 30 days</span>
      <ol className="dp-cal" aria-label="Last 30 days" data-testid="dp-calendar">
        {days.map((c) => (
          <li key={c.day} className="dp-cal-day" data-state={c.state} title={`${dayName(c.day)}: ${STATE_NAME[c.state] || c.state}`}>
            <span className="sr-only">{`${dayName(c.day)}: ${STATE_NAME[c.state] || c.state}`}</span>
          </li>
        ))}
      </ol>
      <span className="xs muted dp-legend"><span className="dp-cal-day" data-state="done" aria-hidden="true" />All 5 done<span className="dp-cal-day" data-state="frozen" aria-hidden="true" />Freeze used<span className="dp-cal-day" data-state="missed" aria-hidden="true" />Not done</span>
    </div>
  );
}

/** The page body for a loaded day ({ day, items, done, total, streak, calendar } from GET /api/me/daily). */
export function DailyView({ d }) {
  const all = d.total > 0 && d.done >= d.total;
  const pct = d.total ? Math.round((d.done / d.total) * 100) : 0;
  return (
    <div className="stack g16">
      <section className="px-card" data-testid="dp-today">
        <span className="row g8 small muted"><IcClock size={16} />Today’s set · {dayName(d.day)} · about 15 min</span>
        <strong className="px-card-title" data-testid="dp-progress">{d.done} of {d.total} done</strong>
        <span className="px-bar" role="progressbar" aria-valuenow={d.done} aria-valuemin={0} aria-valuemax={d.total} aria-label="Today’s set"><span style={{ width: `${pct}%` }} /></span>
        {all ? <><p className="px-note ok" data-testid="dp-all-done"><IcCheck size={16} /> All done for today. A new set comes at midnight (IST).</p><SharePrompt what={{ kind: 'daily' }} label="Share today’s set" testid="dp-share" /></>
          : <span className="xs muted">The same set for everyone today. Solve each one on its practice page; it counts when you get it right today.</span>}
        {d.items.length ? <Items items={d.items} /> : <span className="small muted">No set today. Check again tomorrow.</span>}
      </section>
      <TodayLesson lesson={d.lesson} />
      <PlanToday />
      <SprintToday />
      <section className="px-card" data-testid="dp-streak" title={STREAKS.daily.hint}>
        <div className="dp-streaks">
          <span className="stack g4"><span className="small muted">{STREAKS.daily.name}</span><span className="px-big" data-testid="dp-current">{countOf(d.streak.current, 'day')}</span></span>
          <span className="stack g4"><span className="small muted">Best daily practice streak</span><span className="px-big" data-testid="dp-best">{countOf(d.streak.best, 'day')}</span></span>
        </div>
        <span className="xs muted">Finish all 5 every day to keep it going. If you miss a day, one free freeze a week (Monday to Sunday) keeps your streak.{d.streak.freezeUsedThisWeek ? ' This week’s freeze is used.' : ''}</span>
        <Calendar days={d.calendar} />
      </section>
    </div>
  );
}

export default function DailyHome() {
  const { loading, data, error, preview } = useDaily();
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Daily practice" sub="Five short questions every day across aptitude, pseudocode, SQL and coding, to keep the habit going." />
      {preview ? <p className="px-note" data-testid="dp-preview">Daily practice is saved to your account. Sign in to see today’s set.</p>
        : error ? <p className="error" role="alert">{error}</p>
          : loading || !data ? <p className="muted" role="status">Loading today’s set...</p>
            : <DailyView d={data} />}
    </div>
  );
}
