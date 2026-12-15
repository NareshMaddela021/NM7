// Nm7 Apply helper 1.2: the sign-up / sign-in page of a company's hiring system (Workday, Greenhouse, Lever, Ashby,
// SuccessFactors, iCIMS, Taleo). Injected only when the candidate taps "Fill email and password" in the helper, on
// one of those sites only. It types the email the candidate chose on Nm7 (their account email, or their Nm7
// application address) into the email field and the password they set for company job sites into the password
// fields (the password and its "type it again" field), then STOPS.
//
// It never presses Submit, Sign in, Create account or any other button, never presses Enter, never sends the form,
// never ticks a box (terms, consent, "remember me"), never touches a CAPTCHA, never types an OTP or a code, and never
// moves to another page. It types nothing into a field that already has something in it. The password is a function
// argument only: it is never stored here, never put on the page anywhere else, and never sent back.
(function () {
  if (globalThis.Nm7Account) return;

  // the hiring systems whose account pages it may fill (their own hosts only)
  const SYSTEMS = [
    ['workday', /(^|\.)(myworkdayjobs|myworkdaysite|myworkday)\.com$/],
    ['greenhouse', /(^|\.)greenhouse\.io$/],
    ['lever', /(^|\.)lever\.co$/],
    ['ashby', /(^|\.)ashbyhq\.com$/],
    ['successfactors', /(^|\.)(successfactors\.(com|eu)|sapsf\.(com|eu|cn)|jobs\.sap\.com)$/],
    ['icims', /(^|\.)icims\.com$/],
    ['taleo', /(^|\.)taleo\.net$/],
  ];
  const CAPTCHA = '[class*="captcha" i],[id*="captcha" i],[name*="captcha" i],.g-recaptcha,.h-captcha,.cf-turnstile,[data-sitekey]';
  const EMAILISH = /e-?mail|user(name)?|login|sign.?in.?id/i;
  const CODEISH = /otp|one.?time|verif|code|token|pin\b|captcha|search|phone|mobile/i;

  function siteOf(host) {
    return String(host || '').toLowerCase().replace(/\.$/, '').replace(/^www\./, '');
  }

  function system(host) {
    const h = siteOf(host);
    if (!h || (globalThis.Nm7Blocklist && globalThis.Nm7Blocklist.isBlocked(h))) return '';
    const hit = SYSTEMS.find(([, re]) => re.test(h));
    return hit ? hit[0] : '';
  }

  function usable(el) {
    if (!el || el.disabled || el.readOnly) return false;
    if (el.closest && el.closest(CAPTCHA)) return false;
    if (el.closest && el.closest('[hidden],[aria-hidden="true"]')) return false;
    try {
      const st = getComputedStyle(el);
      if (st.display === 'none' || st.visibility === 'hidden') return false;
    } catch { /* no style: keep it */ }
    return true;
  }

  function words(el) {
    return [el.name, el.id, el.getAttribute('autocomplete'), el.getAttribute('aria-label'), el.getAttribute('placeholder'),
      el.getAttribute('data-automation-id'), ...(el.labels ? [...el.labels].map((l) => l.textContent) : [])].filter(Boolean).join(' ');
  }

  function emailField(el) {
    const type = String(el.getAttribute('type') || 'text').toLowerCase();
    const w = words(el);
    if (CODEISH.test(w) && !/e-?mail/i.test(w)) return false;
    if (String(el.getAttribute('autocomplete') || '').toLowerCase() === 'one-time-code') return false;
    if (type === 'email') return true;
    return type === 'text' && EMAILISH.test(w);
  }

  function setValue(el, value) {
    try { el.focus({ preventScroll: true }); } catch { /* not focusable */ }
    const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value');
    if (d && d.set) d.set.call(el, value); else el.value = value;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    try { el.blur(); } catch { /* fine */ }
  }

  // creds: { email, password } held by the popup for this one tap. Returns counts only, never the password.
  function fill(creds) {
    const host = siteOf(location.hostname);
    const name = system(host);
    if (!name) return { unsupported: true, host };
    const out = { host, system: name, email: 0, password: 0, kept: 0, fields: 0 };
    const inputs = [...document.querySelectorAll('input')].filter(usable);
    const passwords = inputs.filter((el) => String(el.getAttribute('type') || '').toLowerCase() === 'password').slice(0, 2);
    const emails = inputs.filter(emailField).slice(0, 2);
    out.fields = passwords.length + emails.length;
    if (!passwords.length && !emails.length) return out;
    const email = String((creds && creds.email) || '');
    const password = String((creds && creds.password) || '');
    for (const el of emails) {
      if (!email) break;
      if (el.value && el.value !== email) { out.kept += 1; continue; }
      setValue(el, email);
      out.email += 1;
    }
    for (const el of passwords) {
      if (!password) break;
      if (el.value) { out.kept += 1; continue; }
      setValue(el, password);
      out.password += 1;
    }
    return out;
  }

  globalThis.Nm7Account = { fill, system, SYSTEMS };
})();
