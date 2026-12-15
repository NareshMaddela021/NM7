// Who may download a resume or cover letter (PDF / Word), and the one function that makes those files.
//
// The files are built in the browser, so `exportFile` asks the server first (POST /api/me/exports) and only then
// builds and saves the file. Every download button goes through it — the builder, the dashboard (/me, My resumes,
// Cover letters) and the share page — so there is no other path to a file.
//   guests            -> 401 -> "Create a free account to download your resume"
//   payments are off  -> every signed-in account downloads free (no paywall shown)
//   payments are on   -> 402 until the account has paid for any plan -> "Unlock downloads - Rs 99 one-time"
//   admins            -> always (for checking files)
// Preview builds (no server) have no payments: guests need an account, everyone signed in downloads.
// The one exception: a ready resume for freshers (PR RR). A guest downloads it with no account and no server call
// (exportGuestFile): the file is made in the browser, at most GUEST_DAILY_LIMIT a day on one device, and Nm7 stores
// and logs nothing about it.
import { http, LIVE } from '../services/http';
import { currentUser } from './auth';
import { PLANS } from './pricing';
import { freshImport } from './chunks';
import { resumeFileName } from './fileName';
import { countGuestDownload, guestDownloadsLeft } from './guestDownloads';

export class DownloadBlocked extends Error {
  constructor(reason, price, message) {
    super(message || 'Downloads are locked.');
    this.code = 'download_blocked';
    this.reason = reason; // guest / unpaid / owner (a shared resume whose owner hasn't unlocked downloads)
    this.price = price;
  }
}

/** { canDownload, reason: guest|unpaid|paid|plan|admin|payments_off, paymentsOn, planId, price (rupees) } */
export async function getEntitlement() {
  if (LIVE) return http('/api/me/entitlements');
  const u = currentUser();
  const base = { paymentsOn: false, planId: 'diy', price: PLANS.diy.price };
  if (!u) return { ...base, canDownload: false, reason: 'guest' };
  return { ...base, canDownload: true, reason: u.role === 'admin' ? 'admin' : 'payments_off' };
}

/* ---------- the modal (rendered by <DownloadGateHost/>) ---------- */
let gate = null;
const subs = new Set();
const emit = () => subs.forEach((f) => f(gate));
export const onGate = (f) => { subs.add(f); f(gate); return () => subs.delete(f); };
export const closeGate = () => { gate = null; emit(); };
function openGate(g) { gate = g; emit(); }

/* ---------- "Check before download": the print preview + checklist (rendered by <PrintCheckHost/>) ---------- */
let check = null;
const checkSubs = new Set();
const emitCheck = () => checkSubs.forEach((f) => f(check));
export const onCheck = (f) => { checkSubs.add(f); f(check); return () => checkSubs.delete(f); };
/** Opens the preview for a built PDF; resolves true (download) or false (back to editing). */
function askCheck(c) {
  return new Promise((resolve) => {
    check = { ...c, done: (ok) => { check = null; emitCheck(); resolve(ok); } };
    emitCheck();
  });
}
export const declined = () => Object.assign(new Error('Back to editing'), { code: 'declined' });

/* ---------- a guest's download, finished after they sign up or sign in ---------- */
const PENDING = 'nm7-pending-download';
const PENDING_MAX_AGE = 60 * 60 * 1000;
export function rememberDownload(format, what) {
  try { sessionStorage.setItem(PENDING, JSON.stringify({ format, what, at: Date.now() })); } catch { /* ignore */ }
}
// It belongs to the sign-in / sign-up it started: it is kept while the person is on those pages and is finished only
// when the builder opens straight from them (or is reloaded). Any other page forgets it, so a later visit to the
// builder (e.g. from a template card) never starts a download nobody just asked for.
const SIGN_IN_PAGES = ['/login', '/signup', '/forgot-password'];
const BUILDER_PAGES = ['/builder', '/me/builder']; // the public builder and its copy inside the dashboard (PR G)
let shownPage = null; // the last page noted (null until the first one: a fresh load or a reload)
export function forgetPendingDownload() {
  try { sessionStorage.removeItem(PENDING); } catch { /* ignore */ }
}
/** Called on every page change (App). */
export function notePage(path) {
  if (!SIGN_IN_PAGES.includes(path) && !BUILDER_PAGES.includes(path)) forgetPendingDownload();
  shownPage = path;
}
/** Read when the builder first renders: may it finish a pending download? (opened from sign-in / sign-up, or reloaded) */
export const mayFinishDownload = () => shownPage === null || BUILDER_PAGES.includes(shownPage) || SIGN_IN_PAGES.includes(shownPage);
/** The download a guest clicked before creating an account (or null). `take` also forgets it. */
export function pendingDownload(take = false) {
  try {
    const p = JSON.parse(sessionStorage.getItem(PENDING) || 'null');
    if (take) sessionStorage.removeItem(PENDING);
    return p && Date.now() - p.at < PENDING_MAX_AGE && ['pdf', 'docx'].includes(p.format) ? p : null;
  } catch { return null; }
}

/** The server's go-ahead. Throws DownloadBlocked when the file may not be made. */
async function allowed(format, what, share, resumeId) {
  if (!LIVE) {
    if (share) return; // preview: no payments, so a shared resume can always be downloaded
    const e = await getEntitlement();
    if (!e.canDownload) throw new DownloadBlocked(e.reason, e.price);
    return;
  }
  try {
    if (share) await http(`/api/public/resumes/${encodeURIComponent(share)}/export`, { method: 'POST', body: {} });
    else await http('/api/me/exports', { method: 'POST', body: { format, what, ...(resumeId ? { resumeId } : {}) } });
  } catch (e) {
    if (share && e.status === 402) throw new DownloadBlocked('owner', null, e.message);
    if (e.status === 401) throw new DownloadBlocked('guest');
    if (e.status === 402) throw new DownloadBlocked('unpaid', (await getEntitlement().catch(() => null))?.price ?? PLANS.diy.price);
    throw e;
  }
}

/**
 * Builds and saves a resume or cover letter — only after the server allows it. When it doesn't, the matching
 * modal opens (create an account / unlock downloads) and DownloadBlocked is thrown; after the account or payment
 * the same download runs again.
 *   { data, design, format: 'pdf'|'docx', cover?, photo?, photoPng?, share? (a share-link slug),
 *     resumeId? (which saved resume; else the active one: a code can unlock one resume) }
 */
export async function exportFile(opts) {
  const { format = 'pdf', cover, share, resumeId } = opts;
  const opener = typeof document !== 'undefined' ? document.activeElement : null; // focus goes back here after the check
  const what = cover ? 'cover' : 'resume';
  try {
    await allowed(format, what, share, resumeId);
  } catch (e) {
    if (e instanceof DownloadBlocked && e.reason !== 'owner') openGate({ reason: e.reason, price: e.price, format, what, resumeId, retry: () => exportFile(opts) });
    throw e;
  }
  return buildAndSave(opts, opener);
}

/** Builds the file in the browser, shows the print check (unless asked not to) and saves it. */
async function buildAndSave(opts, opener) {
  const { data, design, format = 'pdf', cover, photo, photoPng, share, check: wantCheck = true } = opts;
  // loaded on first use: the PDF / Word makers are large
  const [{ buildResumePdf, savePdf }, { buildDocx }] = await freshImport(() => Promise.all([import('../pages/builder/resumePdf'), import('../pages/builder/resumeDocx')]));
  // the print preview + checks first (not for a shared resume or a kiosk/organization copy): the PDF built here is
  // the one that is saved, so the preview is exactly what prints
  let pdf = null;
  if (wantCheck && !share && typeof window !== 'undefined') {
    pdf = await buildResumePdf({ data, design, photo, cover });
    if (!(await askCheck({ pdf, data, design, format, cover, photo, opener }))) throw declined();
  }
  const blob = format === 'docx' ? await buildDocx({ data, design, cover, photoPng }) : pdf || await buildResumePdf({ data, design, photo, cover });
  const name = resumeFileName(data.personal?.name, { kind: cover ? 'Cover_Letter' : 'Resume', ext: format }); // same rule as organization exports
  await savePdf(blob, name);
  return name;
}

export class GuestLimit extends Error {
  constructor() { super('Daily guest download limit reached.'); this.code = 'guest_limit'; }
}

/**
 * A guest's ready resume (PR RR): built and saved in the browser with no server call at all, so nothing about the
 * person reaches Nm7. Throws GuestLimit after GUEST_DAILY_LIMIT downloads today on this device. Resolves the file name.
 */
export async function exportGuestFile(opts) {
  if (guestDownloadsLeft() <= 0) throw new GuestLimit();
  const opener = typeof document !== 'undefined' ? document.activeElement : null;
  const name = await buildAndSave({ ...opts, cover: undefined, share: undefined }, opener);
  countGuestDownload();
  return name;
}
