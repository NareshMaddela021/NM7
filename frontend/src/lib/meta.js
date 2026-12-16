// Page <title> and meta description per route (issue: every page had the home page's title).
// Search titles: the searched words first, at most 60 characters with " · Nm7" (meta.test.js checks the public ones);
// blog articles' search titles are in src/lib/seo/titles.js.
import { useEffect } from 'react';
import { TAGLINE } from '../pages/newhome/tagline.js'; // the brand line, spelled "Blink-it for hiring"

const SITE = 'Nm7';
const DEFAULT_DESC = 'Free ATS resume scan in seconds. Fix it in our builder with ATS-safe templates, or get a verified expert rewrite.';

/** [path pattern, title, description] — first match wins. */
export const ROUTE_META = [
  [/^\/$/, 'Nm7 — Hire in 60 minutes. Get hired fast.', 'Companies hire any role in 60 minutes. Job seekers from freshers to 15+ years and college students get 360° support, and colleges run placements, all on Nm7.'],
  [/^\/old-home/, 'Previous home page', 'The previous Nm7 home page, kept to compare.'],
  // rounds G1/G2: the official pages about Nm7 (the same words as src/content/featurePages.js: a test checks)
  [/^\/about\/?$/, 'What is Nm7? The hiring and career platform for India', 'Nm7, Blink-it for hiring: India’s hiring and career platform by AsuraaX AI Private Limited, Bengaluru. Jobs with a match score, skill checks, fast hiring.'],
  [/^\/auto-apply\/?$/, 'Auto Apply 2.0: job applications you approve first', 'How Nm7 Auto Apply 2.0 works: it matches jobs to your resume, prepares each application and waits for your approval before sending. Nm7, Blink-it for hiring.'],
  [/^\/chrome-helper\/?$/, 'Nm7 Apply helper: fill job forms, you press Submit', 'The Nm7 Apply helper for Chrome fills a company’s job form from your apply kit. It never signs in, presses Submit or touches CAPTCHAs. Nm7, Blink-it for hiring.'],
  [/^\/skill-checks\/?$/, 'Skill checks: show companies what you can do', 'Nm7 skill checks are 10-minute tests on one skill. You decide who sees the result, no camera, and no one is rejected automatically. Nm7, Blink-it for hiring.'],
  [/^\/pricing/, 'Pricing — free to start', 'Free resume builder, ATS scan, downloads and job tools for job seekers. Plans for colleges and organizations. Nm7, Blink-it for hiring.'],
  [/^\/scan/, 'Your ATS scan report', 'See how applicant tracking systems read your resume and what to fix first.'],
  [/^\/templates/, 'Resume Templates: 19 Free, ATS-Safe Designs', 'Browse 19 ATS-safe resume templates for freshers, tech, govt and healthcare jobs. Preview each with your own details, then use it free in the Nm7 builder.'],
  [/^\/for-companies/, 'Post jobs on Nm7 — free for verified companies', `${TAGLINE}: hire interns, freshers and experienced people. Sign up your company in 5 steps. Verified companies post jobs free.`],
  [/^\/company(\/|$)/, 'Company account', 'Your company on Nm7.'],
  [/^\/companies\/./, 'Company', 'A company hiring on Nm7.'],
  [/^\/jobs\/?$/, 'Jobs in India: Freshers to 15+ Years, by Role and City', 'Find internships, fresher jobs and experienced roles (0 to 15+ years) in India by role, skill, company and city. Filter by salary and remote work. Free.'],
  [/^\/jobs\/./, 'Job', 'A job on the Nm7 job board.'],
  [/^\/reports\/?$/, 'Nm7 reports: fresher hiring in India, from our own job data', 'Monthly reports on fresher jobs posted on Nm7: top cities, roles, experience asked and salaries where stated, with the data to download.'],
  [/^\/reports\/fresher-hiring\/./, 'Fresher hiring report', 'A monthly report on fresher jobs posted on Nm7, from our own job data.'],
  [/^\/salaries(\/|$)/, 'Salary guide for freshers in India', 'Starting salaries by role, city and experience, from real jobs on Nm7 only.'],
  [/^\/linkedin/, 'LinkedIn profile check and headlines, free', 'Get a free score for your LinkedIn profile with a fix for each section, or create a new profile with 5 headline options and a step-by-step guide in English, Telugu and Hindi.'],
  [/^\/college\/login/, 'College sign in', 'Sign in to your college’s Nm7 placement dashboard.'],
  [/^\/college\/signup/, 'Start free for your college', 'Start your college’s free Nm7 placement dashboard in 4 steps.'],
  [/^\/for-orgs/, 'Nm7 for Organizations: Colleges, Institutes, Job Fairs', 'Collect consent-based, ATS-safe resumes from your students or candidates, approve, print and share them with recruiters. Free plan, Drive and Campus plans.'],
  [/^\/partners/, 'Nm7 Partner Programme: Earn by Referring Colleges', 'Refer colleges, training institutes and job fairs to Nm7 for Organizations and earn commission on their plans. Apply in a minute.'],
  [/^\/partner(\/|$)/, 'Your partner page', 'Your Nm7 partner code, link, referred organizations and commission.'],
  [/^\/builder/, 'Free Resume Builder: ATS-Safe, PDF and Word', 'Build an ATS-safe resume free with a live preview and 19 templates, then download it as PDF or Word. For freshers and experienced job seekers in India.'],
  [/^\/editor/, 'Resume editor', 'Edit your scanned resume in the builder.'],
  [/^\/checkout/, 'Checkout', 'Pay securely for your resume service.'],
  [/^\/login/, 'Sign in', 'Sign in to track orders, edit resumes and chat with your expert.'],
  [/^\/signup/, 'Create your free Nm7 account', 'One free account to find jobs, build your career, or work as an expert.'],
  [/^\/forgot-password/, 'Reset your password', 'Get a code by email to set a new password.'],
  [/^\/admin\/setup/, 'Admin setup', 'One-time owner setup.'],
  [/^\/admin\/login/, 'Admin sign in', 'Nm7 admin console.'],
  [/^\/admin\/orders/, 'Orders · Admin', 'Nm7 admin console.'],
  [/^\/admin\/experts/, 'Experts · Admin', 'Nm7 admin console.'],
  [/^\/admin\/refunds/, 'Refunds & disputes · Admin', 'Nm7 admin console.'],
  [/^\/admin\/payments/, 'Payments & invoices · Admin', 'Nm7 admin console.'],
  [/^\/admin\/customers/, 'Customers & support · Admin', 'Nm7 admin console.'],
  [/^\/admin\/quality/, 'Quality · Admin', 'Nm7 admin console.'],
  [/^\/admin\/reports/, 'Reports · Admin', 'Nm7 admin console.'],
  [/^\/admin\/settings/, 'Settings & prices · Admin', 'Nm7 admin console.'],
  [/^\/admin\/automation/, 'Automation · Admin', 'Nm7 admin console.'],
  [/^\/admin\/team/, 'Team and access · Admin', 'Nm7 admin console.'],
  [/^\/admin\/invite/, 'Admin invite', 'Set up your Nm7 admin sign-in.'],
  [/^\/admin\/orgs/, 'Organizations · Admin', 'Nm7 admin console.'],
  [/^\/admin\/shared-resumes/, 'Shared resumes · Admin', 'Nm7 admin console.'],
  [/^\/admin\/plans/, 'Organization plans · Admin', 'Nm7 admin console.'],
  [/^\/admin\/billing-settings/, 'Billing settings · Admin', 'Nm7 admin console.'],
  [/^\/admin\/org-invoices/, 'Organization invoices · Admin', 'Nm7 admin console.'],
  [/^\/admin\/partners/, 'Partners · Admin', 'Nm7 admin console.'],
  [/^\/admin\/?$/, 'Dashboard · Admin', 'Nm7 admin console.'],
  [/^\/admin/, 'Admin console', 'Nm7 admin console.'],
  [/^\/me\/simple/, 'Easy dashboard', 'Your next step in big, simple words.'],
  [/^\/me\/practice\/mock\/attempt\//, 'Mock test in progress · Practice', 'Your timed mock company test, section by section.'],
  [/^\/me\/practice\/mock\/report\//, 'Mock test report · Practice', 'Your mock company test score, weak topics and full review.'],
  [/^\/me\/practice\/mock\/?$/, 'Mock company tests · Practice', 'Full timed tests in the pattern companies use for campus hiring, free.'],
  [/^\/me\/orders/, 'Payments & orders', 'Your orders, payments, refunds, invoices and upgrades.'],
  [/^\/me\/resumes/, 'My resumes', 'All your resumes and their versions.'],
  [/^\/me\/profile/, 'Job Profile', 'Your master career record: fill it once, reuse it in every resume.'],
  [/^\/me\/jobs/, 'My applications', 'Track every job you apply to.'],
  [/^\/me\/covers/, 'Cover letters', 'Your cover letters.'],
  [/^\/me\/ats/, 'ATS & job match', 'Check your resume against a job post.'],
  [/^\/me\/share/, 'Share link', 'One link that always shows your latest resume.'],
  [/^\/me\/payments/, 'Payments & refunds', 'Your payments, refunds and GST invoices.'],
  [/^\/me\/settings/, 'Settings', 'Your account, notifications, password and privacy.'],
  [/^\/me\/messages/, 'Messages', 'Messages with your resume expert.'],
  [/^\/me\/launch/, 'Career Launch', 'Your Career Launch extras.'],
  [/^\/me\/upgrade/, 'Upgrade & add-ons', 'Upgrade your plan or add extras.'],
  [/^\/me\/help/, 'Help & referral', 'Questions, support and your referral link.'],
  [/^\/me/, 'My dashboard', 'Your resumes, orders and applications in one place.'],
  [/^\/expert(\/|$)/, 'Expert workspace', 'Nm7 expert workspace.'],
  [/^\/orders\/[^/]+\/intake/, 'Tell your expert about your goals', 'Four quick questions for your resume expert.'],
  [/^\/orders\/[^/]+\/refund/, 'Ask for a refund', 'Refund request for your order.'],
  [/^\/orders\/[^/]+\/review/, 'Review your draft', 'Review the draft from your resume expert.'],
  [/^\/r\//, 'Resume', 'A resume shared via Nm7.'],
  [/^\/org\/invite\//, 'Organization invite', 'Accept your invite to run resume drives on Nm7.'],
  [/^\/org(\/|$)/, 'My organization', 'Run your organization’s resume drive on Nm7.'],
  [/^\/s\/[^/]+\/?$/, 'Practice card', 'A practice streak shared from Nm7.'],
  [/^\/join\//, 'Join a group', 'Share your resume with your organization for printing and placement support.'],
  [/^\/groups\/stop/, 'Reminders stopped', 'Stop reminder emails from a group.'],
  [/^\/kiosk\//, 'Kiosk', 'Build and print your resume at this event.'],
  [/^\/continue/, 'Continue your resume', 'Keep working on the resume you started at an event kiosk.'],
  [/^\/terms/, 'Terms of service', 'The terms for using Nm7.'],
  [/^\/privacy/, 'Privacy policy', 'How Nm7 collects, uses and protects your data.'],
  [/^\/refund-policy/, 'Refund & cancellation policy', 'When and how Nm7 refunds orders.'],
  [/^\/delivery-policy/, 'Delivery policy', 'How and when Nm7 delivers your resume.'],
  [/^\/expert-terms/, 'Expert terms', 'Terms for resume experts working with Nm7.'],
  [/^\/company-terms/, 'Terms for companies and colleges', 'The terms for companies hiring on Nm7 and for colleges and organizations using it.'],
  [/^\/contact/, 'Contact us', 'Contact Nm7 by email for help with jobs, resumes, orders, refunds and company or college accounts. Support hours: Monday to Saturday, 10 am to 7 pm IST.'],
  [/^\/playground\/interview\/?$/, 'Mock coding interview · Code playground', 'Practise a timed coding interview: one problem, a timer, hints off, and a self-review report at the end.'],
  [/^\/playground\/round\//, 'Coding round · Code playground', 'A timed coding round on Nm7.'],
  [/^\/playground\/s\//, 'Shared code · Code playground', 'Code shared from the Nm7 code playground. Open it, run it and make your own copy.'],
  [/^\/playground(\/|$)/, 'Code playground: run Python, JavaScript and SQL free', 'Run Python (pandas, NumPy, Matplotlib), JavaScript, SQL and HTML free online, nothing to install. Share a read-only link. Nm7, Blink-it for hiring.'], // also the official page about the playground (src/content/featurePages.js: a test checks)
  // public pages that had no entry, so their first HTML had the home page's title and canonical
  [/^\/ready-resumes\/[^/]+\/?$/, 'Ready fresher resume', 'A ready, ATS-safe fresher resume: add your details in 4 steps and download it as PDF or Word, free on Nm7.'], // the page sets the course's own title (pages/ready/ReadyResumes.jsx readyMeta)
  [/^\/ready-resumes\/?$/, 'Ready Resumes for Freshers: Pick Your Course, Free', 'Pick your course, add your details and get a ready, ATS-safe fresher resume in 2 minutes. Free on Nm7, for B.Tech, degree, diploma and school leavers.'],
  [/^\/accessibility\/?$/, 'Accessibility', 'How Nm7 works for everyone: the standard we aim for, what we test and how to report a problem.'],
  [/^\/grievance\/?$/, 'Your data when you apply, and complaints', 'What a company sees when you apply on Nm7, for how long, your rights and how to complain.'],
  [/^\/status\/?$/, 'Status', 'Is Nm7 working right now? Website, API and email.'],
  [/^\/blog(\/|$)/, 'Resume & job-search blog', 'Practical resume, ATS and interview advice for India from the Nm7 team.'],
];

// whole path segments only: /expert-terms is a public page, /expert/orders is not
const PRIVATE = /^\/(new-home|old-home|me|admin|expert|orders|checkout|login|signup|forgot-password|r|s|org|join|groups|kiosk|continue|partner|company|playground\/s|playground\/round)(\/|$)/; // shared playground code and a person's coding rounds are their own

function setMeta(name, content) {
  let el = document.head.querySelector(`meta[name="${name}"]`);
  if (!el) { el = document.createElement('meta'); el.setAttribute('name', name); document.head.appendChild(el); }
  el.setAttribute('content', content);
}

/** The robots tag: "index, follow", "noindex, follow" (a page that is only hidden for now) or "noindex, nofollow". */
export const robotsFor = ({ noindex = false, follow = false }) => (noindex ? `noindex, ${follow ? 'follow' : 'nofollow'}` : 'index, follow');

export function applyMeta({ title, description = DEFAULT_DESC, noindex = false, follow = false, path = '/' }) {
  document.title = path === '/' ? title : `${title} · ${SITE}`; // the home title already starts with the name
  setMeta('description', description);
  setMeta('robots', robotsFor({ noindex, follow }));
  const canonical = document.head.querySelector('link[rel="canonical"]');
  if (canonical) canonical.setAttribute('href', canonicalUrl(path));
}

/** One address per page (duplicate-canonical fix): https://nm7.si, no trailing slash (vercel.json trailingSlash: false
 * redirects /jobs/ to /jobs), no query string or #part. */
export const canonicalUrl = (path = '/') => `https://nm7.si${String(path).split(/[?#]/)[0].replace(/\/+$/, '') || '/'}`;

/** The title and description for a path (unknown paths: "Page not found", not indexed). */
// pages that start as "noindex, follow" until they know better (the salary guide, while it is hidden: round D1)
const HIDDEN_UNTIL_READY = /^\/(salaries|reports)(\/|$)/;
// public pages that are never for search ("noindex, follow"): the live status page is an ops page, not content
const NOT_FOR_SEARCH = /^\/status\/?$/;

export function metaFor(path) {
  const m = ROUTE_META.find(([re]) => re.test(path));
  if (m && (HIDDEN_UNTIL_READY.test(path) || NOT_FOR_SEARCH.test(path))) return { title: m[1], description: m[2], noindex: true, follow: true, path };
  return m ? { title: m[1], description: m[2], noindex: PRIVATE.test(path), path } : { title: 'Page not found', description: 'This page doesn’t exist.', noindex: true, path };
}

// A page that knows better than the route table (the 404 page, a page in a special state) sets its own meta;
// it wins over the route table for as long as that page is shown, whichever effect runs last.
let override = null;
/** The meta for a path: a page's own override when it is showing, else the route table. */
export const currentMeta = (path) => (override && override.path === path ? override.meta : metaFor(path));
export function usePageMeta(meta) {
  useEffect(() => {
    const path = window.location.pathname;
    const mine = { path, meta: { ...meta, path } };
    override = mine;
    applyMeta(mine.meta);
    return () => { if (override === mine) { override = null; applyMeta(metaFor(window.location.pathname)); } };
  }, [meta.title, meta.description, meta.noindex, meta.follow, meta.path]); // eslint-disable-line react-hooks/exhaustive-deps
}
