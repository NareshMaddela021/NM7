// /college-invite/:token — the personal join link a college emailed with bulk invite. No join code needed: the link
// is only for the invited email address and works once. Opening it shares nothing; the student signs in with that
// address, then joins exactly as with a join code: the consent box, the group's questions and the resume to share.
// ?stop=1 (the email's last line): no more emails about this invite.
// Branch and year of passing come filled in from the college's student list (PR IV); the student can change them.
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { Spinner, useToast } from '../../components/ui';
import { LIVE, useAuth } from '../../lib/auth';
import { reloadMe } from '../../lib/customerStore';
import { flush } from '../../lib/meLive';
import { usePageMeta } from '../../lib/meta';
import { http } from '../../services/http';
import { fmtDay } from '../me/shared';
import { BranchYear } from '../me/MyCollege';
import { invitePrefill, inviteProfileBody } from '../../lib/collegeJoin';
import FieldInputs from './FieldInputs';
import '../../styles/me-account.css';
import '../../styles/org-groups.css';
import { IcLock } from '../../components/icons';

function Frame({ children }) {
  return (<><Header /><main id="main" className="container stack g20 og-join-page" style={{ maxWidth: 680, padding: '32px 16px 72px' }}>{children}</main><SiteFooter /></>);
}

function useServer(path) {
  const [st, setSt] = useState({ loading: !!path });
  useEffect(() => {
    if (!path) return undefined;
    let off = false;
    http(path).then((data) => !off && setSt({ data }), (error) => !off && setSt({ error }));
    return () => { off = true; };
  }, [path]);
  return st;
}

export default function CollegeInviteJoin() {
  const { token } = useParams();
  const [sp] = useSearchParams();
  usePageMeta({ title: 'Join your college on Nm7', description: 'Your college invited you to join on Nm7.', noindex: true });
  const { user, ready } = useAuth();
  const info = useServer(LIVE ? `/api/public/college-invites/${encodeURIComponent(token)}` : null);
  const customer = user?.role === 'customer';
  const resumes = useServer(LIVE && customer ? '/api/me/resumes' : null);
  const [consent, setConsent] = useState(false);
  const [recruit, setRecruit] = useState(false);
  const [values, setValues] = useState(null);
  const [by, setBy] = useState(null);
  const [pick, setPick] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [stopped, setStopped] = useState(false);
  const nav = useNavigate();
  const toast = useToast();
  const here = encodeURIComponent(`/college-invite/${token}`);

  if (!LIVE) return <Frame><h1 className="display h2">Join your college</h1><p className="muted">Invites work on the live site (nm7.si) only.</p></Frame>;
  if (info.loading || !ready) return <Frame><div className="row g12 muted" role="status"><Spinner /> Loading…</div></Frame>;
  if (info.error) {
    return (
      <Frame>
        <div className="mcard mcard-bad og-center-card" role="alert" data-testid="ci-error">
          <span className="og-big-ic bad" aria-hidden="true">!</span>
          <h1 className="display" style={{ fontSize: 26 }}>{info.error.code === 'invite_used' ? 'You’ve already used this invite' : 'This invite link doesn’t work'}</h1>
          <p>{info.error.message}</p>
          <Link to="/me/groups" className="btn btn-outline">My groups</Link>
        </div>
      </Frame>
    );
  }
  const j = info.data;
  const defs = j.customFields || [];
  const vals = values || j.prefill || {};
  const start = invitePrefill(j);
  const byNow = by || start;
  const list = [...(resumes.data || [])].sort((a, b) => (b.updated || 0) - (a.updated || 0));
  const chosen = pick || list[0]?.id || '';
  const missing = defs.filter((f) => f.required && !String(vals[f.key] || '').trim());

  const stop = async () => {
    setBusy(true);
    try { await http(`/api/public/college-invites/${encodeURIComponent(token)}/stop`, { method: 'POST' }); setStopped(true); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };
  const submit = async (e) => {
    e.preventDefault();
    if (!consent) { setError('Please tick the box to agree first. Nothing is shared until you do.'); return; }
    if (missing.length) { setError(`Please fill in: ${missing.map((f) => f.label).join(', ')}.`); return; }
    if (!chosen) { setError('Please make a resume first, then come back to this link.'); return; }
    setBusy(true); setError('');
    try {
      await flush();
      await http(`/api/me/college-invites/${encodeURIComponent(token)}/join`, { method: 'POST', body: { consent: true, resumeId: chosen, fields: vals, recruiterOptIn: !!(recruit && j.shareWithRecruiters), ...inviteProfileBody(byNow, start) } });
      toast(`You joined ${j.groupName}`);
      reloadMe();
      nav('/me/groups');
    } catch (err) {
      setError(err.message);
      toast(err.message);
    } finally { setBusy(false); }
  };

  if (sp.get('stop') === '1') {
    return (
      <Frame>
        <div className="mcard og-center-card" data-testid="ci-stop">
          <h1 className="display" style={{ fontSize: 26 }}>No more emails about this invite?</h1>
          {stopped || j.stopped ? <p>Done. {j.orgName} won’t send you reminders about this invite through Nm7.</p> : <p>{j.orgName} invited you to join {j.groupName} on Nm7. We’ll stop reminder emails about it. The link still works until {fmtDay(j.expiresAt)} if you change your mind.</p>}
          {!(stopped || j.stopped) && <button type="button" className="btn btn-signal" disabled={busy} onClick={stop} data-testid="ci-stop-yes">Stop these emails</button>}
          {error && <p className="small" role="alert" style={{ color: 'var(--danger)' }}>{error}</p>}
        </div>
      </Frame>
    );
  }

  return (
    <Frame>
      <div className="mcard og-join-hero" data-testid="ci-hero">
        <span className="og-join-av" aria-hidden="true">{(j.orgName || '?').trim().charAt(0).toUpperCase()}</span>
        <div className="stack g4" style={{ minWidth: 0 }}>
          <span className="mchip mchip-neutral" style={{ alignSelf: 'flex-start' }}>College invite{j.city ? ` · ${j.city}` : ''}</span>
          <h1 className="display h2 og-join-name">{j.orgName}</h1>
          <p className="lead og-join-group">{j.groupName}</p>
        </div>
      </div>
      <p className="og-join-intro">{j.orgName} invited you to join {j.groupName} on Nm7. No join code needed: this link is only for <strong>{j.email}</strong>, works once and expires on {fmtDay(j.expiresAt)}.</p>
      <p className="small" data-testid="ci-consent-note">{j.consentNote}</p>
      <form className="mcard og-join-form" onSubmit={submit} aria-label="Join your college">
        {!user && (
          <div className="stack g8">
            <span className="small muted">First, create a free account or sign in with {j.email}.</span>
            <div className="row g8 og-join-auth">
              <Link className="btn btn-signal" to={`/signup?next=${here}`}>Create a free account</Link>
              <Link className="btn btn-outline" to={`/login?next=${here}`}>I have an account: sign in</Link>
            </div>
          </div>
        )}
        {user && !customer && <p className="small" role="alert">You’re signed in with a {user.role} account. Please sign in with your own account ({j.email}) to join.</p>}
        {customer && (
          <>
            <label className="og-toggle-row">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} data-testid="ci-consent" />
              <span>{j.consentText}</span>
            </label>
            {j.shareWithRecruiters && (
              <label className="og-toggle-row">
                <input type="checkbox" checked={recruit} onChange={(e) => setRecruit(e.target.checked)} />
                <span>Allow {j.orgName} to share my resume with recruiters <span className="small muted">(optional, you can change this any time in My groups)</span></span>
              </label>
            )}
            {defs.length > 0 && <div className="og-join-fields"><FieldInputs defs={defs} values={vals} set={setValues} /></div>}
            {(j.branches || []).length > 0 && (
              <div className="stack g4" data-testid="ci-branch-year">
                <BranchYear v={byNow} set={setBy} branches={j.branches} years={j.years || []} idp="ci-by" />
                {(start.branch || start.year) && <span className="xs faint">Filled in from your college’s student list. Change it if it’s wrong.</span>}
              </div>
            )}
            <div className="field">
              <label className="label" htmlFor="ci-resume">Resume to share</label>
              {resumes.loading ? <span className="small muted"><Spinner /> Loading your resumes…</span> : list.length === 0
                ? <span className="small">You don’t have a resume yet. <Link to="/builder">Make one (free)</Link>, then open this link again.</span>
                : (
                  <select id="ci-resume" className="input" value={chosen} onChange={(e) => setPick(e.target.value)} data-testid="ci-resume">
                    {list.map((r) => <option key={r.id} value={r.id}>{r.name} · updated {fmtDay(r.updated)}</option>)}
                  </select>
                )}
            </div>
            <button type="submit" className="btn btn-signal btn-lg og-join-submit" disabled={busy || resumes.loading} data-testid="ci-join">{busy ? 'Joining…' : 'Agree and join'}</button>
          </>
        )}
        {error && <p className="small" role="alert" style={{ color: 'var(--danger)' }}>{error}</p>}
      </form>
      <p className="xs faint og-join-safe"><IcLock size={14} /> Nm7 never asks for Aadhaar or other ID numbers. Only {j.orgName} and Nm7 see what you choose to share.</p>
    </Frame>
  );
}
