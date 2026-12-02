// The status pill at the top of every page of the full dashboard (/me): "3 ready · 1 needs you · 12 sent · 72 min
// saved". Each part opens its list: ready -> the jobs ready to send or apply to, need you -> the answers or approvals
// waiting, sent and minutes -> the Applications tracker (its "Applied" number, all time). The minutes are sent x the
// minutes one application takes by hand (Admin -> Auto Apply, 6 by default). Hidden while every number is 0 (a new
// account has nothing to show yet). Not on the Easy dashboard (/me/simple): it keeps one clear next step per screen.
// English, Telugu and Hindi (pill.*).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../../lib/i18n';
import { LIVE } from '../../lib/auth';
import { http } from '../../services/http';
import { AA_CHANGED } from './AutoSummaryCard';

const URL = '/api/me/auto-apply/pill';

/** Where each part goes: Auto Apply 2.0's tabs for people who use it, else the Auto Apply page's lists. */
export function pillLinks(d) {
  const v2 = '/me/auto-apply/v2?tab=';
  return {
    ready: d.v2 ? `${v2}ready` : '/me/auto-apply/v2?tab=applied#ready',
    needYou: d.v2 ? `${v2}${d.needsAnswer > 0 || !d.needYou ? 'waiting' : 'approve'}` : '/me/auto-apply/v2?tab=applied#needs',
    sent: '/me/jobs',
    minutes: '/me/jobs',
  };
}

/** Shown only when there is something to count. */
export const pillShown = (d) => !!d && (d.ready > 0 || d.needYou > 0 || d.sent > 0);

export function PillView({ d, t }) {
  if (!pillShown(d)) return null;
  const to = pillLinks(d);
  const parts = [
    ['ready', t('pill.ready', { n: d.ready })],
    ['needYou', t('pill.needYou', { n: d.needYou })],
    ['sent', t('pill.sent', { n: d.sent })],
    ['minutes', t('pill.saved', { n: d.minutes })],
  ];
  return (
    <nav className="me-pill" aria-label={t('pill.label')} data-testid="me-pill">
      {parts.map(([k, label], i) => (
        <span key={k} className="me-pill-part">
          {i > 0 && <span className="me-pill-dot" aria-hidden="true">·</span>}
          <Link to={to[k]} className={`me-pill-link ${k === 'needYou' && d.needYou > 0 ? 'me-pill-warn' : ''}`} data-testid={`me-pill-${k}`}>{label}</Link>
        </span>
      ))}
    </nav>
  );
}

export default function StatusPill({ routeKey }) {
  const [t] = useLang();
  const [d, setD] = useState(null);
  // counted again on each page change (the server keeps the answer for 30 seconds)
  useEffect(() => { if (LIVE) http(URL).then(setD, () => {}); }, [routeKey]);
  // and at once after an answer, an approval or a tap on an Auto Apply list
  useEffect(() => {
    const again = () => { if (LIVE) http(`${URL}?fresh=1`).then(setD, () => {}); };
    window.addEventListener(AA_CHANGED, again);
    return () => window.removeEventListener(AA_CHANGED, again);
  }, []);
  return <PillView d={d} t={t} />;
}
