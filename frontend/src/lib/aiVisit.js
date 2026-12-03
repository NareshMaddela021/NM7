// AI referral counter (Admin -> SEO, backend app/seo/referrals.py). Once per tab, when someone lands on nm7.si from
// an AI assistant (ChatGPT, Perplexity, Claude, Gemini, Copilot ...) or a link with utm_source=chatgpt.com, the page
// tells the server the assistant's host name and the landing path. Never the full referrer link, no cookies, no ids.
// Nothing is sent for any other referrer, or in a browser where someone has signed in to Nm7. The server counts it
// only while the owner has the switch on, and keeps daily totals for 13 months.
import { API_BASE, LIVE } from '../services/http';

// The same hosts as SOURCES in backend app/seo/referrals.py (a host matches itself and its sub-domains).
export const AI_HOSTS = [
  'chatgpt.com', 'chat.openai.com', 'perplexity.ai', 'claude.ai', 'gemini.google.com', 'bard.google.com',
  'copilot.microsoft.com', 'copilot.cloud.microsoft', 'chat.deepseek.com', 'meta.ai', 'grok.com', 'chat.mistral.ai',
  'you.com', 'phind.com', 'poe.com',
];
const UTM_WORDS = ['chatgpt', 'openai', 'perplexity', 'claude', 'gemini', 'copilot', 'deepseek'];
const SENT_KEY = 'nm7-ai-visit';
const SIGNED_IN_KEY = 'asuraa-last-user'; // lib/auth.js: set once someone signs in on this browser

/** The referrer's host if it's an AI assistant, else ''. Takes a full referrer link or a host. */
export function aiHost(referrer) {
  let h = '';
  try { h = new URL(referrer).hostname.toLowerCase(); } catch { h = String(referrer || '').toLowerCase(); }
  h = h.replace(/\.$/, '');
  return AI_HOSTS.some((d) => h === d || h.endsWith(`.${d}`)) ? h : '';
}

/** utm_source if it names an AI assistant (chatgpt.com, perplexity, ...), else ''. */
export function aiUtm(search) {
  let v = '';
  try { v = (new URLSearchParams(search).get('utm_source') || '').trim().toLowerCase().slice(0, 60); } catch { return ''; }
  return v && (aiHost(v) || UTM_WORDS.includes(v)) ? v : '';
}

/** What would be sent for this landing, or null when nothing should be sent. */
export function aiVisitBody({ referrer, search, path, signedIn }) {
  if (signedIn) return null;
  const ref = aiHost(referrer);
  const utm = aiUtm(search);
  if (!ref && !utm) return null;
  return { ref, utm, path: String(path || '/').slice(0, 300) };
}

export function sendAiVisit(landing) {
  if (!LIVE || typeof fetch === 'undefined') return;
  try {
    if (sessionStorage.getItem(SENT_KEY)) return;
    const body = aiVisitBody({ ...landing, signedIn: !!localStorage.getItem(SIGNED_IN_KEY) });
    if (!body) return;
    sessionStorage.setItem(SENT_KEY, '1');
    fetch(`${API_BASE}/api/public/ai-visit`, {
      method: 'POST',
      credentials: 'omit', // no cookies: the count can't be tied to anyone
      keepalive: true,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).catch(() => {});
  } catch { /* ignore */ }
}
