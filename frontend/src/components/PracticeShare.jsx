// Share after practice (live only; the server decides, app/social/practice.py). A right answer's reply carries
// `share`: { panel, note, firstSolve, streak, points }.
//   panel       the 5th Daily practice item was just solved on this page: "Today's set done" ("All 5 done today -
//               Activity streak: day N - +P points", since the server's streak is the activity streak) with Share my streak,
//               Send to friends and Back to Daily practice. The server offers it once per IST day, on whichever of the
//               5 practice pages (aptitude, pseudocode, technical MCQ, SQL, coding) finished the set.
//   note        the day's first practice (the activity streak went up): only a small "Activity streak: day N - Share" note.
//   firstSolve  the first right answer to this question: FirstSolveShare shows its Share button (never on a repeat).
// The panel or note stays on the page until closed, even after the next answer, and never comes back once closed.
import '../styles/social.css';
import { Suspense, lazy, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcFlame, IcShare, IcUsers, IcX } from './icons';
import { LIVE } from '../services/http';
import { DAILY_PATH } from '../lib/daily';
import { STREAKS } from '../lib/practiceCards';
import SharePrompt from './SharePrompt';

const ShareCardSheet = lazy(() => import('./ShareCardSheet'));

const pts = (n) => `+${n} point${n === 1 ? '' : 's'}`;

/** The once-a-day panel or the small first-practice note, from the latest `share` the server sent. */
export default function PracticeShare({ share }) {
  const [offer, setOffer] = useState(null);
  const [closed, setClosed] = useState(false);
  const [open, setOpen] = useState(null);
  useEffect(() => {
    if (!share) return;
    if (share.panel) { setOffer({ ...share, note: false }); setClosed(false); } else if (share.note) { setOffer((o) => (o?.panel ? o : share)); setClosed(false); }
  }, [share]);
  if (!LIVE || !offer || closed) return null;
  const sheet = open && <Suspense fallback={null}><ShareCardSheet what={open.what} start={open.start} onClose={() => setOpen(null)} /></Suspense>;
  const close = <button type="button" className="link-btn ps-close" onClick={() => setClosed(true)} aria-label="Close" data-testid="ps-close"><IcX size={16} /></button>;
  if (offer.panel) {
    return (
      <section className="mcard ps-panel" role="status" aria-label="Today’s set done" data-testid="ps-panel">
        <div className="row g8 ps-head">
          <strong className="row g8 ps-title"><IcFlame size={20} /><span title={STREAKS.activity.hint}>All 5 done today - {STREAKS.activity.name}: day {offer.streak} - {pts(offer.points)}</span></strong>
          {close}
        </div>
        <div className="row g8 wrap">
          <button type="button" className="btn btn-signal sc-btn" onClick={() => setOpen({ what: { kind: 'streak' } })} data-testid="ps-share-streak"><IcShare size={16} />Share my streak</button>
          <button type="button" className="btn btn-outline sc-btn" onClick={() => setOpen({ what: { kind: 'daily' }, start: 'friends' })} data-testid="ps-send-friends"><IcUsers size={16} />Send to friends</button>
          <Link to={DAILY_PATH} className="btn btn-ghost sc-btn" data-testid="ps-back-daily">Back to Daily practice</Link>
        </div>
        {sheet}
      </section>
    );
  }
  return (
    <span className="row g8 ps-note" role="status" data-testid="ps-note">
      <IcFlame size={16} /><span className="small" title={STREAKS.activity.hint}>{STREAKS.activity.name}: day {offer.streak} -</span>
      <button type="button" className="link-btn small" onClick={() => setOpen({ what: { kind: 'streak' } })} data-testid="ps-note-share">Share</button>
      {close}
      {sheet}
    </span>
  );
}

/** The Share button after a right answer, only when the server says it was the first right answer to it. */
export function FirstSolveShare({ share, what, label = 'Share this', testid = 'ps-first' }) {
  if (!LIVE || !share?.firstSolve || !what) return null;
  return <SharePrompt what={what} label={label} testid={testid} />;
}
