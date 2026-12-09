// Share your streak + friends (backend app/social: shares.py, friends.py, rules.py). Live only: cards are drawn on the
// server and friends need accounts, so the preview build (no API) shows none of it.
//
// Share cards: POST /api/me/shares makes one (what it says comes from the server's own records, never code or answers),
// its image is /s/<code>/square.png or /tall.png on nm7.si (vercel.json sends those to the API; the API address works
// too), and the public page is nm7.si/s/<code>?ref=<my referral code>. On a phone the image goes to the phone's share
// sheet (navigator.canShare({ files })); on a laptop: WhatsApp Web, LinkedIn, X, Telegram, Copy link and Download.
import { useEffect, useState } from 'react';
import { API_BASE, LIVE, http } from '../services/http';

export const THEMES = [['violet', 'Purple'], ['night', 'Night'], ['sunrise', 'Sunrise']];
export const SIZES = [['square', 'Square (posts)'], ['tall', 'Tall (stories)']];
export const NOTE_MAX = 200;
export const CARDS_A_DAY = 20;
export const REACTIONS = [['fire', 'Fire'], ['clap', 'Clap'], ['muscle', 'Strong']];
export const REPORT_REASONS = [['spam', 'Spam'], ['harassment', 'Bullying or harassment'], ['inappropriate', 'Something inappropriate'], ['fake', 'Fake account'], ['other', 'Something else']];

// The same idea as the server's check (rules.has_link), for a hint while typing; the server decides.
const LINK = /[a-z][a-z0-9+.-]{1,15}:\/\/|\bwww\d?\s*\.|[a-z0-9-]\.[a-z]{2,24}\b|\b\d{1,3}(?:\s*\.\s*\d{1,3}){3}\b|[^\s@]+@[^\s@]+|\bdot\s+(?:com|in|net|org|io|co|me|ly|si)\b/i;
export const hasLink = (text) => LINK.test(String(text || '').normalize('NFKC'));

/** What is wrong with a note before sending it (null when it can go). */
export function noteIssue(text) {
  const t = String(text || '').trim();
  if (!t) return 'Write a short note first.';
  if (t.length > NOTE_MAX) return `Keep notes to ${NOTE_MAX} characters or less.`;
  if (hasLink(t)) return 'Notes can’t have links or web addresses.';
  return null;
}

/* ---------- share cards ---------- */

export const createShare = (body) => http('/api/me/shares', { method: 'POST', body });
export const listShares = () => http('/api/me/shares');
export const deleteShare = (code) => http(`/api/me/shares/${encodeURIComponent(code)}`, { method: 'DELETE' });
export const nextMilestone = () => http('/api/me/shares/prompt');
export const publicShare = (code) => http(`/api/public/s/${encodeURIComponent(code)}`);
/** The image straight from the API (for downloads, the share sheet and places where /s/... isn't rewritten). */
export const apiImage = (code, size = 'square') => `${API_BASE}/api/public/s/${encodeURIComponent(code)}/${size}.png`;

/** The card image as a File (for the phone's share sheet and Download). */
export async function cardFile(code, size = 'square', get = typeof fetch === 'function' ? fetch : null) {
  const res = await get(apiImage(code, size), { credentials: 'omit' });
  if (!res.ok) throw new Error('The card image did not load. Please try again.');
  const blob = await res.blob();
  return new File([blob], `nm7-card-${code}-${size}.png`, { type: 'image/png' });
}

/** The phone can share this file through its share sheet (Web Share API level 2). */
export function canShareFile(file, nav = typeof navigator !== 'undefined' ? navigator : null) {
  return !!(file && nav && typeof nav.share === 'function' && typeof nav.canShare === 'function' && nav.canShare({ files: [file] }));
}

/** Share the image with the message and link: 'native' when shared, 'closed' when the sheet was closed, 'menu' when
 *  the laptop options should show instead. */
export async function shareFile({ file, text, url }, nav = typeof navigator !== 'undefined' ? navigator : null) {
  if (!canShareFile(file, nav)) return 'menu';
  try {
    await nav.share({ files: [file], text: url ? `${text} ${url}`.trim() : text, title: 'My Nm7 practice card' });
    return 'native';
  } catch (err) {
    return err?.name === 'AbortError' ? 'closed' : 'menu';
  }
}

/** The laptop links: WhatsApp Web, LinkedIn, X and Telegram, each with the message and the link. */
export function laptopTargets({ text, url }) {
  const e = encodeURIComponent;
  const msg = `${text} ${url}`.trim();
  return [
    ['whatsapp', 'WhatsApp Web', `https://web.whatsapp.com/send?text=${e(msg)}`],
    ['linkedin', 'LinkedIn', `https://www.linkedin.com/sharing/share-offsite/?url=${e(url)}`],
    ['x', 'X', `https://x.com/intent/tweet?url=${e(url)}&text=${e(text)}`],
    ['telegram', 'Telegram', `https://t.me/share/url?url=${e(url)}&text=${e(text)}`],
  ];
}

/** Saves a File in the browser's downloads. */
export function downloadFile(file) {
  const href = URL.createObjectURL(file);
  const a = document.createElement('a');
  a.href = href;
  a.download = file.name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}

/* ---------- friends ---------- */

const F = '/api/me/friends';
const id = encodeURIComponent;
export const getFriends = () => http(F);
export const friendsUnread = () => http(`${F}/unread`);
export const sendRequest = (userId) => http(`${F}/requests`, { method: 'POST', body: { userId } });
export const acceptRequest = (uid) => http(`${F}/requests/${id(uid)}/accept`, { method: 'POST' });
export const removeFriend = (uid) => http(`${F}/${id(uid)}`, { method: 'DELETE' });
export const getMessages = (uid) => http(`${F}/${id(uid)}/messages`);
export const sendMessage = (uid, body) => http(`${F}/${id(uid)}/messages`, { method: 'POST', body });
export const blockFriend = (uid) => http(`${F}/${id(uid)}/block`, { method: 'POST' });
export const unblock = (uid) => http(`${F}/blocks/${id(uid)}`, { method: 'DELETE' });
export const reportFriend = (uid, body) => http(`${F}/${id(uid)}/report`, { method: 'POST', body });
export const saveFriendSettings = (body) => http(`${F}/settings`, { method: 'PUT', body });
/** A private card to friends inside nm7 (POST /api/me/friends/cards): one friend message each, no public link. */
export const sendCard = (body) => http(`${F}/cards`, { method: 'POST', body });
export const makeChallenge = (problemId, title) => http('/api/me/challenges', { method: 'POST', body: { problemId, title } });
export const getChallenge = (code) => http(`/api/me/challenges/${id(code)}`);
export const acceptChallenge = (code) => http(`/api/me/challenges/${id(code)}/accept`, { method: 'POST' });

/** Unread friend messages for the Messages badge (checked on load and every 2 minutes while the tab is open). */
let unreadNow = 0;
const subs = new Set();
let timer = null;
const tell = (n) => { if (n !== unreadNow) { unreadNow = n; subs.forEach((f) => f(n)); } };
export async function refreshFriendsUnread() {
  if (!LIVE) return 0;
  try { tell((await friendsUnread()).unread || 0); } catch { /* the badge just stays as it was */ }
  return unreadNow;
}
export function useFriendsUnread(on = true) {
  const [n, setN] = useState(unreadNow);
  useEffect(() => {
    if (!LIVE || !on) return undefined;
    subs.add(setN);
    if (subs.size === 1) {
      refreshFriendsUnread();
      timer = setInterval(refreshFriendsUnread, 120_000);
    }
    return () => { subs.delete(setN); if (!subs.size) { clearInterval(timer); timer = null; } };
  }, [on]);
  return n;
}
/** Tests only. */
export const _resetUnread = () => { unreadNow = 0; subs.clear(); clearInterval(timer); timer = null; };

/** "You vs friend": minutes and tests passed, as words. */
export function resultText(r) {
  if (!r) return 'Not solved yet';
  const parts = [];
  if (r.minutes) parts.push(`${r.minutes} min`);
  if (r.total) parts.push(`${r.passed ?? r.total}/${r.total} tests passed`);
  return parts.join(', ') || 'Solved';
}

/* ---------- share after practice: private cards to friends ---------- */

/** What a Share card can send to friends inside nm7 ({ kind, item? } as POST /api/me/friends/cards takes it; the server
 *  works out the words and numbers from my own records), or null when this card can only be shared outside. */
export function friendCardFor(what) {
  if (!what) return null;
  if (what.kind === 'streak' || what.kind === 'daily') return { kind: what.kind };
  if (['solve', 'answer', 'mock', 'essay', 'proof', 'contest', 'course'].includes(what.kind)) return what.item ? { kind: what.kind, item: what.item } : null;
  if (what.kind === 'milestone' && /^streak\d+$/.test(what.item || '')) return { kind: 'streak' };
  return null;
}

// The pages a card may open (the server's rules.CARD_ROUTES): only pages inside nm7, never another site.
const CARD_ROUTES = [
  /^\/me\/practice\/daily$/,
  /^\/me\/practice\/(?:coding|sql)\/[A-Za-z0-9][A-Za-z0-9_-]{0,39}$/,
  /^\/me\/practice\/aptitude\/[a-z0-9][a-z0-9-]{1,39}(?:\?q=apt-[a-z0-9-]+-[emh][1-9][0-9]{0,2})?$/,
  /^\/me\/practice\/mock$/,
  /^\/me\/learn\/[a-z0-9][a-z0-9-]{1,59}$/,
  /^\/me\/practice\/contests\/[a-z][a-z0-9-]{2,79}$/,
  /^\/me\/courses\/[a-z][a-z0-9-]{1,29}$/,
];
export const cardRouteOk = (path) => typeof path === 'string' && CARD_ROUTES.some((r) => r.test(path));

/** The button on a card in Messages, Friends: where it goes and what it says (null when the page isn't allowed). */
export function cardButton(card) {
  const to = card?.route;
  if (!cardRouteOk(to)) return null;
  if (to === '/me/practice/daily') return { to, label: 'Open Daily practice' };
  if (to === '/me/practice/mock') return { to, label: 'Try a mock test' };
  if (to === '/me/practice/aptitude/essay') return { to, label: 'Write an essay' };
  if (to.startsWith('/me/learn/')) return { to, label: 'Open the learning path' };
  if (to.startsWith('/me/practice/contests/')) return { to, label: 'See the contest' };
  if (to.startsWith('/me/courses/')) return { to, label: 'Open the course' };
  return { to, label: 'Try this problem' };
}

export const CARD_TITLE = { streak: 'Streak card', score: 'Score card', solved: 'Solved card' };
