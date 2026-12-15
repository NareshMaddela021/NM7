// Ready resumes for freshers, no login (PR RR): a guest's downloads and the resume they carry through sign-up.
//
// - Nm7 stores nothing for a guest. The PDF and Word files are made in the browser (lib/downloads exportGuestFile), with
//   no server call: the answers live in the page's memory while the steps are open.
// - A browser-side counter (this device, this day) stops more than GUEST_DAILY_LIMIT guest downloads a day. It holds
//   only the date and a number.
// - "Save it free": the finished answers wait in this tab (sessionStorage) while the person signs up or signs in,
//   are saved once into My resumes when they come back, and the copy is cleared at once.
export const GUEST_DAILY_LIMIT = 10;
export const GUEST_LIMIT_TEXT = `You have downloaded ${GUEST_DAILY_LIMIT} resumes on this device today. Try again tomorrow, or create a free account to keep going.`;

const COUNT = 'nm7-guest-downloads';
const CARRY = 'nm7-ready-answers-v2'; // the same key the steps used before (a guest's answers while they sign in)
const CARRY_MAX_AGE = 24 * 60 * 60 * 1000;
let memory = null; // when the browser blocks storage, the counter still works for this page

const day = (now = new Date()) => `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;

function readCount(now) {
  let v;
  try { v = JSON.parse(localStorage.getItem(COUNT) || 'null'); } catch { v = memory; /* storage blocked: memory only */ }
  return v && v.day === day(now) && Number.isFinite(v.n) ? v.n : 0;
}

/** How many guest downloads are left today on this device. */
export const guestDownloadsLeft = (now = new Date()) => Math.max(0, GUEST_DAILY_LIMIT - readCount(now));

/** Counts one guest download (after the file is saved). */
export function countGuestDownload(now = new Date()) {
  memory = { day: day(now), n: readCount(now) + 1 };
  try { localStorage.setItem(COUNT, JSON.stringify(memory)); } catch { /* storage blocked: memory only */ }
  return memory.n;
}

/** The finished answers of one ready resume, carried through sign-up in this tab: { id, a, at }. */
export const carry = {
  get: () => {
    try {
      const v = JSON.parse(sessionStorage.getItem(CARRY) || 'null');
      return v && v.id && v.a && (!v.at || Date.now() - v.at < CARRY_MAX_AGE) ? v : null;
    } catch { return null; }
  },
  set: (id, a) => { try { sessionStorage.setItem(CARRY, JSON.stringify({ id, a, at: Date.now() })); } catch { /* ignore */ } },
  clear: () => { try { sessionStorage.removeItem(CARRY); } catch { /* ignore */ } },
};
