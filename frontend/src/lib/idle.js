// P2 speed: work that no first screen needs (waking the API, prices, site flags, the home page's live numbers) starts
// when the browser is first idle (at most `timeout` ms later), so its requests and re-renders never compete with the
// first paint of the page's own text.

/** Runs `fn` when the browser is idle, at most `timeout` ms from now. Returns a cancel function. */
export function whenIdle(fn, timeout = 1500, win = typeof window !== 'undefined' ? window : null) {
  if (!win) { fn(); return () => {}; }
  if (win.requestIdleCallback) {
    const id = win.requestIdleCallback(() => fn(), { timeout });
    return () => win.cancelIdleCallback(id);
  }
  const id = win.setTimeout(fn, 200);
  return () => win.clearTimeout(id);
}
