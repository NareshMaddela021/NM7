// My drive prep sprints (Plan C, C4): a plan my college gave me before a company's campus drive. On Home (the plans
// area of the Placement readiness card, from GET /api/me/readiness `plans`) and in Daily practice (GET /api/me/sprints):
// today's task with a link to its Nm7 practice page, how much of the plan is done, past tasks to catch up on and the
// next milestone; the whole plan folds open. Shown only while I share with that college; nothing in the preview build.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcCalendar, IcCheckCircle } from '../../components/icons';
import { LIVE } from '../../lib/auth';
import { useLang } from '../../lib/i18n';
import { http } from '../../services/http';
import { sprintDate, st } from '../org/collegeSprintStrings';
import '../../styles/college-sprints.css';

/** One sprint (pure). full: also the whole plan. */
export function SprintCard({ p, lang = 'en', full = true }) {
  const t = st(lang);
  const pr = p.progress || {};
  const task = p.today;
  return (
    <div className="sp-mine" data-testid={`sp-mine-${p.id}`}>
      <span className="stack g2">
        <strong className="small">{t('sp.my', { company: p.company })}</strong>
        <span className="xs muted">{t('sp.myFrom', { college: p.college, date: sprintDate(p.driveDate) })}</span>
      </span>
      {p.status === 'upcoming' ? <span className="small" data-testid="sp-mine-starts">{t('sp.startsOn', { date: sprintDate(p.start) })}</span> : (
        <div className="sp-mine-today" data-testid="sp-mine-today">
          <span className="stack g2">
            <span className="xs muted">{t('sp.today')}{task ? ` · ${t('sp.day', { n: task.day })} · ${t('sp.min', { n: task.minutes })}` : ''}</span>
            <span className="small">{task ? task.title : t('sp.noToday')}</span>
          </span>
          {task && (task.done
            ? <span className="sp-tag" data-testid="sp-mine-done"><IcCheckCircle size={14} />{t('sp.todayDone')}</span>
            : <Link className="btn btn-signal btn-sm" to={task.link} data-testid="sp-mine-go">{t('sp.start')}</Link>)}
        </div>
      )}
      <span className="sp-prog">
        <span className="sp-bar" role="progressbar" aria-valuenow={pr.pct || 0} aria-valuemin={0} aria-valuemax={100} aria-label={t('sp.my', { company: p.company })}><span style={{ width: `${Math.max(0, Math.min(100, pr.pct || 0))}%` }} /></span>
        <span className="xs" data-testid="sp-mine-progress">{t('sp.progress', { pct: pr.pct || 0, n: pr.done || 0, of: pr.total || 0 })}</span>
      </span>
      {pr.behind && <span className="xs" data-testid="sp-mine-behind">{t('sp.myBehind', { n: pr.overdue })}</span>}
      {p.nextMilestone && <span className="xs muted">{t('sp.next', { title: p.nextMilestone.title, date: sprintDate(p.nextMilestone.date) })}</span>}
      {full && p.plan?.length > 0 && (
        <details className="small">
          <summary>{t('sp.seePlan')}</summary>
          <ol className="sp-mine-plan" data-testid="sp-mine-plan">
            {p.plan.map((d) => (
              <li key={d.day} data-today={d.date === task?.date || undefined}>
                <span className="xs muted sp-day">{t('sp.day', { n: d.day })} · {sprintDate(d.date)}</span>
                <Link to={d.link}>{d.title}</Link>
                <span className="xs muted">{d.done ? t('sp.taskDone') : t('sp.taskOpen')}</span>
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}

/** The sprints among my plans (other kinds of plan are drawn by their own parts). */
export function SprintPlansView({ plans, lang = 'en', full = true }) {
  const mine = (plans || []).filter((p) => p.kind === 'sprint');
  if (!mine.length) return null;
  return <div className="stack g8" data-testid="sp-mine">{mine.map((p) => <SprintCard key={p.id} p={p} lang={lang} full={full} />)}</div>;
}

/** Daily practice: my sprints' tasks for today (nothing when I have none). */
export function SprintToday() {
  const [, lang] = useLang();
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!LIVE) return undefined;
    let live = true;
    http('/api/me/sprints').then((x) => live && setD(x), () => live && setD(null));
    return () => { live = false; };
  }, []);
  if (!d?.sprints?.length) return null;
  return (
    <section className="px-card" data-testid="dp-sprints" aria-label={st(lang)('sp.title')}>
      <span className="row g8 small muted"><IcCalendar size={16} />{st(lang)('sp.title')}</span>
      <SprintPlansView plans={d.sprints} lang={lang} full={false} />
    </section>
  );
}
