// Live admin: settings (prices, delivery promise), automation rules, team + audit log.
import { useEffect, useState } from 'react';
import { useToast } from '../../../components/ui';
import { passwordIssue, useAuth } from '../../../lib/auth';
import { Chip } from '../../me/kit';
import { Hero, Initial } from './SetupKit';
import { ROLES } from '../roles';
import { Loading, emptyIf, http, useAction, useApi, when } from './common';
import { auditText } from './auditText';
import { PaymentSettings } from './PaymentsSettings';
import { TestUsers } from './TestUsers';
import { SquadAdmin } from './SquadAdmin';
import { FriendReports } from './FriendReports';
import { IcBolt, IcBuilding, IcClock, IcFile, IcHeart, IcHome, IcLock, IcMail, IcSettings, IcShield, IcTrash, IcUser } from '../../../components/icons';
import { actionWords } from '../../../lib/activityWords';

/* ---------- settings & prices ---------- */
// same limits as the server (app/admin/console.py), which checks them again
export const PRICE_MIN = 1;
export const PRICE_MAX = 100000;
/** { 'plans.expert': 'Enter a whole number of rupees', hours: 'Delivery must be 24–168 hours' } */
export function settingsErrors(f) {
  const out = {};
  ['plans', 'addons'].forEach((g) => Object.entries(f[g] || {}).forEach(([k, v]) => {
    const t = String(v.text ?? '').trim();
    if (!/^\d+$/.test(t)) out[`${g}.${k}`] = 'Enter a whole number of rupees';
    else if (Number(t) < PRICE_MIN || Number(t) > PRICE_MAX) out[`${g}.${k}`] = 'Price must be ₹1–₹1,00,000';
  }));
  const h = String(f.hoursText ?? '').trim();
  if (!/^\d+$/.test(h)) out.hours = 'Enter a whole number of hours';
  else if (Number(h) < 24 || Number(h) > 168) out.hours = 'Delivery must be 24–168 hours';
  if (f.companies) {
    const lim = { basicJobsPerWeek: [0, 50], verifiedLiveJobs: [0, 500], verifiedMonths: [1, 36], ipBurst: [2, 50], noReplyDays: [7, 60], applicantMonths: [1, 12] };
    if (Object.entries(lim).some(([k, [lo, hi]]) => !/^\d+$/.test(String(f.companies[k] ?? '').trim()) || Number(f.companies[k]) < lo || Number(f.companies[k]) > hi)) out.companies = 'Company limits must be whole numbers in range';
  }
  if (f.simple?.weights && weightTotal(f) !== 100) out.weights = 'The readiness points must add up to 100';
  if (f.referral) {
    const n = String(f.referral.text ?? '').trim();
    if (!/^\d+$/.test(n) || Number(n) < 1 || Number(n) > 20) out.referral = 'Enter 1–20 friends';
  }
  return out;
}
/** "Salaries page: hidden, 0 of 15 roles ready (Auto)" — what the public sees now, and why (round D1). */
export const salariesLine = (st) => (st ? `Salaries page: ${st.visible ? 'shown' : 'hidden'}, ${st.ready} of ${st.needRoles} roles ready (${{ auto: 'Auto', show: 'Always show', hide: 'Always hide' }[st.mode] || 'Auto'})` : 'Salaries page: status loads with the settings');
const weightTotal = (f) => Object.values(f.simple.weights).reduce((a, v) => a + (/^\d+$/.test(String(v).trim()) ? Number(v) : NaN), 0);

export function LiveSettings() {
  const toast = useToast();
  const st = useApi('/api/admin/settings');
  const owner = useAuth().user?.adminRole === 'owner';
  const [busy, run] = useAction(toast);
  const [f, setF] = useState(null);
  // the form keeps what was typed (text), so a bad value can be explained instead of silently becoming 0
  const toForm = (d) => {
    const g = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, { ...v, text: String(Math.round(v.amount / 100)) }]));
    return { ...d, pricing: { visible: !!d.pricing?.visible }, plans: g(d.plans), addons: g(d.addons), hoursText: String(d.deliveryHours), referral: { ...(d.referral || { on: true, needed: 3 }), text: String(d.referral?.needed ?? 3) }, dailySummary: d.dailySummary || { on: true }, languages: d.languages || { teHi: false }, crawlers: d.crawlers || { aiTraining: true }, integrations: { addressOn: !!d.integrations?.addressOn, sitePasswordOn: !!d.integrations?.sitePasswordOn, platformsOn: !!d.integrations?.platformsOn, googleOn: !!d.integrations?.googleOn, microsoftOn: !!d.integrations?.microsoftOn, testers: (d.integrations?.testers || []).join('\n'), boardsOn: !!d.integrations?.boardsOn, smartReplyOn: !!d.integrations?.smartReplyOn, smartReplyPerDay: String(d.integrations?.smartReplyPerDay ?? 10), profileImportOn: !!d.integrations?.profileImportOn }, simple: { on: true, defaultTeHi: 'simple', defaultOther: 'full', ...(d.simple || {}), weights: Object.fromEntries(Object.entries(d.simple?.weights || { resume: 20, score: 25, linkedin: 10, interview: 15, skills: 20, certs: 10 }).map(([k, v]) => [k, String(v)])) }, seek: { salaryMinJobs: String(d.seek?.salaryMinJobs ?? 20), salariesMinRoles: String(d.seek?.salariesMinRoles ?? 15), salariesMode: d.seek?.salariesMode || 'auto', passScore: String(d.seek?.passScore ?? 60), collectorAiDaily: String(d.seek?.collectorAiDaily ?? 3000), nonitSourcesOn: !!d.seek?.nonitSourcesOn, collectorSourcesOff: d.seek?.collectorSourcesOff || [], collectorSources: d.seek?.collectorSources || [] }, hire: { on: d.hire?.on ?? true, confirmDays: String(d.hire?.confirmDays ?? 7), freeShortlists: String(d.hire?.freeShortlists ?? 20), shortlistsPerHour: String(d.hire?.shortlistsPerHour ?? 20), invitesPerDay: String(d.hire?.invitesPerDay ?? 60), replyHours: String(d.hire?.replyHours ?? 24) }, jobChecks: { blocked: (d.jobChecks?.blocked || []).join('\n'), scam: (d.jobChecks?.scam || []).join('\n') }, companies: Object.fromEntries(Object.entries({ noReplyDays: 14, applicantMonths: 12, ...(d.companies || { basicJobsPerWeek: 1, verifiedLiveJobs: 3, verifiedMonths: 12, ipBurst: 3 }) }).map(([k, v]) => [k, String(v)])) };
  };
  useEffect(() => { if (st.data) setF(toForm(st.data)); }, [st.data]);
  const errs = f ? settingsErrors(f) : {};
  const row = (group, k) => {
    const v = f[group][k];
    const set = (patch) => setF({ ...f, [group]: { ...f[group], [k]: { ...v, ...patch } } });
    const err = errs[`${group}.${k}`];
    return (
      <tr key={k}>
        <td className="small">{v.name}</td>
        <td>
          <label className="sr-only" htmlFor={`pr-${k}`}>{v.name} price in rupees</label>
          <input id={`pr-${k}`} className="input" type="number" inputMode="numeric" min={PRICE_MIN} max={PRICE_MAX} step={1} style={{ height: 38, width: 130 }} value={v.text}
            aria-invalid={err ? 'true' : undefined} aria-describedby={err ? `pr-${k}-err` : undefined} onChange={(e) => set({ text: e.target.value })} />
          {err && <div id={`pr-${k}-err`} className="error">{err}</div>}
        </td>
        <td><label className="row g4 small"><input type="checkbox" checked={v.active} onChange={(e) => set({ active: e.target.checked })} />On sale</label></td>
      </tr>
    );
  };
  const save = () => run(async () => {
    const pick = (g) => Object.fromEntries(Object.entries(f[g]).map(([k, v]) => [k, { amount: Number(v.text) * 100, active: v.active }]));
    const r = await http('/api/admin/settings', { method: 'PUT', body: { pricing: { visible: f.pricing.visible }, plans: pick('plans'), addons: pick('addons'), deliveryHours: Number(f.hoursText), referral: { on: f.referral.on, needed: Number(f.referral.text) }, dailySummary: f.dailySummary, languages: f.languages, crawlers: f.crawlers, integrations: { addressOn: f.integrations.addressOn, sitePasswordOn: f.integrations.sitePasswordOn, platformsOn: f.integrations.platformsOn, googleOn: f.integrations.googleOn, microsoftOn: f.integrations.microsoftOn, testers: f.integrations.testers.split('\n').map((x) => x.trim()).filter(Boolean), boardsOn: f.integrations.boardsOn, smartReplyOn: f.integrations.smartReplyOn, smartReplyPerDay: Number(f.integrations.smartReplyPerDay), profileImportOn: f.integrations.profileImportOn }, simple: { ...f.simple, weights: Object.fromEntries(Object.entries(f.simple.weights).map(([k, v]) => [k, Number(v)])) }, companies: Object.fromEntries(Object.entries(f.companies).map(([k, v]) => [k, Number(v)])), seek: { salaryMinJobs: Number(f.seek.salaryMinJobs), salariesMinRoles: Number(f.seek.salariesMinRoles), salariesMode: f.seek.salariesMode, passScore: Number(f.seek.passScore), collectorAiDaily: Number(f.seek.collectorAiDaily), nonitSourcesOn: f.seek.nonitSourcesOn, collectorSourcesOff: f.seek.collectorSourcesOff }, hire: { on: f.hire.on, confirmDays: Number(f.hire.confirmDays), freeShortlists: Number(f.hire.freeShortlists), shortlistsPerHour: Number(f.hire.shortlistsPerHour), invitesPerDay: Number(f.hire.invitesPerDay), replyHours: Number(f.hire.replyHours) }, jobChecks: { blocked: f.jobChecks.blocked.split('\n').map((x) => x.trim()).filter(Boolean), scam: f.jobChecks.scam.split('\n').map((x) => x.trim()).filter(Boolean) } } });
    setF(toForm(r)); st.reload();
  }, 'Saved — new orders use these prices');
  return (
    <>
      <Hero icon={<IcSettings />} title="Settings & prices" sub="Prices include GST. Changes apply to new checkouts at once and are written to the audit log." />
      <PaymentSettings />
      <Loading st={st}>{() => f && (
        <div className="as-settings">
          <nav className="as-index" aria-label="Settings sections">
            {['Plans', 'Add-ons', 'Delivery promise', 'Daily summary', 'Integrations', 'Languages', 'Search and AI crawlers', 'Easy dashboard', 'Company limits', 'Job seekers', 'Job collector', 'Hire in 60 minutes', 'Safe job posting', 'Referral rewards', 'Squad invites'].map((t) => <a key={t} href={`#set-${t.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`}>{t}</a>)}
          </nav>
          <div className="as-sections">
          <section className="mcard as-sec" id="set-plans" aria-label="Plans">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true">₹</span><span className="mcard-ht"><h2 className="mcard-title">Plans</h2></span></header>
            <label className="row g8 small"><input type="checkbox" checked={f.pricing.visible} onChange={(e) => setF({ ...f, pricing: { visible: e.target.checked } })} data-testid="pricing-visible" /><strong>Pricing visible</strong></label>
            <span className="xs muted" data-testid="pricing-visible-help">Off (the default): no prices anywhere on the site, nothing is for sale, downloads and the Tailor, Interview and LinkedIn packs are free, Expert rewrite and Career Launch are hidden, and colleges see “Talk to us”. AI features keep their daily limit per person. On: the prices and plans below come back at once. pricing.md and llms-full.txt update at the next website deploy.</span>
            <table className="table"><thead><tr><th>Plan</th><th>Price (₹)</th><th /></tr></thead><tbody>{Object.keys(f.plans).map((k) => row('plans', k))}</tbody></table>
          </section>
          <section className="mcard as-sec" id="set-add-ons" aria-label="Add-ons">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true">+</span><span className="mcard-ht"><h2 className="mcard-title">Add-ons</h2></span></header>
            <table className="table"><thead><tr><th>Add-on</th><th>Price (₹)</th><th /></tr></thead><tbody>{Object.keys(f.addons).map((k) => row('addons', k))}</tbody></table>
          </section>
          <section className="mcard as-sec" id="set-delivery-promise" aria-label="Delivery promise">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcClock /></span><span className="mcard-ht"><h2 className="mcard-title">Delivery promise</h2></span></header>
            <label className="row g8 small">First draft within <input className="input" type="number" inputMode="numeric" min={24} max={168} step={1} aria-label="Delivery hours" style={{ height: 38, width: 90 }} value={f.hoursText}
              aria-invalid={errs.hours ? 'true' : undefined} aria-describedby={errs.hours ? 'dh-err' : undefined} onChange={(e) => setF({ ...f, hoursText: e.target.value })} /> hours (24–168). Express add-on is always 24 hours.</label>
            {errs.hours && <span id="dh-err" className="error">{errs.hours}</span>}
          </section>
          <section className="mcard as-sec" id="set-daily-summary" aria-label="Daily summary" data-testid="daily-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcMail /></span><span className="mcard-ht"><h2 className="mcard-title">Daily summary</h2></span></header>
            <label className="row g8 small"><input type="checkbox" checked={f.dailySummary.on} onChange={(e) => setF({ ...f, dailySummary: { on: e.target.checked } })} data-testid="daily-on" />Email the Owner admins yesterday’s numbers every day at 8:00 IST (new users, resumes, orders, revenue, codes used, new organizations, server errors)</label>
            <span className="xs muted">The Dashboard’s “Today so far” card has a Share to WhatsApp button for sending the numbers from your phone.</span>
          </section>
          <section className="mcard as-sec" id="set-integrations" aria-label="Integrations" data-testid="int-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcMail /></span><span className="mcard-ht"><h2 className="mcard-title">Integrations</h2></span></header>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.addressOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, addressOn: e.target.checked } })} data-testid="int-address-switch" />Nm7 application address for everyone (name.x7k2@apply.nm7.si on company job sites)</label>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.sitePasswordOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, sitePasswordOn: e.target.checked } })} data-testid="int-sitepw-switch" />Saved password for company job sites, and the Chrome helper filling it, for everyone (needs SITE_PASSWORD_MASTER_KEY on the server)</label>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.platformsOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, platformsOn: e.target.checked } })} data-testid="int-platforms-switch" />Job platforms card for everyone (paste a Naukri, Foundit, Hirist, IIMjobs or Instahyre job, get an apply kit, track it)</label>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.googleOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, googleOn: e.target.checked } })} data-testid="int-google-switch" />Gmail and Google Calendar for everyone (read-only job mail, interviews added on tap)</label>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.microsoftOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, microsoftOn: e.target.checked } })} data-testid="int-microsoft-switch" />Outlook mail and calendar for everyone (read-only job mail, interviews added on tap)</label>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.profileImportOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, profileImportOn: e.target.checked } })} data-testid="int-import-switch" />Profile import for everyone (LinkedIn PDF, Naukri file, public GitHub; the person ticks each change)</label>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.smartReplyOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, smartReplyOn: e.target.checked } })} data-testid="int-reply-switch" />Draft a reply in Replies for everyone (AI draft; the person edits it and taps Send)</label>
            <label className="field"><span className="label small">Replies one person may send a day</span>
              <input className="input" inputMode="numeric" value={f.integrations.smartReplyPerDay} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, smartReplyPerDay: e.target.value.replace(/\D/g, '').slice(0, 2) } })} data-testid="int-reply-perday" /></label>
            <label className="field"><span className="label small">Testers while these are off (one email a line)</span>
              <textarea className="input" rows={3} value={f.integrations.testers} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, testers: e.target.value } })} data-testid="int-address-testers" /></label>
            <span className="xs muted">The testers get every switch that is off. Off: people see “Coming soon” on /me/integrations (testers get it), and no mail is accepted for anyone else. Mail also needs the apply.nm7.si setup in Resend (docs/integrations/apply-mail-setup.md). Gmail / Outlook also need the Google and Microsoft app keys on Render (docs/integrations/google-microsoft-setup.md); without them those cards stay “Coming soon”.</span>
            <label className="row g8 small"><input type="checkbox" checked={f.integrations.boardsOn} onChange={(e) => setF({ ...f, integrations: { ...f.integrations, boardsOn: e.target.checked } })} data-testid="int-boards-switch" />Read public company job boards once a day (only companies approved in Admin, Integrations)</label>
            <span className="xs muted">Off: nothing is read and the Job sources card says “Coming soon”. Approve companies first in <a href="/admin/integrations">Admin, Integrations</a>.</span>
          </section>
          <section className="mcard as-sec" id="set-languages" aria-label="Languages" data-testid="lang-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true">అ</span><span className="mcard-ht"><h2 className="mcard-title">Languages</h2></span></header>
            <label className="row g8 small"><input type="checkbox" checked={f.languages.teHi} onChange={(e) => setF({ ...f, languages: { teHi: e.target.checked } })} data-testid="langs-on" />Show Telugu and Hindi</label>
            <span className="xs muted">Off: no language switch on any page, the easy dashboard doesn’t ask for a language, and voice, emails and alerts are in English. People’s saved Telugu / Hindi choices are kept and come back when this is on. Turn it on once a native speaker has checked the translations (docs/translations-review.csv).</span>
          </section>
          <section className="mcard as-sec" id="set-search-and-ai-crawlers" aria-label="Search and AI crawlers" data-testid="crawler-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcSettings /></span><span className="mcard-ht"><h2 className="mcard-title">Search and AI crawlers</h2></span></header>
            {/* robots.txt (round P4/G5): one switch for AI training crawlers; AI search bots are always allowed on public pages */}
            <label className="row g8 small"><input type="checkbox" checked={f.crawlers.aiTraining} onChange={(e) => setF({ ...f, crawlers: { aiTraining: e.target.checked } })} data-testid="crawlers-training" />Allow AI training crawlers</label>
            <span className="xs muted">On (the default): GPTBot, ClaudeBot, Google-Extended, CCBot and Applebot-Extended may read Nm7’s public pages. Off: robots.txt tells them to keep out of the whole site. Search engines and AI search assistants (ChatGPT search, Perplexity, Claude, Bing) can always read public pages. Accounts, dashboards and private links are closed to every bot either way. nm7.si/robots.txt follows this within about 10 minutes.</span>
          </section>
          <section className="mcard as-sec" id="set-easy-dashboard" aria-label="Easy dashboard" data-testid="simple-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcHome /></span><span className="mcard-ht"><h2 className="mcard-title">Easy dashboard</h2></span></header>
            <span className="small muted">Big buttons, voice and English / Telugu / Hindi at /me/simple. Everyone can switch between Simple and Full at the top of their dashboard; a college can make Simple its students’ default (Organization &gt; Groups).</span>
            <label className="row g8 small"><input type="checkbox" checked={f.simple.on} onChange={(e) => setF({ ...f, simple: { ...f.simple, on: e.target.checked } })} data-testid="simple-on" />Offer the simple dashboard (off: everyone gets the full dashboard)</label>
            {[['defaultTeHi', 'People who picked Telugu or Hindi start with'], ['defaultOther', 'Everyone else starts with']].map(([k, label]) => (
              <label key={k} className="row g8 small">{label}
                <select className="input" style={{ height: 38, width: 'auto' }} value={f.simple[k]} onChange={(e) => setF({ ...f, simple: { ...f.simple, [k]: e.target.value } })} data-testid={`simple-${k}`}>
                  <option value="simple">Simple</option><option value="full">Full</option>
                </select></label>
            ))}
            <span className="small">Job readiness score: points for each part (they must add up to 100; now {Number.isNaN(weightTotal(f)) ? "—" : weightTotal(f)})</span>
            <div className="as-fieldgrid">{[['resume', 'Resume complete'], ['score', 'Resume score'], ['linkedin', 'LinkedIn link'], ['interview', 'Interview practice'], ['skills', 'Skills for the chosen jobs'], ['certs', 'Certificates']].map(([k, label]) => (
              <label key={k} className="row g8 small">{label} <input className="input" type="number" inputMode="numeric" min={0} max={100} step={1} style={{ height: 38, width: 80 }} value={f.simple.weights[k]} data-testid={`ready-w-${k}`}
                aria-invalid={errs.weights ? 'true' : undefined} aria-describedby={errs.weights ? 'rw-err' : undefined} onChange={(e) => setF({ ...f, simple: { ...f.simple, weights: { ...f.simple.weights, [k]: e.target.value } } })} /></label>
            ))}</div>
            {errs.weights && <span id="rw-err" className="error">{errs.weights}</span>}
          </section>
          <section className="mcard as-sec" id="set-company-limits" aria-label="Company limits" data-testid="company-limits">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcBuilding /></span><span className="mcard-ht"><h2 className="mcard-title">Company limits</h2></span></header>
            <span className="small muted">What companies may post by trust level (Admin &gt; Companies). Basic: the emails are confirmed. Verified: approved by our team.</span>
            <div className="as-fieldgrid">{[['basicJobsPerWeek', 'Basic: jobs a week', 0, 50], ['verifiedLiveJobs', 'Verified: live jobs at a time', 0, 500], ['verifiedMonths', 'Verified lasts (months)', 1, 36], ['ipBurst', 'Flag sign-ups from one address within 2 hours, from', 2, 50], ['noReplyDays', 'Close an Nm7 application the company hasn’t answered after (days)', 7, 60], ['applicantMonths', 'Companies see an applicant for (months, at most 12)', 1, 12]].map(([k, label, lo, hi]) => (
              <label key={k} className="row g8 small">{label} <input className="input" type="number" inputMode="numeric" min={lo} max={hi} step={1} style={{ height: 38, width: 90 }} value={f.companies[k]} data-testid={`co-${k}`} onChange={(e) => setF({ ...f, companies: { ...f.companies, [k]: e.target.value } })} /></label>
            ))}</div>
          </section>
          <section className="mcard as-sec" id="set-job-seekers" aria-label="Job seekers" data-testid="seek-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcUser /></span><span className="mcard-ht"><h2 className="mcard-title">Job seekers</h2></span></header>
            <span className="small muted">The salary guide shows a range only when at least this many real jobs (not demo, last 90 days) have a salary; otherwise it says “Not enough data yet”. “Skill verified” needs the official skill check at or above the pass mark, and the learning path project sent.</span>
            <span className="small" data-testid="seek-salaries-status">{salariesLine(f.salariesStatus)}</span>
            <label className="row g8 small">Salaries page <select className="input" style={{ height: 38, width: 160 }} value={f.seek.salariesMode} data-testid="seek-salaries-mode" onChange={(e) => setF({ ...f, seek: { ...f.seek, salariesMode: e.target.value } })}><option value="auto">Auto (by the rule below)</option><option value="show">Always show</option><option value="hide">Always hide</option></select></label>
            <label className="row g8 small">Roles that must be ready to show it <input className="input" type="number" inputMode="numeric" min={1} max={100} step={1} style={{ height: 38, width: 90 }} value={f.seek.salariesMinRoles} data-testid="seek-min-roles" onChange={(e) => setF({ ...f, seek: { ...f.seek, salariesMinRoles: e.target.value } })} /></label>
            <label className="row g8 small">Jobs with pay a role needs (live or last 90 days) <input className="input" type="number" inputMode="numeric" min={3} max={1000} step={1} style={{ height: 38, width: 90 }} value={f.seek.salaryMinJobs} data-testid="seek-min-jobs" onChange={(e) => setF({ ...f, seek: { ...f.seek, salaryMinJobs: e.target.value } })} /></label>
            <label className="row g8 small">Skill check pass mark for “Skill verified” (%) <input className="input" type="number" inputMode="numeric" min={30} max={100} step={1} style={{ height: 38, width: 90 }} value={f.seek.passScore} data-testid="seek-pass" onChange={(e) => setF({ ...f, seek: { ...f.seek, passScore: e.target.value } })} /></label>
          </section>
          <section className="mcard as-sec" id="set-job-collector" aria-label="Job collector" data-testid="collector-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true">⟳</span><span className="mcard-ht"><h2 className="mcard-title">Job collector</h2></span></header>
            <span className="small muted">AI summaries a day for the morning job collector. Jobs over the limit wait in Admin &gt; Jobs for review.</span>
            <span className="small" data-testid="collector-ai-today">Used today: {Number(f.collectorAiToday || 0).toLocaleString('en-IN')} of {Number(f.seek.collectorAiDaily || 0).toLocaleString('en-IN')}</span>
            <label className="row g8 small">AI summaries a day <input className="input" type="number" inputMode="numeric" min={0} max={20000} step={100} style={{ height: 38, width: 110 }} value={f.seek.collectorAiDaily} data-testid="collector-ai-daily" onChange={(e) => setF({ ...f, seek: { ...f.seek, collectorAiDaily: e.target.value } })} /></label>
            <span className="small muted">More non-IT jobs: public job lists of big employers (warehouse, delivery, customer support, nursing, factory). Read politely, robots.txt first. Off: their jobs are not taken.</span>
            <label className="row g8 small"><input type="checkbox" checked={f.seek.nonitSourcesOn} onChange={(e) => setF({ ...f, seek: { ...f.seek, nonitSourcesOn: e.target.checked } })} data-testid="nonit-on" />Take jobs from the non-IT sources</label>
            <div className="as-fieldgrid" data-testid="nonit-sources">{(f.seek.collectorSources || []).map((x) => (
              <label key={x.key} className="row g8 small"><input type="checkbox" disabled={!f.seek.nonitSourcesOn} checked={!f.seek.collectorSourcesOff.includes(x.key)} onChange={(e) => setF({ ...f, seek: { ...f.seek, collectorSourcesOff: e.target.checked ? f.seek.collectorSourcesOff.filter((k) => k !== x.key) : [...f.seek.collectorSourcesOff, x.key] } })} data-testid={`nonit-${x.key}`} />{x.employer} ({x.sector})</label>
            ))}</div>
          </section>
          <section className="mcard as-sec" id="set-hire-in-60-minutes" aria-label="Hire in 60 minutes" data-testid="hire-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcBolt /></span><span className="mcard-ht"><h2 className="mcard-title">Hire in 60 minutes</h2></span></header>
            <span className="small muted">Candidates can say they are ready to join now (/me/hire). They stay visible to companies hiring now for the days below, then one tap (in the app or the reminder email) keeps them visible again. Off: nobody can turn it on, and nobody is shown.</span>
            <label className="row g8 small"><input type="checkbox" checked={f.hire.on} onChange={(e) => setF({ ...f, hire: { ...f.hire, on: e.target.checked } })} data-testid="hire-on" />Offer “Ready to join”</label>
            <label className="row g8 small">Ask “Still ready?” every (days) <input className="input" type="number" inputMode="numeric" min={1} max={30} step={1} style={{ height: 38, width: 80 }} value={f.hire.confirmDays} data-testid="hire-days" onChange={(e) => setF({ ...f, hire: { ...f.hire, confirmDays: e.target.value } })} /></label>
            <div className="as-fieldgrid">{[['freeShortlists', 'Instant shortlists free a month, per company (roles)', 0, 10000], ['shortlistsPerHour', 'Instant shortlists a company may run an hour', 1, 1000], ['invitesPerDay', 'Invites a company may send a day', 0, 5000], ['replyHours', 'Reliability: an invite answered within (hours) is a quick reply', 1, 168]].map(([k, label, lo, hi]) => (
              <label key={k} className="row g8 small">{label} <input className="input" type="number" inputMode="numeric" min={lo} max={hi} step={1} style={{ height: 38, width: 90 }} value={f.hire[k]} data-testid={`hire-${k}`} onChange={(e) => setF({ ...f, hire: { ...f.hire, [k]: e.target.value } })} /></label>
            ))}</div>
            <span className="xs muted">Beyond the free roles a month, instant shortlists are a paid company feature: Admin &gt; Plans &gt; Company hiring (open to every Verified company unless you untick it).</span>
          </section>
          <section className="mcard as-sec" id="set-safe-job-posting" aria-label="Safe job posting" data-testid="job-checks">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcShield /></span><span className="mcard-ht"><h2 className="mcard-title">Safe job posting</h2></span></header>
            <span className="small muted">Checked on every job a company posts. One phrase per line; case and punctuation don’t matter.</span>
            <label className="field"><span className="label">Unfair wording: the job can’t be posted</span>
              <textarea className="input" rows={6} value={f.jobChecks.blocked} onChange={(e) => setF({ ...f, jobChecks: { ...f.jobChecks, blocked: e.target.value } })} data-testid="checks-blocked" /></label>
            <label className="field"><span className="label">Scam signs: the job waits for review in Admin &gt; Jobs</span>
              <textarea className="input" rows={6} value={f.jobChecks.scam} onChange={(e) => setF({ ...f, jobChecks: { ...f.jobChecks, scam: e.target.value } })} data-testid="checks-scam" /></label>
          </section>
          <section className="mcard as-sec" id="set-referral-rewards" aria-label="Referral rewards" data-testid="ref-settings">
            <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcHeart /></span><span className="mcard-ht"><h2 className="mcard-title">Referral rewards</h2></span></header>
            <span className="small muted">When enough invited friends sign up, confirm their email and build a resume with their name, the inviter’s downloads unlock free (the same unlock as paying for the resume plan). One reward per account; the inviter’s own device or network and throwaway emails don’t count.</span>
            <label className="row g8 small"><input type="checkbox" checked={f.referral.on} onChange={(e) => setF({ ...f, referral: { ...f.referral, on: e.target.checked } })} data-testid="ref-on" />Give referral rewards</label>
            <label className="row g8 small">Friends needed <input className="input" type="number" inputMode="numeric" min={1} max={20} step={1} style={{ height: 38, width: 80 }} value={f.referral.text} data-testid="ref-needed"
              aria-invalid={errs.referral ? 'true' : undefined} aria-describedby={errs.referral ? 'rf-err' : undefined} onChange={(e) => setF({ ...f, referral: { ...f.referral, text: e.target.value } })} /></label>
            {errs.referral && <span id="rf-err" className="error">{errs.referral}</span>}
          </section>
          <div className="as-savebar">
            <button type="button" className="btn btn-signal" disabled={busy || Object.keys(errs).length > 0} onClick={save}>Save settings</button>
            {Object.keys(errs).length > 0 ? <span className="small" role="status" style={{ color: 'var(--danger)' }}>Fix the {Object.keys(errs).length === 1 ? 'value' : `${Object.keys(errs).length} values`} marked above to save.</span>
              : <span className="xs muted">One save for every section on this page.</span>}
          </div>
          <ReferralRewards />
          <SquadAdmin />
          <FriendReports />
          {owner && <SampleCleanup />}
          {owner && <TestUsers />}
          </div>
        </div>
      )}</Loading>
    </>
  );
}

/* ---------- referral rewards given (see, revoke) ---------- */
export function ReferralRewards() {
  const toast = useToast();
  const st = useApi('/api/admin/referral-rewards');
  const [busy, run] = useAction(toast);
  const revoke = (r) => run(async () => {
    const note = window.prompt(`Revoke ${r.name}’s referral reward? Their downloads lock again. Note (optional):`, '');
    if (note === null) return;
    await http(`/api/admin/referral-rewards/${r.userId}/revoke`, { method: 'POST', body: { note } });
    st.reload();
  }, 'Reward revoked');
  return (
    <section className="mcard as-sec" id="set-referral-rewards-given" aria-label="Referral rewards given" data-testid="ref-rewards">
      <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcHeart /></span><span className="mcard-ht"><h2 className="mcard-title">Referral rewards given</h2></span></header>
      <Loading st={st}>{(rows) => (rows.length === 0 ? <span className="small muted">No rewards yet.</span> : (
        <div style={{ overflowX: 'auto' }}>
          <table className="table mtable"><thead><tr><th>Customer</th><th>Given</th><th>Friends</th><th /></tr></thead>
            <tbody>{rows.map((r) => (
              <tr key={r.userId} data-testid="ref-row">
                <td className="small"><span className="as-name"><Initial name={r.name} small /><span>{r.name}<div className="xs muted" style={{ overflowWrap: 'anywhere' }}>{r.email}</div></span></span></td>
                <td className="small" data-label="Given">{new Date(r.at).toLocaleDateString('en-IN')}</td>
                <td className="small as-num" data-label="Friends">{r.friends}</td>
                <td>{r.revokedAt ? <span className="badge b-neutral" title={r.note}>Revoked</span> : <button type="button" className="btn btn-outline" style={{ minHeight: 32 }} disabled={busy} onClick={() => revoke(r)} data-testid="ref-revoke">Revoke</button>}</td>
              </tr>
            ))}</tbody></table>
        </div>
      ))}</Loading>
    </section>
  );
}

/* ---------- one-time sample-data cleanup (owner only) ---------- */
// Older builder versions saved the example person's details (Sai Varsha) into real resumes. "Check" is a dry run:
// it lists the resumes and the fields it would clear. "Remove sample values" clears exactly those values, nothing else.
export function SampleCleanup() {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [found, setFound] = useState(null);
  const [done, setDone] = useState(null);
  const call = (dryRun) => http('/api/admin/maintenance/sample-cleanup', { method: 'POST', body: { dryRun, ids: dryRun ? undefined : found.resumes.map((r) => r.id) } });
  return (
    <section className="mcard as-sec" id="set-sample-data-cleanup" aria-label="Sample data cleanup" data-testid="sample-cleanup">
      <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcTrash /></span><span className="mcard-ht"><h2 className="mcard-title">Sample data cleanup</h2></span></header>
      <span className="small muted">Finds resumes that still hold the example person’s details (Sai Varsha) from an older version of the builder. Check first; removing clears only those exact values.</span>
      <div className="row g8">
        <button type="button" className="btn btn-outline" disabled={busy} onClick={() => run(async () => { setDone(null); setFound(await call(true)); })}>Check (dry run)</button>
        {found?.count > 0 && !done && <button type="button" className="btn btn-ink" disabled={busy} onClick={() => run(async () => { setDone(await call(false)); setFound(null); }, 'Sample values removed')}>Remove sample values from {found.count} resume{found.count === 1 ? '' : 's'}</button>}
      </div>
      {found && <div role="status" className="small" data-testid="sample-scan">{found.count === 0 ? 'No resumes hold sample data.' : `${found.count} resume${found.count === 1 ? '' : 's'} hold sample data:`}
        {found.count > 0 && <ul className="xs mono">{found.resumes.map((r) => <li key={r.id}>{r.id} · {r.fields.join(', ')}</li>)}</ul>}</div>}
      {done && <div role="status" className="small" data-testid="sample-done">Cleaned {done.count} resume{done.count === 1 ? '' : 's'}.</div>}
    </section>
  );
}

/* ---------- automation ---------- */
export function LiveAutomation() {
  const toast = useToast();
  const st = useApi('/api/admin/automation');
  const [busy, run] = useAction(toast);
  const [vals, setVals] = useState({});
  return (
    <>
      <Hero icon={<IcBolt />} title="Automation" sub="Rules the server runs every 10 minutes while it’s awake (the free server sleeps when nobody uses the site)."
        stats={st.data ? [['Rules on', st.data.filter((r) => r.on).length, 'ok'], ['Rules off', st.data.filter((r) => !r.on).length], ['Items acted on so far', st.data.reduce((t, r) => t + (r.acted || 0), 0), 'accent']] : null} right={
        <button type="button" className="btn btn-outline" disabled={busy} onClick={() => run(async () => { const r = await http('/api/admin/automation/run', { method: 'POST' }); st.reload(); return r; }, 'Rules ran now')}>Run now</button>} />
      <Loading st={st}>{(rules) => (
        <div className="as-rules">{rules.map((r) => (
          <section key={r.id} className={`as-rule${r.on ? ' is-on' : ''}`} aria-label={r.label}>
            <div className="as-rule-top">
              <span className="mcard-ic violet" aria-hidden="true"><IcBolt /></span>
              <span className="stack g4" style={{ flex: 1, minWidth: 0 }}>
                <strong className="small">{r.label} <input className="input" inputMode="numeric" aria-label={`${r.label} (${r.unit})`} style={{ height: 36, width: 70, display: 'inline-block' }} value={vals[r.id] ?? r.value} onChange={(e) => setVals({ ...vals, [r.id]: e.target.value.replace(/\D/g, '') })} /> {r.unit}</strong>
                <Chip tone={r.on ? 'ok' : 'neutral'}>{r.on ? 'Running' : 'Paused'}</Chip>
              </span>
            </div>
            <div className="as-rule-foot">
            <span className="xs faint">Last run {when(r.lastRun)} · acted on {r.acted} item(s) so far</span>
            <span className="row g8">
            <label className="row g8 small"><input type="checkbox" role="switch" checked={r.on} disabled={busy} onChange={(e) => run(async () => { await http(`/api/admin/automation/${r.id}`, { method: 'PUT', body: { on: e.target.checked, value: Number(vals[r.id] ?? r.value) || 1 } }); st.reload(); }, e.target.checked ? 'Rule on' : 'Rule off')} />{r.on ? 'On' : 'Off'}</label>
            <button type="button" className="btn btn-outline" style={{ minHeight: 36 }} disabled={busy || vals[r.id] == null || Number(vals[r.id]) === r.value || !Number(vals[r.id])} onClick={() => run(async () => { await http(`/api/admin/automation/${r.id}`, { method: 'PUT', body: { on: r.on, value: Number(vals[r.id]) } }); setVals({ ...vals, [r.id]: undefined }); st.reload(); }, 'Saved')}>Save</button>
            </span>
            </div>
          </section>
        ))}</div>
      )}</Loading>
    </>
  );
}

/* ---------- team & audit log ---------- */
export function LiveTeam() {
  const toast = useToast();
  const { user } = useAuth();
  const st = useApi('/api/admin/team');
  const [busy, run] = useAction(toast);
  const [f, setF] = useState({ name: '', email: '', role: 'support', password: '' });
  const [created, setCreated] = useState(null);
  const [action, setAction] = useState(''); // what's typed
  const [filter, setFilter] = useState(''); // what's asked for: 300 ms after typing stops, not on every key
  useEffect(() => { const t = setTimeout(() => setFilter(action.trim()), 300); return () => clearTimeout(t); }, [action]);
  const log = useApi(`/api/admin/audit-log?limit=100${filter ? `&action=${encodeURIComponent(filter)}` : ''}`);
  const patch = (id, body, ok) => run(async () => { await http(`/api/admin/team/${id}`, { method: 'PATCH', body }); st.reload(); log.reload(); }, ok);
  return (
    <>
      <Hero icon={<IcLock />} title="Team & audit log" sub="Every admin uses two-step login. Role changes sign that person out."
        stats={st.data ? [['Team members', st.data.length], ['Two-step set up', st.data.filter((t) => t.twoStep).length, 'ok'], ['Switched off', st.data.filter((t) => t.disabled).length]] : null} />
      <Loading st={st}>{(team) => (
        <ul className="as-team" aria-label="Team" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
          {team.map((t) => (
            <li key={t.id} className={`as-member${t.disabled ? ' is-off' : ''}`}>
              <span className="as-name"><Initial name={t.name} /><span className="small"><strong>{t.name}</strong><div className="xs faint">{t.email}</div></span></span>
              <div>{t.id === user?.id ? <Chip tone="accent">{ROLES[t.role]?.label} (you)</Chip> : (
                  <select aria-label={`Role for ${t.name}`} className="input" style={{ height: 36, width: 'auto' }} value={t.role} disabled={busy} onChange={(e) => patch(t.id, { role: e.target.value }, 'Role changed')}>
                    {Object.entries(ROLES).map(([k, r]) => <option key={k} value={k}>{r.label}</option>)}
                  </select>)}</div>
              <div className="as-member-meta">
                <span><b>Two-step</b><Chip tone={t.twoStep ? 'ok' : 'warn'}>{t.twoStep ? 'Set up' : 'Not set up'}</Chip></span>
                <span><b>Last sign-in</b>{when(t.lastLogin)}</span>
              </div>
              {t.id !== user?.id && <button type="button" className="link-btn small" disabled={busy} onClick={() => patch(t.id, { disabled: !t.disabled }, t.disabled ? 'Switched on' : 'Switched off and signed out')}>{t.disabled ? 'Switch on' : 'Switch off'}</button>}
            </li>
          ))}
        </ul>
      )}</Loading>

      <form className="mcard" aria-label="Add a team member" onSubmit={(e) => { e.preventDefault(); run(async () => { const r = await http('/api/admin/team', { method: 'POST', body: f }); setCreated({ ...r, email: f.email }); setF({ name: '', email: '', role: 'support', password: '' }); st.reload(); log.reload(); }, 'Team member added'); }}>
        <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true">+</span><span className="mcard-ht"><h2 className="mcard-title">Add a team member</h2><span className="mcard-sub">They get an authenticator key and recovery codes, shown once below.</span></span></header>
        <div className="row g12">
          <div className="field" style={{ flex: '1 1 180px' }}><label className="label" htmlFor="tm-n">Name</label><input id="tm-n" className="input" style={{ height: 40 }} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></div>
          <div className="field" style={{ flex: '1 1 220px' }}><label className="label" htmlFor="tm-e">Work email</label><input id="tm-e" type="email" className="input" style={{ height: 40 }} value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
          <div className="field" style={{ flex: '1 1 160px' }}><label className="label" htmlFor="tm-r">Role</label><select id="tm-r" className="input" style={{ height: 40 }} value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}>{Object.entries(ROLES).map(([k, r]) => <option key={k} value={k}>{r.label}</option>)}</select></div>
          <div className="field" style={{ flex: '1 1 200px' }}><label className="label" htmlFor="tm-p">First password</label><input id="tm-p" type="password" autoComplete="new-password" className="input" style={{ height: 40 }} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /><span className="xs faint">{f.password && passwordIssue(f.password) ? passwordIssue(f.password) : 'Hand it over in person.'}</span></div>
        </div>
        <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy || !f.name.trim() || !f.email.trim() || !!passwordIssue(f.password)}>Add</button>
        {created && (
          <div className="as-secret" role="status">
            <strong>Shown once — give these to {created.email} in person</strong>
            <span>Authenticator key: <code style={{ userSelect: 'all' }}>{created.secret}</code></span>
            <span className="xs">Or the setup link: <code style={{ userSelect: 'all', overflowWrap: 'anywhere' }}>{created.otpauthUri}</code></span>
            <span>Recovery codes: <code style={{ userSelect: 'all' }}>{created.recoveryCodes.join('  ')}</code></span>
            <button type="button" className="link-btn xs" style={{ alignSelf: 'flex-start' }} onClick={() => setCreated(null)}>I’ve handed them over — hide</button>
          </div>
        )}
      </form>

      <section className="mcard as-audit" aria-label="Audit log">
        <div className="row between g8" style={{ flexWrap: 'wrap' }}><span className="as-name"><span className="mcard-ic violet" aria-hidden="true"><IcFile /></span><h2 className="mcard-title">Audit log</h2></span>
          <label className="row g8 small">Action <input className="input" style={{ height: 36, width: 200 }} placeholder="e.g. settings.changed" value={action} onChange={(e) => setAction(e.target.value)} /></label></div>
        {filter && log.data?.length === 0 ? (
          <div className="well row between g8 small" role="status" style={{ padding: 16 }}>
            <span>No entries match “{filter}”.</span>
            <button type="button" className="btn btn-outline" style={{ minHeight: 34 }} onClick={() => { setAction(''); setFilter(''); }}>Clear</button>
          </div>
        ) : <Loading st={log} empty={emptyIf((d) => !d.length, 'Nothing logged yet.')}>{(rows) => (
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Table — scroll sideways to see all columns"><table className="table"><thead><tr><th>#</th><th>When</th><th>Who</th><th>Action</th><th>Target</th><th>Details</th></tr></thead>
            <tbody>{rows.map((a) => <tr key={a.id}><td className="xs mono">{a.id}</td><td className="small">{when(a.at)}</td><td className="small">{a.actorName || 'System / customer'}</td><td className="small" title={a.action}>{actionWords(a.action)}</td><td className="small mono">{a.target || '—'}</td><td className="xs" style={{ maxWidth: 320, overflowWrap: 'anywhere' }}>{auditText(a.data)}</td></tr>)}</tbody></table></div>
        )}</Loading>}
      </section>
    </>
  );
}
