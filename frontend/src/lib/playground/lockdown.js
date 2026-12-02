// The code playground's engine workers run the visitor's code on nm7.si's own origin (a web worker can't be given an
// opaque origin the way the preview iframe is). Before that code runs, lockdown() takes away everything in the
// worker that could reach the network or this site's stored data: fetch / XHR / sockets, loading other scripts,
// IndexedDB, Cache Storage, BroadcastChannel (other nm7.si tabs), more workers, storage and locks. Each worker's
// Content-Security-Policy (vercel.json, /assets/engine-*) also blocks connections and workers: two locks, not one.
// The worker keeps its own postMessage (taken before lockdown) to send output back; the visitor's code can't use it.

export const BLOCKED = [
  'fetch', 'XMLHttpRequest', 'WebSocket', 'WebSocketStream', 'EventSource', 'WebTransport', 'importScripts',
  'indexedDB', 'IDBFactory', 'caches', 'CacheStorage', 'BroadcastChannel', 'Worker', 'SharedWorker',
  'ServiceWorker', 'Notification', 'postMessage', 'cookieStore',
];
const NAVIGATOR = ['storage', 'locks', 'serviceWorker', 'sendBeacon', 'permissions'];

/** Removes `name` from `obj` and every object on its prototype chain, then pins it to undefined (not writable, not
 * configurable) so the original can't be found again and nothing else can be put there. */
function strip(obj, name) {
  for (let o = obj; o && o !== Object.prototype; o = Object.getPrototypeOf(o)) {
    if (Object.prototype.hasOwnProperty.call(o, name)) { try { delete o[name]; } catch { /* not configurable */ } }
  }
  try { Object.defineProperty(obj, name, { value: undefined, configurable: false, writable: false }); } catch { /* already locked */ }
}

/** Locks the worker's global scope (self). Returns the names that are still there afterwards (should be none). */
export function lockdown(scope = globalThis) {
  BLOCKED.forEach((n) => strip(scope, n));
  const nav = scope.navigator;
  if (nav) NAVIGATOR.forEach((n) => strip(nav, n));
  return [...BLOCKED.filter((n) => { try { return scope[n] !== undefined; } catch { return false; } }),
    ...(nav ? NAVIGATOR.filter((n) => { try { return nav[n] !== undefined; } catch { return false; } }) : [])];
}
