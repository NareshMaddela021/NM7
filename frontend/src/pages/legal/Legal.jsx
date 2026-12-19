// Legal pages: Terms, Privacy, Refunds & cancellation, Delivery, Expert terms, Terms for companies and colleges, Contact.
// Plain wording; a lawyer may still review it. Business details come from src/lib/legal.js; a sentence whose detail
// is still empty is left out. Lines starting "?? " are business decisions to confirm (tagged in the preview only).
import { PageArt } from '../../components/PageHero';
import { useEffect } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import JobRemovalForm from './JobRemovalForm';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { LEGAL as L, LEGAL_UPDATED, join, missingLegal } from '../../lib/legal';
import { LIVE } from '../../services/http';
import { PLANS, ADDONS, PROMISES, FEES, inr, pricesShown } from '../../lib/pricing';
import { showPhone } from '../../lib/phone';

const PREVIEW = !LIVE && import.meta.env.VITE_PREVIEW === '1';
/** A line of text. "?? " at the start = a decision to confirm (tagged in the preview build only). */
function T({ s }) {
  const confirm = s.startsWith('?? ');
  return <>{confirm && PREVIEW && <span className="badge b-warning" style={{ marginRight: 6, fontSize: 11 }}>To confirm</span>}{confirm ? s.slice(3) : s}</>;
}

/** Round W: the page is full width; on a wide screen "On this page" stays in view in a left column and the text keeps a
 *  readable line (about 72 characters); on a phone the list sits above the text.
 *  A section is [heading, body] or [heading, body, id]: the id is the anchor (nm7.si/privacy#extension); else s1, s2, …
 *  The page is lazy, so it scrolls to the address's #anchor itself once it is drawn. */
function Page({ title, intro, sections, updated = L.updated }) {
  const { hash } = useLocation();
  useEffect(() => {
    if (hash) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView();
  }, [hash]);
  const shown = sections.filter(([, body]) => body.length).map(([h, body, id], i) => [h, body, id || `s${i + 1}`]);
  return (
    <>
      <Header />
      <main id="main" className="app-wide stack g20 legal legal-page">
        <div className="ph-row"><div className="stack g8">
          <span className="kicker">Last updated · {updated}</span>
          <h1 className="display" style={{ fontSize: 36 }}>{title}</h1>
          {intro && <p className="lead" style={{ fontSize: 17, margin: 0 }}><T s={intro} /></p>}
          {PREVIEW && <div className="well small" style={{ borderLeft: '3px solid var(--warning)' }}><strong>Draft for review.</strong> Have a lawyer check this page before going live. Still empty in src/lib/legal.js (those lines are hidden): {missingLegal().join(', ') || 'nothing'}.</div>}
        </div><PageArt shape="resume" /></div>
        <div className="legal-body">
        <nav aria-label="On this page" className="card stack g4 small legal-toc" style={{ padding: 16 }}>
          <strong className="xs muted">ON THIS PAGE</strong>
          {shown.map(([h, , id], i) => <a key={h} href={`#${id}`} onClick={(e) => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' }); }}>{i + 1}. {h}</a>)}
        </nav>
        <div className="stack g20 legal-text">
        {shown.map(([h, body, id], i) => (
          <section key={h} id={id} className="stack g8" style={{ scrollMarginTop: 90 }}>
            <h2 style={{ fontSize: 21 }}>{i + 1}. {h}</h2>
            {body.map((b, j) => (Array.isArray(b)
              ? <ul key={j} className="stack g4" style={{ margin: 0, paddingLeft: 20, lineHeight: 1.6 }}>{b.map((li) => <li key={li}><T s={li} /></li>)}</ul>
              : <p key={j} style={{ margin: 0, lineHeight: 1.65 }}>{typeof b === 'string' ? <T s={b} /> : b}</p>))}
          </section>
        ))}
        <p className="small muted" style={{ margin: 0 }}>Questions? Write to <a href={`mailto:${L.email}`}>{L.email}</a> or see <Link to="/contact">Contact us</Link>.</p>
        </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}

const officer = join(', ', L.grievance.name, L.grievance.title);
const grievance = [
  L.grievance.name ? `Grievance Officer: ${join(' · ', officer, L.grievance.email, showPhone(L.grievance.phone))}.` : `Complaints and grievances: ${L.grievance.email || L.email}.`,
  L.address && `Postal address: ${L.company}, ${L.address}.`,
  'We acknowledge every complaint within 48 hours and aim to resolve it within one month, as the Consumer Protection (E-Commerce) Rules, 2020 require.',
].filter(Boolean);

// round J2 (agreed by Naresh): jobs from companies' own careers pages, and how a company has one removed
const jobRemoval = <>Some jobs on Nm7 come from companies’ own careers pages. A company can ask us to remove a job at <Link to="/contact?topic=job-removal">nm7.si/contact?topic=job-removal</Link>; we remove it, usually within 2 working days.</>;

const companyTermsLink = <Link key="ct" to="/company-terms">Terms for companies and colleges</Link>;
const helperLink = <Link key="ph" to="/privacy#extension">Privacy Policy, section “Nm7 Apply helper”</Link>;

// While Admin > Settings > Pricing visible is off nothing is sold: the pages say so instead of listing prices.
const FREE_SERVICES = 'PDF and Word downloads, every template, AI line fixes, the live ATS score, cover letters, share links, and the Tailor, Interview and LinkedIn packs: free for now, with a fair daily limit on AI use per person.';
const NOTHING_SOLD = 'Nm7 is not selling anything right now. If we start charging again, we will show the price and its refund rules before you pay.';
const priceTag = (p) => (pricesShown() ? ` (${inr(p)})` : '');

export function Terms() {
  const shown = pricesShown();
  return <Page updated={LEGAL_UPDATED} title="Terms of Service" intro={`These terms are an agreement between you and ${L.company}, which runs Nm7 at ${L.site}. By creating an account or buying a service you accept them.`} sections={[
    ['Who we are', [`${L.company} runs ${L.brands}. Nm7 is a job site: it helps job seekers find jobs, apply, prove their skills and improve their resumes with free tools, paid tools and verified human experts, and it helps companies and colleges hire and place people.${L.address ? ` Registered office: ${L.address}.` : ''}`]],
    ['Who can use Nm7', ['You must be 18 or older. If you are younger, a parent or guardian must agree to these terms and to our Privacy Policy for you.', 'Give true details when you sign up, keep your password private and tell us at once if someone else uses your account. One person, one account.']],
    ['Our services', [[
      'The job board, Ready to join, skill checks and the Nm7 Apply helper (free).',
      'Auto Apply: Nm7 applies to jobs for you within rules you set.',
      `Free resume scan and the resume builder.`,
      ...(shown ? [
        `${PLANS.diy.name} — ${inr(PLANS.diy.price)}: ${PLANS.diy.blurb}.`,
        `${PLANS.expert.name} — ${inr(PLANS.expert.price)}: ${PLANS.expert.blurb}.`,
        `${PLANS.launch.name} — ${inr(PLANS.launch.price)}: ${PLANS.launch.blurb}.`,
        `Add-ons: ${Object.values(ADDONS).map((a) => `${a.name} (${inr(a.price)})`).join(', ')}.`,
      ] : [FREE_SERVICES, 'Expert rewrites and Career Launch are paused for new orders.']),
    ], 'What each plan includes is shown on the page where you buy it. That description is part of these terms. Auto Apply 2.0 is live for everyone; some skill-check and vetting features are still being tested and may not be on for your account yet.', <>Companies and colleges also follow our {companyTermsLink}.</>]],
    ['Prices and payment', shown ? [`Prices are in Indian rupees and include GST. You pay through ${PROMISES.paymentProvider} by UPI, card, netbanking or wallet; we never see your card, UPI or bank details.`, 'A GST invoice is emailed to you after each payment and stays in My orders. Upgrades charge only the difference between plans.'] : [NOTHING_SOLD, 'If you paid before, your GST invoice stays in My orders.']],
    ['How expert orders work', [[
      `After payment, a verified expert in your field accepts the order and you answer a few intake questions.`,
      `Your first draft arrives within ${PROMISES.delivery} of completing the intake questions.`,
      'You comment on the draft; the expert revises it. When you are happy, you approve the final.',
      `If you don’t respond, a delivered final is approved automatically after ${PROMISES.autoApproveDays}.`,
    ]]],
    ['The job board', ['Jobs on Nm7 are posted by companies on Nm7 or come from companies’ own careers pages. We check new jobs for scam signs and unfair wording, but we cannot promise that every job is real or still open. The hiring decision is always the company’s.', 'You never have to pay anyone to apply for a job on Nm7. If a company asks you for money, do not pay: report the job from its page or write to us.']],
    ['Auto Apply', [
      'Auto Apply is off until you turn it on, set your rules (roles, cities, salary, job types and a daily limit) and agree that Nm7 may apply for you and share your profile with those companies.',
      [
        'Approve each (the default): every morning you get a list. Nothing is sent until you tap Approve or Approve all.',
        'Full auto: Nm7 applies for you within your rules and daily limit. You can see everything it sent.',
        'Weekly digest: jobs collect in one list for the week and you approve them when it suits you.',
      ],
      'Nm7 applies on Nm7 itself, by email from your own apply address on apply.nm7.si, through a company’s hiring system, through a simple form on the company’s own website, or it leaves the job ready for you to send with one tap. What was sent for each job is shown in your tracker.',
      'Nm7 only uses facts from your own resume, profile and saved answers. It may reorder and rephrase your resume for a job, but never adds degrees, jobs or skills you did not give. If a job asks something we don’t know, it waits for you.',
      'You stay responsible for what is sent in your name. Keep your resume, profile and answers true and up to date, and check your tracker.',
      'We never ask for, keep or use your passwords or logins for other websites. Nm7 never signs in to job sites for you, never creates accounts for you there and never solves “I’m not a robot” checks.',
      'You can pause or stop Auto Apply at any time. Stopping it means nothing more is prepared or sent; applications already sent stay with the companies. We do not promise replies, interviews or offers.',
    ]],
    ['Skill checks and vetting', [
      'Skill checks, practical tasks, AI interviews and the other checks show companies what you can do. Their results only mean something if they are honest, so these rules apply:',
      ['Take every check yourself, alone, on your own account.', 'Don’t get help from another person, and don’t copy, search or use AI tools unless the check says you may.', 'Don’t share the questions, and don’t use someone else’s ID, photo or voice.'],
      'Before your first check we tell you what is watched (for example leaving the page, copy and paste, and answer timing), and you agree to it. Some checks also need your camera or microphone; we ask first, and you can ask for a manual check instead.',
      'A warning sign on its own never rejects, hides or removes you. A person at Nm7 looks at it first, and you can explain. If a person confirms cheating, we may cancel the result or badge, stop retests for a while, or close the account.',
      'If you think a result is wrong, tap “I think this is wrong” on it. A person reviews it within 72 hours and gives a free retest, a corrected score, or a reason for keeping it.',
    ]],
    ['Ready to join and company invites', ['When you turn on Ready to join, verified companies hiring now can see your profile and invite you. Your phone number and email are shown to a company only after you accept its invite. You can pause it or turn it off at any time.']],
    ['Nm7 Apply helper', [<>The Nm7 Apply helper is our free Chrome extension. It fills a company’s application form from your Nm7 apply kit, only when you tap Fill. It never presses Submit or Next: you check the form and send it yourself, and you are responsible for what you send, including any answer it drafted that you chose to use. It does nothing on job boards. What it does with your data is in our {helperLink}.</>]],
    ['Students and colleges', ['If you join your college’s (or another organization’s) group on Nm7 with its join code, you share the resume you choose and the details the group asks for with that organization, for printing and placement support. You can change the shared resume, or leave the group, at any time.', <>Colleges and organizations must follow our {companyTermsLink}.</>]],
    ['What we promise — and what we don’t', ['We promise a resume written to the standard described for your plan, on time. We do not promise interviews, job offers or any particular result from employers or their tracking systems; those decisions are theirs.', 'ATS scores, match scores and keyword matches on Nm7 are our own guidance, not a score any employer uses.']],
    ['Your content', ['You own your resume and everything you upload. You let us store, process and show it only to provide the service — for example, to your assigned expert, to companies you apply to or that you let see you, to your college if you join its group, to the share link you turn on, and to our tools that check and format it.', 'Only give us information that is true and that you are allowed to share. Do not ask an expert to invent degrees, jobs or skills; experts will refuse.']],
    ['Experts', ['Experts are independent professionals we verify through a profile review and a test task. They are not our employees. They must keep your resume confidential and may not contact you outside Nm7.']],
    ['AI features', ['Some tools suggest wording, tailor your resume, grade answers or read replies automatically. Suggestions can be wrong — read them before you use them. You are responsible for what your resume says. An AI grade can be checked again by a person if you ask.']],
    ['Share links', ['If you turn on a share link, anyone with the link can view and download that resume until you turn it off. You can hide your phone number on the link.']],
    ['Refunds', [<>Refunds follow our <Link key="r" to="/refund-policy">Refund &amp; Cancellation Policy</Link>.</>]],
    ['Things you must not do', [['Break the law, or upload content that is false, abusive or belongs to someone else.', 'Cheat on a skill check or another check, or help someone else cheat.', 'Try to get around payments, scrape the site or access other people’s accounts.', 'Pay an expert outside Nm7 for an order that started here.']]],
    ['Ending your account', ['You can delete your account any time from Profile & settings. We may suspend accounts that break these terms; we will tell you why unless the law stops us.']],
    ['Liability', ['To the extent the law allows, our total liability for any claim about a service is limited to the amount you paid for that service. We are not liable for indirect losses such as lost job opportunities.']],
    ['Changes to these terms', ['If we change these terms in a way that matters, we tell you by email or in your dashboard at least 7 days before the change applies.']],
    ['Law and disputes', [`Indian law applies. Courts in ${L.courts} have jurisdiction. Please contact us first — most problems are solved quickly.`]],
    ['Grievances and contact', [...grievance, jobRemoval]],
  ]} />;
}

export function Privacy() {
  return <Page updated={LEGAL_UPDATED} title="Privacy Policy" intro={`How ${L.company} collects, uses and protects your personal data on ${L.site}, in line with the Digital Personal Data Protection Act, 2023 and the Information Technology Act, 2000.`} sections={[
    ['Who we are', [`${L.company} runs Nm7 and decides how your personal data on Nm7 is used.${L.address ? ` Registered office: ${L.address}.` : ''} Auto Apply 2.0, including email applications from apply.nm7.si and the replies companies send back, is live for everyone. Some skill-check and vetting features below are still being tested and may not be on for your account yet; this policy covers them anyway.`]],
    ['What we collect', [[
      'Account details: name, email, mobile number, password (stored encrypted).',
      'If you sign in with Google: your Google account ID, email, name and picture link. Never your Google password.',
      'Resume content you add or upload — this can include education, work history, photo, date of birth, family names and address if you choose to add them.',
      'Ready resumes: if you answer “Your weakness and how you are improving it”, we keep that answer with that resume only for your mock interview practice. It is never printed on the resume or its PDF or Word file, and never shown on your share link or to a company, college or expert.',
      'Ready resumes without an account: if you are not signed in, we store nothing. Your answers stay only in that page, and the PDF or Word file is made in your browser; none of it is sent to us. Your browser keeps only today’s date and how many ready resumes it downloaded (at most 10 a day). If you choose “Save it free”, your answers wait in that browser tab while you sign up or sign in, are saved once to your new account’s My resumes, and are then removed from the tab.',
      'Job search details: your job profile, saved jobs, applications, the answers you give to companies’ questions, your Auto Apply rules, and the job search exclusions you save as your default (staffing agencies, companies you hide).',
      'Ready to join details, if you turn it on: when you can join, cities, expected salary, notice period and job types.',
      'Skill checks and vetting, if you take them: your answers, scores and what is watched during a check (see “Skill checks and vetting” below).',
      'Your date of birth, once, before skill checks or AI interviews (only to check your age).',
      'Code you choose to save in the code playground (see “Code playground” below).',
      'Proof you add to hands-on tasks in Learning paths: GitHub or other links, short written answers, and photos or PDFs of your work (JPG, PNG or PDF up to 5 MB). We use them to show your progress, and on your Job Profile only for a task you finish and tick “Show on my Job Profile”. We remove camera and location details from photos. Files are never at a public link: only you can open them, and your expert only while you share your Job Profile and show that task.',
      'Order details: plan, intake answers, messages with your expert, drafts and ratings.',
      `Payment records: amount, date, ${PROMISES.paymentProvider} payment ID and GST invoice. ${PROMISES.paymentProvider} processes payments; Nm7 never sees your card, UPI or bank details.`,
      'Usage data: pages visited, device and browser type, and error logs, to keep the site working. Some taps are counted without cookies or any ID.',
      'Visits from AI assistants: if you arrive from an AI assistant such as ChatGPT or Perplexity and are not signed in on this browser, we count the visit by the assistant’s site name (for example chatgpt.com) and the public page you land on. We never keep the full link you came from, your IP address or any ID, only daily totals.',
    ]]],
    ['Why we use it', [['To provide what you ask for: the job board, applications, Auto Apply, scans, the builder, expert orders, downloads and share links.', 'To order your job search: when you are signed in, jobs in your own city come first, then remote jobs, and your target role decides what a word with two meanings means (warehouse jobs, not data warehouse jobs). This uses what is already in your profile and stores nothing new.', 'To show your profile to companies when you apply or turn on Ready to join, and to your college when you join its group.', 'To run skill checks and vetting, and to keep their results honest.', 'To match you with an expert and let them work on your order.', 'To take payments, send invoices and process refunds.', 'To send order and job updates by email (order emails stay on because they carry invoices), and on WhatsApp or SMS if you turn them on in Settings.', 'To prevent fraud and keep accounts secure, and to meet legal and tax duties.'], 'We use your data for these purposes because you consent to them when you sign up, turn a feature on or place an order, or because the law requires it. You can withdraw consent any time — some services may then stop working.']],
    ['Auto Apply', [
      'When you turn on Auto Apply (Auto Apply and Auto Apply 2.0), we send your resume, the answers you saved and a short cover note to the companies whose jobs you approve or that match your rules. We may reorder and rephrase your resume for each job, using only your own facts.',
      ['On Nm7: the company sees your application in its Nm7 dashboard.', 'By email, sent through Resend: in Auto Apply 2.0 from your own apply address (for example firstname.x7k2@apply.nm7.si), only to an address the company published itself, with your tailored resume and a link to your Nm7 profile; in the first Auto Apply from Nm7’s address, with your own email as the reply address.', 'Through the company’s own hiring system, when the company has connected it to Nm7 (Zoho Recruit, Greenhouse or Lever).', 'Through a simple application form on the company’s own website, without any login.'],
      'Replies that companies send to your apply address (Auto Apply 2.0) come to Nm7. We store them, read them (with our rules, and with AI only when the rules can’t tell) to show them in your dashboard and spot interview invitations, and forward them to your own email. We also read status updates from Nm7 companies and connected hiring systems.',
      'We do not track whether a company opens our emails.',
    ]],
    ['Nm7 application address (Integrations)', [
      'Only if you turn it on in Integrations, with its own consent, you get your own address (for example firstname.x7k2@apply.nm7.si) to use on company job sites. It is the same address Auto Apply 2.0 sends from.',
      ['Mail sent to it comes to Nm7 through Resend. We check it for spam (the provider’s spam and virus checks, the sender’s SPF, DKIM and DMARC results, and obvious spam), limit how many mails it can get, and refuse the rest without keeping them.', 'We keep the sender, subject and text of each mail, not its attachments. We sort it (interview, task, offer, rejected or conversation) with our rules, and with AI only when the rules can’t tell, show it in your dashboard and forward it to your own confirmed email.', 'If a mail asks you to verify your email or confirm an account, we show you the link so you can open it yourself. Nm7 never opens, follows or clicks links in your mails, and never signs in, signs up or applies anywhere for you.', 'Nm7 never asks for or keeps your Naukri, Foundit, LinkedIn or email password.'],
      'Turn it off in Integrations or in Privacy & consent at any time: the address stops getting mail at once and the mails it got are deleted. Otherwise each mail is deleted 180 days after it arrived, and all of them when you delete your account.',
    ]],
    ['Your login for company job sites (Integrations)', [
      'Only if you set one in Integrations, with its own consent, Nm7 keeps one password you choose (typed twice), with your account email or, if you choose it, your Nm7 application address, for you to use when you create an account on or sign in to company job sites (for example Workday, SuccessFactors, iCIMS, Taleo, Greenhouse, Lever or Ashby). It must not be your Nm7 password (we check this against your stored Nm7 password, without ever reading it), and we ask you not to reuse your Gmail, bank, Naukri, Foundit or LinkedIn password. It is not your Naukri, Foundit, LinkedIn or email password, and Nm7 does not accept those sites for it.',
      ['It is stored encrypted, with a key of its own for each person, which is itself encrypted with a master key kept only on our server. It is never shown on the page, written to our logs or put in our activity log.', 'It is shown to you, or given to the Nm7 Apply helper, only after you confirm it is you again (your Nm7 password, plus your authenticator code if you use one, or a code we email you), and only for 5 minutes after that. We record each time it was shown or filled (the time and the site’s name), never the password.', 'We keep the list of sites where you used it: the site’s name only, added by the Nm7 Apply helper when it fills the password there, or by you.', 'Nm7 never signs in, signs up or applies anywhere for you with it.'],
      'Change it or delete it at any time in Integrations, after you confirm it is you again; deleting it (or taking the consent back in Privacy & consent) removes it and the sites list at once. If you don’t use it for a year we delete it, and it is deleted with your account. Download my data shows that one is set, which email it goes with, when, and the sites list, never the password itself.',
    ]],
    ['Always ask me answers (Job Profile)', [
      'Only if you fill them in, in your Job Profile: your total experience, current CTC, expected CTC, notice period, whether you are willing to relocate and your work authorisation. Company forms ask these often; Nm7 never guesses them and always shows them to you to confirm before a form gets them. They are kept apart from the rest of your Job Profile: never on a share link, never shown to an expert and never in a resume.',
      'We record when you change them (which answers, never the amounts). They are in Download my data; clear them at any time in your Job Profile; they are deleted two years after you last changed them, and with your account.',
    ]],
    ['Job platforms (Integrations)', [
      'Only if you turn on Job platforms in Integrations, with its own consent: you tick the job platforms you use (Naukri, Foundit, Hirist, IIMjobs, Instahyre). We keep only those ticks, never a password, and Nm7 never signs in to those sites.',
      ['When you paste a job from one of them, we keep the job text and the link you paste, and make an apply kit (a tailored resume, a cover note and answers) from your resume, with our rules and with AI when today’s limit allows. Nm7 never opens the link, never visits or reads those sites and never fills forms or applies there for you. The Chrome helper does nothing on them.', 'When you tap “I applied”, or when your Nm7 application address gets a platform’s “application submitted” mail (sent straight to it, or forwarded by you from your own email), we add the company, role, platform and link to your tracker. Mails that only look like they come from a platform are ignored.'],
      'Turn it off in Integrations or in Privacy & consent at any time: your ticks, pasted jobs and kits are deleted at once. Cards in your tracker stay until you delete them.',
    ]],
    ['Job sources (Integrations)', [
      'Nm7 reads the public lists of open jobs that some companies publish on their own hiring systems (Greenhouse, Lever, Ashby, SmartRecruiters and Workday), only for companies our team has approved, and only India jobs. We obey each site’s robots.txt and read politely, at most once a day. Nm7 never reads job boards such as Naukri or LinkedIn.',
      'These lists hold jobs, not personal data: nothing about you is sent to these companies when Nm7 reads them. You apply on the company’s own page.',
    ]],
    ['Gmail, Outlook and your calendar (Integrations)', [
      'Only if you connect them in Integrations, each with its own consent. You sign in on Google’s or Microsoft’s own page; Nm7 never sees or keeps your email password. You can connect your mailbox (Gmail or Outlook) and your calendar (Google Calendar or Outlook calendar) separately.',
      ['Mailbox, read-only: we ask only for read access (Gmail: gmail.readonly; Outlook: Mail.Read). For each new mail we first look only at who sent it. We keep a mail only when it comes from a company job site, a hiring system or a company you applied to. Every other mail is skipped and nothing of it is stored.', 'For the job mails we keep, we store the sender, subject, date and text, never attachments. We sort them (interview, task, offer, rejected or conversation) with our rules, and with AI only when the rules can’t tell, and use them to update your application tracker. A mail that says you were not selected never changes your tracker by itself: you decide.', 'Nm7 never sends, deletes, labels, moves or changes your mail, and never opens links in it.', 'Calendar: Nm7 adds an interview to your calendar only when you tap Add to calendar, or when you turn on adding them for you. Each event has the time, the company, a link to prepare on Nm7 and reminders. Nm7 does not read, change or delete your other events.', 'Your sign-in tokens from Google and Microsoft are kept encrypted. When you disconnect, we cancel Nm7’s access at Google and delete the tokens (Microsoft has no way for an app to cancel its own access, so we delete the tokens and show you where to remove Nm7 from your Microsoft account).', 'Nm7’s use and transfer of information received from Google APIs follows the Google API Services User Data Policy, including the Limited Use requirements. We do not use your mail or calendar data for advertising, do not sell it, and do not use it to train AI models.'],
      'Disconnect any of them, or delete all integration data at once, in Integrations. Disconnecting a mailbox deletes its job mails on Nm7 now. Otherwise job mails are deleted 180 days after they arrived, and everything is deleted when you delete your account. You can download the log of what the integrations did (CSV or JSON) in Integrations.',
    ]],
    ['Profile import and draft replies (Integrations)', [
      'Profile import, only when you use it, with its own consent: you can fill your resume from your LinkedIn profile PDF or a profile file you downloaded from Naukri. The file is read on your device; only what was read (headline, location, summary, skills, roles, education, projects, certificates and profile links) comes to Nm7. Phone numbers and email addresses in the file are never used. For GitHub, Nm7 reads only your public profile and public repositories through GitHub’s public API, with no sign-in. You see every change first and only the changes you tick are added to your resume. What waits for your confirm is deleted after 1 day.',
      'Draft replies, only when you use them, with their own consent: for a mail a company sent you, AI (Anthropic) writes a short draft from your resume and what you type. Nm7 checks that it adds nothing that isn’t in your resume or your words, and never agrees to a date, time or salary for you. Nothing is sent until you edit it as you like and tap Send; then it goes from your Nm7 application address, through Resend, only to the address that wrote to you. Nm7 never writes to a recruiter who didn’t write to you first and has no setting that sends replies by itself. We keep your drafts and the replies you sent for 180 days.',
      'Nm7 never asks for your LinkedIn, Naukri, GitHub or email password, never signs in to these sites and never copies pages from linkedin.com or naukri.com. Take either consent back in Integrations or in Privacy & consent: what it kept is deleted at once. All of it is deleted when you delete your account.',
    ]],
    ['Invites and rewards', ['When you invite friends with your link (for example on WhatsApp), we count how many invites you send, but we never see or keep a friend’s number. If a friend who joined with your link makes their first paid purchase, you both get extra Auto Apply applications for a few days. To stop people rewarding themselves, we compare the friend’s account and payment (phone, UPI ID, card type and last 4 digits, sign-in network) with yours; if they match, a person at Nm7 checks it first. If the payment is refunded, the reward ends.']],
    ['What companies and colleges see', [
      [
        'When you apply to a job on Nm7 (yourself or through Auto Apply): the company sees your application, the resume you applied with, your answers and your match score. Your email and phone are shown once the company shortlists you. ID numbers are never shown. A company sees an application for 12 months after you apply; you can withdraw it any time.',
        'When Ready to join is on: verified companies hiring now see, in Hire now, your first name and the first letter of your last name, your match score and why you fit, when you can join, whether your salary fits, and your skill check badges and reliability. Your email and phone are shown only after you accept that company’s invite.',
        'Skill checks: companies see your badge and level, and your scores only if you choose to share them. They never see what was watched during a check. For integrity they see only a short label (such as “Low risk” or “Reviewed by Nm7”).',
        'The Verified tag from the 10-minute check (skill, score, date and a link to check it) goes to a company only when you tick “Add my Verified tag” on that application, or turn on “Add my Verified tag” in Auto Apply 2.0: then each Auto Apply application to a matching job carries it (on Nm7, by email, on the company’s form and in your apply kit), only while the tag is valid. Turn it off any time.',
        'Colleges and other organizations: when you join a group with its join code, the organization sees the resume you chose to share, the details the group asks for (such as roll number and branch), your resume review and print status, your ATS score, whether your resume is LinkedIn-ready, drive-day check-ins, shortlists from recruiters it invited, and the offers recorded for you. You can change the shared resume or leave at any time.',
        'My college: when you join your college on Nm7 we keep your branch, year of passing and whether you are verified (by your college email or college code). For a college email we keep only its domain, not the address. If you ask us to add a missing college, we keep the request for up to a year.',
        'College invites: when your college uploads its student list to invite you by email, we keep only what it uploaded (roll number, name, email, department, batch and, if given, phone) and whether the invite was sent, opened, joined or bounced. The emailed link is only for you and works once. Opening it shares nothing: your college sees your resume only after you agree on the join page. An invite you don’t use is deleted 30 days after its link expires; one you used, a year after you joined. It is in Download my data and is deleted with your account.',
      ],
    ]],
    ['Skill checks and vetting', [
      [
        'What we keep: your answers, scores, time per question and, for coding and typing tasks, your code and typing timing.',
        'What is watched during a check (told before your first check, and only with your agreement): leaving the page and for how long, copy and paste, right-click and developer tools, answer timing and typing speed, and a scrambled (hashed) code for your device and network.',
        'AI interviews: the transcript of your answers.',
        'Spoken English: your voice is sent to our speech partner to measure pronunciation; we keep the scores, not the audio (unless we tell you otherwise).',
        'ID + selfie check, only if you agree: a live selfie and a photo of your driving licence or PAN card are compared by our face-check partner. We keep the result, the scores and an encrypted face reference for the joining-day check — never the photos. Aadhaar cards are refused.',
        'Webcam snapshots, only with a separate agreement and never needed to take a test: a few photos at random moments during a test, stored encrypted.',
        'Documents from DigiLocker, only if you choose to share them (never Aadhaar numbers).',
      ],
      'Who sees results: you, and the Nm7 team and reviewers who check results. Companies see only what is listed above. A warning sign is never a rejection on its own: a person reviews it, and you can explain.',
      'You can ask for a manual check instead of the camera checks — a short video call with the Nm7 team — from the ID + selfie card in Profile & settings, or by writing to info@nm7.si. You can take back any of these agreements in Profile & settings > Privacy & consent; the data it covers is then deleted.',
    ]],
    ['Nm7 Apply helper (Chrome extension)', [
      'The Nm7 Apply helper is our Chrome extension. It fills a company’s application form with the details in your Nm7 apply kit, step by step on forms with several pages.',
      [
        'It works only on the page you are on, and only when you open it and tap Fill (Chrome’s “activeTab” permission). It reads the form on that page only to fill it. It never reads your other tabs or your browsing history.',
        'Some forms sit inside a box from another site (a hiring system’s frame). To fill one, the helper asks Chrome, at that moment and for that one site only, for permission to read and change it (an optional permission). If you say no, nothing changes and the helper offers to open the form on its own page. You can take the permission back in Chrome’s extension settings.',
        'It stores the pairing token (with its expiry date), a marker of the last job you pressed Submit for, whether you switched on the improvement report, and whether it already asked you for a store rating, in Chrome’s storage on your device (chrome.storage.local). While a tab is open it also remembers which job and which step you filled there (chrome.storage.session); this goes when you close the tab or the browser.',
        'It sends data only to the Nm7 API (nm7-api.onrender.com): to get your apply kit and resume, to mark a job as applied when you tap “Mark as applied on Nm7”, and with each fill the number of fields it filled out of the fields on the page (counts only).',
        'Smart answers: when a form asks a question your kit doesn’t answer and you tap “Draft answers”, the helper sends Nm7 that question’s text (from the page) and the job it is for. Nm7 drafts an answer only from your own Nm7 profile and resume, with our AI provider Anthropic, and never for personal questions such as gender, caste, religion, disability, date of birth or salary history. The draft shows on the page for you to use, edit or discard; nothing is saved unless you use it. Answers you use are saved to your Nm7 account (and reused for the same question later) for up to a year, and you can delete them with your account.',
        'Improvement report (off unless you switch it on in the helper’s Settings; consent “Help improve the Nm7 Apply helper”): the labels of fields the helper couldn’t fill, the kind of field, the hiring system and the site’s name. Never what you typed, never the page address, and the improvement data is not linked to you. Kept for 180 days after a label was last seen. The same labels are also put on your own kit for that job, so your review list on Nm7 can ask you those questions once; they go with the kit. Switch it off any time in the helper or in Privacy & consent.',
        'It has no analytics and no advertising, and it runs no code from the internet: all its code is inside the extension. Smart answers come back as plain text only.',
        'Saved password (version 1.2, only if you made one in Integrations): on the sign-up or sign-in page of a company’s hiring system (Workday, Greenhouse, Lever, Ashby, SuccessFactors, iCIMS or Taleo), when you tap “Fill email and password”, the helper gets the email you chose (your account email or your Nm7 application address) and your saved password from Nm7, only if you unlocked it on nm7.si in the last 5 minutes, and types them into the email and password boxes. It never presses Sign in, Create account or any other button: you do that yourself. It keeps the password only in memory for that one fill and never stores it. It then tells Nm7 the site’s name, for your “Sites where you used it” list.',
        'It never presses Submit, Next, Sign in, Create account or any other button on the page, never signs in or creates accounts for you, never types any other password or a one-time code, never ticks a box and never solves “I’m not a robot” checks. It does nothing on job boards.',
        'Signing the browser out (“Sign this browser out”) removes the token from your device and ends it on Nm7.',
      ],
      'The use of information received from Nm7 Apply helper will adhere to the Chrome Web Store User Data Policy, including the Limited Use requirements.',
    ], 'extension'],
    ['Code playground', [
      'The code playground (nm7.si/playground) runs your code in your own browser, with open-source engines that nm7.si serves itself. Your code is never sent to another company to run, and the code you run can’t read your Nm7 account, cookies or other pages.',
      [
        'Saving is optional and needs your agreement (consent “Save my code in the playground”, given with your first Save). We then keep the code you save: its files, its title and up to 20 earlier versions. While a saved snippet is open, changes are saved automatically.',
        'Only you see your saved code. If you turn on a read-only link for a snippet, anyone with the link can read it and make their own copy until you turn the link off. The link does not show your name or email.',
        'A copy someone makes of your shared code is theirs: it stays when you turn your link off or delete your snippet.',
        'What you type in the Input box and what your code prints are not saved.',
        'Projects (nm7.si/playground/project) are kept the same way as snippets: their files, folders and test cases.',
        'Publishing a project is optional and has its own consent (“Show my playground projects on my profile”). Anyone can then open it read only at its own link, and it is listed on your public resume link while that link is on. They see the title, files and visible tests, never your email or phone number; hidden tests stay hidden. You can unpublish a project any time; taking this consent back unpublishes all of them.',
        'Hidden tests: when you check your code against hidden tests (a practice problem, a daily challenge or someone’s published project), your code is sent to Nm7’s own code sandbox and run there with no network access, never by another company. The code is not kept; only your last and best score for that problem are (1 year).',
        'AI tutor: when you press Explain, Hint or Review, the code you are looking at and its error are sent to our AI provider to write the answer, within the daily AI limits. Neither the code nor the answer is kept. Hidden tests are never sent. The tutor is off while you are in a timed coding round or a skill check. The debugger, the notebook and the SQL lab run only in your browser.',
      ],
      'You can delete a snippet any time. Taking back the consent in Profile & settings > Privacy & consent deletes all your saved code at once.',
      [
        'Timed coding rounds (a mock interview at nm7.si/playground/interview, a company coding test or a college coding round) are different: the code you submit is checked against hidden tests in Nm7’s code sandbox, the same one used for coding tasks in skill checks, and the clock and the score are kept by Nm7’s server. We keep your code as you type it (so nothing is lost), the code you submit and its score.',
        'Your typing in the round’s editor is recorded only if you agreed to “Coding replay”, as for coding tasks.',
        'A mock interview, its report and your notes are seen only by you.',
        'A company coding test (sent to you only after the company shortlisted you) shows that company your score. Your final code and the replay of your typing go to that company only if you turn on “Share my code” for that test; you can turn it off any time and the company then no longer sees them.',
        'Your college’s practice sets and drive-day coding rounds show your coordinator your score, under the same rules as your shared resume (only while you are an active member who agreed to share). Your college never sees your code.',
        'If your college has the Campus plan, its coordinators see a summary of your Nm7 practice: your points, activity streak, last active day, mock test averages and strongest and weakest topics, with your name, roll number, branch and group, in a page and a CSV. Only while you are an active member who agreed to share. Never your code, answers, resume, applications, email address or phone number. Each time a coordinator opens the page or downloads the CSV, it is written to the college’s Activity log.',
        'Placement readiness: Nm7 works out a readiness score for you (Aptitude, Coding, SQL, Resume, Interview and Overall, each 0 to 100, with your practice points, activity streak and where your points came from) from things you already do on Nm7. Recent work counts more. You see exactly the same on your dashboard. Your college sees it only while you are an active member who agreed to share with it, and the words are always supportive: a score is never used to reject anyone.',
        'If you share with your college, its placement staff can see when you have had no practice for a week or your Overall readiness is below 40, and can send you a kind practice reminder by email (at most one every 3 days, never at night, never by WhatsApp or SMS; Stop reminders in the email turns them off) or a 14-day catch-up plan of Nm7 lessons and practice. The plan shows on your Home and in Daily practice, and its progress comes from the practice you do. Each reminder and plan is written to the college’s Activity log.',
        'Drive prep sprints: your college can give your batch or group a day-by-day plan of Nm7 practice before a company’s campus drive (the company name is only a label for the drive). Your coordinator sees how much of the plan you have done and whether you are behind, worked out from the practice you already do on Nm7, only while you are an active member who agreed to share with the college. You see the same plan and today’s task on your dashboard.',
        'Courses from your college: your college can give your batch or group an nm7 course with a deadline, and can choose to open its chapters week by week. Your coordinator sees how many lessons you finished, your lesson quiz and assignment results and whether you passed the course exam, and whether you are behind the pace for the deadline (then you also count in their at-risk list), only while you are an active member who agreed to share with the college. Your notes are never shown. You get one email when a course is given to you (the group’s Stop reminders link works for it) and see it on your dashboard. Lessons you already finished always stay open.',
        'Readiness reports: while you share with your college, its placement staff can download a readiness report (PDF) and a CSV with one row per student (your name, department, batch, nm7 ID, the five scores, Overall, points, last active day, at-risk reasons and plan progress), and NAAC / NIRF-style numbers that are counts only. If you are among the top performers, your name (never your scores) can appear in the Monday readiness email to the college’s Owner. Each download is written to the college’s Activity log. College staff who get the Monday email can turn it off on the Dashboard; we keep only that on / off choice with their staff access and delete it with their account (it is in Download my data).',
        'College coordinators: a college’s Owner can add coordinators by name, email and department, and choose what each may do. A coordinator sees only the students of their own departments (readiness, reminders, plans, sprints, tests and reports), and the Monday readiness email they get covers only those departments. For coordinators we keep their name, departments and permission choices with their staff access; they are in Download my data, cleared a year after the coordinator is removed, and deleted with their account.',
        'Starting a college on Nm7 (nm7.si/college/signup): we keep your role at the college (for example Training and placement officer) and a contact mobile number with your staff access, and with the college its number of final-year students (as a range) and when you agreed to the Terms for companies and colleges and which version. The mobile number is only for Nm7 to reach the placement office: we do not verify it, send it SMS or show it to students or companies. If you sign up with a college email address (ending in .ac.in or .edu.in), we keep only its domain with the college, for the Verified college badge, not the address. Your role and mobile number are in Download my data, cleared a year after you leave the college team, and deleted with your account; the college keeps the terms record without your name.',
        'Campus hiring drives: when a company your college invited posts a drive that matches your batch, department and readiness, you see it on your Home. Nothing about you goes to the company unless you opt in to that drive and your college then shares the list: the company sees your name, nm7 ID, department, batch, your five skill scores and Overall, and the resume you shared with your college (without your phone, email, address or photo). You can withdraw at any time and the company stops seeing you at once. Your college can email you about interview rounds (email only). A company’s stages are set by hand, never by a score alone. Opt-ins, shares, rounds and offers are written to the college’s Activity log.',
        'Test hall: your college’s Owner and coordinators can set you timed placement tests made from Nm7’s practice banks. You take them as a member of the college, and they are emailed to you and shown on your Home only while you share with the college. While you share, its placement staff see your score, section scores, rank, the time you took and how many times you left the test tab or full screen or tried to copy or paste; never your answers or code. Those counts are flags for a person to review and never change your score; the only automatic step is the test submitting itself after the tab-switch limit your college chose. Your attempt also counts towards your placement readiness. We keep attempts for 2 years and the events (tab switches, extra time) for 1 year, then delete them; they are in Download my data and are deleted with your account.',
        'If your college has the Campus plan, its coordinators can run timed contests for its verified students who agreed to share with the college. Only those students can see or join them. For each contest your coordinators see your name, roll number, branch, group, score, time and how often you switched tabs or left full screen, even if you chose Anonymous on the contest board, in a page and a CSV. Creating, publishing and downloading results are written to the college’s Activity log. College contests give no activity points.',
        'A company coding test can use a coding challenge the company wrote itself. Nm7 checks every such challenge before it can be used, and the same rules apply: the company sees your score, and your code only if you share it. A college can also share Nm7’s ready practice sets with its groups; it then sees how many students started and finished and the average score.',
      ],
    ], 'playground'],
    ['Who we share it with', [[
      'Companies you apply to, that you let see you, or whose jobs Auto Apply sends you to — as described above.',
      'Your college or organization, if you join its group.',
      'Your assigned expert — only for the order they work on.',
      'AI: Anthropic (Claude models) reads resume text, job posts, skill-check and interview answers and company replies to suggest wording, tailor resumes, grade answers, sort replies and draft replies you choose to send.',
      'Sign-in: Google, if you choose “Continue with Google”.',
      `Payments: ${PROMISES.paymentProvider}, to take payments and refunds.`,
      'Email: Resend sends our emails, including Auto Apply emails, and receives companies’ replies and the mail sent to your Nm7 application address.',
      'Messages and calls about jobs, only if you agree: Meta (WhatsApp) and Bolna (AI phone calls).',
      'Checks, only when you use them: Amazon Web Services (face check, Mumbai), Microsoft Azure (spoken English pronunciation), Setu (DigiLocker documents), Judge0 (running your code in coding tasks), and Surepass (checking companies’ business registration).',
      'Google and Microsoft, only if you connect Gmail, Google Calendar, Outlook mail or Outlook calendar in Integrations: to read your job mail (read-only) and add the interviews you choose to your calendar.',
      'Error reports: Sentry, to find and fix errors.',
      'Blog: Hygraph stores our older blog articles, which nm7.si/blog shows (no personal data from your account).',
      `Cloud hosting and storage providers that run Nm7${L.hosting ? ` (${L.hosting})` : ''}.`,
      'Authorities, when the law requires it.',
    ], 'Some of these providers process data outside India. We do not sell your personal data and we do not share it for advertising.']],
    ['How long we keep it', [[
      `Files your expert creates: ${PROMISES.retentionDays} days after delivery, then deleted.`,
      'Your own resumes (with a ready resume’s weakness answer for mock interviews), cover letters, applications, Auto Apply history and the company replies to your apply address: until you delete them or your account.',
      'Mail to your Nm7 application address (Integrations): 180 days, or until you turn the address off or delete your account.',
      'Your saved password for company job sites (Integrations) and its sites list: until you delete it, a year after it was last used, or until you delete your account.',
      'Your Always ask me answers (Job Profile: experience, CTC, notice period, relocation, work authorisation): until you clear them, two years after you last changed them, or until you delete your account.',
      'Jobs you paste from job platforms and their apply kits (Integrations): 90 days, or until you turn Job platforms off or delete your account.',
      'Job mails read from your connected Gmail or Outlook (Integrations): 180 days, or until you disconnect or delete your account. The integrations activity log: 1 year.',
      'Draft replies and the replies you sent from Nm7: 180 days. A profile import waiting for your confirm: 1 day.',
      'Skill check answers, scores, badges and what was watched during the checks: while your account is open (a badge stays valid for 90 days unless renewed); deleted with your account.',
      'Face-match results and webcam snapshots: 30 days. The ID + selfie result and face reference: 30 days after your hiring process ends.',
      'Photos of past work: 30 days. Voice recordings: 90 days. Spoken-English scores: 180 days.',
      'AI interview transcripts: 180 days. DigiLocker documents: 180 days (or sooner when the check ends).',
      'Raw IP addresses in our activity log and device codes from skill checks: 30 days.',
      'Daily totals of visits from AI assistants (no personal data): 13 months.',
      'Integrity rating and the review by a person: 1 year after it was last worked out. Coding replays: 90 days; code from coding tasks: 1 year.',
      'Typing, situational and aptitude test results, joining-day answers and reliability records: 2 years.',
      'Invite counts: about 13 months. Invite reward days: 90 days after they end.',
      'Code saved in the playground: 1 year after you last change it, or until you delete it or take back the consent (snippets and projects). Playground scores: 1 year. Code and scores from timed coding rounds: 1 year.',
      'Mock company tests (your answers, code and test results, scores, time per section, and how often you left the test tab or full screen): 3 years after the test, or until you delete your account. Only you see them.',
      'Written English essays and their feedback: kept only for you, 3 years after writing, and deleted with your account. An essay is sent only to our AI provider Anthropic, only to write its feedback, and is not used to train AI models.',
      'Placement readiness: one record a day while you share with a college (your five skill scores, overall score, points, this week’s points, activity streak and where your points came from), kept 1 year after the day it describes so your college can see your progress over 8 weeks, and deleted with your account. It is in Download my data.',
      'Plans from your college and practice reminder emails (the plan’s tasks and dates, who assigned it, and when a reminder was sent): kept 1 year after the plan or reminder, and deleted with your account. They are in Download my data.',
      'Drive prep sprints: which sprint your college gave you and its dates, kept 180 days after the drive and deleted with your account. Your progress is not stored: it is worked out from your practice when shown. It is in Download my data.',
      'Courses from your college: which course your college gave you, its deadline and whether the email about it went out, kept 180 days after the deadline and deleted with your account. Your progress is not stored again: it is worked out from your lessons when shown. It is in Download my data.',
      'College sign-up details (your role at the college and contact mobile number): kept while you help run the college, cleared a year after you leave its team, and deleted with your account. They are in Download my data.',
      'Campus hiring drives: which drives you opted in to or withdrew from, when your college shared you with the company, the company’s stage and the rounds you were in, kept 1 year after the drive day and deleted with your account. The drive itself (company, role, the company contact’s work email, the post) is kept 2 years after the drive day. It is in Download my data.',
      'Company prep pack checklists (which of your own items you ticked, such as registered on the careers portal or documents ready, and when): kept for you, 1 year after your last change, and deleted with your account. Your plan and mock progress in a pack is not stored: it is worked out from your practice and mock tests when shown. Nm7 never creates or signs in to company accounts. It is in Download my data.',
      'Practice points and your activity grid (what each award was for, and your points and activities per day): kept for you, 3 years after each award, and deleted with your account. They appear on your Job Profile only if you turn on “Show my activity” (off unless you do).',
      'Courses lessons (which lessons you finished, when, and how many Try it runs it took): kept for you, 3 years after the last change, and deleted with your account. Only you see them.',
      'Courses lesson steps (which of a lesson’s steps you did and when, your lesson quiz scores and the pass or fail of each assignment check): kept for you, 3 years after the last change, and deleted with your account. The quiz answers you pick are marked and only whether each was right is kept. Each lesson quiz attempt (its time, score and which questions were right; your last 20 per lesson, so you can review your mistakes) is kept the same way. For the SQL course’s coding questions we keep, per question, your best score, how many checks passed, whether you solved it, how many tries and your last 20 submissions (the SQL you wrote, which checks passed and the score); your SQL is run and marked on the nm7 server against the question’s sample database. So your work follows you to your other devices, we also keep the SQL you are writing in each coding question and in the SQL playground beside each lesson’s video (only your latest copy, at most 5,000 characters each), kept and deleted the same way. For each SQL course lesson video we keep how many seconds of it you really watched, its length and the per cent watched, so a video continues its count after a reload and can be marked complete once you watched 90%. It is in Download my data. Only you see it.',
      'My notes on Courses lessons (the words you write in My notes on a lesson, and when you last changed them): kept for you, 3 years after your last change, and deleted with your account, or at once when you empty the box. It is in Download my data. Only you see your notes; your college does not.',
      'Excel practice (your last formula for each Excel task, how many times you checked it, and when you solved it): kept for you, 3 years after the last change, and deleted with your account. Only you see it. Download this sheet makes the file in your browser; nothing is sent.',
      'Git practice (the commands you last typed for each Git task, how many tries, and when you solved it): kept for you, 3 years after the last change, and deleted with your account. Only you see it. The practice terminal and practice GitHub run in your browser; nothing touches a real computer or the real GitHub.',
      'Prompt challenges (your best score for each challenge, its token count and the prompt text, how many times you checked, and when you first reached 90): kept for you, 3 years after the last change, and deleted with your account. Your prompt text is seen only by you. Your best score and token count appear on that challenge\'s leaderboard for verified students of your college only if you agreed to be shown on leaderboards. Prompts are scored on nm7 by a checklist; no AI is used.',
      'Courses chapter quizzes (your best score, how many tries, the score of your last try, and when you passed each quiz): kept for you, 3 years after your last try, and deleted with your account. The answers you pick are marked and not kept. A course certificate is worked out from your lessons and quizzes (nothing more is stored; a course with a course exam gives its certificate for passing the exam, see Courses exams) and appears on your Job Profile only if you turn on “Show my course certificates” (off unless you do).',
      'Courses exams, grand assignments and certificates: for each course exam try, the questions you got, your answers (the options you picked and the queries you wrote), your score, which chapters to revise, and when you started and finished; for each chapter’s grand assignment, your last query, which checks passed, how many tries and when you passed. Both are kept for you, 3 years after your last change, and deleted with your account. Only you see them. Your answers are marked on the nm7 server. When you pass a course exam we keep the certificate (its verify code, the course, the date and your score) for 5 years, and it is deleted with your account. Anyone you give the verify code or link to can see your name, the course, the date and your score. It appears on your Job Profile only if you turn on “Show my course certificates” (off unless you do). All of it is in Download my data.',
      'Prompt practice (which prompt tasks you tried and solved, and how many tries): kept for you, 3 years after your last change, and deleted with your account. The answer you pick is marked on the nm7 server and not kept. No AI is called: every task and check is pre-written.',
      'Programming basics checkpoints (your best score, tries and when you passed each topic, which give your topic badges and certificate): kept for you, 3 years after your last try, and deleted with your account. The certificate appears on your Job Profile only if you turn on “Show my Programming basics certificate” (off unless you do).',
      'Contest rating and badges: your contest rating (it starts at 1200 and changes once per rated contest from your final rank), its history and your contest badges (Top 10%, Top 100, 4-week contest streak) are kept for you, 3 years after the contest, and deleted with your account. Your rating appears on your Job Profile only if you turn on “Show my contest rating” (off unless you do), and then only the rating, how many rated contests you took and your badge counts.',
      'Share cards: when you choose to share a card, we keep what it says (your name, your streak, what you did, the last 12 weeks of activity, total points, and your college only if you tick “Show my college”), its theme, and a photo only if you add one just for that card (we remove its location and camera details). Anyone with the card’s link can see it. It never shows your code or answers. Delete a card any time in Settings: its link stops working at once. Kept until you delete it, at most 1 year, and deleted with your account.',
      'Friends in Messages: who you are friends with (only after both of you accept), and the cards, challenges, reactions and short notes you send each other (no links, files or photos). “People you may know” shows only your name to members of your own college organization; you can hide yourself. If you report someone, our team sees the report and their last few messages to you. Messages are kept 1 year, friendships 2 years after the last activity, reports 1 year and blocks until you remove them; when either account is deleted, everything between you goes. Emails about new messages follow your choice in Messages, at most once a day and never at night. A card you send to friends from a practice page stays inside Nm7: it says only your streak, score or what you solved, and makes no public link. To show the “Today’s set done” panel only once a day, we note the day it was offered and delete that note after 3 days.',
      'Leaderboards: you are on your college’s leaderboard only if you turn off “Hide me from leaderboards” (it is on until you do), and only while you are a verified member of your college on Nm7. Other verified students of your college then see your name, college, branch, year of passing and practice points, and your points count towards your college’s average in the all-colleges ranking. Nothing else is shown. We keep your choice with the words you agreed to. Each week we keep a copy of every college’s top 10 and the all-colleges ranking for 1 year; hiding yourself or deleting your account removes you from those copies.',
      'Contests: when you register for a contest we keep your registration (and whether you chose “Show as Anonymous”), the code or answers you submit and their results, your score, rank and time, and how often you left the contest tab or full screen. The leaderboard shows only your rank, name, college, score, problems solved and time (with Anonymous, others see no name or college), never your email, and people you blocked do not see you. After each contest we compare submissions to spot copying; a match is only a warning that our team reviews, and nobody is removed without a person deciding, with a reason we keep. Registrations, code and results: 3 years after the contest; the copy-check record of a match: 1 year; both deleted earlier if you delete your account. You can download all of it with your data.',
      'Learning path progress and the proof you add to tasks (links, written answers and files): until you replace or remove it, 3 years after your last change to that learning path, or until you delete your account. Files are deleted with it, and listed in Download my data.',
      'WhatsApp messages and call transcripts: 90 days. Location pin: 1 year. Work preferences: 2 years after the last change.',
      'Invoices and payment records: as long as Indian tax law requires, even after you delete your account.',
      L.supportRetention && `Support messages: ${L.supportRetention}.`,
    ].filter(Boolean), 'These are our standard periods; the current list is always in Profile & settings > Privacy & consent. A daily job deletes data when its time is over. When you delete your account, everything above is deleted except what the law makes us keep.']],
    ['Your rights', [['See a summary of your data and download a copy (Profile & settings > Download my data).', 'Correct or update your data.', 'Erase your data (Profile & settings > Delete account).', 'Withdraw consent.', 'Nominate someone to exercise these rights if you cannot.', 'Complain to our Grievance Officer, and then to the Data Protection Board of India.']]],
    ['Children', ['Nm7 is for people 18 and older. If you are under 18, we need verifiable consent from a parent or guardian before we process your data.']],
    ['Security', ['We use encryption in transit (HTTPS), encrypted passwords, two-step login for staff, access only on a need-to-know basis, and audit logs of admin actions. Nm7 staff may view your account data to give you support; every such view is logged (who, what and when), and internal notes our team writes about you are included when you download your data. No system is perfectly secure; if a breach affects you, we will tell you and the authorities as the law requires.']],
    ['Cookies and local storage', ['We use essential cookies and browser storage to keep you signed in, to save drafts on your device, and to count ready resume downloads made without an account (only the date and a number). We do not use advertising cookies.']],
    ['Changes', ['We will post changes here and tell you by email if they matter.']],
    ['Grievance Officer and contact', [...grievance, jobRemoval]],
  ]} />;
}

export function RefundPolicy() {
  const shown = pricesShown();
  return <Page updated={LEGAL_UPDATED} title="Refund & Cancellation Policy" intro="Our promise is simple: if we don’t deliver what you paid for, you get your money back." sections={[
    ...(shown ? [] : [['Right now', [`${NOTHING_SOLD} The rules below cover orders already paid, and will apply again when paid plans come back.`]]]),
    ['Late delivery — automatic full refund', [`If your first draft from an expert doesn’t arrive within ${PROMISES.delivery} of completing the intake questions, you get a full refund automatically. You don’t need to ask.`]],
    ['Not happy with the quality — re-do first', ['Tell us what is wrong from your order page. Your expert re-works it free, using your comments.', 'If the re-do still doesn’t meet the standard described for your plan, ask for a refund from the order page. Our team reviews it within 24 hours and replies by email.']],
    ['Cancelling an order', ['Before an expert accepts your order: cancel from your order page for a full refund.', 'After an expert has started: please use the re-do and refund steps above.']],
    [`${PLANS.diy.name}${priceTag(PLANS.diy.price)}`, [`The DIY plan unlocks tools straight away, so it is refunded only if a problem on our side stops you using them and we can’t fix it${L.diyFixTime ? ` within ${L.diyFixTime}` : ''}.`]],
    ['Add-ons and upgrades', [`Express delivery${priceTag(ADDONS.express.price)}: refunded if your first draft misses the 24-hour promise.`, 'Upgrades and other add-ons follow the same rules as the order they were added to.']],
    ['How and when you get the money', [`Refunds go back to your original payment method (the UPI app, card, bank account or wallet you paid with) through ${PROMISES.paymentProvider}. They usually reach you in ${PROMISES.refundDays} after approval.`, 'You can see the refund status in My orders.']],
    ['Plans for colleges and organizations', [
      'The Free plan costs nothing. The Drive, Campus and Custom plans are paid once for a fixed period, at the price shown when you buy (GST is added when it applies). They do not renew by themselves: we email the Owner before a plan ends, and after a 7-day grace period the Free limits apply. Nothing is deleted.',
      'You can cancel a paid plan within 7 days of payment for a full refund, if your organization has not used the paid features yet (for example no drive day, kiosk or recruiter link was set up).',
      'After that, we refund only if a problem on our side stops you using the plan and we can’t fix it; then we refund the unused part of the plan.',
      `To ask, write to ${L.email} with your organization’s name and the invoice number. Money paid through ${PROMISES.paymentProvider} goes back to the original payment method; a bank transfer, cheque or purchase order payment is refunded by bank transfer. We issue a GST credit note against the invoice and adjust the plan.`,
    ]],
    ['Companies', ['Posting jobs and the hiring tools for companies on Nm7 are free today. Nm7 takes no payment from companies, so there is nothing to refund. If we start charging for something, we will show the price and its refund rules before you pay.', 'Job seekers never pay to apply for a job on Nm7.']],
    ['Contact', [`Write to ${L.email} with your order number, or use Help > Raise an issue in your dashboard.`, ...grievance]],
  ]} />;
}

export function CompanyTerms() {
  return <Page updated={LEGAL_UPDATED} title="Terms for companies and colleges" intro={`These terms apply to companies hiring on ${L.site} and to colleges and other organizations (institutes, job fairs, skill centres, NGOs and placement agencies) using Nm7, in addition to our Terms of Service and Privacy Policy.`} sections={[
    ['Who we are', [`${L.company} runs Nm7.${L.address ? ` Registered office: ${L.address}.` : ''} By signing up your company or creating an organization on Nm7, you accept these terms for it, and you confirm you may do so.`]],
    ['Your account', ['Give true details about your company or organization, and keep your team’s sign-ins private. You are responsible for what your team does on Nm7.', 'A new company starts as Basic (1 job a week). Once our team checks it (for example its GSTIN, CIN or Udyam number), it becomes Verified and can post more and use Hire now. We may check again later, and we may pause an account while we check.']],
    ['Posting jobs', [[
      'Post only real jobs that you are hiring for now, that are legal, and that you can fill.',
      'Give the true role, place, salary or stipend and requirements. Show an unpaid internship as unpaid.',
      'Never ask candidates for money — no registration, training, deposit, kit or interview fee — and never ask them to buy anything. Applying through Nm7 is always free for candidates.',
      'No unfair conditions, such as “male only” or an age limit the law does not allow.',
      'Close a job as soon as it is filled.',
    ], 'We check new jobs for scam signs and unfair wording, with our rules and AI. We may hold a job for review, ask you to change it, or remove it. Repeated or serious breaks can close the account. Candidates can report a job to us.']],
    ['Job removal', [jobRemoval, 'You can close or remove your own jobs at any time from your company dashboard.']],
    ['Candidate data: only for hiring', [[
      'Use what you see about candidates — in Hire now, Ready to join, applications, skill checks and drive days — only to hire for the job they applied to or were invited for.',
      'Never sell, rent or give candidate data to anyone else, and never add it to other lists or databases.',
      'Never send candidates spam, marketing or messages that are not about the job.',
      'Share candidate data only with people in your team who are hiring for that job, keep it safe, and delete what you downloaded when you no longer need it for hiring or when the candidate asks.',
      'A candidate’s email and phone are shown only after they accept your invite or after you shortlist them. Don’t try to find them another way.',
    ], 'Under the Digital Personal Data Protection Act, 2023 you are responsible for the candidate data you take out of Nm7.']],
    ['Applications sent by Auto Apply', ['Some applications are sent by Nm7 Auto Apply on behalf of a candidate who agreed to it, from their own apply address on apply.nm7.si. Replies to that address reach the candidate. Each email has a one-click link to stop Auto Apply emails to your address or your whole domain.', 'If you connect your own hiring system (for example Zoho Recruit, Greenhouse or Lever), we keep its key encrypted and use it only to deliver applications and read their status. You can disconnect it at any time.']],
    ['Drive days and colleges', [[
      'A college or organization sees only the members who joined its group with consent, and only what they chose to share. Use it only for placement support, printing and your own placement reports.',
      'Don’t upload ID numbers (such as Aadhaar or PAN) in roll lists; Nm7 refuses them.',
      'On a drive day, students check in with the code shown in the room. There is no location tracking. Companies at a drive see only the students and resumes the college shares with them.',
      'Recruiters you invite can see the resumes you share with them. Invite only people who are hiring, and remove them when the drive is over.',
      'Students can change their shared resume or leave your group at any time.',
    ]]],
    ['Demo accounts', ['The demo company and the demo college hold made-up people only, so you can try Nm7. Do not put real people’s data in them. They can be reset or removed at any time, and they never appear on the job board.']],
    ['Plans and payments', ['For companies, posting jobs and the hiring tools are free today; Nm7 takes no payment from companies. If that changes, we will show the price before you pay.', <>{pricesShown() ? 'Colleges and organizations can use the Free plan, or buy a Drive, Campus or Custom plan at the price shown when buying.' : 'Colleges and organizations can use the Free plan. For bigger drives and placements, talk to us; nothing is charged without a written quote first.'} Payment is through {PROMISES.paymentProvider}, or by bank transfer against our proforma invoice. Plans do not renew by themselves. Refunds follow our <Link key="r" to="/refund-policy">Refund &amp; Cancellation Policy</Link>.</>]],
    ['Things you must not do', [['Post fake jobs, or jobs that are really a sale, a course or a scheme.', 'Copy, scrape or download candidate data in bulk outside the tools Nm7 gives you.', 'Contact candidates to sell them something.', 'Pretend to be another company, or let someone outside your organization use your account.']]],
    ['Ending and changes', [`You can close your account by writing to ${L.email}. We may suspend or close an account that breaks these terms; we will tell you why unless the law stops us. If we change these terms in a way that matters, we tell your account’s main admin by email at least 7 days before.`]],
    ['Liability', ['To the extent the law allows, our total liability for any claim is limited to the amount you paid Nm7 in the 12 months before it. Nm7 does not promise that you will find candidates, or that a candidate will join or stay.']],
    ['Law and disputes', [`Indian law applies. Courts in ${L.courts} have jurisdiction. Please contact us first — most problems are solved quickly.`]],
    ['Grievances and contact', grievance],
  ]} />;
}

export function DeliveryPolicy() {
  return <Page title="Delivery Policy" intro="Nm7 sells digital services. Nothing is shipped to a physical address." sections={[
    ['How you receive your order', ['Everything is delivered digitally: in your dashboard on Nm7, with an email when something is ready. Final resumes download as PDF and Word and stay in My resumes.']],
    ['Timelines', [[`${PLANS.diy.name}, packs and the annual pass: unlocked as soon as the payment is confirmed.`, `${PLANS.expert.name} and ${PLANS.launch.name}: first draft within ${PROMISES.delivery} of completing the intake questions; revisions usually within 24 hours of your comments.`, `${ADDONS.express.name}: first draft within 24 hours of buying it.`, `Mentor calls (${PLANS.launch.name}): booked at a time you pick from three your expert offers.`]]],
    ['If we are late', [<>You get a full refund automatically — see our <Link key="r" to="/refund-policy">Refund &amp; Cancellation Policy</Link>.</>]],
    ['Contact', [join(' · ', L.email, L.hours)]],
  ]} />;
}

export function ExpertTerms() {
  return <Page title="Expert Terms" intro={`These terms apply to resume experts working on ${L.site}, in addition to the Terms of Service.`} sections={[
    ['Joining', ['You apply with a profile, go through a review and complete a short test task. We approve experts who meet our quality bar; we may decline without giving detailed reasons.', 'You are an independent professional, not an employee of ' + L.company + '.']],
    ['Taking orders', [['Offers must be accepted within 30 minutes or they go to another expert.', `Deliver the first draft within ${PROMISES.delivery} of the customer completing the intake. Late delivery means an automatic full refund to the customer and no payout for that order.`, 'If a customer raises a quality complaint, you do one free re-do within 24 hours.', 'Set your weekly capacity, working days and hours, and use holiday mode when you are away.']]],
    ['Quality and honesty', [['Use only facts the customer gives you. Never invent degrees, jobs, numbers or skills — if a fact is missing, mark the gap clearly and ask the customer.', 'Keep layouts ATS-safe and follow the 5-point checklist in the workspace before sending.']]],
    ['Confidentiality', ['Customer resumes and messages are confidential. Do not copy, keep, share or reuse them, and do not contact customers outside Nm7.']],
    ['Fees and payouts', [[`For each order, ${L.company} keeps a platform fee of ${FEES.platformPct}% of the order price, plus GST (${FEES.gstPct}%) on that fee, plus payment transaction charges (about ${FEES.txPct}%).`, `TDS is deducted where Indian tax law requires it${L.tdsRate ? ` (${L.tdsRate})` : ''}.`, `Your earning becomes available when the customer approves the order, or automatically ${PROMISES.autoApproveDays} after delivery.`, `You can withdraw any time; money reaches your bank or UPI in ${PROMISES.withdrawalDays}.`, 'If an order is refunded because of late delivery or a quality failure on your side, you are not paid for it.']]],
    ['Ratings and removal', ['Customers rate every order. We may pause or remove experts with repeated late deliveries, low ratings or any breach of these terms.']],
    ['Contact', [L.email]],
  ]} />;
}

export function Contact() {
  const [params] = useSearchParams();
  const removal = params.get('topic') === 'job-removal'; // round J: the job-removal form
  return (
    <>
      <Header />
      <main id="main" className="container stack g20 legal" style={{ maxWidth: 820, padding: '32px 20px 64px' }}>
        <div className="ph-row"><div className="stack g8"><p className="kicker">Support, complaints and job removal</p><h1 className="display" style={{ fontSize: 36 }}>Contact us</h1></div><PageArt shape="sphere" /></div>
        {removal && <JobRemovalForm link={params.get('job') || ''} />}
        <div className="row g16" style={{ alignItems: 'stretch' }}>
          <section className="card stack g8" style={{ flex: '1 1 300px' }}>
            <strong>Support</strong>
            <span>Email: <a href={`mailto:${L.email}`}>{L.email}</a></span>
            <span className="small muted">{L.hours}</span>
            <span className="small">Have an order? The fastest way is <Link to="/me/help">Help, then Raise an issue</Link> in your dashboard.</span>
          </section>
          <section className="card stack g8" style={{ flex: '1 1 300px' }}>
            <strong>Company</strong>
            <span>{L.company}</span>
            {L.address ? <span data-testid="contact-address">Registered office: {L.address}</span> : <span>{L.city}</span>}
            <strong style={{ marginTop: 8 }}>{L.grievance.name ? 'Grievance Officer' : 'Complaints'}</strong>
            {L.grievance.name
              ? <span>{join(' · ', officer, showPhone(L.grievance.phone))}{(L.grievance.email || L.email) && <> · <a href={`mailto:${L.grievance.email || L.email}`}>{L.grievance.email || L.email}</a></>}</span>
              : <a href={`mailto:${L.grievance.email || L.email}`}>{L.grievance.email || L.email}</a>}
            <span className="small muted">We acknowledge complaints within 48 hours.</span>
            {!removal && <Link className="small" to="/contact?topic=job-removal" data-testid="contact-job-removal">Ask us to remove a job from Nm7</Link>}
          </section>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
