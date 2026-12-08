// The open account menu (loaded when it opens): home, settings, a link to the person's other dashboard (only for people
// who have both an expert role and a job seeker / student role: "Go to my expert dashboard" / "Go to my dashboard"; it
// opens that role's quick start first, once) — and sign out. No "Now: …" / "Switch to …" list and no "Add another role"
// here (Naresh): adding a role lives in Profile & settings ("Become an expert", "Hiring for a company?"). Stored roles
// are never changed. An admin also gets "Switch to: Job seeker / Student / Expert /
// Company / College view" (components/AdminViews.jsx); inside such a view "Back to Admin" replaces Sign out.
import { Suspense, lazy, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LIVE, homeFor, signOut } from '../lib/auth';
import { activeRoleOf, rolesOf, switchRole } from '../lib/roles';
import { getSetup, startPath } from '../lib/quickStart';

const AdminViewItems = lazy(() => import('./AdminViews').then((m) => ({ default: m.AccountItems })));
const ITEM = { border: 0, background: 'transparent', width: '100%', textAlign: 'left', cursor: 'pointer' };

export function AccountRoles({ user, onDone }) {
  const nav = useNavigate();
  const [busy, setBusy] = useState('');
  const [err, setErr] = useState('');
  const mine = rolesOf(user);
  const active = activeRoleOf(user);
  // the other dashboard, only when the person really has it (job seeker and student share one dashboard)
  const target = active === 'expert' ? mine.find((r) => r !== 'expert') : mine.includes('expert') ? 'expert' : null;
  const go = async (r) => {
    setBusy(r); setErr('');
    try {
      const u = await switchRole(r);
      // each role's quick start once: a role whose quick start isn't done opens it (steps already answered are passed)
      const done = await getSetup(r).then((s) => s.done, () => true);
      onDone?.();
      nav(done ? homeFor(u) : startPath(r));
    } catch (e) { setErr(e.message || 'Please try again.'); } finally { setBusy(''); }
  };
  if (!target) return null;
  return (
    <div className="stack g4" data-testid="account-roles" style={{ borderTop: '1px solid var(--border)', borderBottom: '1px solid var(--border)', padding: '4px 0' }}>
      <button role="menuitem" type="button" className="admin-link" disabled={!!busy} aria-busy={busy === target || undefined} style={{ ...ITEM, minHeight: 44 }} onClick={() => go(target)} data-testid="other-dashboard">
        {target === 'expert' ? 'Go to my expert dashboard' : 'Go to my dashboard'}
      </button>
      {err && <span role="alert" className="error xs" style={{ padding: '0 8px' }}>{err}</span>}
    </div>
  );
}

export default function AccountPanel({ user, onClose }) {
  const nav = useNavigate();
  const homeLabel = { customer: 'My dashboard', expert: 'Expert home', admin: 'Admin console' }[user.role];
  return (
    <div role="menu" className="card stack g4" style={{ position: 'absolute', right: 0, top: 48, width: 230, zIndex: 30, padding: 8, boxShadow: 'var(--shadow)' }}>
      <span className="xs muted" style={{ padding: '4px 8px' }}>{user.email}</span>
      {/* My dashboard opens its Home (/me) for every customer, students too (homeFor is where sign-in lands) */}
      <Link role="menuitem" to={user.role === 'customer' && !user.rolesPending ? '/me' : homeFor(user)} className="admin-link">{homeLabel}</Link>
      {user.role === 'customer' && <Link role="menuitem" to="/me/settings" className="admin-link">Profile & settings</Link>}
      {user.role === 'expert' && <Link role="menuitem" to="/expert/profile" className="admin-link">Expert profile</Link>}
      {LIVE && (user.view || user.role === 'admin') && <Suspense fallback={null}><AdminViewItems view={user.view} /></Suspense>}
      {user.role !== 'admin' && !user.view && <AccountRoles user={user} onDone={onClose} />}
      {!user.view && <button role="menuitem" type="button" className="admin-link" style={ITEM} onClick={async () => { const to = user.role === 'admin' ? '/admin/login' : '/'; await signOut(); nav(to); }}>Sign out</button>}
    </div>
  );
}
