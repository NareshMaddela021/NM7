// Live admin console: frame, data hooks and small parts. Every number comes from /api/admin/*; every change is a
// request the server checks (role + two-step login) and writes to the audit log.
import { useCallback, useEffect, useState } from 'react';
import AppShell from '../../../components/AppShell';
import ErrorBoundary from '../../../components/ErrorBoundary';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import Header from '../../../components/Header';
import { Spinner } from '../../../components/ui';
import { useAuth } from '../../../lib/auth';
import { usePageMeta } from '../../../lib/meta';
import { navMeta } from '../../../lib/navTitle';
import { http } from '../../../services/http';
import { ROLES, adminCan } from '../roles';
import '../../../styles/admin.css';
import { IcBolt, IcBook, IcBriefcase, IcBuilding, IcCalendar, IcCap, IcChart, IcCheckCircle, IcFile, IcFlag, IcGlobe, IcGrid, IcKey, IcLink, IcLock, IcMenu, IcMessage, IcPlay, IcPrint, IcRefresh, IcRobot, IcScale, IcSettings, IcSpark, IcStar, IcSun, IcSwap, IcTarget, IcThumb, IcTrend, IcTrophy, IcUsers, IcWallet } from '../../../components/icons';

export { http };
export const NAV = [
  ['dashboard', '/admin/daily-report', 'Daily report', <IcSun key="i" />],
  ['dashboard', '/admin', 'Dashboard', <IcGrid key="i" />],
  ['orders', '/admin/orders', 'Orders', <IcFile key="i" />],
  ['experts', '/admin/experts', 'Experts', <IcStar key="i" />],
  ['refunds', '/admin/refunds', 'Refunds & disputes', <IcRefresh key="i" />],
  ['payments', '/admin/payments', 'Payments & invoices', <IcWallet key="i" />],
  ['customers', '/admin/users', 'Users', <IcUsers key="i" />], // PR U1: was Customers & support (/admin/customers still opens it)
  ['customers', '/admin/stories', 'Stories', <IcMessage key="i" />],
  ['jobs', '/admin/jobs', 'Jobs', <IcBriefcase key="i" />],
  ['companies', '/admin/companies', 'Companies', <IcBuilding key="i" />],
  ['jobs', '/admin/auto-apply', 'Auto Apply', <IcRobot key="i" />],
  ['jobs', '/admin/skill-tests', 'Skill checks', <IcCheckCircle key="i" />],
  ['jobs', '/admin/integrations', 'Integrations', <IcLink key="i" />],
  ['jobs', '/admin/coding-tests', 'Coding tests', <IcPlay key="i" />],
  ['companies', '/admin/programs', 'Internships & projects', <IcTarget key="i" />],
  ['companies', '/admin/joining-reports', 'Joining reports', <IcFlag key="i" />],
  ['jobs', '/admin/hiring-reports', 'Hiring reports', <IcChart key="i" />],
  ['quality', '/admin/quality', 'Quality', <IcThumb key="i" />],
  ['reports', '/admin/reports', 'Reports', <IcChart key="i" />],
  ['seo', '/admin/seo', 'SEO', <IcGlobe key="i" />],
  ['settings', '/admin/settings', 'Settings & prices', <IcSettings key="i" />],
  ['settings', '/admin/codes', 'Codes', <IcKey key="i" />],
  ['settings', '/admin/courses', 'Courses', <IcBook key="i" />],
  ['settings', '/admin/learn-paths', 'Learning paths', <IcTrend key="i" />],
  ['settings', '/admin/dashboard-menu', 'Dashboard menu', <IcMenu key="i" />],
  ['automation', '/admin/automation', 'Automation', <IcBolt key="i" />],
  ['jobs', '/admin/code-runner', 'Code runner', <IcPlay key="i" />],
  ['jobs', '/admin/contests', 'Contests', <IcTrophy key="i" />], // Practice -> Contests: the Weekly Coding Contest
  ['jobs', '/admin/practice-courses', 'Courses', <IcCap key="i" />], // Practice -> Courses: nm7 Courses lessons (hide, edit words)
  ['jobs', '/admin/prep-packs', 'Company prep', <IcBuilding key="i" />], // Practice -> Company prep: pack patterns, last checked, hide, add
  ['team', '/admin/team', 'Team and access', <IcLock key="i" />], // PR U2: was Team & audit log
  ['organizations', '/admin/orgs', 'Organizations', <IcCap key="i" />],
  ['organizations', '/admin/college-groups', 'College groups', <IcGlobe key="i" />],
  ['organizations', '/admin/shared-resumes', 'Shared resumes', <IcLink key="i" />],
  ['organizations', '/admin/plans', 'Organization plans', <IcScale key="i" />],
  ['organizations', '/admin/demo-college', 'Demo college', <IcSpark key="i" />], // D3: reset, open (college / student view), demo script
  ['payments', '/admin/org-invoices', 'Organization invoices', <IcPrint key="i" />],
  ['payments', '/admin/partners', 'Partners', <IcSwap key="i" />],
  ['settings', '/admin/billing-settings', 'Billing settings', <IcCalendar key="i" />],
];

/** GET a path; { data, error, loading, reload }. `path` null = don't load. */
export function useApi(path) {
  // state remembers which path its data belongs to: after a tab switch the new tab never sees the old tab's data
  // (or a not-yet-loading null) — it reads as loading until its own response arrives
  const [st, setSt] = useState({ for: null, data: null, error: null, loading: false });
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!path) return undefined;
    let off = false;
    setSt((s) => (s.for === path ? { ...s, loading: true, error: null } : { for: path, data: null, error: null, loading: true }));
    http(path).then((data) => !off && setSt({ for: path, data, error: null, loading: false }), (error) => !off && setSt({ for: path, data: null, error, loading: false }));
    return () => { off = true; };
  }, [path, n]);
  const reload = useCallback(() => setN((x) => x + 1), []);
  const mine = !!path && st.for === path;
  return { data: mine ? st.data : null, error: mine ? st.error : null, loading: !!path && (!mine || st.loading), reload };
}

/** Runs an admin action once at a time; returns [busy, run(fn, okText)]; shows errors via `onError`. */
export function useAction(toast) {
  const [busy, setBusy] = useState(false);
  const run = async (fn, ok) => {
    if (busy) return undefined;
    setBusy(true);
    try { const r = await fn(); if (ok) toast(ok); return r; } catch (e) { toast(e.message || 'That didn’t work. Please try again.'); return undefined; } finally { setBusy(false); }
  };
  return [busy, run];
}

/** failText: shown instead of the error message (e.g. a search the hosting edge refused); not for "No access". */
export function Loading({ st, children, empty, failText }) {
  if (!st.error && (st.loading || st.data == null)) return <div className="row g12 muted" role="status" style={{ padding: 24 }}><Spinner /> Loading…</div>;
  if (st.error) {
    return (
      <div className="card stack g8" role="alert">
        <strong>{st.error.status === 403 ? 'No access' : 'Couldn’t load this'}</strong>
        <span className="small muted">{st.error.status !== 403 && failText ? failText : st.error.message}</span>
        {st.error.status !== 403 && <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={st.reload}>Try again</button>}
      </div>
    );
  }
  if (empty && empty(st.data)) return <div className="well small muted" style={{ textAlign: 'center', padding: 24 }}>{typeof empty.text === 'string' ? empty.text : 'Nothing here yet.'}</div>;
  return children(st.data);
}
/** An empty-state rule with its message: <Loading st={x} empty={emptyIf((d) => !d.length, 'No orders yet.')}> */
export const emptyIf = (fn, text) => Object.assign(fn, { text });

export const rupees = (paise) => `₹${(Math.round((paise || 0) / 100) || 0).toLocaleString('en-IN')}`;
export const when = (v) => (v ? new Date(typeof v === 'number' ? v : Date.parse(v)).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : '—');
export const day = (v) => (v ? new Date(typeof v === 'number' ? v : Date.parse(v)).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—');

export const STATUS_LABEL = {
  pending_payment: 'Awaiting payment', awaiting_payment: 'Waiting for payment · old (WhatsApp)', offer: 'Finding expert', in_progress: 'Expert writing', waiting: 'Draft with customer', revision: 'Changes',
  delivered: 'Delivered', approved: 'Approved', done: 'Done (DIY)', expired: 'Expired', cancelled: 'Cancelled', refunded: 'Refunded',
};
export const tone = (s) => ({ refunded: 'neutral', expired: 'neutral', cancelled: 'neutral', approved: 'success', done: 'success', delivered: 'success', offer: 'warning', revision: 'warning' }[s] || 'neutral');

/** Round P, Phase 5: the side menu in groups (the same links, order inside each group as in NAV). */
export const NAV_GROUPS = [
  ['Overview', ['/admin/daily-report', '/admin', '/admin/reports', '/admin/seo', '/admin/quality']],
  ['Orders & money', ['/admin/orders', '/admin/refunds', '/admin/payments', '/admin/org-invoices', '/admin/partners', '/admin/billing-settings']],
  ['People', ['/admin/users', '/admin/experts', '/admin/stories', '/admin/team']],
  ['Jobs & companies', ['/admin/jobs', '/admin/companies', '/admin/auto-apply', '/admin/skill-tests', '/admin/coding-tests', '/admin/integrations', '/admin/programs', '/admin/joining-reports', '/admin/hiring-reports']],
  ['Practice', ['/admin/contests', '/admin/practice-courses', '/admin/prep-packs']],
  ['Colleges', ['/admin/orgs', '/admin/college-groups', '/admin/shared-resumes', '/admin/plans', '/admin/demo-college']],
  ['Setup', ['/admin/settings', '/admin/dashboard-menu', '/admin/codes', '/admin/courses', '/admin/learn-paths', '/admin/automation', '/admin/code-runner']],
];

export const KEYS_MISSING = 'Razorpay keys missing: add RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET in Render';

/** Shown at the top of every live admin page while the Razorpay keys aren't set (payments stay off). Not dismissible. */
function KeysBanner() {
  return (
    <div role="status" className="well row between g8" data-testid="admin-keys-banner" style={{ borderLeft: '3px solid var(--warning)', alignItems: 'center', flexWrap: 'wrap' }}>
      <span className="small">{KEYS_MISSING}. Until then every pay button shows “Payments coming soon”.</span>
      <NavLink to="/admin/settings" className="btn btn-outline" style={{ minHeight: 44 }}>How to set up</NavLink>
    </div>
  );
}

export function LiveAdminLayout() {
  const { user } = useAuth();
  const { pathname, search } = useLocation();
  const can = adminCan(user); // Custom: only its ticked sections
  const current = NAV.find(([, to]) => (to === '/admin' ? pathname === '/admin' || pathname === '/admin/' : pathname.startsWith(to)));
  const allowed = !current || can.includes(current[0]);
  usePageMeta(navMeta(pathname, NAV, { home: '/admin', generic: 'Admin console', suffix: ' · Admin' })); // the tab title (Batch E item 46)
  // Razorpay keys missing on the server: a calm banner on every page (GET /api/admin/payments/status; errors -> none)
  const [keys, setKeys] = useState(null);
  useEffect(() => {
    let on = true;
    http('/api/admin/payments/status').then((r) => on && setKeys(r), () => {});
    return () => { on = false; };
  }, []);
  const byPath = Object.fromEntries(NAV.map((n) => [n[1], n]));
  const groups = NAV_GROUPS.map(([g, paths]) => [g, paths.map((p) => byPath[p]).filter((n) => n && can.includes(n[0]))]).filter(([, l]) => l.length);
  const nav = groups.map(([g, links]) => (
    <div key={g} className="ad-group" role="group" aria-label={g}>
      <span className="ad-group-h app-side-h" aria-hidden="true">{g}</span>
      {links.map(([_k, to, l, ic]) => (
        <NavLink key={to} to={to} end={to === '/admin'} className="admin-link ad-link" title={l}><span aria-hidden="true" className="ad-link-ic">{ic}</span><span className="app-side-text">{l}</span></NavLink>
      ))}
    </div>
  ));
  // round W: full width; the side menu runs the full height and folds to icons; on a phone it stays the sideways strip
  return (
    <>
      <Header variant="admin" />
      <AppShell label="Admin sections" nav={nav} storageKey="nm7.admin.menuFolded" phone="strip" routeKey={pathname}
        className="ad-shell" sideClassName="ad-side admin-side" mainClassName="stack g20 ad-main"
        foot={<span className="xs faint ad-signed">Signed in as {user?.name} · {ROLES[user?.adminRole]?.label || 'Admin'}</span>}>
        {keys && keys.razorpayReady === false && <KeysBanner />}
        {current && <div className="ad-crumb" aria-hidden="true"><span className="ad-crumb-ic">{current[3]}</span><span>{current[2]}</span></div>}
        {allowed ? <ErrorBoundary resetKey={`${pathname}${search}`}><Outlet /></ErrorBoundary> : <div className="card stack g8"><strong>No access</strong><span className="small muted">Your role ({ROLES[user?.adminRole]?.label}) can’t open {current[2]}. Ask the owner.</span></div>}
      </AppShell>
    </>
  );
}
