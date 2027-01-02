// Customer dashboard frame: a grouped side menu on desktop, bottom tab bar + a grouped "More" sheet on phones (round P:
// the new design; the links and their order inside each group are unchanged). Round W: the frame is components/AppShell
// (full width, a full-height side menu that folds to icons); phones keep the bottom tabs (phone="none").
import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import Header from '../../components/Header';
import { useMe, unreadCount, syncFromBuilder, reloadMe } from '../../lib/customerStore';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { useExpertOrders } from '../../lib/expertStore';
import { useLang } from '../../lib/i18n';
import { LIVE, useAuth } from '../../lib/auth';
import { loadSimple, savePrefs } from '../../lib/simple';
import { Still } from '../newhome/ParticleStage';
import AppShell, { readFolded, saveFolded } from '../../components/AppShell';
import { useMedia } from '../../lib/useMedia';
import { isCourseQuestion, isProblemPage, shownFolded } from '../../lib/practiceFit';
import MenuEditor from './MenuEditor';
import MoreSheet from './MoreSheet';
import { IcArrowUp, IcBell, IcChevronDown, IcBolt, IcBook, IcBriefcase, IcBuilding, IcCap, IcChart, IcCheckCircle, IcEdit, IcExternal, IcFile, IcFlag, IcGrid, IcHelp, IcHome, IcInfo, IcMenu, IcLink, IcMail, IcMonitor, IcMessage, IcPanelLeft, IcPlay, IcRefresh, IcRobot, IcScale, IcSearch, IcSettings, IcSpark, IcStar, IcSwap, IcTarget, IcThumb, IcTrophy, IcTrend, IcUser, IcUsers, IcWallet } from '../../components/icons';
import { useSiteFlags } from '../../lib/siteFlags';
import { phoneTabs } from '../../lib/meTabs';
import { D1_GONE, FIRST_GROUP, groupLabel, isNew, isOpen, localToday, mergeMenu, openHere, pageHeading, pageOff, sameMenu, toSaved, toggleOpen, visibleGroups } from '../../lib/meMenu';
import { readOpenLocal, writeOpenLocal } from '../../lib/menuOpen';
import { activeKeys, keyOfPath, namedNav, navEntry } from './menuNav';
import { OffContext } from './menuContext';
import { AA_CHANGED } from './AutoSummaryCard';
import { http } from '../../services/http';
import { usePageMeta } from '../../lib/meta';
import { navMeta } from '../../lib/navTitle';
import { useFriendsUnread } from '../../lib/shareCards';
import { ME_BUILDER } from '../../lib/dashPaths';
import '../../styles/me-kit.css';

export const ME_NAV = [
  ['home', '/me', 'Home', IcHome],
  ['orders', '/me/orders', 'Payments & orders', IcWallet], // PR D1: one page with tabs Orders, Payments & refunds, Upgrade
  ['messages', '/me/messages', 'Messages', IcMessage],
  ['resumes', '/me/resumes', 'My resumes', IcFile],
  ['templates', '/me/templates', 'Templates', IcGrid], // the templates and the ready resumes, inside the dashboard (picking one opens the builder)
  ['profile', '/me/profile', 'Profile', IcUser], // the Job Profile
  ['roles', '/me/roles', 'Find my role', IcTarget],
  ['courses', '/me/courses', 'Courses', IcMonitor], // nm7 Courses: animated lessons (SQL first)
  ['roleprograms', '/me/role-programs', 'Programs', IcFlag], // role programs: every course a role needs, in order (pages/me/programs)
  ['learn', '/me/learn', 'Learning paths', IcBook],
  ['practice', '/me/practice', 'Practice', IcEdit],
  ['contests', '/me/practice/contests', 'Contests', IcTrophy], // the weekly coding contests: a Practice card (PR D1: not a menu item)
  ['promptchallenges', '/me/practice/prompts?tab=challenges', 'Prompt challenges', IcSpark], // PR D1: the Real-work challenges tab of Practice > Prompts
  ['prep', '/me/prep', 'Company prep', IcBuilding], // Company prep packs: a company's test pattern, 4-week plan, mocks, interview questions
  ['playground', '/me/playground', 'Code playground', IcPlay], // inside the dashboard (signed-in visitors of /playground are sent here)
  ['offercheck', '/me/offer-check', 'Offer checker', IcScale],
  ['feedback', '/me/feedback', 'Interview feedback', IcThumb],
  ['programs', '/me/programs', 'Internships & projects', IcGrid],
  ['guidance', '/me/guidance', 'Guidance', IcInfo],
  ['progress', '/me/progress', 'My progress', IcTrend],
  ['ats', '/me/ats', 'ATS & job match', IcChart],
  ['covers', '/me/covers', 'Cover letters', IcMail],
  ['certificates', '/me/progress?tab=certificates', 'Certificates', IcCap], // PR D1: a tab of My progress
  ['findjobs', '/me/find-jobs', 'Jobs', IcSearch], // the job board inside the dashboard (PR G: the same page as /jobs); PR D1: tabs All jobs, For you, Saved
  ['matches', '/me/find-jobs?sort=match', 'Jobs for you', IcSpark], // PR D1: the For you tab of Jobs
  ['savedjobs', '/me/find-jobs?saved=1', 'Saved jobs', IcStar], // PR D1: the Saved tab of Jobs
  ['jobs', '/me/jobs', 'My applications', IcBriefcase], // the applications the person sent (the Me filter)
  ['auto', '/me/auto-apply/v2', 'Auto Apply', IcRefresh],
  ['autoresults', '/me/jobs?by=auto', 'Auto Apply results', IcRobot], // PR D1: the Auto Apply filter of My applications
  ['integrations', '/me/integrations', 'Integrations', IcSwap],
  ['alerts', '/me/settings#job-alerts', 'Job alerts', IcBell], // the Job alerts part of Profile & settings
  ['hire', '/me/hire', 'Ready to join', IcBolt],
  ['skills', '/me/skill-checks', 'Skill checks', IcCheckCircle],
  ['share', '/me/share', 'Share link', IcLink],
  ['groups', '/me/groups', 'My groups', IcUsers],
  ['launch', '/me/launch', 'Career Launch', IcFlag],
  ['payments', '/me/orders?tab=payments', 'Payments & refunds', IcWallet], // PR D1: a tab of Payments & orders
  ['upgrade', '/me/orders?tab=upgrade', 'Upgrade & add-ons', IcArrowUp], // PR D1: a tab of Payments & orders
  ['settings', '/me/settings', 'Settings', IcSettings],
  ['help', '/me/help', 'Help & referral', IcHelp],
];
/** The side menu (PR D1: one menu item per page). Every link of ME_NAV is in exactly one group, except OFF_MENU; the
 * last group is "More". Sections: Overview (Home, Profile, Messages); Jobs (Jobs, My applications, Ready to join; its
 * id stays "Manual apply" so saved menus and Admin's switches keep working, lib/meMenu.js GROUP_TITLE); Jobs
 * automation; Resume tools; Learning; More. Job seekers and students get the same order (Admin > Setup > Dashboard menu
 * keeps a menu per role). A menu saved before D1 is read as this layout (lib/meMenu.js upgradeSaved).
 * backend/app/simple/me_menu.py DEFAULT_GROUPS keeps the same lists (meMenu.test.js compares them). */
/** Pages that keep their ME_NAV entry (the tab title) but have no menu link: they are tabs or cards of another page
 * now (lib/meMenu.js PAGE_OF) or open from My progress, and still open from a direct link. */
export const OFF_MENU = ['roles', ...D1_GONE];
/** Pages dropped from the dashboard (23 Dec 2026): Find my role, Career Launch, Guidance, Interview feedback, Internships
 * & projects. Their addresses only redirect now (App.jsx) and nothing links to them; the keys stay in ME_NAV and on the
 * server (backend/app/simple/me_menu.py KEYS) so menus saved earlier, which may still name them, keep saving. */
export const DROPPED = ['roles', 'launch', 'guidance', 'feedback', 'programs'];
const MORE_KEYS = ['progress', 'orders', 'settings', 'help', 'groups'];
export const MORE_GROUP = 'More';
export const MANUAL_GROUP = 'Manual apply';
export const AUTO_GROUP = 'Jobs automation';
const MANUAL_KEYS = ['findjobs', 'jobs', 'hire'];
const AUTO_KEYS = ['auto', 'integrations', 'alerts'];
// eslint-disable-next-line no-unused-vars
export function meGroups(student = false) {
  return [
    ['Overview', ['home', 'profile', 'messages']],
    [MANUAL_GROUP, MANUAL_KEYS],
    [AUTO_GROUP, AUTO_KEYS],
    ['Resume tools', ['templates', 'resumes', 'ats', 'covers', 'share']],
    ['Learning', ['courses', 'roleprograms', 'learn', 'practice', 'prep', 'playground']],
    [MORE_GROUP, MORE_KEYS],
  ];
}
export const ME_GROUPS = meGroups(false);
/** Each section's small dotted shape and tint for the page header: job seekers orange, learning (students) magenta. */
export const SECTION_ART = {
  'Overview': ['sphere', 'seeker'], 'Resume tools': ['resume', 'seeker'], [MANUAL_GROUP]: ['briefcase', 'seeker'],
  [AUTO_GROUP]: ['stopwatch', 'seeker'], 'Learning': ['cap', 'student'], [MORE_GROUP]: ['handshake', 'seeker'],
};
/** The page's section art: the menu item with the longest path that holds this page (an address's query counts; a
 * link to a part of a page, like Job alerts, never decides it; PR D1: only items in the menu, so a tab such as
 * My applications' Auto Apply filter keeps its page's art). */
export const artFor = (pathname, search = '') => {
  const here = (to) => {
    if (to.includes('#')) return false;
    const [p, q] = to.split('?');
    return (pathname === p || (p !== '/me' && pathname.startsWith(`${p}/`))) && (!q || new URLSearchParams(search).toString().split('&').includes(q));
  };
  const hit = ME_NAV.filter(([k, to]) => !OFF_MENU.includes(k) && here(to)).sort((x, y) => y[1].length - x[1].length)[0];
  const group = hit && ME_GROUPS.find(([, keys]) => keys.includes(hit[0]));
  return SECTION_ART[group?.[0]] || SECTION_ART.Overview;
};

/** Admin's "Also use as the page heading" (Admin > Setup > Dashboard menu): (pathname) => the new h1, or ''. */
const HeadingContext = createContext(null);
/** The menu as shown (mergeMenu's result: Admin's names and shortcuts), for pages that name things after it (Practice
 * home's cards). null outside the dashboard frame. */
const MenuContext = createContext(null);
export const useMeMenu = () => useContext(MenuContext);
// PR D1: usePageOff / useLinkOff (menuContext.js): what Admin switched Off, for the pages inside this frame
export { usePageOff, useLinkOff } from './menuContext';

/** A dashboard page's header: title, line under it (`purpose`: it says what the page is for, PR D1), buttons, and the
 * section's small dotted shape (desktop only).
 * When Admin renamed this page's menu item and ticked "Also use as the page heading", the h1 is the new name. */
export function MeHead({ title, sub, right, purpose = false }) {
  const { pathname, search } = useLocation();
  const [shape, tint] = artFor(pathname, search);
  const heading = useContext(HeadingContext)?.(pathname);
  return (
    <div className="me-head">
      <div className="stack g4 me-head-text"><h1 className="display me-h1">{heading || title}</h1>{sub && <span className="small muted" data-testid={purpose ? 'page-purpose' : undefined}>{sub}</span>}</div>
      {right && <div className="row g8 me-head-right">{right}</div>}
      <span className="me-head-art" aria-hidden="true" data-tint={tint}><Still shape={shape} tint={tint} className="me-head-still" /></span>
    </div>
  );
}

/** PR CM1: the SQL course mode's addresses (/me/courses/sql and everything under it). */
// PR CM1: in the course mode the side menu shows the page's section (Learning) straight under Overview, as in the
// course mode design; the person's own order is kept everywhere else and among the other sections
export const courseOrder = (groups, hereGroup) => {
  const at = groups.findIndex(([g]) => g === hereGroup);
  const head = groups[0]?.[0] === FIRST_GROUP ? 1 : 0;
  if (at <= head) return groups;
  const rest = groups.filter((_, k) => k !== at);
  return [...rest.slice(0, head), groups[at], ...rest.slice(head)];
};
export const isCourseMode = (pathname) => /^\/me\/courses\/(sql|dsa|py|js|pe|ge|ag|pm|da|st|pb|excel|aptitude|ml|dl|nl|mlops)(\/|$)/.test(String(pathname || '')); // PLAN DSA-BEGINNER: and DSA; PLAN PY: and Python, and JavaScript, and Prompt engineering, and GenAI engineering, and Agentic AI, and AI product management, and Data analysis; PR EXCEL-L: and Excel; PR APT-L: and Aptitude
/** The course mode's top bar links: Home and Code playground. */
function CourseTopLinks() {
  return (
    <nav className="row cm-top" aria-label="Course top bar">
      <Link to="/me" data-testid="cm-top-home">Home</Link>
      <Link to="/me/playground" data-testid="cm-top-playground">Code playground</Link>
    </nav>
  );
}

const SIDE_KEY = 'nm7-me-side'; // the side menu's "Collapse menu" (folded to icons), remembered in this browser
const SIDE_ID = 'main-side'; // AppShell's side menu id (`${mainId}-side`)
const MORE_ID = 'me-more-sheet';

/** The top bar's menu button (before the logo). Computers: folds the menu to icons or opens it again (the same fold as
 * the menu's own "Collapse menu" button, one state), so the page gets the width. Phones: opens the More menu. */
function MenuButton({ phone, folded, onFold, more, onMore }) {
  if (phone) {
    return (
      <button type="button" className="btn btn-ghost me-menu-btn" aria-label="Open the menu" title="Menu" aria-haspopup="dialog" aria-expanded={more} aria-controls={MORE_ID} onClick={onMore} data-testid="me-menu-btn">
        <IcMenu size={20} />
      </button>
    );
  }
  const label = folded ? 'Expand menu' : 'Collapse menu'; // the same words as the menu's own button
  return (
    <button type="button" className="btn btn-ghost me-menu-btn" aria-label={label} title={label} aria-expanded={!folded} aria-controls={SIDE_ID} onClick={() => onFold(!folded)} data-testid="me-menu-btn">
      <IcPanelLeft size={20} />
    </button>
  );
}

/** The Jobs automation section's status line (PR J): "Auto Apply on, N sent today, N needs you" (to Auto Apply
 * results), or "Off" with a Turn on link (to Auto Apply). "Needs you": questions to answer, jobs waiting for Approve
 * and jobs ready for one tap. Nothing until the numbers load (and nothing offline). */
export function AutoStatusLine({ d, t }) {
  if (!d?.today) return null;
  const c = d.today;
  const needs = (c.needsAnswer || 0) + (c.waiting || 0) + (c.ready || 0);
  return d.on ? (
    <Link to="/me/jobs?by=auto" className="me-group-status xs" data-testid="aa-menu-status">{t('aa.menu.on', { sent: c.applied || 0, needs })}</Link>
  ) : (
    <span className="me-group-status xs" data-testid="aa-menu-status">{t('aa.menu.off')} <Link to="/me/auto-apply/v2" data-testid="aa-menu-turn-on">{t('aa.menu.turnOn')}</Link></span>
  );
}

export default function MeLayout() {
  const me = useMe();
  useExpertOrders(); // re-render when the expert sends something
  const friendsUnread = useFriendsUnread(); // Messages -> Friends (live only)
  const unread = unreadCount(me) + friendsUnread;
  const [more, setMore] = useState(false);
  const [savedFold, setSavedFold] = useState(() => readFolded(SIDE_KEY));
  const phoneMenu = useMedia('(max-width: 899px)'); // the side menu is hidden there (bottom tabs and More instead)
  const { pathname, search, hash } = useLocation();
  // PR CM1: the SQL course mode has a minimal top bar (the logo, Home, Code playground, the account) and no phone tabs:
  // the course brings its own sidebar and bottom bar; the side menu stays (it folds to icons, hidden on phones). On a
  // phone the top bar keeps the menu button, which opens the whole dashboard menu (every section: there are no tabs)
  const courseMode = isCourseMode(pathname);
  // a practice problem page (the editor gets the width) and the resume builder (/me/builder, PR G) fold the menu to icons
  // by themselves; the menu button there opens it again for this visit only, and the person's saved "Collapse menu"
  // choice for other pages is never changed
  // SCF-2: so does the SQL course mode on a narrow computer window (lib/courseFit.js NARROW_QUERY: both menus open would
  // leave the course under 900 px), so the video is not squeezed; opened there, it stays open while in the course
  const courseNarrow = useMedia('(min-width: 900px) and (max-width: 1447px)') && courseMode;
  const foldKind = isProblemPage(pathname) || isCourseQuestion(pathname, search) ? 'problem' : pathname === ME_BUILDER ? 'builder' : courseNarrow ? 'course' : '';
  const autoFold = foldKind !== '';
  const [pageFold, setPageFold] = useState(null);
  const [wasFoldKind, setWasFoldKind] = useState(foldKind);
  if (wasFoldKind !== foldKind) { setWasFoldKind(foldKind); setPageFold(null); }
  const folded = shownFolded(savedFold, autoFold, pageFold);
  const fold = (v) => {
    if (autoFold) { setPageFold(v); return; }
    setSavedFold(v); saveFolded(SIDE_KEY, v);
  };
  const autoOn = useSiteFlags().autoApply;
  const student = useAuth().user?.activeRole === 'student';
  const role = student ? 'student' : 'seeker';
  const toast = useToast();
  // a notification when friends send something new (a card, a note) while the dashboard is open; the badge stays
  const seenFriends = useRef(null);
  useEffect(() => {
    if (seenFriends.current !== null && friendsUnread > seenFriends.current) toast?.('New from your friends. See Messages, Friends.');
    seenFriends.current = friendsUnread;
  }, [friendsUnread]); // eslint-disable-line react-hooks/exhaustive-deps
  const [simple, setSimple] = useState(null);
  // the menu in the person's own order (Edit menu; saved on the account, the same on phone and computer). Which order:
  // their own saved menu > Admin's default for their role (Admin > Setup > Dashboard menu) > Nm7's built-in order
  // (meGroups and phoneTabs: Auto Apply in the bar while it is on, else My orders); a saved menu that can't be loaded
  // or read gives the defaults (lib/meMenu.js)
  const defaults = meGroups(student);
  const menuOpts = { defaultTabs: phoneTabs(autoOn), noTab: autoOn ? [] : ['auto'] };
  const adminDefault = simple?.menuDefault?.[role];
  // Admin's names, sections and shortcuts reach everyone; a person with their own menu keeps its order and hiding
  const menu = mergeMenu(defaults, simple?.menu?.[role], adminDefault, menuOpts);
  // PR D1: the pages and cards inside leave out links to pages Admin switched Off
  const offs = { pageOff: (k) => pageOff(menu, k), linkOff: (to) => pageOff(menu, keyOfPath(ME_NAV, to)) };
  const today = simple?.today || localToday(); // the "New" tag's end date: the server's date (this device's: display only)
  const [edit, setEdit] = useState(null); // { menu, phone } while the editor is open (nothing is saved until Done)
  const [saving, setSaving] = useState(false);
  const TABS = menu.tabs;
  const groups = visibleGroups(menu);
  const lit = activeKeys(menu.groups.flatMap(([, keys]) => keys).map((k) => navEntry(menu, ME_NAV, k)), pathname, search, hash);
  const here = (k) => lit.has(k);
  // PR MS: every section but Overview is a drop-down. Open or closed stays until the person clicks it again, several
  // can be open, and the choice is remembered per device ('desk': the side menu, 'phone': the More sheet) in their
  // saved prefs, with this browser's copy as the fallback; a section they never clicked follows Admin's "Starts open /
  // Starts closed" (lib/meMenu.js isOpen). Off sections and items are not in `groups` at all: no "Hidden" list.
  const [opens, setOpens] = useState({}); // this visit's choices: { 'role.device': { group: open } }
  const [loaded, setLoaded] = useState(false); // the saved prefs answered (or failed): only then open the page's section
  const openSave = useRef({ timer: null, body: null });
  const openOf = (device) => {
    const key = `${role}.${device}`;
    if (opens[key]) return opens[key];
    const server = simple?.menuOpen?.[role]?.[device];
    return server && typeof server === 'object' ? server : readOpenLocal(role, device) || {};
  };
  const setOpen = (device, next) => {
    if (next === openOf(device)) return;
    setOpens((o) => ({ ...o, [`${role}.${device}`]: next }));
    writeOpenLocal(role, device, next);
    // saved on the account a moment later (a few quick clicks are one save); this browser's copy is there at once
    const q = openSave.current;
    clearTimeout(q.timer);
    q.body = { menuOpen: { role, device, open: next } };
    q.timer = setTimeout(() => { const b = q.body; q.body = null; savePrefs(b).catch(() => {}); }, 800);
  };
  useEffect(() => () => { const q = openSave.current; clearTimeout(q.timer); if (q.body) savePrefs(q.body).catch(() => {}); }, []);
  const hereGroup = groups.find(([, keys]) => keys.some(here))?.[0];
  // PR CM1: in the SQL course mode the side menu starts with only the page's section (Learning) open and the others
  // closed to one row each, as in the course mode design. Clicks there last for this visit only: the person's saved
  // open sections are never changed and still apply on every other page.
  const [courseOpen, setCourseOpen] = useState({});
  const courseOpenOf = (g) => (g in courseOpen ? courseOpen[g] : g === hereGroup);
  const toggle = (device, g) => {
    if (courseMode && device === 'desk') { setCourseOpen((o) => ({ ...o, [g]: !courseOpenOf(g) })); return; }
    setOpen(device, toggleOpen(openOf(device), menu, g));
  };
  const nowDevice = phoneMenu ? 'phone' : 'desk';
  // the section of the page the person is on opens (and stays open until they close it)
  useEffect(() => { if (loaded && hereGroup && !courseMode) setOpen(nowDevice, openHere(openOf(nowDevice), menu, hereGroup)); }, [loaded, hereGroup, nowDevice, pathname]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { syncFromBuilder(); }, []);
  useEffect(() => { setMore(false); }, [pathname]);
  // the Easy dashboard (Phase 4): people whose dashboard is Simple land there; everyone can switch at the top
  const [t] = useLang();
  const go = useNavigate();
  usePageMeta(navMeta(pathname, namedNav(menu, ME_NAV), { home: '/me', generic: 'My dashboard', renamed: Object.keys(menu.names || {}) })); // the tab title: this page's name (Batch E item 46), Admin's name when renamed
  useEffect(() => { loadSimple().then((d) => { setSimple(d); setLoaded(true); }, () => setLoaded(true)); }, []);
  // Auto Apply's numbers for the Jobs automation status line (GET /api/me/auto-apply/summary, the person's own
  // records), again after an answer, an approval or "Add to Auto Apply"
  const [aa, setAa] = useState(null);
  useEffect(() => {
    if (!LIVE) return undefined;
    const load = () => http('/api/me/auto-apply/summary').then(setAa, () => {});
    load();
    window.addEventListener(AA_CHANGED, load);
    return () => window.removeEventListener(AA_CHANGED, load);
  }, []);
  if (simple?.on && simple.mode === 'simple' && pathname === '/me') return <Navigate to="/me/simple" replace />;
  const openEdit = (phone) => { setMore(false); setEdit({ menu, phone }); };
  const defaultMenu = () => mergeMenu(defaults, null, adminDefault, menuOpts); // "Reset to default": Admin's default if set
  const saveMenu = async (next) => {
    // the same as the default: nothing of their own is kept, so they follow the default (and Admin's later changes)
    const saved = sameMenu(next, defaultMenu()) ? null : toSaved(next);
    setSaving(true);
    try {
      setSimple(await savePrefs({ menu: { role, saved } }));
      setEdit(null);
      toast?.('Menu saved');
    } catch (e) {
      toast?.(e?.message ? `Menu not saved: ${e.message}` : 'Menu not saved. Please try again.');
    } finally { setSaving(false); }
  };
  const toSimple = async () => { try { await savePrefs({ mode: 'simple' }); } catch { /* open it anyway */ } go('/me/simple'); };
  // one menu link: Admin's name (as text), the "New" tag until its end date, and for an outside link a new tab with
  // rel="noopener noreferrer" and the small external-link icon
  const link = (k, cls = 'admin-link') => {
    const e = navEntry(menu, ME_NAV, k);
    if (!e) return null;
    const { Icon } = e;
    const inner = (
      <>
        <Icon style={{ flex: 'none' }} /><span className="app-side-text">{e.label}</span>
        {isNew(menu, k, today) && <span className="badge b-accent me-new" data-testid={`me-new-${k}`}>New</span>}
        {e.external && <IcExternal size={14} className="me-ext" />}
        {k === 'messages' && unread > 0 && <span className="badge b-danger" style={{ marginLeft: 'auto', padding: '1px 7px', fontSize: 11 }} aria-label={`${unread} unread`}>{unread}</span>}
      </>
    );
    if (e.external) {
      return <a key={k} href={e.to} target="_blank" rel="noopener noreferrer" className={cls} title={`${e.label} (opens another website)`} data-external="true">{inner}<span className="sr-only"> (opens another website)</span></a>;
    }
    // the page's own link is lit (class "active", aria-current) by activeKeys: ?by= and #parts count
    const on = here(k);
    return <Link key={k} to={e.to} className={`${cls}${on ? ' active' : ''}`} aria-current={on ? 'page' : undefined} title={e.label}>{inner}</Link>;
  };
  // the Jobs automation section's status line: Auto Apply on with today's numbers, or Off with a Turn on link
  const statusLine = (g) => g === AUTO_GROUP && <AutoStatusLine d={aa} t={t} />;
  // one section: Overview as a plain group; every other one a drop-down (a button with an arrow drawn as an SVG icon)
  const section = (g, keys, device, headCls) => {
    const name = groupLabel(menu, g);
    if (g === FIRST_GROUP) {
      return (
        <div key={g} className="me-group" role="group" aria-label={name}>
          <span className={`me-group-h ${headCls}`} aria-hidden="true">{name}</span>
          {statusLine(g)}
          {keys.map((k) => link(k))}
        </div>
      );
    }
    const open = courseMode && device === 'desk' ? courseOpenOf(g) : isOpen(openOf(device), menu, g);
    const id = `me-sec-${device}-${String(g).replace(/[^a-z0-9]+/gi, '-')}`;
    return (
      <div key={g} className="me-group me-sec" data-open={open} data-testid={`me-sec-${device}-${g}`}>
        <button type="button" className="me-sec-btn" aria-expanded={open} aria-controls={id} title={t(open ? 'menu.sec.close' : 'menu.sec.open')} onClick={() => toggle(device, g)} data-testid={`me-sec-btn-${device}-${g}`}>
          <span className="app-side-text">{name}</span><IcChevronDown size={16} className="me-sec-arrow" />
        </button>
        <div id={id} className="me-sec-body" role="group" aria-label={name} hidden={!open}>
          {statusLine(g)}
          {keys.map((k) => link(k))}
        </div>
      </div>
    );
  };
  return (
    <>
      {courseMode
        ? <Header variant="me" minimal left={phoneMenu && <MenuButton phone more={more} onMore={() => setMore(true)} />} right={<CourseTopLinks />} />
        : <Header variant="me" left={<MenuButton phone={phoneMenu} folded={folded} onFold={fold} more={more} onMore={() => setMore(true)} />} right={<span className="row g8">{simple?.on && <button type="button" className="btn btn-outline" style={{ minHeight: 40 }} onClick={toSimple} data-testid="to-simple">{t('simple.switch.toSimple')}</button>}<Link to={ME_BUILDER} state={{ open: 'build' }} className="btn btn-outline hide-sm" style={{ minHeight: 40 }} data-testid="open-builder">Open builder</Link></span>} />}
      <AppShell
        label="My dashboard" phone="none" storageKey={SIDE_KEY} folded={folded} onFold={fold} routeKey={pathname} className={courseMode ? 'me-shell me-shell-course' : 'me-shell has-tabs'} sideClassName="me-side" mainClassName="stack g20"
        foot={<span className="xs muted">Signed in as <strong>{me.account.name}</strong></span>}
        nav={(courseMode ? courseOrder(groups, hereGroup) : groups).map(([g, keys]) => section(g, keys, 'desk', 'app-side-h')).concat(
          <button key="edit-menu" type="button" className="admin-link me-edit-menu" title="Edit menu" onClick={() => openEdit(false)} data-testid="edit-menu"><IcEdit style={{ flex: 'none' }} /><span className="app-side-text">Edit menu</span></button>,
        )}
      >
        {me.loading && !me.error && <div className="row g12 muted" role="status" style={{ padding: '48px 0' }}><Spinner /> Loading your dashboard…</div>}
        {me.loading && me.error && (
          <div className="card stack g12" role="alert">
            <strong>We couldn’t load your dashboard.</strong><span className="small muted">{me.error}</span>
            <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={reloadMe}>Try again</button>
          </div>
        )}
        {!me.loading && <HeadingContext.Provider value={(p) => pageHeading(menu, ME_NAV, p)}><MenuContext.Provider value={menu}><OffContext.Provider value={offs}><Outlet /></OffContext.Provider></MenuContext.Provider></HeadingContext.Provider>}
      </AppShell>
      {/* phones: bottom tabs (not in the SQL course mode, which has its own bottom bar) */}
      {!courseMode && <nav aria-label="My dashboard (tabs)" className="me-tabs">
        {TABS.map((k) => navEntry(menu, ME_NAV, k)).filter(Boolean).map(({ key: k, to, tab, Icon, external }) => (external ? (
          <a key={k} href={to} target="_blank" rel="noopener noreferrer" data-tab={k} title={`${tab} (opens another website)`}><Icon size={20} />{tab}<span className="sr-only"> (opens another website)</span></a>
        ) : (
          <Link key={k} to={to} className={here(k) ? 'active' : undefined} aria-current={here(k) ? 'page' : undefined} data-tab={k}><Icon size={20} />{tab}</Link>
        )))}
        <button type="button" aria-expanded={more} onClick={() => setMore(!more)}><IcMenu size={20} />More{unread > 0 && <span className="dot" aria-label={`${unread} unread messages`} />}</button>
      </nav>}
      {more && (
        <MoreSheet id={MORE_ID} onClose={() => setMore(false)} overlayStyle={{ alignItems: 'flex-end', padding: 0 }} panelStyle={{ borderRadius: '20px 20px 0 0', maxWidth: '100%', margin: 0, paddingBottom: 88, gap: 4 }}>
          <button type="button" className="admin-link me-edit-menu" onClick={() => openEdit(true)} data-testid="edit-menu-phone"><IcEdit style={{ flex: 'none' }} /><span>Edit menu</span></button>
          {groups.map(([g, keys]) => [g, keys.filter((k) => courseMode || !TABS.includes(k))]).filter(([, keys]) => keys.length > 0).map(([g, keys]) => section(g, keys, 'phone', ''))}
        </MoreSheet>
      )}
      {edit && (
        <Dialog title="Editing menu" onClose={() => !saving && setEdit(null)} panelStyle={{ maxWidth: 600 }}>
          <MenuEditor
            initial={edit.menu} resetTo={defaultMenu()} nav={ME_NAV} phone={edit.phone} busy={saving}
            onDone={saveMenu} onCancel={() => setEdit(null)}
          />
        </Dialog>
      )}
    </>
  );
}
