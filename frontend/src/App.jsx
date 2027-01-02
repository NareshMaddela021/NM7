import { Component, Suspense, lazy as reactLazy, useEffect, useRef, useState } from 'react';
import { Link, Navigate, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import Header from './components/Header';
import { notePage, onCheck, onGate } from './lib/downloads';
import { Spinner } from './components/ui';
import { prerendered } from './lib/blog/prerendered';
import { useAuth, previewSignIn, previewUsers, tabRole, LIVE } from './lib/auth';
import { dashRedirect } from './lib/dashPaths';
import { MOVED, movedTo } from './lib/movedPages';
import { RequireAuth } from './pages/auth/RequireAuth';
import { applyMeta, currentMeta, usePageMeta } from './lib/meta';
import { StaleBuildPage, isChunkError, lazyRetry, reloadOnce } from './lib/chunks';
import { onSlow } from './services/http';
import { reportError } from './lib/monitoring';
import { rememberCode } from './lib/codeLink';
import { isLandingSlug } from './lib/seo/landing';
import './lib/contestsC2'; // C2: registers the Aptitude Sprint and SQL Challenge pages with the Contests page (kindPage)

// Batch C item 26: while a page's file loads (the old page stays on screen meanwhile), a thin bar runs at the top.
let loads = 0;
const loadSubs = new Set();
const loading = (d) => { loads += d; loadSubs.forEach((f) => f(loads > 0)); };
const tracked = (load) => () => { loading(1); return load().finally(() => loading(-1)); };
function RouteBar() {
  const [on, setOn] = useState(false);
  useEffect(() => { let t; const f = (v) => { clearTimeout(t); t = v ? setTimeout(() => setOn(true), 120) : setOn(false); }; loadSubs.add(f); return () => { clearTimeout(t); loadSubs.delete(f); }; }, []);
  return on ? <div className="route-bar" role="progressbar" aria-label="Loading the page" data-testid="route-bar" /> : null;
}

// a page file missing after a deploy (tab opened on the old build) reloads onto the new build
const lazy = (load) => reactLazy(lazyRetry(tracked(load)));

// /jobs/<slug>: a search landing page ("data-analyst-in-bengaluru", src/lib/seo/landing.js) or a job
function JobOrLanding() {
  const { slug } = useParams();
  return isLandingSlug(String(slug || '').toLowerCase()) ? <LandingPage /> : <JobPage />;
}

// Every page is its own chunk, loaded when first opened (the home page too, round P: the 3D home is lazy).
const named = (load, name) => lazy(() => load().then((m) => ({ default: m[name] })));
const Scan = lazy(() => import('./pages/Scan'));
const blog = () => import('./pages/blog/Blog');
const BlogList = named(blog, 'BlogList');
const BlogPost = named(blog, 'BlogPost');
const jobBoard = () => import('./pages/jobs/Jobs');
const JobsList = named(() => import('./pages/jobs/JobSearch'), 'JobsList'); // PR C: the search page
const JobPage = named(jobBoard, 'JobPage');
const LandingPage = lazy(() => import('./pages/jobs/LandingPage')); // P5: search landing pages
const Salaries = lazy(() => import('./pages/salaries/Salaries')); // Phase 6 S4: the salary guide
const reports = () => import('./pages/reports/Reports'); // G3: the monthly Fresher Hiring Report and /reports
const ReportsIndex = named(reports, 'ReportsIndex');
const FresherReport = named(reports, 'FresherReport');
const CompanySignup = lazy(() => import('./pages/company/CompanySignup'));
const CompanyHome = lazy(() => import('./pages/company/CompanyHome'));
const CompanyPublic = lazy(() => import('./pages/company/CompanyPublic'));
const Grievance = lazy(() => import('./pages/company/Grievance'));
// The download pop-ups (and the account code they need) load only when a download is blocked.
const DownloadGate = lazy(() => import('./components/DownloadGate'));
function DownloadGateHost() {
  const [opened, setOpened] = useState(false);
  useEffect(() => onGate((g) => { if (g) setOpened(true); }), []);
  return opened ? <Suspense fallback={null}><DownloadGate /></Suspense> : null;
}
// "Check before download": the print preview + checklist, loaded when a download starts.
const PrintCheck = lazy(() => import('./components/PrintCheck'));
const ViewBanner = lazy(() => import('./components/AdminViews')); // an admin's "viewing as …" banner
const DemoStrip = lazy(() => import('./components/AdminViews').then((m) => ({ default: m.DemoStrip })));
const isDemoPath = (p) => p === '/org/demo-engineering-college' || p.startsWith('/org/demo-engineering-college/'); // lib/adminViews.js
/** While an admin has a view open (Switch to …, View as this user): the banner on every page, above the header.
 *  D3: the demo college's pages opened any other way show the "Demo data" strip. */
function ViewBannerHost() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  if (user?.view) return <Suspense fallback={null}><ViewBanner view={user.view} /></Suspense>;
  return isDemoPath(pathname) ? <Suspense fallback={null}><DemoStrip /></Suspense> : null;
}
function PrintCheckHost() {
  const [opened, setOpened] = useState(false);
  useEffect(() => onCheck((c) => { if (c) setOpened(true); }), []);
  return opened ? <Suspense fallback={null}><PrintCheck /></Suspense> : null;
}
const Checkout = lazy(() => import('./pages/Checkout'));
const StopAlerts = lazy(() => import('./pages/StopAlerts'));
const Reference = lazy(() => import('./pages/Reference')); // Vetting V4: a referee's 5 questions (#t=…)
const HireStillReady = lazy(() => import('./pages/HireStillReady'));
const AutoApplyConfirm = lazy(() => import('./pages/AutoApplyConfirm')); // one-tap Approve / Skip links (no sign-in)
// rounds G1/G2: the official pages about Nm7 (words in src/content/featurePages.js)
const AboutPage = lazy(() => import('./pages/features/About'));
const FeaturePage = lazy(() => import('./pages/features/FeaturePage'));
const HireWalkin = lazy(() => import('./pages/HireWalkin'));
const Intake = lazy(() => import('./pages/Intake'));
const Refund = lazy(() => import('./pages/Refund'));
const Editor = lazy(() => import('./pages/Editor'));
const Builder = lazy(() => import('./pages/Builder'));
const DraftReview = lazy(() => import('./pages/DraftReview'));
const auth = () => import('./pages/auth/Auth');
const Login = named(auth, 'Login');
const Signup = named(auth, 'Signup');
const ForgotPassword = named(auth, 'ForgotPassword');
const AdminLogin = named(auth, 'AdminLogin');
const AdminSetup = named(auth, 'AdminSetup');
const AdminInvite = lazy(() => import('./pages/auth/AdminInvite')); // Team and access (PR U2): the emailed invite
const Welcome = named(auth, 'Welcome'); // "What would you like to do?" after sign-up; "Add another role"
const QuickStart = named(auth, 'QuickStart'); // each role's quick start and first results (its own chunk)
const legal = () => import('./pages/legal/Legal');
const Terms = named(legal, 'Terms');
const Privacy = named(legal, 'Privacy');
const RefundPolicy = named(legal, 'RefundPolicy');
const DeliveryPolicy = named(legal, 'DeliveryPolicy');
const CompanyTerms = named(legal, 'CompanyTerms');
const Contact = named(legal, 'Contact');
const MeLayout = lazy(() => import('./pages/me/MeLayout'));
const MeHome = lazy(() => import('./pages/me/MeHome'));
const meOrders = () => import('./pages/me/MeOrders');
const OrderDetail = named(meOrders, 'OrderDetail');
const MeMessages = lazy(() => import('./pages/me/MeMessages'));
const MeChallenge = lazy(() => import('./pages/me/MeChallenge')); // a friend challenge and "You vs friend"
const ShareCardPage = lazy(() => import('./pages/ShareCardPage')); // a public share card, nm7.si/s/<code>
const MeResumes = lazy(() => import('./pages/me/MeResumes'));
const MeTemplates = lazy(() => import('./pages/me/MeTemplates')); // /me/templates: templates and ready resumes inside the dashboard
const MeProfile = lazy(() => import('./pages/me/MeProfile'));
const MeAts = lazy(() => import('./pages/me/MeAts'));
const MeInterview = lazy(() => import('./pages/me/MeInterview'));
const MeCovers = lazy(() => import('./pages/me/MeCovers'));
const MeJobs = lazy(() => import('./pages/me/MeJobs'));
const AutoApply = lazy(() => import('./pages/me/AutoApply'));
const MeIntegrations = lazy(() => import('./pages/me/MeIntegrations')); // /me/integrations: the Nm7 address and more
const MeHire = lazy(() => import('./pages/me/MeHire'));
const MeSkillChecks = lazy(() => import('./pages/me/MeSkillChecks'));
const MeInterviews = lazy(() => import('./pages/me/MeInterviews'));
const MeVerification = lazy(() => import('./pages/me/MeVerification')); // Vetting V4: the Nm7 human check
const MeLearn = lazy(() => import('./pages/me/MeLearn'));
const MeRoadmap = lazy(() => import('./pages/me/learn/Roadmap')); // Learning paths 2.0: one role's roadmap
const MeCourses = lazy(() => import('./pages/me/courses/CoursesHome')); // nm7 Courses: animated lessons
const MeRolePrograms = lazy(() => import('./pages/me/programs/ProgramsHome')); // Learning > Programs: role programs
const MeRoleProgram = lazy(() => import('./pages/me/programs/ProgramPage')); // one role program: its path, price and certificate
const MeCourse = lazy(() => import('./pages/me/courses/CoursePage'));
const MeLesson = lazy(() => import('./pages/me/courses/LessonPage'));
const MeTopicIntro = lazy(() => import('./pages/me/courses/TopicIntroPage')); // PR L6-SQL: a chapter's topic intro
const MeCourseExam = lazy(() => import('./pages/me/courses/CourseExam')); // nm7 Courses L3: the timed course exam
const MeGrand = lazy(() => import('./pages/me/courses/GrandAssignment')); // nm7 Courses L3: a chapter's grand assignment
const MeSqlCourse = lazy(() => import('./pages/me/courses/mode/CourseMode')); // PR CM1: the SQL course mode, one item per screen
const MeApiPractice = lazy(() => import('./pages/me/practice/ApiPractice')); // How the web works and APIs: API practice
const MeApiTask = lazy(() => import('./pages/me/practice/ApiPractice').then((m) => ({ default: m.ApiTask })));
const MePractice = lazy(() => import('./pages/me/MePractice'));
const MeAptitude = lazy(() => import('./pages/me/practice/AptitudeHome')); // Placement aptitude: topics
const MeAptitudeTopic = lazy(() => import('./pages/me/practice/AptitudeTopic'));
const MePromptPractice = lazy(() => import('./pages/me/practice/PromptPractice')); // Prompt practice (Courses I2)
const MeAptitudeTest = lazy(() => import('./pages/me/practice/AptitudeTest'));
const MeEssays = lazy(() => import('./pages/me/practice/EssayHome')); // Written English: essay topics, my essays
const MeEssayWrite = lazy(() => import('./pages/me/practice/EssayWrite'));
const MeEssayView = lazy(() => import('./pages/me/practice/EssayView'));
const MePracticeHome = lazy(() => import('./pages/me/practice/PracticeHome'));
const MeLeaderboard = lazy(() => import('./pages/me/practice/Leaderboard'));
const meCollegeContests = () => import('./pages/me/practice/CollegeContests'); // C4: contests from the student's college
const MeCollegeContests = lazy(meCollegeContests);
const MeCollegeContestRoom = named(meCollegeContests, 'CollegeContestRoom');
const MeContestRecord = lazy(() => import('./pages/me/practice/ContestRecord')); // Contests C3: past contests, rating, badges
const MeContests = lazy(() => import('./pages/me/practice/ContestsHome')); // Weekly Coding Contest (Sundays 8:00 to 9:30 pm IST)
const MeContest = lazy(() => import('./pages/me/practice/ContestPage'));
const MeContestProblem = lazy(() => import('./pages/me/practice/ContestProblem'));
const MeCoding = lazy(() => import('./pages/me/practice/CodingHome'));
const MeCodingProblem = lazy(() => import('./pages/me/practice/Problem'));
const MeBasics = lazy(() => import('./pages/me/practice/BasicsHome')); // Programming basics: 25 topics, same problem page
const MeBasicsCheckpoint = lazy(() => import('./pages/me/practice/BasicsCheckpoint'));
const MeBeginnerContest = lazy(() => import('./pages/me/practice/contests/BeginnerContest')); // the Beginner Contest (new to coding)
const MeBeginnerProblem = lazy(() => import('./pages/me/practice/contests/BeginnerProblem'));
const MeSql = lazy(() => import('./pages/me/practice/SqlHome'));
const MeSqlProblem = lazy(() => import('./pages/me/practice/SqlProblem'));
const MeExcel = lazy(() => import('./pages/me/practice/ExcelHome')); // Excel practice: tasks on a live sheet (Courses E1)
const MeExcelTask = lazy(() => import('./pages/me/practice/ExcelTask'));
const MeGit = lazy(() => import('./pages/me/practice/GitHome')); // Git practice: tasks in the safe practice terminal (Courses G1)
const MeGitTask = lazy(() => import('./pages/me/practice/GitTask'));
const MePromptRole = lazy(() => import('./pages/me/practice/PromptChallenges').then((m) => ({ default: m.PromptRole })));
const MePromptChallenge = lazy(() => import('./pages/me/practice/PromptChallenge')); // one challenge (the tokenizer loads only here)
const MeDaily = lazy(() => import('./pages/me/practice/DailyHome')); // Daily practice: today's 5 items, streak
const MePrep = lazy(() => import('./pages/me/prep/PrepHome')); // Company prep packs (Learning > Company prep)
const MePrepPack = lazy(() => import('./pages/me/prep/PrepPack')); // one pack: pattern, plan, mocks, interview, checklist
const MeMockAttempt = lazy(() => import('./pages/me/practice/MockAttempt'));
const MeMockFocus = lazy(() => import('./pages/me/practice/MockFocusLayout')); // a running mock test: no dashboard menu or bar
const MeContestSprint = lazy(() => import('./pages/me/practice/ContestSprint')); // C2: the Aptitude Sprint (mock-test screen)
const MeContestSql = lazy(() => import('./pages/me/practice/ContestSql')); // C2: the SQL Challenge (Problem page, SQL mode)
const MeMockReport = lazy(() => import('./pages/me/practice/MockReport'));
const MeOfferCheck = lazy(() => import('./pages/me/MeOfferCheck'));
const MeProgress = lazy(() => import('./pages/me/MeProgress'));
const Verify = lazy(() => import('./pages/Verify')); // Phase 6 S8: certificate check
const VerifiedTag = lazy(() => import('./pages/VerifiedTag')); // the 10-minute check's Verified tag link
const Playground = lazy(() => import('./pages/playground/Entry')); // code playground, shared links, timed rounds (Entry.jsx); also /me/playground/*
const meShare = () => import('./pages/me/MeShare');
const MeShare = named(meShare, 'default');
const RecruiterPortal = lazy(() => import('./pages/recruit/RecruiterPortal')); // /recruiter/<token>: college recruiter invites
const RecruiterHome = lazy(() => import('./pages/recruit/RecruiterHome')); // /recruiter, /recruiter/drives: recruiter accounts
const CompanyDrive = lazy(() => import('./pages/recruit/CompanyDrive')); // /recruiter/drive/<token>: a college's hiring drive (PR H)
const ShareRoute = lazy(() => import('./pages/recruit/Recruiter')); // /r/<name> resume links and /r/<token> recruiter links
const meMoney = () => import('./pages/me/MeMoney');
const MeMoneyPage = named(meMoney, 'MeMoneyPage'); // PR D1: Payments & orders, one page with tabs (/me/orders?tab=)
const groups = () => import('./pages/org/Groups');
const Join = named(groups, 'Join');
const MeGroups = named(groups, 'MeGroups');
const portal = () => import('./pages/org/Portal');
const PortalBulkInvite = lazy(() => import('./pages/org/BulkInvite')); // /org/:id/invite-students: college bulk invite
const CollegeInviteJoin = lazy(() => import('./pages/org/CollegeInviteJoin')); // /college-invite/<token>: its emailed join link
const OrgHome = named(portal, 'OrgHome');
const PortalLayout = named(portal, 'PortalLayout');
const PortalGroups = named(portal, 'PortalGroups');
const PortalIndex = named(portal, 'PortalIndex'); // D2: /org/:id opens Dashboard (#og-… links open Students & groups)
const PortalReports = named(portal, 'PortalReports'); // D2: Reports (PDF, CSV, NAAC / NIRF numbers)
const PortalPrepPacks = named(portal, 'PortalPrepPacks'); // D2: Company prep packs (drive prep sprints)
const PortalResumes = named(portal, 'PortalResumes');
const PortalPlacement = named(portal, 'PortalPlacement');
const PortalDashboard = named(portal, 'PortalDashboard');
const PortalActivity = named(portal, 'PortalActivity');
const PortalKiosks = named(portal, 'PortalKiosks');
const PortalBranding = named(portal, 'PortalBranding');
const PortalRecruiters = named(portal, 'PortalRecruiters');
const PortalBilling = named(portal, 'PortalBilling');
const PortalTeam = named(portal, 'PortalTeam');
const PortalDrives = named(portal, 'PortalDrives');
const PortalPractice = named(portal, 'PortalPractice');
const PortalOffers = named(portal, 'PortalOffers');
const PortalAlumni = named(portal, 'PortalAlumni');
const PortalReviewers = named(portal, 'PortalReviewers');
const PortalStudentPractice = named(portal, 'PortalStudentPractice');
const PortalTestHall = named(portal, 'PortalTestHall');
const MeTestHallTake = lazy(() => import('./pages/me/TestHallTake')); // PR T: a college test hall test (focused screen)
const ReviewPage = lazy(() => import('./pages/review/Review'));
const CollegeGroupPage = lazy(() => import('./pages/campus/CollegeGroup'));
const meAlumni = () => import('./pages/me/MeAlumni');
const MeAlumni = named(meAlumni, 'default');
const AlumniJoin = named(meAlumni, 'AlumniJoin');
const drivesPages = () => import('./pages/org/Drives');
const CheckinScreen = named(drivesPages, 'CheckinScreen');
const meDrive = () => import('./pages/me/MeDrive');
const MeDrive = named(meDrive, 'default');
const CheckinLink = named(meDrive, 'CheckinLink');
const ForOrgs = lazy(() => import('./pages/org/ForOrgs'));
const CollegeLogin = lazy(() => import('./pages/college/CollegeLogin')); // PR CL: /college/login
const CollegeSignup = lazy(() => import('./pages/college/CollegeSignup')); // PR CL: /college/signup (4 steps)
const StatusPage = lazy(() => import('./pages/Status'));
const AccessibilityPage = lazy(() => import('./pages/Accessibility'));
const Templates = lazy(() => import('./pages/Templates'));
const ReadyList = named(() => import('./pages/ready/ReadyResumes'), 'ReadyList'); // ready resumes for freshers
const ReadyFlow = named(() => import('./pages/ready/ReadyResumes'), 'ReadyFlow');
const Partners = lazy(() => import('./pages/partners/Partners'));
const PartnerHome = lazy(() => import('./pages/partners/PartnerHome'));
const kioskPages = () => import('./pages/kiosk/Kiosk');
const KioskScreen = named(kioskPages, 'default');
const ContinueHere = named(kioskPages, 'ContinueHere');
const OrgInvite = named(portal, 'OrgInvite');
const AcceptTransfer = lazy(() => import('./pages/org/Transfer'));
const DemoLogin = lazy(() => import('./pages/org/DemoLogin'));
const DemoStudentLogin = lazy(() => import('./pages/me/DemoStudentLogin'));
const PracticeApply = lazy(() => import('./pages/demo/PracticeApply')); // the Chrome Web Store review's practice forms
const NewHome = lazy(() => import('./pages/newhome/NewHome')); // /: the 3D home page (round P)
const OldHome = lazy(() => import('./pages/Home')); // /old-home: the previous home page, not indexed, kept to compare until removed
const PricingPage = lazy(() => import('./pages/PricingPage')); // /pricing: prices, the free scan, organization plans
const PageArt = named(() => import('./components/PageHero'), 'PageArt'); // the 404 page's dotted shape: kept out of the main bundle
const SimpleApp = lazy(() => import('./pages/simple/SimpleApp')); // /me/simple: the Easy dashboard (Phase 4), its own small chunk
const StopReminders = named(portal, 'StopReminders');
const meSettings = () => import('./pages/me/MeSettings');
const MeSettings = named(meSettings, 'MeSettings');
const MeHelp = named(meSettings, 'MeHelp');

// Admin console: real data on the live site; the sample console only in the preview build.
const liveAdmin = { billing: () => import('./pages/admin/live/BillingPages'), partners: () => import('./pages/admin/live/PartnerPages'), orgs: () => import('./pages/admin/live/OrgPages'), common: () => import('./pages/admin/live/common'), ops: () => import('./pages/admin/live/OpsPages'), people: () => import('./pages/admin/live/PeoplePages'), setup: () => import('./pages/admin/live/SetupPages'), codes: () => import('./pages/admin/live/CodePages'), courses: () => import('./pages/admin/live/CoursePages'), campuses: () => import('./pages/admin/live/CollegeGroups'), stories: () => import('./pages/admin/live/StoryPages'), jobs: () => import('./pages/admin/live/JobPages'), companies: () => import('./pages/admin/live/CompanyPages'), autoapply: () => import('./pages/admin/live/AutoApplyPages'), skilltests: () => import('./pages/admin/live/SkillTestPages'), learn: () => import('./pages/admin/live/LearnPathPages'), joining: () => import('./pages/admin/live/JoiningPages'), daily: () => import('./pages/admin/live/DailyReport'), integrations: () => import('./pages/admin/live/IntegrationsAdmin'), runner: () => import('./pages/admin/live/RunnerPage'), hiringReports: () => import('./pages/admin/live/HiringReports'), seo: () => import('./pages/admin/live/SeoPage'), coding: () => import('./pages/admin/live/CodingTestsAdmin'), dashMenu: () => import('./pages/admin/live/DashboardMenuPage'), contests: () => import('./pages/admin/live/ContestsAdmin'), lessons: () => import('./pages/admin/live/LessonsAdmin'), prepPacks: () => import('./pages/admin/live/PrepPacksAdmin'), users: () => import('./pages/admin/live/UserPages') };
// D3: Admin -> Demo college and its demo script (live API only, in both builds)
const AdminDemoCollege = lazy(() => import('./pages/admin/live/DemoCollege').then((m) => ({ default: m.LiveDemoCollege })));
const AdminDemoScript = lazy(() => import('./pages/admin/live/DemoCollege').then((m) => ({ default: m.LiveDemoScript })));
const AdminRolePrograms = lazy(() => import('./pages/admin/live/RoleProgramsAdmin').then((m) => ({ default: m.LiveRolePrograms }))); // Practice -> Programs: price, fresher pay, visible (live API only)
const AdminLessonVideos = lazy(() => import('./pages/admin/live/LessonVideosAdmin').then((m) => ({ default: m.LiveLessonVideos }))); // AV: Courses -> SQL -> Lesson videos
const ADMIN = LIVE ? {
  Layout: named(liveAdmin.common, 'LiveAdminLayout'), Dashboard: named(liveAdmin.ops, 'LiveDashboard'), Orders: named(liveAdmin.ops, 'LiveOrders'),
  Refunds: named(liveAdmin.ops, 'LiveRefunds'), Payments: named(liveAdmin.ops, 'LivePayments'),
  Reports: named(liveAdmin.people, 'LiveReports'),
  Settings: named(liveAdmin.setup, 'LiveSettings'), Automation: named(liveAdmin.setup, 'LiveAutomation'), Team: named(liveAdmin.setup, 'LiveTeam'),
  Orgs: named(liveAdmin.orgs, 'LiveOrgs'), Shared: named(liveAdmin.orgs, 'LiveShared'),
  Plans: named(liveAdmin.billing, 'LivePlans'), BillingSettings: named(liveAdmin.billing, 'LiveBillingSettings'), OrgInvoices: named(liveAdmin.billing, 'LiveOrgInvoices'), Partners: named(liveAdmin.partners, 'LivePartners'),
  Codes: named(liveAdmin.codes, 'LiveCodes'), Courses: named(liveAdmin.courses, 'LiveCourses'), CollegeGroups: named(liveAdmin.campuses, 'LiveCollegeGroups'), Stories: named(liveAdmin.stories, 'LiveStories'), Jobs: named(liveAdmin.jobs, 'LiveJobs'), Integrations: named(liveAdmin.integrations, 'LiveIntegrations'), Companies: named(liveAdmin.companies, 'LiveCompanies'), AutoApply: named(liveAdmin.autoapply, 'LiveAutoApply'), SkillTests: named(liveAdmin.skilltests, 'LiveSkillTests'), LearnPaths: named(liveAdmin.learn, 'LiveLearnPaths'), JoiningReports: named(liveAdmin.joining, 'LiveJoiningReports'), DailyReport: lazy(liveAdmin.daily), CodeRunner: named(liveAdmin.runner, 'LiveCodeRunner'), HiringReports: named(liveAdmin.hiringReports, 'LiveHiringReports'), Seo: named(liveAdmin.seo, 'LiveSeo'), CodingTests: named(liveAdmin.coding, 'LiveCodingTests'), DashboardMenu: named(liveAdmin.dashMenu, 'LiveDashboardMenu'), Contests: named(liveAdmin.contests, 'LiveContests'), Lessons: named(liveAdmin.lessons, 'LiveLessons'), PrepPacks: named(liveAdmin.prepPacks, 'LivePrepPacks'),
  Users: named(liveAdmin.users, 'LiveUsers'), UserPage: named(liveAdmin.users, 'LiveUserPage'), OldCustomers: named(liveAdmin.users, 'OldCustomersRedirect'),
} : {
  Layout: lazy(() => import('./pages/admin/AdminLayout')), Dashboard: lazy(() => import('./pages/admin/Dashboard')), Orders: lazy(() => import('./pages/admin/Orders')),
  Refunds: lazy(() => import('./pages/admin/Refunds')), Payments: lazy(() => import('./pages/admin/Payments')),
  Reports: lazy(() => import('./pages/admin/Reports')),
  Settings: lazy(() => import('./pages/admin/Settings')), Automation: lazy(() => import('./pages/admin/Automation')), Team: lazy(() => import('./pages/admin/Team')),
  Orgs: named(liveAdmin.orgs, 'LiveOrgs'), Shared: named(liveAdmin.orgs, 'LiveShared'), // live API only
  Plans: named(liveAdmin.billing, 'LivePlans'), BillingSettings: named(liveAdmin.billing, 'LiveBillingSettings'), OrgInvoices: named(liveAdmin.billing, 'LiveOrgInvoices'), Partners: named(liveAdmin.partners, 'LivePartners'),
  Codes: named(liveAdmin.codes, 'LiveCodes'), Courses: named(liveAdmin.courses, 'LiveCourses'), CollegeGroups: named(liveAdmin.campuses, 'LiveCollegeGroups'), Stories: named(liveAdmin.stories, 'LiveStories'), Jobs: named(liveAdmin.jobs, 'LiveJobs'), Integrations: named(liveAdmin.integrations, 'LiveIntegrations'), Companies: named(liveAdmin.companies, 'LiveCompanies'), AutoApply: named(liveAdmin.autoapply, 'LiveAutoApply'), SkillTests: named(liveAdmin.skilltests, 'LiveSkillTests'), LearnPaths: named(liveAdmin.learn, 'LiveLearnPaths'), JoiningReports: named(liveAdmin.joining, 'LiveJoiningReports'), DailyReport: lazy(liveAdmin.daily), CodeRunner: named(liveAdmin.runner, 'LiveCodeRunner'), HiringReports: named(liveAdmin.hiringReports, 'LiveHiringReports'), Seo: named(liveAdmin.seo, 'LiveSeo'), CodingTests: named(liveAdmin.coding, 'LiveCodingTests'), DashboardMenu: named(liveAdmin.dashMenu, 'LiveDashboardMenu'), Contests: named(liveAdmin.contests, 'LiveContests'), Lessons: named(liveAdmin.lessons, 'LiveLessons'), PrepPacks: named(liveAdmin.prepPacks, 'LivePrepPacks'), // live API only
  Users: lazy(() => import('./pages/admin/Customers')), UserPage: named(liveAdmin.users, 'LiveUserPage'), OldCustomers: named(liveAdmin.users, 'OldCustomersRedirect'), // the user page: live API only
};

if (!LIVE && import.meta.env.VITE_PREVIEW === '1') {
  Promise.all([import('./lib/expert'), import('./lib/expertTest')]).then(([e, t]) => t.seedPreviewExpert(e.keyFor, e.BLANK));
}

/** Old tracking links (/orders/RS-…) now open the order in the dashboard. */
/** PR G: a signed-in customer who opens the public /jobs or /builder (an old link, a bookmark, the site header) is sent
 * to the same page inside the dashboard (/me/find-jobs, /me/builder) with the same query, #part and history state,
 * replacing the history entry so Back does not loop. Everyone else keeps the public page (lib/dashPaths.js). */
function DashRedirect({ children }) {
  const loc = useLocation();
  const auth = useAuth();
  const to = dashRedirect(loc, auth, tabRole());
  if (to === 'wait') return null;
  if (to) return <Navigate to={to} replace state={loc.state} />;
  return children;
}

/** PR D1: an old dashboard address opens the page and tab that hold it now (lib/movedPages.js), with its query,
 * #part and history state. */
function Moved({ to }) {
  const loc = useLocation();
  return <Navigate to={movedTo(to, loc.search, loc.hash)} replace state={loc.state} />;
}

function OrderRedirect() {
  const { id } = useParams();
  const { state } = useLocation();
  return <Navigate to={`/me/orders/${id}`} state={state} replace />;
}
const C = (el) => <RequireAuth role="customer">{el}</RequireAuth>;

/** A link like /builder?code=CAMPUS26 or /for-orgs?code=…: the code is kept for the pay step's "Have a code?" field
 * (filled in there, never used by itself). */
function CodeFromLink() {
  const { search } = useLocation();
  useEffect(() => { if (search.includes('code=')) rememberCode(search); }, [search]);
  return null;
}

/** After a route change, keyboard and screen-reader users land on the new page's main content instead of staying
 * on the link they pressed somewhere in the old page. The first render is left alone. */
function RouteFocus() {
  const { pathname } = useLocation();
  // Compare with the last path rather than a "first render" flag: StrictMode runs effects twice on load.
  const last = useRef(pathname);
  useEffect(() => { notePage(pathname); }, [pathname]); // a guest's pending download lives only through its sign-in
  useEffect(() => {
    if (last.current === pathname) return;
    last.current = pathname;
    const id = requestAnimationFrame(() => focusMain());
    return () => cancelAnimationFrame(id);
  }, [pathname]);
  return null;
}
/** Moves focus to the page's main content (the skip link and route changes). */
export function focusMain() {
  const main = document.getElementById('main') || document.querySelector('main');
  if (!main) return false;
  if (!main.hasAttribute('tabindex')) main.setAttribute('tabindex', '-1');
  main.focus({ preventScroll: true });
  return true;
}

function ScrollToTop() {
  const { pathname, hash } = useLocation();
  useEffect(() => { applyMeta(currentMeta(pathname)); }, [pathname]);
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [pathname, hash]);
  return null;
}

/** /new-home was the test address of the new home page: it now goes to /, keeping ?for= (round P). */
function ToNewHome() {
  const { search } = useLocation();
  return <Navigate to={`/${search}`} replace />;
}

const SCREENS = [
  ['/', 'Home · free scan'], ['/scan', 'Scan report'], ['/checkout', 'Checkout'], 
  ['/login', 'Sign in'], ['/signup', 'Sign up'], ['/admin/login', 'Admin login (two-step)'], ['/orders/RS-1117/intake', 'Intake questions'], ['/orders/RS-1117/refund', 'Refund request'], ['/editor', 'Editor'],
  ['/builder', 'Resume builder'], ['/me', 'Customer · dashboard'], ['/me/orders/RS-1117', 'Customer · order'], ['/me/resumes', 'Customer · my resumes'], ['/me/profile', 'Customer · Job Profile'], ['/me/jobs', 'Customer · applications'], ['/me/ats', 'Customer · ATS & job match'], ['/r/sai-varsha', 'Public resume link'], ['/expert', 'Expert home'], ['/expert/orders', 'Expert orders'], ['/expert/orders/RS-1117', 'Expert workspace · builder'], ['/orders/RS-1117/review', 'Customer · review draft'], ['/expert/earnings', 'Expert earnings'], ['/expert/profile', 'Expert profile · join'], ['/admin', 'Admin · dashboard'], ['/admin/orders', 'Admin · orders'], ['/admin/experts?tab=applications', 'Admin · expert applications'], ['/admin/payments?tab=payouts', 'Admin · payouts'], ['/expert/test', 'Expert · test task (sign in as Ravi)'], ['/terms', 'Terms'], ['/privacy', 'Privacy policy'], ['/refund-policy', 'Refund policy'], ['/company-terms', 'Terms for companies and colleges'], ['/contact', 'Contact us'],
];

/** Shown only in the shareable preview build: says it's sample data and lets you jump to any screen. */
function PreviewBar() {
  if (LIVE || import.meta.env.VITE_PREVIEW !== '1') return null;
  return <PreviewBarInner />;
}
function PreviewBarInner() {
  const nav = useNavigate();
  const { pathname } = useLocation();
  const { user } = useAuth();
  const current = SCREENS.find(([p]) => p === pathname)?.[0] ?? '';
  return (
    <div role="note" style={{ background: 'var(--signal)', color: 'var(--signalink)', fontSize: 13 }}>
      <div className="container-wide row between g8" style={{ paddingBlock: 6 }}>
        <span><strong>Preview</strong> · sample data, no real payments or AI yet</span>
        <label className="row g8" style={{ fontWeight: 600 }}>
          Signed in as
          <select value={user?.id || ''} onChange={(e) => previewSignIn(e.target.value)} style={{ minHeight: 32, borderRadius: 8, border: '1px solid currentColor', background: 'transparent', color: 'inherit', padding: '0 8px', fontWeight: 600, maxWidth: 200 }}>
            <option value="">Nobody (guest)</option>
            {previewUsers().map((u) => <option key={u.id} value={u.id}>{u.name} · {u.role}{u.role === 'expert' && u.expertStatus !== 'approved' ? ` (${u.expertStatus})` : ''}</option>)}
          </select>
        </label>
        <label className="row g8" style={{ fontWeight: 600 }}>
          Jump to screen
          <select value={current} onChange={(e) => nav(e.target.value)} style={{ minHeight: 32, borderRadius: 8, border: '1px solid currentColor', background: 'transparent', color: 'inherit', padding: '0 8px', fontWeight: 600 }}>
            {!current && <option value="">Choose…</option>}
            {SCREENS.map(([p, l]) => <option key={p} value={p}>{l}</option>)}
          </select>
        </label>
      </div>
    </div>
  );
}

function NotFound() {
  usePageMeta({ title: 'Page not found', description: 'This page doesn’t exist.', noindex: true });
  return (
    <>
      <Header />
      <main id="main" className="container stack g16" style={{ padding: '48px 24px 96px', maxWidth: 960 }}>
        <div className="ph-row"><div className="stack g16">
          <p className="kicker">Error 404</p>
          <h1 className="display h2">This page doesn’t exist.</h1>
          <p className="lead">The link may be old. Start from the home page, or look for a job.</p>
          <div className="row g8"><Link to="/" className="btn btn-primary btn-lg">Go to home</Link><Link to="/jobs" className="btn btn-outline btn-lg">Find a job</Link></div>
        </div><PageArt shape="magnifier" /></div>
      </main>
    </>
  );
}

// A blog address opened straight from the server: its pre-rendered page stays on screen while the blog's code
// loads (no blank "Loading" screen, nothing moves; see lib/blog/prerendered.js). Other pages: the "Loading" line.
function Fallback() {
  const pre = prerendered(useLocation().pathname);
  if (pre) return <div className="blog-static" dangerouslySetInnerHTML={{ __html: pre.page }} />; // safe: the page's own pre-rendered HTML
  return <div className="row g12 muted" role="status" style={{ padding: '96px 24px', justifyContent: 'center' }}><Spinner /> Loading…</div>;
}

/** "Waking up the server": shown while any API request has been running for more than 3 s (the free plan sleeps
 * when idle and the first request takes up to a minute). */
function ServerWaking() {
  const [slow, setSlow] = useState(false);
  useEffect(() => onSlow(setSlow), []);
  if (!slow) return null;
  return <div role="status" className="small" data-testid="server-waking" style={{ position: 'fixed', left: 12, right: 12, bottom: 12, zIndex: 60, padding: '10px 14px', borderRadius: 12, background: 'var(--ink)', color: 'var(--onink)', textAlign: 'center' }}>Waking up the server — the first request after a quiet spell can take up to a minute. Please keep this page open.</div>;
}

/**
 * Catches anything a page throws while rendering, so the app never goes blank: an old build's missing file shows
 * "Nm7 was just updated" (and reloads once), anything else a short message with a Reload button. Clears itself
 * when the URL changes.
 */
class RouteBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null, key: props.resetKey }; }

  static getDerivedStateFromError(error) { return { error }; }

  static getDerivedStateFromProps(props, state) { return props.resetKey !== state.key ? { error: null, key: props.resetKey } : null; }

  componentDidCatch(error, info) {
    console.error('Page crashed:', error, info?.componentStack);
    if (isChunkError(error)) reloadOnce();
    else reportError(error, { componentStack: info?.componentStack });
  }

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;
    if (isChunkError(error)) return <StaleBuildPage reloading={false} />;
    return (
      <main className="container stack g12" role="alert" style={{ padding: '96px 24px', maxWidth: 520 }}>
        <h1 className="h3" style={{ margin: 0 }}>Something went wrong on this page.</h1>
        <p className="muted" style={{ margin: 0 }}>Your work is saved as you type. Reloading usually fixes it; if not, write to us from the contact page.</p>
        <div className="row g8">
          <button type="button" className="btn btn-ink" onClick={() => window.location.reload()}>Reload</button>
          <Link to="/" className="btn btn-outline">Go to home</Link>
        </div>
      </main>
    );
  }
}
function Pages({ children }) {
  const { pathname } = useLocation();
  return <RouteBoundary resetKey={pathname}>{children}</RouteBoundary>;
}

export default function App() {
  return (
    <>
      <a href="#main" className="skip-link" onClick={(e) => { if (focusMain()) e.preventDefault(); }}>Skip to content</a>
      <ScrollToTop />
      <RouteFocus />
      <CodeFromLink />
      <PreviewBar />
      <ViewBannerHost />
      <DownloadGateHost />
      <PrintCheckHost />
      <ServerWaking />
      <RouteBar />
      <Pages>
      <Suspense fallback={<Fallback />}>
      <Routes>
        <Route path="/" element={<NewHome />} />
        <Route path="/old-home" element={<OldHome />} />
        <Route path="/new-home" element={<ToNewHome />} />
        <Route path="/scan" element={<Scan />} />
        <Route path="/checkout" element={<Checkout />} />
        <Route path="/stop-alerts" element={<StopAlerts />} />
        <Route path="/reference" element={<Reference />} />
        <Route path="/hire/still-ready" element={<HireStillReady />} />
        <Route path="/auto-apply/confirm" element={<AutoApplyConfirm />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/auto-apply" element={<FeaturePage pageKey="autoApply" />} />
        <Route path="/chrome-helper" element={<FeaturePage pageKey="chromeHelper" />} />
        <Route path="/skill-checks" element={<FeaturePage pageKey="skillChecks" />} />
        <Route path="/hire/walkin/:token" element={<RequireAuth role="customer"><HireWalkin /></RequireAuth>} />
        <Route path="/orders/:id" element={<OrderRedirect />} />
        <Route path="/orders/:id/intake" element={C(<Intake />)} />
        <Route path="/orders/:id/refund" element={C(<Refund />)} />
        <Route path="/editor" element={<Editor />} />
        <Route path="/builder" element={<DashRedirect><Builder /></DashRedirect>} />
        <Route path="/templates" element={<Templates />} />
        <Route path="/ready-resumes" element={<ReadyList />} />
        <Route path="/ready-resumes/:id" element={<ReadyFlow />} />
        <Route path="/linkedin" element={<Navigate to="/me" replace />} />{/* LinkedIn services left (23 Dec 2026) */}
        <Route path="/jobs" element={<DashRedirect><JobsList /></DashRedirect>} />
        <Route path="/jobs/in/:city" element={<LandingPage />} />
        <Route path="/jobs/:slug" element={<JobOrLanding />} />
        <Route path="/salaries" element={<Salaries />} />
        <Route path="/salaries/:role" element={<Salaries />} />
        <Route path="/reports" element={<ReportsIndex />} />
        <Route path="/reports/fresher-hiring/:month" element={<FresherReport />} />
        <Route path="/verify/:token" element={<Verify />} />
        <Route path="/verified/:token" element={<VerifiedTag />} />
        <Route path="/playground/*" element={<Playground />} />
        <Route path="/for-companies" element={<CompanySignup />} />
        <Route path="/company" element={<CompanyHome />} />
        <Route path="/companies/:slug" element={<CompanyPublic />} />
        <Route path="/grievance" element={<Grievance />} />
        {/* The expert dashboard left (23 Dec 2026): Expert rewrite and Career Launch are not sold any more */}
        <Route path="/expert/*" element={<Navigate to="/me" replace />} />
        <Route path="/orders/:id/review" element={C(<DraftReview />)} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup/*" element={<Signup />} />
        <Route path="/welcome" element={<Welcome />} />
        <Route path="/start/*" element={<QuickStart />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/admin/login" element={<AdminLogin />} />
        <Route path="/admin/setup" element={<AdminSetup />} />
        <Route path="/admin/invite" element={<AdminInvite />} />
        <Route path="/terms" element={<Terms />} />
        <Route path="/privacy" element={<Privacy />} />
        <Route path="/refund-policy" element={<RefundPolicy />} />
        <Route path="/delivery-policy" element={<DeliveryPolicy />} />
        <Route path="/expert-terms" element={<Navigate to="/terms" replace />} />{/* Expert terms left (23 Dec 2026) */}
        <Route path="/company-terms" element={<CompanyTerms />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/blog" element={<BlogList />} />
        <Route path="/blog/page/:page" element={<BlogList />} />
        <Route path="/blog/category/:slug" element={<BlogList />} />
        <Route path="/blog/category/:slug/page/:page" element={<BlogList />} />
        <Route path="/blog/:slug" element={<BlogPost />} />
        <Route path="/admin" element={<RequireAuth role="admin"><ADMIN.Layout /></RequireAuth>}>
          <Route index element={<ADMIN.Dashboard />} />
          <Route path="daily-report" element={<ADMIN.DailyReport />} />
          <Route path="orders" element={<ADMIN.Orders />} />
          <Route path="experts" element={<Navigate to="/admin" replace />} />{/* the expert dashboard and Admin's Experts page left (23 Dec 2026) */}
          <Route path="refunds" element={<ADMIN.Refunds />} />
          <Route path="payments" element={<ADMIN.Payments />} />
          <Route path="users" element={<ADMIN.Users />} />
          <Route path="users/:id" element={<ADMIN.UserPage />} />
          <Route path="customers" element={<ADMIN.OldCustomers />} /> {/* PR U1: the old address of the Users list */}
          <Route path="quality" element={<Navigate to="/admin" replace />} />{/* Quality (scoring expert-delivered resumes) left (23 Dec 2026) */}
          <Route path="reports" element={<ADMIN.Reports />} />
          <Route path="settings" element={<ADMIN.Settings />} />
          <Route path="automation" element={<ADMIN.Automation />} />
          <Route path="team" element={<ADMIN.Team />} />
          <Route path="orgs" element={<ADMIN.Orgs />} />
          <Route path="shared-resumes" element={<ADMIN.Shared />} />
          <Route path="plans" element={<ADMIN.Plans />} />
          <Route path="billing-settings" element={<ADMIN.BillingSettings />} />
          <Route path="org-invoices" element={<ADMIN.OrgInvoices />} />
          <Route path="partners" element={<ADMIN.Partners />} />
          <Route path="whatsapp-payments" element={<Navigate to="/admin/payments?tab=old" replace />} />
          <Route path="codes" element={<ADMIN.Codes />} />
          <Route path="courses" element={<ADMIN.Courses />} />
          <Route path="college-groups" element={<ADMIN.CollegeGroups />} />
          <Route path="stories" element={<ADMIN.Stories />} />
          <Route path="jobs" element={<ADMIN.Jobs />} />
          <Route path="companies" element={<ADMIN.Companies />} />
          <Route path="auto-apply" element={<ADMIN.AutoApply />} />
          <Route path="integrations" element={<ADMIN.Integrations />} />
          <Route path="skill-tests" element={<ADMIN.SkillTests />} />
          <Route path="coding-tests" element={<ADMIN.CodingTests />} />
          <Route path="learn-paths" element={<ADMIN.LearnPaths />} />
          <Route path="programs" element={<Navigate to="/admin" replace />} />{/* Internships & projects left (23 Dec 2026) */}
          <Route path="joining-reports" element={<ADMIN.JoiningReports />} />
          <Route path="hiring-reports" element={<ADMIN.HiringReports />} />
          <Route path="code-runner" element={<ADMIN.CodeRunner />} />
          <Route path="seo" element={<ADMIN.Seo />} />
          <Route path="dashboard-menu" element={<ADMIN.DashboardMenu />} />
          <Route path="contests" element={<ADMIN.Contests />} />
          <Route path="practice-courses" element={<ADMIN.Lessons />} />
          <Route path="practice-courses/sql/videos" element={<AdminLessonVideos />} />
          <Route path="practice-courses/dsa/videos" element={<AdminLessonVideos course="dsa" />} />
          <Route path="practice-courses/py/videos" element={<AdminLessonVideos course="py" />} />
          <Route path="practice-courses/js/videos" element={<AdminLessonVideos course="js" />} />
          <Route path="practice-courses/pe/videos" element={<AdminLessonVideos course="pe" />} />
          <Route path="practice-courses/ge/videos" element={<AdminLessonVideos course="ge" />} />
          <Route path="practice-courses/ag/videos" element={<AdminLessonVideos course="ag" />} />
          <Route path="practice-courses/pm/videos" element={<AdminLessonVideos course="pm" />} />
          <Route path="practice-courses/da/videos" element={<AdminLessonVideos course="da" />} />
          <Route path="practice-courses/st/videos" element={<AdminLessonVideos course="st" />} />
          <Route path="practice-courses/pb/videos" element={<AdminLessonVideos course="pb" />} />
          <Route path="practice-courses/excel/videos" element={<AdminLessonVideos course="excel" />} />
          <Route path="practice-courses/aptitude/videos" element={<AdminLessonVideos course="aptitude" />} />
          <Route path="practice-courses/ml/videos" element={<AdminLessonVideos course="ml" />} />
          <Route path="practice-courses/dl/videos" element={<AdminLessonVideos course="dl" />} />
          <Route path="practice-courses/nl/videos" element={<AdminLessonVideos course="nl" />} />
          <Route path="practice-courses/mlops/videos" element={<AdminLessonVideos course="mlops" />} />
          <Route path="prep-packs" element={<ADMIN.PrepPacks />} />
          <Route path="role-programs" element={<AdminRolePrograms />} />
          <Route path="demo-college" element={<AdminDemoCollege />} />
          <Route path="demo-college/script" element={<AdminDemoScript />} />
        </Route>
        <Route path="/me/simple/*" element={<RequireAuth role="customer" keep><SimpleApp /></RequireAuth>} />
        {/* a mock test while it runs: the focused layout (no dashboard menu, top bar or links away); the report keeps MeLayout */}
        <Route element={C(<MeMockFocus />)}>
          <Route path="/me/practice/mock/attempt/:id" element={<MeMockAttempt />} />
        </Route>
        {/* PR T: a college test hall test runs on the same focused screen */}
        <Route element={C(<MeMockFocus />)}>
          <Route path="/me/test-hall/:id" element={<MeTestHallTake />} />
        </Route>
        {/* C2: the Aptitude Sprint runs on the same focused mock-test screen */}
        <Route element={C(<MeMockFocus />)}>
          <Route path="/me/practice/contests/:id/sprint" element={<MeContestSprint />} />
        </Route>
        <Route path="/me" element={C(<MeLayout />)}>
          <Route index element={<MeHome />} />
          <Route path="orders" element={<MeMoneyPage />} />
          <Route path="orders/:id" element={<OrderDetail />} />
          <Route path="messages" element={<MeMessages />} />
          <Route path="challenge/:code" element={<MeChallenge />} />
          <Route path="profile" element={<MeProfile />} />
          <Route path="certificates" element={<Moved to={MOVED['/me/certificates']} />} />
          <Route path="drive" element={<MeDrive />} />
          <Route path="alumni" element={<MeAlumni />} />
          <Route path="resumes" element={<MeResumes />} />
          <Route path="templates" element={<MeTemplates />} />
          <Route path="ats" element={<MeAts />} />
          <Route path="interview/:id" element={<MeInterview />} />
          <Route path="covers" element={<MeCovers />} />
          <Route path="jobs" element={<MeJobs />} />
          <Route path="find-jobs" element={<JobsList />} /> {/* PR G: the job search inside the dashboard (the same page as /jobs; lib/dashPaths.js) */}
          <Route path="find-jobs/:slug" element={<JobPage />} />
          <Route path="builder" element={<Builder />} /> {/* PR G: the resume builder inside the dashboard (the same page as /builder) */}
          <Route path="auto-apply/*" element={<AutoApply />} />
          <Route path="integrations" element={<MeIntegrations />} />
          <Route path="hire" element={<MeHire />} />
          <Route path="skill-checks" element={<MeSkillChecks />} />
          <Route path="skill-checks/:id" element={<MeSkillChecks />} />
          <Route path="interviews" element={<MeInterviews />} />
          <Route path="interviews/:id" element={<MeInterviews />} />
          <Route path="verification" element={<MeVerification />} />
          <Route path="roles" element={<Navigate to="/me/learn" replace />} />{/* dropped from the dashboard (23 Dec 2026): old links land on the nearest page */}
          <Route path="courses" element={<MeCourses />} />
          <Route path="role-programs" element={<MeRolePrograms />} />
          <Route path="role-programs/:id" element={<MeRoleProgram />} />
          {/* PR CM1: the SQL course in course mode (its own sidebar, one item per screen); the other courses as before */}
          {['courses/sql', 'courses/sql/exam', 'courses/sql/start/:item', 'courses/sql/topic/:chapter', 'courses/sql/grand/:chapter', 'courses/sql/quiz/:chapter', 'courses/sql/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse />} />)}
          {/* PLAN DSA-BEGINNER: the DSA course in the same course mode */}
          {['courses/dsa', 'courses/dsa/exam', 'courses/dsa/start/:item', 'courses/dsa/grand/:chapter', 'courses/dsa/quiz/:chapter', 'courses/dsa/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="dsa" />} />)}
          {['courses/py', 'courses/py/exam', 'courses/py/start/:item', 'courses/py/grand/:chapter', 'courses/py/quiz/:chapter', 'courses/py/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="py" />} />)}
          {['courses/js', 'courses/js/exam', 'courses/js/start/:item', 'courses/js/grand/:chapter', 'courses/js/quiz/:chapter', 'courses/js/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="js" />} />)}
          {['courses/pe', 'courses/pe/exam', 'courses/pe/start/:item', 'courses/pe/quiz/:chapter', 'courses/pe/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="pe" />} />)}
          {['courses/ge', 'courses/ge/exam', 'courses/ge/start/:item', 'courses/ge/quiz/:chapter', 'courses/ge/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="ge" />} />)}
          {['courses/ag', 'courses/ag/exam', 'courses/ag/start/:item', 'courses/ag/quiz/:chapter', 'courses/ag/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="ag" />} />)}
          {['courses/pm', 'courses/pm/exam', 'courses/pm/start/:item', 'courses/pm/quiz/:chapter', 'courses/pm/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="pm" />} />)}
          {['courses/da', 'courses/da/exam', 'courses/da/start/:item', 'courses/da/quiz/:chapter', 'courses/da/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="da" />} />)}
          {['courses/st', 'courses/st/exam', 'courses/st/start/:item', 'courses/st/quiz/:chapter', 'courses/st/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="st" />} />)}
          {['courses/pb', 'courses/pb/exam', 'courses/pb/start/:item', 'courses/pb/quiz/:chapter', 'courses/pb/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="pb" />} />)}
          {['courses/excel', 'courses/excel/exam', 'courses/excel/start/:item', 'courses/excel/quiz/:chapter', 'courses/excel/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="excel" />} />)}
          {['courses/ml', 'courses/ml/exam', 'courses/ml/start/:item', 'courses/ml/quiz/:chapter', 'courses/ml/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="ml" />} />)}
          {['courses/dl', 'courses/dl/exam', 'courses/dl/start/:item', 'courses/dl/quiz/:chapter', 'courses/dl/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="dl" />} />)}
          {['courses/nl', 'courses/nl/exam', 'courses/nl/start/:item', 'courses/nl/quiz/:chapter', 'courses/nl/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="nl" />} />)}
          {['courses/mlops', 'courses/mlops/exam', 'courses/mlops/start/:item', 'courses/mlops/quiz/:chapter', 'courses/mlops/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="mlops" />} />)}
          {/* PR APT-L: the Aptitude course in course mode (its old lesson addresses, /me/courses/aptitude/<id>, open there) */}
          {['courses/aptitude', 'courses/aptitude/exam', 'courses/aptitude/quiz/:chapter', 'courses/aptitude/:lesson'].map((p) => <Route key={p} path={p} element={<MeSqlCourse courseId="aptitude" />} />)}
          <Route path="courses/:course" element={<MeCourse />} />
          <Route path="courses/:course/exam" element={<MeCourseExam />} />
          <Route path="courses/:course/grand/:chapter" element={<MeGrand />} />
          <Route path="courses/:course/:lesson" element={<MeLesson />} />
          <Route path="courses/:course/topic/:chapter" element={<MeTopicIntro />} />
          <Route path="learn" element={<MeLearn />} />
          <Route path="learn/:slug" element={<MeRoadmap />} />
          <Route path="practice" element={<MePracticeHome />} />
          <Route path="practice/aptitude" element={<MeAptitude />} />
          <Route path="practice/aptitude/essay" element={<MeEssays />} />
          <Route path="practice/aptitude/essay/topic/:topicId" element={<MeEssayWrite />} />
          <Route path="practice/aptitude/essay/:id" element={<MeEssayView />} />
          <Route path="practice/aptitude/test" element={<MeAptitudeTest />} />
          <Route path="practice/aptitude/:topic" element={<MeAptitudeTopic />} />
          <Route path="practice/prompts" element={<MePromptPractice />} />
          <Route path="practice/prompts/:id" element={<MePromptPractice />} />
          <Route path="practice/daily" element={<MeDaily />} />
          <Route path="practice/leaderboard" element={<MeLeaderboard />} />
          <Route path="practice/college-contests" element={<MeCollegeContests />} />
          <Route path="practice/college-contests/:id" element={<MeCollegeContestRoom />} />
          <Route path="practice/contests/past" element={<MeContestRecord />} />
          <Route path="practice/contests" element={<MeContests />} />
          <Route path="practice/contests/:cid" element={<MeContest />} />
          <Route path="practice/contests/:cid/:pid" element={<MeContestProblem />} />
          <Route path="practice/tests" element={<MePractice />} />
          <Route path="practice/coding" element={<MeCoding />} />
          <Route path="practice/coding/:id" element={<MeCodingProblem />} />
          <Route path="practice/basics" element={<MeBasics />} />
          <Route path="practice/basics/checkpoint/:topic" element={<MeBasicsCheckpoint />} />
          <Route path="practice/basics/:id" element={<MeCodingProblem />} />
          <Route path="practice/contests/beginner" element={<MeBeginnerContest />} />
          <Route path="practice/contests/beginner/:pid" element={<MeBeginnerProblem />} />
          <Route path="practice/sql" element={<MeSql />} />
          <Route path="practice/sql/:id" element={<MeSqlProblem />} />
          <Route path="practice/api" element={<MeApiPractice />} />
          <Route path="practice/api/:id" element={<MeApiTask />} />
          <Route path="practice/excel" element={<MeExcel />} />
          <Route path="practice/excel/:id" element={<MeExcelTask />} />
          <Route path="practice/git" element={<MeGit />} />
          <Route path="practice/git/:id" element={<MeGitTask />} />
          <Route path="practice/prompt-challenges" element={<Moved to={MOVED['/me/practice/prompt-challenges']} />} />
          <Route path="practice/prompt-challenges/:role" element={<MePromptRole />} />
          <Route path="practice/prompt-challenges/:role/:id" element={<MePromptChallenge />} />
          <Route path="practice/mock" element={<Moved to={MOVED['/me/practice/mock']} />} />
          <Route path="practice/mock/report/:id" element={<MeMockReport />} />
          <Route path="prep" element={<MePrep />} />
          <Route path="prep/:id" element={<MePrepPack />} />
          <Route path="practice/contests/:id/sql" element={<MeContestSql />} />
          <Route path="playground/*" element={<Playground />} /> {/* the code playground inside the dashboard (pages/playground/pgBase.js) */}
          <Route path="offer-check" element={<MeOfferCheck />} />
          <Route path="feedback" element={<Navigate to="/me/interviews" replace />} />
          <Route path="programs" element={<Navigate to="/me/find-jobs?jobType=internship" replace />} />
          <Route path="guidance" element={<Navigate to="/me" replace />} />
          <Route path="progress" element={<MeProgress />} />
          <Route path="share" element={<MeShare />} />
          <Route path="groups" element={<MeGroups />} />
          <Route path="launch" element={<Navigate to="/me/orders" replace />} />
          <Route path="payments" element={<Moved to={MOVED['/me/payments']} />} />
          <Route path="upgrade" element={<Moved to={MOVED['/me/upgrade']} />} />
          <Route path="settings" element={<MeSettings />} />
          <Route path="help" element={<MeHelp />} />
        </Route>
        <Route path="/r/:slug" element={<ShareRoute />} />
        <Route path="/s/:code" element={<ShareCardPage />} />
        <Route path="/recruiter" element={<RecruiterHome />} />
        <Route path="/recruiter/drives" element={<RecruiterHome />} />
        <Route path="/recruiter/drive/:token" element={<CompanyDrive />} />
        <Route path="/recruiter/:token" element={<RecruiterPortal />} />
        <Route path="/join/:code" element={<Join />} />
        <Route path="/college-invite/:token" element={<CollegeInviteJoin />} />
        <Route path="/groups/stop" element={<StopReminders />} />
        <Route path="/org/invite/:token" element={<OrgInvite />} />
        <Route path="/org/transfer" element={C(<AcceptTransfer />)} />
        <Route path="/org/demo-login" element={<DemoLogin />} />
        <Route path="/demo-student" element={<DemoStudentLogin />} />
        <Route path="/demo/apply/:slug" element={<PracticeApply />} />
        <Route path="/pricing" element={<PricingPage />} />
        <Route path="/for-orgs" element={<ForOrgs />} />
        <Route path="/college/login" element={<CollegeLogin />} />
        <Route path="/college/signup" element={<CollegeSignup />} />
        <Route path="/status" element={<StatusPage />} />
        <Route path="/accessibility" element={<AccessibilityPage />} />
        <Route path="/partners" element={<Partners />} />
        <Route path="/partner" element={C(<PartnerHome />)} />
        <Route path="/org" element={C(<OrgHome />)} />
        <Route path="/org/:orgId" element={C(<PortalLayout />)}>
          <Route index element={<PortalIndex />} />
          <Route path="dashboard" element={<PortalPlacement />} />
          <Route path="students" element={<PortalGroups />} />
          <Route path="reports" element={<PortalReports />} />
          <Route path="prep-packs" element={<PortalPrepPacks />} />
          <Route path="resumes" element={<PortalResumes />} />
          <Route path="groups/:groupId" element={<PortalDashboard />} />
          <Route path="kiosks" element={<PortalKiosks />} />
          <Route path="branding" element={<PortalBranding />} />
          <Route path="recruiters" element={<PortalRecruiters />} />
          <Route path="billing" element={<PortalBilling />} />
          <Route path="team" element={<PortalTeam />} />
          <Route path="drives" element={<PortalDrives />} />
          <Route path="practice" element={<PortalPractice />} />
          <Route path="offers" element={<PortalOffers />} />
          <Route path="alumni" element={<PortalAlumni />} />
          <Route path="reviewers" element={<PortalReviewers />} />
          <Route path="student-practice" element={<PortalStudentPractice />} />
          <Route path="test-hall" element={<PortalTestHall />} />
          <Route path="invite-students" element={<PortalBulkInvite />} />
          <Route path="activity" element={<PortalActivity />} />
        </Route>
        <Route path="/org/:orgId/checkin-screen/:driveId/:slotId" element={C(<CheckinScreen />)} />
        <Route path="/checkin" element={C(<CheckinLink />)} />
        <Route path="/alumni/join/:token" element={C(<AlumniJoin />)} />
        <Route path="/review/:orgId" element={C(<ReviewPage />)} />
        <Route path="/college-group/:id" element={C(<CollegeGroupPage />)} />
        <Route path="/kiosk/:token" element={<KioskScreen />} />
        <Route path="/continue" element={<ContinueHere />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      </Suspense>
      </Pages>
    </>
  );
}
