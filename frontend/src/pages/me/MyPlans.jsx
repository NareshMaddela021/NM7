// Plans from my college (Plan C, C3): 14-day catch-up plans a college assigned (C4 adds drive prep sprints, same
// shape, kind "sprint"). On My progress inside "Placement readiness" (PlanList, from GET /api/me/readiness `plans`) and on Daily
// practice (PlanToday, GET /api/me/readiness/plans: today's task of each active plan). Progress is worked out on the
// server from what the student already does; nothing to tick here. Every link is an nm7 page.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../../lib/i18n';
import { LIVE } from '../../lib/auth';
import { http } from '../../services/http';
import { IcCalendar, IcCheck } from '../../components/icons';
import { rt } from './readinessStrings';
import '../../styles/readiness.css';

/** "Day 3 of 14", "Finished" or "Starts today". */
export function dayText(t, p) {
  if (p.status === 'finished') return t('rd.planFinished');
  return t('rd.planDay', { day: Math.max(1, Math.min(p.day || 1, 14)) });
}

function Task({ task }) {
  return (
    <li className="rd-task" data-done={task.done ? 'yes' : 'no'}>
      {task.done ? <IcCheck size={14} aria-hidden="true" /> : <span className="rd-dot" aria-hidden="true" />}
      <Link to={task.path}>{task.title}</Link>
      {task.done && <span className="sr-only"> (done)</span>}
    </li>
  );
}

function Plan({ p, t, today }) {
  const day = (p.days || []).find((d) => d.day === today);
  return (
    <li className="rd-plan" data-testid={`rd-plan-${p.id}`}>
      <span className="row between g8 rd-plan-h">
        <strong className="small">{p.title}</strong>
        <span className="xs muted">{dayText(t, p)}</span>
      </span>
      {p.from && <span className="xs muted">{t('rd.planFrom', { college: p.from })}</span>}
      <span className="rd-plan-bar" role="progressbar" aria-valuenow={p.pct} aria-valuemin={0} aria-valuemax={100} aria-label={p.title}><span style={{ width: `${p.pct}%` }} /></span>
      <span className="xs">{t('rd.planDone', { pct: p.pct, done: p.tasks.done, total: p.tasks.total, daily: p.daily.done })}</span>
      {p.status === 'active' && day && (
        <div className="stack g4" data-testid="rd-plan-today">
          <span className="xs muted">{t('rd.planToday')}</span>
          <ul className="rd-tasks">
            {day.tasks.map((x) => <Task key={x.id} task={x} />)}
            <Task task={{ id: 'daily', title: t('rd.planDaily'), path: p.dailyPath || '/me/practice/daily', done: day.dailyDone }} />
          </ul>
        </div>
      )}
      <details className="xs">
        <summary>{t('rd.planAll')}</summary>
        <ol className="rd-days">
          {(p.days || []).map((d) => (
            <li key={d.n}>
              <span className="muted">{t('rd.planDayN', { n: d.n })}</span>
              <ul className="rd-tasks">{d.tasks.map((x) => <Task key={x.id} task={x} />)}</ul>
            </li>
          ))}
        </ol>
      </details>
    </li>
  );
}

/** The plans area of "Placement readiness" (pure). `today`: the server's IST day (YYYY-MM-DD). */
export function PlanList({ plans, today, lang = 'en' }) {
  const t = rt(lang);
  if (!plans?.length) return <span className="small muted">{t('rd.plansNone')}</span>;
  return <ul className="rd-plan-list" data-testid="rd-plan-list">{plans.map((p) => <Plan key={p.id} p={p} t={t} today={today} />)}</ul>;
}

/** Daily practice: today's tasks from my college's plans (pure). */
export function PlanTodayView({ d, lang = 'en' }) {
  const t = rt(lang);
  if (!d?.todayTasks?.length) return null;
  return (
    <section className="px-card stack g8" data-testid="dp-plan">
      <span className="row g8 small muted"><IcCalendar size={16} aria-hidden="true" />{t('rd.planTodayTitle')}</span>
      {d.todayTasks.map((x) => (
        <div key={x.planId} className="stack g4">
          <strong className="small">{x.title} · {t('rd.planDayN', { n: x.n })}</strong>
          {x.from && <span className="xs muted">{t('rd.planFrom', { college: x.from })}</span>}
          <ul className="rd-tasks">{x.tasks.map((task) => <Task key={task.id} task={task} />)}</ul>
          <span className="xs muted">{x.dailyDone ? t('rd.planDailyDone') : t('rd.planDailyToo')}</span>
        </div>
      ))}
    </section>
  );
}

export default function PlanToday() {
  const [, lang] = useLang();
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!LIVE) return undefined;
    let live = true;
    http('/api/me/readiness/plans').then((x) => live && setD(x), () => live && setD(null));
    return () => { live = false; };
  }, []);
  return <PlanTodayView d={d} lang={lang} />;
}
