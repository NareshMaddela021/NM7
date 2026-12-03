// The playground's saved code (backend app/playground/snippets.py). Only for signed-in people on the live site.
import { http } from '../../services/http';

const BASE = '/api/me/playground';
const enc = encodeURIComponent;

export const listSnippets = () => http(`${BASE}/snippets`);
export const getSnippet = (id) => http(`${BASE}/snippets/${enc(id)}`).then((r) => r.item);
export const createSnippet = (body) => http(`${BASE}/snippets`, { method: 'POST', body }).then((r) => r.item);
export const saveSnippet = (id, body) => http(`${BASE}/snippets/${enc(id)}`, { method: 'PUT', body }).then((r) => r.item);
export const getVersion = (id, n) => http(`${BASE}/snippets/${enc(id)}/versions/${enc(n)}`);
export const shareSnippet = (id, on) => http(`${BASE}/snippets/${enc(id)}/share`, { method: 'POST', body: { on } }).then((r) => r.item);
export const deleteSnippet = (id) => http(`${BASE}/snippets/${enc(id)}`, { method: 'DELETE' });
export const forkSnippet = (body) => http(`${BASE}/fork`, { method: 'POST', body }).then((r) => r.item);
export const sharedSnippet = (token) => http(`/api/public/playground/${enc(token)}`);

/** The read-only link for a shared snippet. */
export const shareLink = (token, origin = typeof location === 'undefined' ? 'https://nm7.si' : location.origin) => `${origin}/playground/s/${enc(token)}`;
