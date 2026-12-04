// The official pages about Nm7 itself (rounds G1 and G2): /about ("What is Nm7?") and the feature pages
// /auto-apply, /chrome-helper, /skill-checks, /playground and /pricing. ONE content source for:
//   - the pages in the app (pages/features/FeaturePage.jsx, About.jsx, and the sections added to /pricing and /playground),
//   - the pre-rendered HTML robots read first (scripts/prerender-features.mjs),
//   - /llms-full.txt and /pricing.md, made from this at build time (lib/featurePages.js), so they never drift.
// Plain data with no React or browser imports. Write for people: short, plain English, every number either live
// (from GET /api/public/about or /api/public/prices) or dated. A feature with a launch switch is described only as
// open when the live switch says so (`live` below: a key of /api/public/about's `live`).
import { LEGAL } from '../lib/legal.js';
import { LANGUAGES } from '../lib/playground/templates.js';
import { TAGLINE } from '../pages/newhome/content.js';

/** Naresh's brand line, spelled with the hyphen ("Blink-it for hiring"), from the one place it is kept. */
export { TAGLINE };
export const BRAND_LINE = `Nm7 · ${TAGLINE}`;

/** "Last updated" on every page here: change it with the words. */
export const UPDATED = '1 December 2026';
export const UPDATED_ISO = '2026-12-01';
export const ORIGIN = 'https://nm7.si';

/** The company facts (the legal pages' wording, src/lib/legal.js; P4's Organization JSON-LD uses the same source). */
export const COMPANY = {
  brand: LEGAL.brand,
  site: LEGAL.site,
  legalName: LEGAL.company,
  recognition: 'DPIIT-recognised startup',
  city: 'Bengaluru, Karnataka, India',
  address: LEGAL.address,
  email: LEGAL.email,
  grievance: LEGAL.grievance,
  hours: LEGAL.hours,
};
export const COMPANY_SENTENCE = `${COMPANY.brand} is a brand of ${COMPANY.legalName}, a ${COMPANY.recognition} based in ${COMPANY.city}.`;

/** The safety facts every page states (the product rules in the shared brief). */
export const SAFETY = [
  'Approve before apply is the default. Auto Apply waits for your approval before anything is sent, unless you choose a different mode yourself.',
  'Nm7 never signs in to other websites for you and never presses Submit on a company’s form. You press Submit yourself.',
  'Nm7 never solves CAPTCHAs or “I’m not a robot” checks, and never enters an OTP or ticks a consent box for you.',
  'Your data is handled under India’s Digital Personal Data Protection Act (DPDP): you agree to each use, can withdraw that consent, and can download or delete your data from Settings.',
];

/** Features that are open to everyone without a launch switch. Everything else needs `live[key] === true`. */
export const ALWAYS_ON = new Set(['jobBoard', 'resumeBuilder', 'skillChecks', 'playground', 'collegeDrives']);

/** Every feature, in the order /about lists them. `href`: where to read more (public pages only). */
export const FEATURES = [
  { key: 'jobBoard', name: 'Job board with a match score', href: '/jobs', text: 'Internships, fresher jobs and experienced roles in India, by role, skill, company and city. Each job shows how well your resume fits it.' },
  { key: 'resumeBuilder', name: 'Resume builder and ATS scan', href: '/builder', text: 'Build an ATS-safe resume free from an old file, photos or simple questions, and scan it to see what to fix.' },
  { key: 'autoApplyV2', name: 'Auto Apply 2.0, with approve before apply', href: '/auto-apply', text: 'Nm7 matches jobs to your resume and prepares each application. Nothing is sent until you approve it (the default).' },
  { key: 'applyKits', name: 'Apply kits', href: '/auto-apply#apply-kits', text: 'For a job on a company’s own website: a tailored resume PDF, a cover note and ready answers, so you can apply in minutes.' },
  { key: 'chromeHelper', name: 'Nm7 Apply helper for Chrome', href: '/chrome-helper', text: 'Fills a company’s application form from your apply kit when you tap Fill. You check it and press Submit yourself.' },
  { key: 'skillChecks', name: 'Skill checks', href: '/skill-checks', text: 'Ten-minute tests on one skill. You decide whether companies see your result.' },
  { key: 'verifiedBadge', name: 'The Verified badge', href: '/skill-checks#verified', text: 'Pass a skill check and its practical task to show a Verified badge on your profile.' },
  { key: 'interviewPrep', name: 'Interview prep', href: '', text: 'Practise common interview questions out loud and get feedback on each answer.' },
  { key: 'playground', name: 'Code playground', href: '/playground', text: 'Write and run code in your browser, then save it or share a read-only link.' },
  { key: 'hireNow', name: 'Hire now, for companies', href: '/for-companies', text: 'Hire in 60 minutes: an instant shortlist of checked candidates who are ready to join, and invites they answer quickly.' },
  { key: 'collegeDrives', name: 'College drives', href: '/for-orgs', text: 'Colleges, job fairs and NGOs run resume and placement drives: one join link, approvals, printing and recruiter links.' },
];

/** Is this feature open to everyone? live = /api/public/about's `live` (null when it could not be read). */
export const isLive = (key, live) => ALWAYS_ON.has(key) || Boolean(live && live[key] === true);
export const liveFeatures = (live) => FEATURES.filter((f) => isLive(f.key, live));

const playgroundLanguages = () => {
  const names = LANGUAGES.map((l) => l.label);
  return names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : names.join('');
};

/**
 * The pages. Each: path, h1, metaTitle (without " · Nm7"), description (the meta description), answer (the 40-60 word
 * direct answer, first on the page), steps ("How it works", numbered), facts (page-specific, after the shared SAFETY),
 * faq ([question, answer], shown on the page and as FAQPage JSON-LD), live (the launch switch, or null).
 * A fact or FAQ entry may carry { live: key } and is then shown only while that feature is open.
 */
export const PAGES = {
  about: {
    path: '/about',
    h1: 'What is Nm7?',
    metaTitle: 'What is Nm7? The hiring and career platform for India',
    description: `Nm7, ${TAGLINE}: India’s hiring and career platform by AsuraaX AI Private Limited, Bengaluru. Jobs with a match score, skill checks, fast hiring.`,
    live: null,
    answer: 'Nm7 (nm7.si) is a hiring and career platform for India, run by AsuraaX AI Private Limited in Bengaluru. Job seekers at every experience level get a free job board with a match score, resume tools, skill checks and interview practice. Companies hire with Hire in 60 minutes, and colleges run placement drives on Nm7.',
    steps: [
      'Make a free account and build or upload your resume.',
      'Search the job board. Every job shows how well your resume fits it.',
      'Apply yourself, or let Auto Apply prepare applications that wait for your approval.',
      'Prepare with skill checks and interview practice, and choose what companies may see.',
      'Companies shortlist ready-to-join candidates with Hire in 60 minutes, and a person makes every hiring decision.',
    ],
    facts: [],
    faq: [
      ['Is Nm7 free?', 'Yes, to start. Building a resume, the ATS scan, the job board and applying for jobs are free. Expert rewrites and some extras are paid once, with a GST invoice. See nm7.si/pricing.'],
      ['Who runs Nm7?', `${COMPANY_SENTENCE} The founder and CEO is ${COMPANY.grievance.name}.`],
      ['Does Nm7 apply to jobs without asking me?', 'Not by default. Approve before apply is the default: Auto Apply prepares each application and waits for your approval. Nm7 never signs in to other websites and never presses Submit on a company’s form.'],
      ['Is Nm7 only for freshers?', 'No. The job board has internships, fresher jobs and experienced roles. The experience range on this page is read from the open jobs right now.'],
      ['How does Nm7 handle my data?', 'Under India’s DPDP Act: you agree to each use of your data, can withdraw that consent, and can download or delete your data from Settings.'],
    ],
  },
  autoApply: {
    path: '/auto-apply',
    h1: 'Auto Apply 2.0',
    metaTitle: 'Auto Apply 2.0: job applications you approve first',
    description: `How Nm7 Auto Apply 2.0 works: it matches jobs to your resume, prepares each application and waits for your approval before sending. Nm7, ${TAGLINE}.`,
    live: 'autoApplyV2',
    answer: 'Auto Apply 2.0 is Nm7’s job application assistant for India. It matches open jobs to your resume, prepares a tailored resume copy, a short cover note and ready answers for each one, and waits for your approval before anything is sent. Approve each is the default, and it never adds skills you do not have.',
    steps: [
      'Turn it on in your dashboard: choose roles, cities, experience, minimum salary, job types and a daily limit, and give your consent.',
      'Nm7 gives each new job a match score from 0 to 100 against your resume. Strong matches are ready to apply; near matches show as suggested.',
      'For each job it prepares one version of your resume (only reordered and reworded), a cover note of a few lines and answers to common questions. A truth check blocks anything that is not on your resume.',
      'Each morning you see the list and approve or skip each job. That is the default mode; a weekly list or full auto only if you choose it.',
      'Follow every application in one tracker: waiting for you, applied, viewed, replied, interview and offer.',
    ],
    facts: [
      { text: 'Apply kits: for a job on a company’s own website, Nm7 makes an apply kit with your tailored resume PDF, a cover note and ready answers. You apply on that website yourself, or with the Nm7 Apply helper for Chrome.', id: 'apply-kits' },
      { text: 'Fair matching: the match never reads your name, photo, gender, religion, caste, age or date of birth.' },
      { text: 'Nm7 does not apply on other job boards, and limits how often it applies to the same company.' },
      { text: 'When a company asks a question Nm7 cannot answer, the job waits for you. Your answer is saved, so you are not asked again.' },
    ],
    faq: [
      ['Does Auto Apply send applications without asking me?', 'Not by default. Approve each is the default: nothing is sent until you approve it. You can choose a weekly list or full auto yourself, and change back at any time.'],
      ['Will Auto Apply add skills I do not have?', 'No. Each version only reorders and rewords your own resume. A truth check blocks any new skill, degree, company, job title or number, and the plain version of your resume is used instead.'],
      ['What is an apply kit?', 'A ready set for one job on a company’s own website: your tailored resume PDF, a short cover note and answers to common questions. You apply on the website yourself, or the Nm7 Apply helper fills the form for you to check.'],
      ['How do I stop Auto Apply?', 'Pause it at any time, or stop it. Stopping withdraws your consent and withdraws every application that has not been sent yet.'],
      ['Does Nm7 sign in to job sites for me?', 'No. Nm7 never asks for or keeps passwords for other websites, never creates accounts for you, never solves CAPTCHAs and never presses Submit on a company’s form.'],
      ['Is Auto Apply 2.0 free?', `As of ${UPDATED}, yes. Nm7 will say on this page and in the app before any price applies.`],
    ],
  },
  chromeHelper: {
    path: '/chrome-helper',
    h1: 'Nm7 Apply helper for Chrome',
    metaTitle: 'Nm7 Apply helper: fill job forms, you press Submit',
    description: `The Nm7 Apply helper for Chrome fills a company’s job form from your apply kit. It never signs in, presses Submit or touches CAPTCHAs. Nm7, ${TAGLINE}.`,
    live: 'chromeHelper',
    answer: 'The Nm7 Apply helper is a free Chrome extension that fills a company’s job application form from your Nm7 apply kit, one step at a time. It fills a page only when you tap Fill. It never presses Submit or Next, never signs in anywhere, and leaves CAPTCHAs and personal questions to you.',
    steps: [
      'Install the Nm7 Apply helper from the Chrome Web Store.',
      'On nm7.si, open Jobs ready, make a pairing code, paste it into the helper and tap Connect.',
      'Open the company’s application form and tap Fill this page.',
      'Check the colours: green is filled, yellow needs a check, red is left for you. Press Next yourself, then tap Fill this step.',
      'Press Submit yourself, then tap Mark as applied on Nm7 so your tracker moves the job to Applied.',
    ],
    facts: [
      { text: 'It works only on the page you are on, when you tap Fill. It never reads your other tabs or your browsing history.' },
      { text: 'It keeps only a sign-in token and small settings on your device, and talks only to Nm7: no analytics, no ads, no code from the internet.' },
      { text: 'Smart answers: for a question your kit does not answer, Nm7 drafts one from your own profile, never for personal questions. You use, edit or discard each draft.' },
      { text: 'It does nothing on job boards, and Undo puts the page back as it was.' },
    ],
    faq: [
      ['Does the Nm7 Apply helper submit applications for me?', 'No. It never presses Submit, Next or any other button. You check every field and press Submit yourself.'],
      ['Does it need my passwords?', 'No. It never signs in, never creates accounts and never asks for passwords for other websites. It keeps only an Nm7 sign-in token on your device.'],
      ['Can it fill CAPTCHAs or personal questions?', 'No. It never touches “I’m not a robot” checks, and it leaves personal questions such as gender or date of birth for you.'],
      ['What data does it send?', 'Only counts, such as how many fields it filled. “Help improve the helper” is off unless you turn it on, and even then it sends only the labels of fields it could not fill, never what you typed.'],
      ['Which forms does it work on?', 'The application forms of the common hiring systems companies use in India, including forms with several steps. It does nothing on job boards.'],
    ],
  },
  skillChecks: {
    path: '/skill-checks',
    h1: 'Skill checks',
    metaTitle: 'Skill checks: show companies what you can do',
    description: `Nm7 skill checks are 10-minute tests on one skill. You decide who sees the result, no camera, and no one is rejected automatically. Nm7, ${TAGLINE}.`,
    live: 'skillChecks',
    answer: 'Skill checks on Nm7 are short online tests that show companies what you can do. A check takes about 10 minutes, with 10 questions on one skill. You are told up front what is watched, there is no camera, you decide whether companies see your result, and no one is rejected automatically by a check.',
    steps: [
      'Open Skill checks in your Nm7 dashboard and pick a skill.',
      'Read what is watched (leaving the page, copy and paste, answer timing), then start. The timer starts.',
      'Answer the questions. Your score shows as soon as you finish.',
      'Choose whether companies may see your result. Sharing is off until you turn it on.',
      'Pass, then finish the practical task, to earn the Verified badge.',
    ],
    stepLive: [null, null, null, null, 'verifiedBadge'],
    facts: [
      { text: 'No camera. The microphone is used only in voice tasks, and your browser turns speech into text, so no audio reaches Nm7.' },
      { text: 'A result that looks unusual goes to a person to review. A check never rejects anyone automatically.' },
      { text: 'Companies never see the monitoring signals, only your score and badge, and only when you share them.', live: 'verifiedBadge' },
      { text: 'The Verified badge: pass a check and its practical task, and the badge shows on your profile for companies.', live: 'verifiedBadge', id: 'verified' },
    ],
    faq: [
      ['How long does a skill check take?', 'About 10 minutes for 10 questions on one skill. Answers sent after the time are not counted.'],
      ['Do companies see my result?', 'Only if you turn sharing on. It is off by default, and you can change it later.'],
      ['Is my camera used?', 'No. Nm7 never uses the camera in a skill check. The page notes things like leaving the tab, and tells you this before you start.'],
      ['Can I fail because the page thinks I cheated?', 'No. An unusual result goes to a person to review. A check never rejects anyone automatically.'],
      ['Can I take a check again?', 'Yes, after a waiting period. The page shows when you can try again.'],
      ['What is the Verified badge?', 'A badge you earn by passing a skill check and its practical task. Companies see it on your profile.', { live: 'verifiedBadge' }],
    ],
  },
  playground: {
    path: '/playground',
    h1: 'Code playground',
    metaTitle: 'Code playground — run Python, JavaScript, SQL and web code free in your browser',
    description: `Run Python (pandas, NumPy, Matplotlib), JavaScript, SQL and HTML free in your browser, nothing to install. Share a read-only link. Nm7, ${TAGLINE}.`,
    live: 'playground',
    get answer() {
      return `The Nm7 code playground is a free online code editor that runs code in your browser: ${playgroundLanguages()}. No account is needed to run code; sign in to save, keep versions and share a read-only link. Each run gets a fresh, throwaway sandbox.`;
    },
    steps: [
      'Open nm7.si/playground and pick a language.',
      'Write your code. Programs that read input take it from the Input box.',
      'Press Run and see the output, the console and any errors.',
      'Sign in and agree to save your code. It then saves as you type and keeps versions.',
      'Share a read-only link. Others can open it and make their own copy.',
    ],
    facts: [
      { text: 'Code runs in a locked-down sandbox in your browser, and each run gets a fresh one.' },
      { text: 'Saved code is kept only with your consent, and you can delete it at any time.' },
      { text: 'C, C++, Java and Go run on Nm7’s own code runner, never on the servers that hold your account.', live: 'codeRunner' },
    ],
    faq: [
      ['Is the Nm7 code playground free?', 'Yes. Running code is free and needs no account. A free account lets you save, keep versions and share.'],
      ['Which languages can I run?', `${playgroundLanguages()}, in your browser.`],
      ['Is my code private?', 'Code you do not save stays in your browser. Saved code is kept only with your consent and is seen only by you, unless you share a read-only link.'],
      ['Can I share my code?', 'Yes. Signed in, you can share a read-only link. Anyone with the link can view it and make their own copy.'],
    ],
  },
  pricing: {
    path: '/pricing',
    h1: 'Pricing',
    metaTitle: 'Pricing — free to start',
    description: `Free resume builder, ATS scan, downloads and job tools for job seekers. Plans for colleges and organizations. Nm7, ${TAGLINE}.`,
    live: null,
    answer: 'Nm7 is free to start. Building a resume, the ATS scan, the job board and applying for jobs are free. You pay once, only for extras you choose: an expert rewrite, the Tailor, Interview or LinkedIn packs, or the annual student pass. Every payment gets a GST invoice. Colleges and organizations have their own plans.',
    steps: [
      'Start free: make an account, build your resume, run the ATS scan and apply for jobs.',
      'Pick an extra only if you need it. The price is shown before you pay, and each price is a one-time payment.',
      'Pay once through Razorpay and get a GST invoice.',
      'If we do not deliver the service you paid for, you get a full refund, as the refund policy says.',
    ],
    facts: [
      { text: 'Prices on this page and in /pricing.md are read from the live site, not typed in by hand.' },
    ],
    faq: [
      ['Is Nm7 free?', 'Yes, to start. The resume builder, the ATS scan, the job board and applying for jobs are free. Extras are one-time payments.'],
      ['Is there a monthly subscription?', 'No. Job seekers pay once for what they choose. The annual student pass covers 12 months of downloads and packs for one price.'],
      ['Do I get a GST invoice?', 'Yes. Every payment gets a GST invoice, and you can download it from your dashboard.'],
      ['Do colleges and organizations pay?', 'There is a free plan for one group, and paid plans for bigger resume and placement drives. See the plans on this page.'],
      ['Is Auto Apply 2.0 paid?', `As of ${UPDATED}, Auto Apply 2.0 is free.`],
    ],
  },
};

/** /pricing while Admin > Settings > Pricing visible is off (the default for now): nothing is sold, the paid features
 * are free with a daily AI limit, Expert rewrite and Career Launch are paused and colleges talk to us. */
export const PRICING_FREE = {
  ...PAGES.pricing,
  metaTitle: 'Pricing — free for now',
  description: `Everything for job seekers is free for now: resume builder, ATS score, PDF and Word downloads, templates, cover letters and job packs. Colleges, talk to us. Nm7, ${TAGLINE}.`,
  answer: 'Everything for job seekers on Nm7 is free for now. Build your resume with every template, check the live ATS score, download PDF or Word, fix lines with AI, write cover letters, share a link, and use the Tailor, Interview and LinkedIn packs. AI help has a fair daily limit per person. Colleges and organizations can talk to us.',
  steps: [
    'Make a free account and build your resume with any template.',
    'Check the live ATS score, fix lines with AI and download it as PDF or Word.',
    'Tailor it for a job, write a cover letter and practise the interview. AI help has a fair daily limit per person.',
    'Colleges and organizations: use the Free plan, or talk to us about bigger drives.',
  ],
  facts: [
    { text: 'Nothing is for sale right now. If prices come back, they are shown before anyone pays.' },
  ],
  faq: [
    ['Is Nm7 free?', 'Yes. Everything for job seekers is free for now, including downloads, every template and the Tailor, Interview and LinkedIn packs.'],
    ['Is there a limit?', 'AI features have a fair daily limit per person, so they can stay free for everyone. The limit resets every day.'],
    ['Can I get an expert to rewrite my resume?', 'Expert rewrites and Career Launch are paused for now. You can fix your resume yourself with the free AI tools.'],
    ['Do colleges and organizations pay?', 'There is a free plan for one group. For bigger resume and placement drives, talk to us.'],
    ['Is Auto Apply 2.0 paid?', `As of ${UPDATED}, Auto Apply 2.0 is free.`],
  ],
};
/** The /pricing page to show: the free-for-now one when prices are hidden (visible: false from /api/public/prices).
 * Not known (the prices could not be read at build time): the usual page, which then points to the live prices. */
export const pricingPageFor = (visible) => (visible === false ? PRICING_FREE : PAGES.pricing);
/** Any page, with /pricing swapped for the right version. */
export const withPricing = (page, visible) => (page.path === '/pricing' ? pricingPageFor(visible) : page);

/** Page keys in the order /llms-full.txt lists them. */
export const PAGE_ORDER = ['about', 'autoApply', 'chromeHelper', 'skillChecks', 'playground', 'pricing'];
export const pageByPath = (path) => Object.values(PAGES).find((p) => p.path === path) || null;

/** Shown items: drop the ones whose feature is not open (an item's `live`, or a FAQ entry's third element). */
export const shownFacts = (page, live) => page.facts.filter((f) => !f.live || isLive(f.live, live));
export const shownFaq = (page, live) => page.faq.filter(([, , o]) => !o?.live || isLive(o.live, live)).map(([q, a]) => [q, a]);
export const shownSteps = (page, live) => page.steps.filter((_, i) => !page.stepLive?.[i] || isLive(page.stepLive[i], live));

/** The note on a page whose feature has a launch switch that is OFF (null: open, or not known). */
export function statusNote(page, live) {
  if (!page.live || ALWAYS_ON.has(page.live) || !live || live[page.live] === true) return null;
  return `Not open to everyone yet: ${page.h1} is being tested with a small group. This page explains how it works; it opens on Nm7 when testing is done.`;
}

/** Word count, the way the answer-length check counts (40-60 words). */
export const wordCount = (s) => String(s).trim().split(/\s+/).filter(Boolean).length;
