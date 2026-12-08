// /stop-alerts#t=…: the "Stop these emails" link in the resume health email (no sign-in needed). The token is in the
// address fragment, so it never reaches server logs; one tap confirms.
import { Suspense, lazy, useState } from 'react';
import { Link } from 'react-router-dom';
import Header from '../components/Header';
import { http } from '../services/http';

const tokenOf = (hash) => (/(?:^#|&)t=([A-Za-z0-9._-]{10,200})/.exec(hash || '') || [])[1] || '';
const KINDS = {
  health: { title: 'Resume health emails', ask: 'Stop the emails about small fixes for your resume? The tips stay on your dashboard.', done: 'resume health emails', api: '/api/public/health/unsubscribe', where: <Link to="/me/settings">Settings</Link> },
  followups: { title: 'Follow-up reminder emails', ask: 'Stop the emails that remind you to follow up a week after you apply? The reminder still shows on My applications.', done: 'follow-up reminder emails', api: '/api/public/jobs/stop-followups', where: <Link to="/me/jobs">My applications</Link> },
  autoapply: { title: 'Auto Apply summary emails', ask: 'Stop the daily Auto Apply summary and the weekly report? Auto Apply keeps working; you can see everything on the Auto Apply page.', done: 'Auto Apply summary emails', api: '/api/public/auto-apply/stop-emails', where: <Link to="/me/auto-apply">Auto Apply</Link> },
  searches: { title: 'Saved search emails', ask: 'Stop the emails with new jobs for your saved searches? Your saved searches stay on the Jobs page.', done: 'saved search emails', api: '/api/public/jobs/stop-search-alerts', where: <Link to="/jobs?searches=1">Saved searches</Link> },
  alerts: { title: 'Job alert emails', ask: 'Stop the emails with new jobs that match your alert? You can turn them back on any time.', done: 'job alert emails', api: '/api/public/jobs/stop-alerts', where: <Link to="/me/settings#job-alerts">Profile & settings</Link> },
  vetting: { title: 'Skill check invites', ask: 'Stop the weekly invite to get a skill verified? You can still take skill checks any time.', done: 'skill check invites', api: '/api/public/vetting/stop-invites', where: <Link to="/me/skill-checks">Skill checks</Link> },
  friends: { title: 'Emails about friends’ messages', ask: 'Stop the emails about new messages from friends? Your messages stay in Messages.', done: 'emails about friends’ messages', api: '/api/public/friends/stop-nudges', where: <Link to="/me/messages?tab=friends">Messages</Link> },
  learn: { title: 'Learning path reminders', ask: 'Stop the weekly reminder about your unfinished learning path? Your progress stays on the Learning paths page.', done: 'learning path reminders', api: '/api/public/learn/stop-nudges', where: <Link to="/me/learn">Learning paths</Link> },
  progress: { title: 'Weekly progress and check-in emails', ask: 'Stop the weekly progress email and the day 7 / day 30 check-in emails after you join a job? You can still see everything on My progress.', done: 'progress emails', api: '/api/public/progress/stop', where: <Link to="/me/progress">My progress</Link> },
  setup: { title: 'Profile setup reminders', ask: 'Stop the weekly reminder about the next step of your profile? Your checklist stays on your dashboard.', done: 'profile setup reminders', api: '/api/public/setup/stop-reminders', where: <Link to="/me/settings#s-notify">Profile &amp; settings</Link> },
  weekly: { title: 'Weekly report email', ask: 'Stop the weekly email about your job search (applied, replies, interviews, time saved)? Your applications stay on My applications.', done: 'the weekly report email', api: '/api/public/weekly-report/stop', where: <Link to="/me/settings#s-notify">Profile &amp; settings</Link> },
  interviews: { title: 'Interview reminder emails', ask: 'Stop the reminder emails the day before an interview? Interview invitations and changes still come.', done: 'interview reminder emails', api: '/api/public/interviews/stop-reminders', where: <Link to="/me/drive">My drive day</Link> },
};
const TrustLink = lazy(() => import('./me/trust/TrustLink')); // Vetting Trust T1: #k=consent (take back) · #k=parent
const trustKind = (hash) => ((/(?:^#|&)k=(consent|parent|book|join|cjoin|ratt|rstay|rme)(?:&|$)/.exec(hash || '') || [])[1] || ''); // T11: book · join · cjoin · T15: ratt · rstay · rme
// A3: an employer's one-click opt-out from Auto Apply 2.0 emails (#k=employer&t=…) has its own page, loaded only here
const AutoApplyOptOut = lazy(() => import('./AutoApplyOptOut'));
const kindOf = (hash) => ((/(?:^#|&)k=(interviews|followups|alerts|searches|autoapply|learn|progress|setup|weekly|friends)(?:&|$)/.exec(hash || '') || [])[1] || 'health');

export default function StopAlerts() {
  const employer = typeof window !== 'undefined' && /(?:^#|&)k=employer(?:&|$)/.test(window.location.hash || '');
  return employer ? <Suspense fallback={null}><AutoApplyOptOut /></Suspense> : <StopMine />;
}

function StopMine() {
  const [token] = useState(() => tokenOf(typeof window !== 'undefined' ? window.location.hash : ''));
  const [k] = useState(() => KINDS[kindOf(typeof window !== 'undefined' ? window.location.hash : '')]);
  const [trust] = useState(() => trustKind(typeof window !== 'undefined' ? window.location.hash : ''));
  const [st, setSt] = useState({});
  const stop = async () => {
    setSt({ busy: true });
    try { await http(k.api, { method: 'POST', body: { token } }); setSt({ done: true }); } catch (e) { setSt({ error: e.message }); }
  };
  return (
    <>
      <Header />
      <main id="main" className="container stack g16" style={{ maxWidth: 560, padding: '48px 16px' }}>
        {trust ? <Suspense fallback={null}><TrustLink kind={trust} token={token} /></Suspense> : <>
        <h1 className="display h2">{k.title}</h1>
        {st.done ? (
          <p data-testid="stop-done">Done — you won’t get {k.done} any more. You can turn them back on in {k.where}.</p>
        ) : !token ? (
          <p>This link is incomplete. You can turn these emails off in {k.where}.</p>
        ) : (
          <>
            <p className="muted">{k.ask}</p>
            {st.error && <p role="alert" className="error">{st.error}</p>}
            <button type="button" className="btn btn-ink" style={{ alignSelf: 'flex-start' }} disabled={st.busy} onClick={stop} data-testid="stop-confirm">Stop these emails</button>
          </>
        )}
        </>}
      </main>
    </>
  );
}
