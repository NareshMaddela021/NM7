// Auto Apply 2.0 > Email & WhatsApp > WhatsApp updates (backend/app/autoapply/wa.py). Shown only while Admin's
// "WhatsApp updates" switch is on (the API answers 404 otherwise and this draws nothing). The person agrees to the
// consent "WhatsApp updates", gets a 6-digit code on WhatsApp and types it here; then Nm7 sends the daily jobs (with
// Approve / Skip for each), questions, replies and the weekly summary. They can turn it off, or take the consent back
// (the kept messages are deleted). Strings in English, Telugu and Hindi (waStrings.js).
import { useCallback, useEffect, useState } from 'react';
import { useLang } from '../../lib/i18n';
import { http } from '../../services/http';
import { wt } from './waStrings';

const API = '/api/me/whatsapp-updates';
const hm = (s) => { const [h, m] = String(s || '0:0').split(':').map(Number); return `${((h + 11) % 12) + 1}${m ? `:${String(m).padStart(2, '0')}` : ''} ${h < 12 ? 'AM' : 'PM'}`; };
const fmt = (v) => (v ? new Date(v).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }) : '');

/** The card itself (no requests), so tests can draw each state. */
export function WhatsAppUpdatesView({ d, lang = 'en', f, setF, busy, err, onSend, onVerify, onToggle, onWithdraw }) {
  const t = wt(lang);
  const agreed = d.consent === 'granted';
  return (
    <section className="mcard stack g12" aria-labelledby="wa-h" data-testid="wa-card">
      <h2 id="wa-h" className="mcard-title">{t('wa.title')}</h2>
      <p className="small muted" style={{ margin: 0 }}>{t('wa.sub', { from: hm(d.quiet.from), to: hm(d.quiet.to), n: d.perDay })}</p>
      <p className="xs muted" style={{ margin: 0 }}>{t('wa.approveEach')}</p>
      {d.on ? (
        <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
          <strong className="small" data-testid="wa-on">{t('wa.on', { p: d.phone })}</strong>
          <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onToggle(false)} data-testid="wa-off">{t('wa.turnOff')}</button>
        </div>
      ) : d.verifiedAt && agreed ? (
        <div className="stack g8">
          {d.optedOutAt && <p className="mcard mcard-tight mcard-warn small" role="status" style={{ margin: 0 }} data-testid="wa-stopped">{t('wa.stopped', { at: fmt(d.optedOutAt) })}</p>}
          <div><button type="button" className="btn btn-signal btn-sm" disabled={busy} onClick={() => onToggle(true)} data-testid="wa-on-again">{t('wa.turnOn')}</button></div>
        </div>
      ) : (
        <form className="stack g8" onSubmit={(e) => { e.preventDefault(); if (d.pending) onVerify(); else onSend(); }} aria-label={t('wa.title')}>
          {!agreed && <p className="small" style={{ margin: 0 }} data-testid="wa-consent">{d.consentText}</p>}
          {!d.pending ? (
            <>
              <label className="field stack g4" style={{ maxWidth: 320 }}>
                <span className="label">{t('wa.phone')}</span>
                <input className="input" inputMode="tel" autoComplete="tel" value={f.phone} placeholder={t('wa.phonePh')} onChange={(e) => setF({ ...f, phone: e.target.value })} data-testid="wa-phone" />
                {d.profilePhone && <span className="xs muted">{t('wa.phoneHint', { p: d.profilePhone })}</span>}
              </label>
              <label className="field stack g4" style={{ maxWidth: 320 }}>
                <span className="label">{t('wa.lang')}</span>
                <select className="input" value={f.lang} onChange={(e) => setF({ ...f, lang: e.target.value })} data-testid="wa-lang">
                  {d.langs.map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
                </select>
              </label>
              {!agreed && (
                <label className="row g8" style={{ alignItems: 'flex-start', minHeight: 44 }}>
                  <input type="checkbox" checked={f.agree} onChange={(e) => setF({ ...f, agree: e.target.checked })} data-testid="wa-agree" />
                  <span className="small">{t('wa.agree')}</span>
                </label>
              )}
              <div><button type="submit" className="btn btn-signal" disabled={busy || (!agreed && !f.agree)} data-testid="wa-send">{t('wa.send')}</button></div>
            </>
          ) : (
            <>
              <p className="small" role="status" style={{ margin: 0 }} data-testid="wa-sent">{t('wa.sent', { p: d.pending })}</p>
              <label className="field stack g4" style={{ maxWidth: 200 }}>
                <span className="label">{t('wa.code')}</span>
                <input className="input" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={f.code} onChange={(e) => setF({ ...f, code: e.target.value.replace(/\D/g, '') })} data-testid="wa-code" />
              </label>
              <div className="row g8" style={{ flexWrap: 'wrap' }}>
                <button type="submit" className="btn btn-signal" disabled={busy || f.code.length < 6} data-testid="wa-verify">{t('wa.verify')}</button>
                <button type="button" className="link-btn small" disabled={busy} onClick={onSend}>{t('wa.send')}</button>
              </div>
            </>
          )}
        </form>
      )}
      {err && <p className="error" role="alert" style={{ margin: 0 }}>{err}</p>}
      {agreed && <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={onWithdraw} data-testid="wa-withdraw">{t('wa.withdraw')}</button>}
    </section>
  );
}

export default function WhatsAppUpdates({ toast }) {
  const [, lang] = useLang();
  const t = wt(lang);
  const [d, setD] = useState(null);
  const [f, setF] = useState({ phone: '', lang: 'en', agree: false, code: '' });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const load = useCallback(() => http(API).then((x) => { setD(x); setF((o) => ({ ...o, lang: x.lang })); }, () => setD(null)), []);
  useEffect(() => { load(); }, [load]);
  if (!d) return null;
  const act = async (fn, ok) => {
    setBusy(true); setErr('');
    try { setD(await fn()); if (ok) toast(ok); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <WhatsAppUpdatesView d={d} lang={lang} f={f} setF={setF} busy={busy} err={err}
      onSend={() => act(() => http(`${API}/code`, { method: 'POST', body: { phone: f.phone, lang: f.lang, consent: f.agree } }))}
      onVerify={() => act(() => http(`${API}/verify`, { method: 'POST', body: { code: f.code } }), t('wa.saved'))}
      onToggle={(on) => act(() => http(API, { method: 'PUT', body: { on, lang: d.lang } }), t('wa.saved'))}
      onWithdraw={() => act(() => http(`${API}/consent`, { method: 'DELETE' }), t('wa.withdrawn'))} />
  );
}
