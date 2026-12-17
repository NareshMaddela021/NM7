import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { BRAND } from '../lib/brand';
import { useAuth, LIVE } from '../lib/auth';
import { track } from '../lib/track';
import { useProfilePhoto } from '../lib/profilePhoto';
import { Icon } from './ui';


/** to: '/' (the public home) by default; the dashboard's top bar passes '/me' while someone is signed in (PR G). */
export function Logo({ to = '/' }) {
  return (
    <Link to={to} className="logo" aria-label={to === '/me' ? `${BRAND.name}: my dashboard` : `${BRAND.name} home`} data-testid="logo">
      <b>Nm<mark>7</mark></b>
    </Link>
  );
}

/** The light/dark switch: hidden while the site is light only (round P). Kept so it can return in one place. */
export function ThemeToggle() {
  return null;
}

// The open menu (home, settings, "Switch to: Job seeker / Student / Expert", "Add another role", sign out): its own
// small chunk, loaded when the menu opens, so the Easy dashboard's first download stays small.
const AccountPanel = lazy(() => import('./AccountRoles'));

/** Signed in: name + menu (my home, roles, sign out). Signed out: "Sign in" and "Create free account". */
export function AccountMenu({ initials = false } = {}) {
  const { user } = useAuth();
  const { photo } = useProfilePhoto(); // customers only (none for other roles)
  const [open, setOpen] = useState(false);
  const ref = useRef();
  const { pathname } = useLocation();
  useEffect(() => { setOpen(false); }, [pathname]);
  useEffect(() => {
    if (!open) return undefined;
    const close = (e) => { if (!ref.current?.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', close); document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', esc); };
  }, [open]);
  if (!user) {
    return (
      <>
        <Link to={`/login?next=${encodeURIComponent(pathname)}`} className="btn hdr-signin">Sign in</Link>
        <Link to="/signup" className="btn btn-signal hdr-join" data-testid="hdr-join">Create free account</Link>
      </>
    );
  }
  return (
    <span ref={ref} style={{ position: 'relative' }}>
      <button type="button" className="btn btn-outline" style={{ minHeight: 40, gap: 8 }} aria-expanded={open} aria-haspopup="menu" aria-label={`Account menu: ${user.name}`} onClick={() => setOpen(!open)}>
        <span aria-hidden="true" className="hdr-avatar" style={{ width: 24, height: 24, borderRadius: '50%', background: 'var(--ink)', color: 'var(--onink)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 700, overflow: 'hidden' }}>{photo ? <img src={photo} alt="" /> : initials ? user.name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join('').toUpperCase() : user.name.trim()[0]?.toUpperCase()}</span>
        <span className="hide-sm">{user.name.split(' ')[0]}</span>
      </button>
      {open && <Suspense fallback={null}><AccountPanel user={user} onClose={() => setOpen(false)} /></Suspense>}
    </span>
  );
}

const FLOW = [
  ['scan', 'Scan', ['/scan']],
  ['pay', 'Checkout', ['/checkout']],
  ['track', 'Track', ['/orders']],
];

// Public header links. The home page passes them translated (labels), with the language code (lang).
const LABELS = { build: 'Build a resume', jobs: 'Jobs', templates: 'Templates', linkedin: 'LinkedIn', pricing: 'Pricing', orgs: 'For organizations', blog: 'Blog', scan: 'Free scan', buildFree: 'Build free', menu: 'Menu', openMenu: 'Open menu', closeMenu: 'Close menu',
  companies: 'For companies', colleges: 'For colleges', students: 'For students', studentHome: 'Student home', playground: 'Code playground', readyResumes: 'Ready resumes',
  // PR CL: the "For colleges" menu (English; the translated header falls back to these)
  collegeSignin: 'College sign in', collegeStart: 'Start free for your college', collegePlans: 'Plans and demo' };

/**
 * A small dropdown in the main menu ("For students", "For colleges"; round P, PR CL). Desktop: a panel under the
 * button; phone (inside the open Menu): the links open in place. The button says whether it is open
 * (aria-expanded); Escape closes it and puts focus back on the button; a click outside or a new page closes it.
 */
function NavDrop({ id, label, here, children }) {
  const [open, setOpen] = useState(false);
  const ref = useRef();
  const { pathname, hash } = useLocation();
  useEffect(() => { setOpen(false); }, [pathname, hash]);
  useEffect(() => {
    if (!open) return undefined;
    const close = (e) => { if (!ref.current?.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') { setOpen(false); ref.current?.querySelector('button')?.focus(); } };
    // on a finished click, not on mousedown: closing first would shrink the phone menu under the finger, and the tap
    // meant for the next link (Pricing, Blog) would land on empty space
    document.addEventListener('click', close); document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('click', close); document.removeEventListener('keydown', esc); };
  }, [open]);
  return (
    <div ref={ref} className="nav-drop" data-open={open}>
      <button type="button" className="nav-drop-btn" aria-expanded={open} aria-controls={id} data-here={here} onClick={() => setOpen(!open)}>
        {label}<Icon name="chev" size={14} className="nav-drop-caret" />
      </button>
      <div id={id} className="nav-sub" hidden={!open}>{children}</div>
    </div>
  );
}

/** "For students": the student tools (Build a resume, Ready resumes, Templates, LinkedIn), the free scan, the code
 * playground and the home page's student tab. Ready resumes (PR RR) is English in every language for now. */
function StudentsMenu({ L }) {
  const { pathname } = useLocation();
  const here = ['/builder', '/ready-resumes', '/templates', '/linkedin', '/playground'].some((p) => pathname.startsWith(p));
  return (
    <NavDrop id="students-menu" label={L.students} here={here}>
      <Link to="/?for=student">{L.studentHome}</Link>
      <NavLink to="/builder">{L.build}</NavLink>
      <NavLink to="/ready-resumes">{L.readyResumes || LABELS.readyResumes}</NavLink>
      <NavLink to="/templates">{L.templates}</NavLink>
      <NavLink to="/linkedin">{L.linkedin}</NavLink>
      <Link to="/pricing#scan">{L.scan}</Link>
      <NavLink to="/playground">{L.playground}</NavLink>
    </NavDrop>
  );
}

/** "For colleges" (PR CL): college sign in, start free for your college, and the plans and demo page (/for-orgs). */
export function CollegesMenu({ L = LABELS }) {
  const { pathname } = useLocation();
  const here = ['/college/', '/for-orgs'].some((p) => pathname.startsWith(p));
  return (
    <NavDrop id="colleges-menu" label={L.colleges} here={here}>
      <NavLink to="/college/login">{L.collegeSignin}</NavLink>
      <NavLink to="/college/signup">{L.collegeStart}</NavLink>
      <NavLink to="/for-orgs" onClick={() => track('to_for_orgs')}>{L.collegePlans}</NavLink>
    </NavDrop>
  );
}

/** variant: public | flow | expert | admin | builder | me. `left`: a control before the logo (the dashboard's menu button).
 *  `minimal`: only the logo, `right` and the account menu (the SQL course mode's top bar, PR CM1). */
export default function Header({ variant = 'public', left, right, labels, lang, minimal = false }) {
  const L = { ...LABELS, ...labels };
  const { pathname } = useLocation();
  const { user } = useAuth();
  const flowIdx = FLOW.findIndex(([, , paths]) => paths.some((p) => pathname.startsWith(p)));
  const [menu, setMenu] = useState(false); // phones: the public links open from a Menu button
  const { hash } = useLocation();
  useEffect(() => { setMenu(false); }, [pathname, hash]);

  return (
    <header className="site-header" data-variant={variant} data-menu={menu} data-minimal={minimal || undefined} lang="en">
      <div className="bar">
        {left}
        <Logo to={variant === 'me' && user ? '/me' : '/'} />

        {variant === 'public' && (
          <span className="row g8 hdr-quick" lang={lang}>
            <button type="button" className="btn btn-outline nav-toggle" aria-expanded={menu} aria-controls="main-nav" aria-label={menu ? L.closeMenu : L.openMenu} onClick={() => setMenu(!menu)}>
              <Icon name={menu ? 'x' : 'menu'} size={22} stroke={2.25} className="nav-toggle-ic" /><span className="nav-toggle-text" aria-hidden="true">{L.menu}</span>
            </button>
          </span>
        )}
        {variant === 'public' && (
          <nav id="main-nav" className="nav nav-public" data-open={menu} aria-label="Main" lang={lang}>
            {!user && <NavLink to={`/login?next=${encodeURIComponent(pathname)}`} className="nav-signin">Sign in</NavLink>/* phones under 400 px: Sign in moves here */}
            <NavLink to="/jobs">{L.jobs}</NavLink>
            <NavLink to="/for-companies">{L.companies}</NavLink>
            <CollegesMenu L={L} />
            <StudentsMenu L={L} />
            <NavLink to="/pricing">{L.pricing}</NavLink>
            <NavLink to="/blog">{L.blog}</NavLink>
          </nav>
        )}

        {variant === 'flow' && (
          <ol className="steps" aria-label="Progress">
            {FLOW.map(([id, label], i) => (
              <li key={id} aria-current={i === flowIdx ? 'step' : undefined} data-state={i < flowIdx ? 'done' : undefined}>
                <span className="mono">{i < flowIdx ? <Icon name="check" size={14} /> : i + 1}</span>{label}
              </li>
            ))}
          </ol>
        )}

        {variant === 'expert' && user?.role === 'expert' && user.expertStatus !== 'approved' && (
          <nav className="nav" aria-label="Expert">
            <NavLink to="/expert/profile">Profile</NavLink>
            {['test', 'testReview'].includes(user.expertStatus) && <NavLink to="/expert/test">Test task</NavLink>}
            <NavLink to="/expert/help">Help</NavLink>
          </nav>
        )}

        {variant === 'expert' && !(user?.role === 'expert' && user.expertStatus !== 'approved') && (
          <nav className="nav" aria-label="Expert">
            <NavLink to="/expert" end>Home</NavLink>
            <NavLink to="/expert/orders">Orders</NavLink>
            <NavLink to="/expert/snippets">Snippets</NavLink>
            <NavLink to="/expert/earnings">Earnings</NavLink>
            <NavLink to="/expert/performance">Performance</NavLink>
            <NavLink to="/expert/profile">Profile</NavLink>
            <NavLink to="/expert/help">Help</NavLink>
          </nav>
        )}

        {/* the sample console can hop to the sample expert view; on the live site an admin isn't an expert */}
        {variant === 'admin' && !LIVE && (
          <nav className="nav" aria-label="Admin">
            <NavLink to="/expert" end>Expert view</NavLink>
          </nav>
        )}

        <div className="row g8 hdr-right">
          {right}
          {!minimal && <ThemeToggle />}
          <AccountMenu initials={minimal} />
        </div>
      </div>
    </header>
  );
}
