// The Nm7 Apply helper 1.2 on a hiring system's sign-up / sign-in page (extension/src/account.js) and its service
// worker messages: it types the email chosen on Nm7 (the account email or the Nm7 application address) into the email box and the saved password into the password
// boxes, then stops. Never a click, a submit, Enter, a ticked box, an OTP, a CAPTCHA or another page; never a field
// that already has something in it; nothing at all on unsupported sites or job boards. The service worker hands the
// password to the popup for the one fill and stores it nowhere.
import vm from 'node:vm';
import { describe, expect, it } from 'vitest';
import { makePage, read } from './lib/helper-harness.mjs';

const FILES = ['src/blocklist.js', 'src/account.js'];
const CREDS = { email: 'sai.x7k2@apply.nm7.si', password: 'Kp7#xQ2m!vR9tW4z' };
const page = (html, url) => makePage(html, { url, files: FILES });

const WORKDAY_SIGNUP = `<div data-automation-id="createAccountPage"><form id="f">
  <label for="e">Email Address</label><input id="e" type="text" data-automation-id="email">
  <label for="p1">Password</label><input id="p1" type="password" data-automation-id="password">
  <label for="p2">Verify New Password</label><input id="p2" type="password" data-automation-id="verifyPassword">
  <input type="checkbox" id="terms" data-automation-id="createAccountCheckbox"><label for="terms">I agree to the terms</label>
  <label for="otp">Verification code</label><input id="otp" type="text" autocomplete="one-time-code" name="otp">
  <div class="g-recaptcha" data-sitekey="k"><input id="cap" name="g-recaptcha-response"></div>
  <button type="submit" id="go" data-automation-id="createAccountSubmitButton">Create Account</button>
  <a href="/other" id="away">Sign in instead</a>
</form></div>`;

describe('filling a hiring system account page', () => {
  it('fills the email and both password boxes, then stops: no click, no submit, no box ticked, no OTP, no CAPTCHA, no new page', () => {
    const url = 'https://acme.wd3.myworkdayjobs.com/en-US/careers/login';
    const p = page(WORKDAY_SIGNUP, url);
    const seen = [];
    for (const t of ['click', 'submit', 'keydown', 'keypress', 'mousedown']) p.doc.addEventListener(t, (e) => seen.push(`${e.target.id}:${t}`), true);
    const r = p.box.Nm7Account.fill(CREDS);
    expect(r).toEqual({ host: 'acme.wd3.myworkdayjobs.com', system: 'workday', email: 1, password: 2, kept: 0, fields: 3 });
    expect(p.doc.getElementById('e').value).toBe(CREDS.email);
    expect(p.doc.getElementById('p1').value).toBe(CREDS.password);
    expect(p.doc.getElementById('p2').value).toBe(CREDS.password);
    expect(p.doc.getElementById('terms').checked).toBe(false);
    expect(p.doc.getElementById('otp').value).toBe('');
    expect(p.doc.getElementById('cap').value).toBe('');
    expect(seen).toEqual([]);
    expect(p.win.location.href).toBe(url);
    expect(JSON.stringify(r)).not.toContain(CREDS.password); // counts only go back
    expect(p.sent).toEqual([]); // and nothing is sent from the page
    p.close();
  });

  it('works on each supported hiring system and nowhere else', () => {
    const yes = { 'acme.wd3.myworkdayjobs.com': 'workday', 'wd5.myworkdaysite.com': 'workday', 'boards.greenhouse.io': 'greenhouse', 'job-boards.greenhouse.io': 'greenhouse',
      'jobs.lever.co': 'lever', 'jobs.ashbyhq.com': 'ashby', 'career5.successfactors.eu': 'successfactors', 'career10.sapsf.com': 'successfactors', 'jobs.sap.com': 'successfactors',
      'careers-acme.icims.com': 'icims', 'acme.taleo.net': 'taleo' };
    const p = page('', 'https://acme.wd3.myworkdayjobs.com/');
    for (const [h, name] of Object.entries(yes)) expect(p.box.Nm7Account.system(h), h).toBe(name);
    for (const h of ['careers.zeta.in', 'www.naukri.com', 'linkedin.com', 'accounts.google.com', 'nm7.si', 'notmyworkdayjobs.com', 'greenhouse.io.evil.com', 'darwinbox.in', '']) {
      expect(p.box.Nm7Account.system(h), h).toBe('');
    }
    p.close();
  });

  it('does nothing on an unsupported site or a job board', () => {
    const html = '<label for="e">Email</label><input id="e" type="email"><label for="p">Password</label><input id="p" type="password">';
    for (const url of ['https://careers.zeta.in/login', 'https://www.naukri.com/nlogin/login', 'https://www.linkedin.com/login', 'https://accounts.google.com/signin']) {
      const p = page(html, url);
      const r = p.box.Nm7Account.fill(CREDS);
      expect(r.unsupported, url).toBe(true);
      expect(p.doc.getElementById('e').value).toBe('');
      expect(p.doc.getElementById('p').value).toBe('');
      p.close();
    }
  });

  it('keeps what is already typed, and skips hidden, disabled and read-only boxes', () => {
    const p = page(`<label for="e">Email</label><input id="e" type="email" value="me@gmail.com">
      <input id="h" type="password" style="display:none"><input id="d" type="password" disabled><input id="ro" type="email" readonly>
      <label for="p">Password</label><input id="p" type="password">`, 'https://boards.greenhouse.io/acme/login');
    const r = p.box.Nm7Account.fill(CREDS);
    expect(r).toMatchObject({ email: 0, password: 1, kept: 1 });
    expect(p.doc.getElementById('e').value).toBe('me@gmail.com');
    expect(p.doc.getElementById('h').value).toBe('');
    expect(p.doc.getElementById('d').value).toBe('');
    expect(p.doc.getElementById('ro').value).toBe('');
    expect(p.doc.getElementById('p').value).toBe(CREDS.password);
    p.close();
  });

  it('with no address (the address is off) fills the password only; with no boxes it says so', () => {
    const p = page('<label for="e">Email</label><input id="e" type="email"><label for="p">Password</label><input id="p" type="password">', 'https://acme.taleo.net/careersection/login.jsf');
    expect(p.box.Nm7Account.fill({ email: '', password: CREDS.password })).toMatchObject({ email: 0, password: 1 });
    expect(p.doc.getElementById('e').value).toBe('');
    p.close();
    const q = page('<p>Hello</p>', 'https://acme.icims.com/jobs/login');
    expect(q.box.Nm7Account.fill(CREDS)).toMatchObject({ fields: 0, email: 0, password: 0 });
    q.close();
  });

  it('has no code path that clicks, submits, presses keys, ticks boxes, navigates or stores anything', () => {
    const src = read('src/account.js');
    expect(src).not.toMatch(/\.submit\s*\(|requestSubmit|\.click\s*\(|dispatchEvent\(\s*new\s+(Mouse|Keyboard)?Event\(\s*['"](submit|click|keydown|keypress|keyup)/);
    expect(src).not.toMatch(/\.checked\s*=|location\.(href|assign|replace)\s*=?|window\.open|chrome\.storage|localStorage|sessionStorage|sendMessage|fetch\(/);
  });
});

describe('the service worker and the saved password', () => {
  function worker(respond) {
    const store = { local: { token: 'nm7h_test' }, session: {} };
    const area = (name) => ({
      get: async (keys) => { const all = store[name]; if (typeof keys === 'string') keys = [keys]; return Object.fromEntries((keys || Object.keys(all)).filter((k) => k in all).map((k) => [k, all[k]])); },
      set: async (o) => { Object.assign(store[name], o); },
      remove: async (keys) => { for (const k of [].concat(keys)) delete store[name][k]; },
    });
    const calls = [];
    const listeners = {};
    const box = {
      importScripts: () => vm.runInContext(read('src/config.js'), box),
      btoa, Uint8Array, String, JSON, Date, Math, Number, Array, Error, Promise, URL, console,
      fetch: async (url, init) => {
        calls.push({ url, method: init.method, body: init.body ? JSON.parse(init.body) : null });
        const r = respond(url);
        return { ok: r.status < 400, status: r.status, json: async () => r.body };
      },
      chrome: {
        runtime: { id: 'ext', getURL: (p) => p, getManifest: () => ({ version: '1.2.0' }), onMessage: { addListener: (fn) => { listeners.msg = fn; } }, onInstalled: { addListener() {} } },
        storage: { local: area('local'), session: area('session') },
        tabs: { onRemoved: { addListener() {} }, create() {} },
        action: { setBadgeText() {}, setBadgeBackgroundColor() {} },
      },
    };
    box.globalThis = box;
    vm.createContext(box);
    vm.runInContext(read('background.js'), box);
    const send = (msg, sender = { id: 'ext' }) => new Promise((resolve) => { listeners.msg(msg, sender, resolve); });
    return { store, calls, send };
  }
  const API = 'https://nm7-api.onrender.com/api/helper';

  it('fetches it on the popup’s request, hands it back and stores it nowhere', async () => {
    const w = worker(() => ({ status: 200, body: { email: CREDS.email, address: CREDS.email, password: CREDS.password } }));
    const r = await w.send({ type: 'site-password', host: 'acme.wd3.myworkdayjobs.com' });
    expect(r).toEqual({ email: CREDS.email, password: CREDS.password });
    expect(w.calls).toEqual([{ url: `${API}/site-password`, method: 'POST', body: { host: 'acme.wd3.myworkdayjobs.com', version: '1.2.0' } }]);
    expect(JSON.stringify(w.store)).not.toContain(CREDS.password);
    // an older API that sends only `address` (the chosen email under its old name) still works
    const old = worker(() => ({ status: 200, body: { address: 'sai@example.com', password: CREDS.password } }));
    expect(await old.send({ type: 'site-password', host: 'acme.wd3.myworkdayjobs.com' })).toEqual({ email: 'sai@example.com', password: CREDS.password });
    await w.send({ type: 'site-used', host: 'acme.wd3.myworkdayjobs.com' });
    expect(w.calls[1]).toEqual({ url: `${API}/site-password/used`, method: 'POST', body: { host: 'acme.wd3.myworkdayjobs.com' } });
  });

  it('never answers a page script, and says to pair again when the token is from 1.1', async () => {
    const w = worker(() => ({ status: 200, body: { address: CREDS.email, password: CREDS.password } }));
    const fromPage = await w.send({ type: 'site-password', host: 'acme.wd3.myworkdayjobs.com' }, { id: 'ext', tab: { id: 3 } });
    expect(fromPage.error).toBeTruthy();
    expect(w.calls).toEqual([]);
    const old = worker(() => ({ status: 403, body: { error: { code: 'scope', message: 'The helper can’t do that.' } } }));
    expect((await old.send({ type: 'site-password', host: 'acme.wd3.myworkdayjobs.com' })).error).toContain('connect it again');
    const locked = worker(() => ({ status: 403, body: { error: { code: 'locked', message: 'Unlock your saved password on nm7.si first.' } } }));
    expect((await locked.send({ type: 'site-password', host: 'acme.wd3.myworkdayjobs.com' })).error).toBe('Unlock your saved password on nm7.si first.');
  });
});
