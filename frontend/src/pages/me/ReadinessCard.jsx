// "Placement readiness" (Plan C, college placement readiness): the student's full card, on My progress (PR D1: Home shows the short block, homeParts.jsx). It shows exactly
// what a college sees for this student (the five skill scores, Overall, points, activity streak and where points came
// from), worked out on the server from things the student already does (GET /api/me/readiness, backend
// app/college/readiness.py). One line says whether a college can see it: only while the student shares with it.
// The plans area lists plans from the student's college: C3 catch-up plans (MyPlans.jsx) and C4 drive prep sprints
// (SprintPlans.jsx); each part draws only its own kind. PR L4: courses my college gave me with a deadline
// (MyCollegeCourses.jsx, `courses`) come first. Nothing while loading, on an error or in the preview build.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../../lib/i18n';
import { LIVE } from '../../lib/auth';
import { http } from '../../services/http';
import { IcTarget } from '../../components/icons';
import { RD_SOURCE_NAME, rt } from './readinessStrings';
import { PlanList } from './MyPlans';
import { SprintPlansView } from './SprintPlans';
import MyCollegeCourses from './MyCollegeCourses';
import '../../styles/readiness.css';

function Score({ name, score, label, testid, big = false }) {
  const none = score == null;
  return (
    <span className={`rd-tile${big ? ' rd-tile-big' : ''}`} data-testid={testid} data-band={none ? 'no_data' : undefined}>
      <span className="xs muted">{name}</span>
      <strong className="rd-num">{none ? '-' : score}</strong>
      <span className="xs">{label}</span>
    </span>
  );
}

/** The card from GET /api/me/readiness (pure, so tests can draw every state). */
export function ReadinessView({ d, lang = 'en' }) {
  const t = rt(lang);
  if (!d?.skills || !d?.overall) return null;
  const shared = !!d.sharing?.shared;
  const sources = (d.sources || []).filter((s) => s.points > 0);
  const label = (x) => (x.score == null ? t('rd.noData') : x.label);
  return (
    <section className="mcard stack g12" aria-labelledby="rd-h" data-testid="home-readiness">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcTarget /></span>
        <span className="mcard-ht">
          <h2 id="rd-h" className="mcard-title">{t('rd.title')}</h2>
          <span className="mcard-sub">{t('rd.sub')}</span>
        </span>
      </header>
      <div className="rd-grid">
        <Score name={t('rd.overall')} score={d.overall.score} label={label(d.overall)} testid="rd-overall" big />
        {d.skills.map((s) => <Score key={s.key} name={s.name} score={s.score} label={label(s)} testid={`rd-${s.key}`} />)}
      </div>
      {d.skills.some((s) => s.score == null) && <span className="xs muted">{t('rd.noDataHelp')}</span>}
      <div className="rd-grid rd-grid-3">
        <span className="rd-tile"><span className="xs muted">{t('rd.points')}</span><strong className="rd-num" data-testid="rd-points">{d.points?.total ?? 0}</strong></span>
        <span className="rd-tile"><span className="xs muted">{t('rd.week')}</span><strong className="rd-num" data-testid="rd-week">{d.points?.week ?? 0}</strong></span>
        <span className="rd-tile"><span className="xs muted">{t('rd.streak')}</span><strong className="rd-num" data-testid="rd-streak">{t('rd.days', { n: d.streak?.current ?? 0 })}</strong></span>
      </div>
      <div className="stack g4" data-testid="rd-sources">
        <strong className="small">{t('rd.pointsFrom')}</strong>
        {sources.length ? (
          <ul className="rd-sources">
            {sources.map((s) => <li key={s.source}><span>{RD_SOURCE_NAME[s.source] || s.source}</span><strong>{s.points}</strong></li>)}
          </ul>
        ) : <span className="small muted">{t('rd.noPoints')}</span>}
      </div>
      <div className="stack g4 rd-plans" data-testid="rd-plans">
        <strong className="small">{t('rd.plansTitle')}</strong>
        <MyCollegeCourses courses={d.courses} lang={lang} />
        {d.plans?.some((p) => p.kind === 'sprint') && <SprintPlansView plans={d.plans} lang={lang} />}
        {(!(d.plans?.length || d.courses?.length) || d.plans?.some((p) => p.kind !== 'sprint')) && <PlanList plans={d.plans?.filter((p) => p.kind !== 'sprint')} today={d.today} lang={lang} />}
      </div>
      <details className="small" data-testid="rd-how">
        <summary><strong>{t('rd.how')}</strong></summary>
        <div className="stack g4" style={{ marginTop: 8 }}>
          <span>{t('rd.how1')}</span>
          <span>{t('rd.how2')}</span>
          <span>{t('rd.how3')}</span>
        </div>
      </details>
      <div className="row between g8" style={{ flexWrap: 'wrap' }}>
        <span className="small" data-testid="rd-sharing">{shared ? t('rd.shared', { colleges: (d.sharing.colleges || []).join(', ') }) : t('rd.notShared')}</span>
        <Link to="/me/practice" className="small">{t('rd.practice')}</Link>
      </div>
    </section>
  );
}

export default function ReadinessCard() {
  const [, lang] = useLang();
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!LIVE) return undefined;
    let live = true;
    http('/api/me/readiness').then((x) => live && setD(x), () => live && setD(null));
    return () => { live = false; };
  }, []);
  return <ReadinessView d={d} lang={lang} />;
}
