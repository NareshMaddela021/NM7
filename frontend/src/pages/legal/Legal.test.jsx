import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { PRICING } from '../../lib/pricing';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { CompanyTerms, Contact, DeliveryPolicy, ExpertTerms, Privacy, RefundPolicy, Terms } from './Legal';
import SiteFooter from '../../components/SiteFooter';
import { LEGAL, LEGAL_UPDATED, missingLegal } from '../../lib/legal';

const html = (C) => renderToStaticMarkup(<MemoryRouter><C /></MemoryRouter>);
const PAGES = { Terms, Privacy, RefundPolicy, DeliveryPolicy, ExpertTerms, CompanyTerms, Contact };

describe('legal pages', () => {
  it.each(Object.entries(PAGES))('%s shows no [placeholder] brackets and no empty separators', (_, C) => {
    const out = html(C);
    expect(out).not.toMatch(/\[[A-Z][^\]]*\]/);
    expect(out).not.toMatch(/\[(rate|provider|retention|48 hours|Phone|grievance)/i);
    expect(out).not.toMatch(/ · ·|· \.|\(\)/);
  });
  it.each([['Terms', Terms], ['Privacy', Privacy]])('%s says how a company has a job removed, with a working link (round J2)', (_, C) => {
    const out = html(C);
    expect(out).toContain('Some jobs on Nm7 come from companies’ own careers pages.');
    expect(out).toMatch(/<a href="\/contact\?topic=job-removal"[^>]*>nm7\.si\/contact\?topic=job-removal<\/a>; we remove it, usually within 2 working days\./);
  });
  it('the registered office and the Grievance Officer are filled in (email only, no phone)', () => {
    const missing = missingLegal();
    expect(missing).not.toContain('Registered office address');
    expect(missing).not.toContain('Grievance Officer name');
    expect(missing).toContain('TDS rate on expert payouts');
    expect(missing).not.toContain('Support phone number');
    expect(missing).not.toContain('Grievance Officer phone');
  });
  it('shows a detail once it is filled in', () => {
    const was = LEGAL.address;
    LEGAL.address = '1 MG Road, Bengaluru 560001';
    try {
      expect(html(Terms)).toContain('Registered office: 1 MG Road');
    } finally { LEGAL.address = was; }
  });
  it('free for now (prices hidden): no prices, says nothing is sold, refunds still cover paid orders', () => {
    const terms = html(Terms);
    expect(terms).not.toMatch(/₹\d/);
    expect(terms).toContain('Nm7 is not selling anything right now');
    expect(terms).toContain('Expert rewrites are not offered for new orders.');
    const refund = html(RefundPolicy);
    expect(refund).not.toMatch(/₹\d/);
    expect(refund).toContain('The rules below cover orders already paid');
  });
  it('payments are Razorpay only: no WhatsApp payments, no placeholders, email and city on Contact', () => {
    PRICING.visible = true;
    const terms = html(Terms);
    PRICING.visible = false;
    expect(terms).toContain('AsuraaX AI Private Limited');
    expect(terms).toMatch(/UPI, card, netbanking or wallet/);
    expect(terms).toMatch(/include GST/);
    const refund = html(RefundPolicy);
    expect(refund).not.toMatch(/WhatsApp|\?\?/);
    expect(refund).toContain('original payment method');
    expect(refund).toContain('5–7 working days');
    expect(html(DeliveryPolicy)).not.toMatch(/WhatsApp/);
    expect(html(Privacy)).toMatch(/Nm7 never sees your card, UPI or bank details/);
    const contact = html(Contact);
    expect(contact).toContain('info@nm7.si');
    expect(contact).toContain('Bengaluru, Karnataka 560066, India');
    expect(contact).not.toMatch(/Phone/);
  });

  it('Terms, Privacy, Refunds and Company terms share one "Last updated" date; Delivery and Expert terms keep theirs', () => {
    for (const C of [Terms, Privacy, RefundPolicy, CompanyTerms]) expect(html(C)).toContain(`Last updated · ${LEGAL_UPDATED}`);
    for (const C of [DeliveryPolicy, ExpertTerms]) expect(html(C)).toContain(`Last updated · ${LEGAL.updated}`);
  });
  it('the registered office, the named Grievance Officer and Bengaluru courts are on Terms, Privacy and Company terms', () => {
    for (const C of [Terms, Privacy, CompanyTerms]) {
      const out = html(C);
      expect(out).toContain('BHIVE Premium Whitefield Campus, Plot No. 77, JBR Tech Park, 6th Rd, Whitefield, EPIP Zone, Bengaluru, Karnataka 560066, India');
      expect(out).toContain('Grievance Officer: Naresh Maddela, Founder &amp; CEO · info@nm7.si.');
      expect(out).not.toMatch(/asuraa\.in/i);
    }
    expect(html(Terms)).toContain('Courts in Bengaluru, Karnataka have jurisdiction');
    expect(html(CompanyTerms)).toContain('Courts in Bengaluru, Karnataka have jurisdiction');
  });
  it('/privacy has the Nm7 Apply helper section at id="extension" (nm7.si/privacy#extension), with the Limited Use line', () => {
    const out = html(Privacy);
    expect(out).toMatch(/<section id="extension"[^>]*><h2[^>]*>\d+\. Nm7 Apply helper \(Chrome extension\)<\/h2>/);
    expect(out).toContain('href="#extension"');
    expect(out).toContain('The use of information received from Nm7 Apply helper will adhere to the Chrome Web Store User Data Policy, including the Limited Use requirements.');
    for (const p of ['activeTab', 'chrome.storage.local', 'chrome.storage.session', 'nm7-api.onrender.com', 'never presses Submit', 'never reads your other tabs or your browsing history', 'no analytics',
      'optional permission', 'Anthropic', 'Smart answers', 'Improvement report', 'not linked to you', '180 days', 'counts only']) expect(out).toContain(p);
  });
  it('/privacy names the AI provider and the other processors', () => {
    const out = html(Privacy);
    for (const p of ['Anthropic', 'Google', 'Razorpay', 'Resend', 'Hygraph', 'Vercel', 'Render', 'MongoDB Atlas', 'Amazon Web Services', 'Setu', 'Sentry']) expect(out).toContain(p);
    expect(out).toContain('apply.nm7.si');
    expect(out).toContain('manual check');
  });
  it('/company-terms renders the rules for companies and colleges', () => {
    const out = html(CompanyTerms);
    expect(out).toContain('Terms for companies and colleges');
    for (const p of ['Posting jobs', 'Never ask candidates for money', 'Candidate data: only for hiring', 'Never sell, rent or give candidate data', 'Drive days and colleges', 'Demo accounts', 'Job removal', 'Plans and payments']) expect(out).toContain(p);
  });
  it('the footer links Company terms right after Delivery; no Expert terms (Expert rewrite left, 23 Dec 2026)', () => {
    const out = renderToStaticMarkup(<MemoryRouter><SiteFooter /></MemoryRouter>);
    expect(out).toMatch(/<a href="\/delivery-policy"[^>]*>Delivery<\/a><a href="\/company-terms"[^>]*>Company terms<\/a>/);
    expect(out).not.toContain('Expert terms');
  });
  it('Refunds: company features are free and organization plans have their own rules', () => {
    const out = html(RefundPolicy);
    expect(out).toContain('Plans for colleges and organizations');
    expect(out).toContain('Nm7 takes no payment from companies');
  });
  it('no line is left as a decision to confirm ("?? "): every business decision is final', () => {
    const src = readFileSync(new URL('./Legal.jsx', import.meta.url), 'utf8');
    expect(src).not.toMatch(/['`]\?\? [A-Z]/);
  });
  it('/privacy covers the Nm7 application address (Integrations): consent, spam checks, links never opened, 180 days', () => {
    const out = html(Privacy);
    expect(out).toContain('Nm7 application address (Integrations)');
    expect(out).toContain('Nm7 never opens, follows or clicks links in your mails');
    expect(out).toContain('Mail to your Nm7 application address (Integrations): 180 days');
  });
  it('/privacy covers Job platforms (Integrations): no password, links never opened, no form filling, 90 days', () => {
    const out = html(Privacy);
    expect(out).toContain('Job platforms (Integrations)');
    expect(out).toContain('Nm7 never opens the link, never visits or reads those sites');
    expect(out).toContain('apply kits (Integrations): 90 days');
  });
  it('/privacy covers the saved password for company job sites and the helper 1.2 filling it', () => {
    const out = html(Privacy);
    expect(out).toContain('Your login for company job sites (Integrations)');
    expect(out).toContain('It is not your Naukri, Foundit, LinkedIn or email password');
    expect(out).toContain('It must not be your Nm7 password');
    expect(out).toContain('never the password itself');
    expect(out).toContain('It never presses Sign in, Create account or any other button');
    expect(out).toContain('only after you confirm it is you again');
    expect(out).toContain('never stores it');
    expect(out).toContain('a year after it was last used');
    expect(out).not.toContain('never fills passwords');
  });
  it('/privacy covers the Always ask me answers (Auto Apply v2 A): never guessed, kept apart, retention, export', () => {
    const out = html(Privacy);
    expect(out).toContain('Always ask me answers (Job Profile)');
    expect(out).toContain('Nm7 never guesses them and always shows them to you to confirm');
    expect(out).toContain('They are in Download my data');
    expect(out).toContain('two years after you last changed them');
    expect(LEGAL_UPDATED).toBe('8 December 2026');
  });
  it('/privacy covers Gmail / Outlook (read-only, job mail only) and the calendar (Integrations step E1)', () => {
    const out = html(Privacy);
    expect(out).toContain('Gmail, Outlook and your calendar (Integrations)');
    expect(out).toContain('Nm7 never sends, deletes, labels, moves or changes your mail');
    expect(out).toContain('Limited Use requirements');
    expect(out).toContain('Job mails read from your connected Gmail or Outlook (Integrations): 180 days');
  });
  it('/privacy covers Profile import and draft replies: on-device files, public GitHub, sent only on your tap', () => {
    const out = html(Privacy);
    expect(out).toContain('Profile import and draft replies (Integrations)');
    expect(out).toContain('The file is read on your device');
    expect(out).toContain('Nothing is sent until you edit it as you like and tap Send');
    expect(out).toContain('never writes to a recruiter who didn’t write to you first');
    expect(out).toContain('A profile import waiting for your confirm: 1 day.');
  });
});
