// nm7 Courses, How the web works and APIs: the request tester. Method (GET, POST, PUT, DELETE), URL, headers (rows
// to add and remove), a JSON body and Send; the answer shows the status code, the time, the headers and the body, and
// On the wire shows both messages as real text. It talks to nm7's practice API (lib/lessons/web/tester.js): made-up
// jobs, students and applications in MY own sandbox on the server, which Reset puts back as they started. Used by a web
// lesson's Try it (WebTryIt.jsx, judged in the page) and by an API practice task (pages/me/practice/ApiPractice.jsx,
// `task`: judged on the server, which saves the solve).
import { useId, useState } from 'react';
import { IcPlay, IcPlus, IcRefresh, IcX, IcInfo } from '../../../components/icons';
import { CAN_SEND, METHODS, resetSandbox, sendRequest } from '../../../lib/lessons/web/tester';
import { statusClass } from '../../../lib/lessons/web/play';
import { WireText } from './WebScene';
import '../../../styles/web-course.css';

const fresh = (start) => ({
  method: start?.method || 'GET',
  url: start?.url || '',
  headers: (start?.headers || []).map((h) => ({ name: h.name, value: h.value })),
  body: start?.body || '',
});

function Answer({ r, t }) {
  if (!r?.response) return null;
  const res = r.response;
  const headers = Object.entries(res.headers || {});
  return (
    <section className="wx-answer" aria-label={t('wx.answer')} data-testid="wx-answer">
      <div className="row g8 wrap">
        <span className="wx-code" data-c={statusClass(res.status)} data-testid="wx-status">{t('wx.status')} {res.status} {res.reason}</span>
        {Number.isFinite(r.ms) && <span className="xs muted">{t('wx.ms', { n: r.ms })}</span>}
      </div>
      <h4 className="dx-h">{t('wx.resHeaders')}</h4>
      <dl className="wx-hlist">
        {headers.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
      </dl>
      <h4 className="dx-h">{t('wx.resBody')}</h4>
      {res.body ? <pre className="wx-pre wx-body" data-testid="wx-res-body">{res.body}</pre> : <p className="small muted">{t('wx.noBody')}</p>}
      <details className="wx-raw">
        <summary>{t('wx.wire')}</summary>
        <WireText text={r.request?.raw} label={t('wx.request')} testid="wx-raw-request" />
        <WireText text={res.raw} label={t('wx.response')} testid="wx-raw-response" />
      </details>
    </section>
  );
}

export default function RequestTester({ start, task, onResult, t }) {
  const id = useId();
  const [f, setF] = useState(() => fresh(start));
  const [sending, setSending] = useState(false);
  const [r, setR] = useState(null);
  const [err, setErr] = useState('');
  const [resetState, setResetState] = useState('');
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));
  const setHeader = (k, part, v) => setF((x) => ({ ...x, headers: x.headers.map((h, j) => (j === k ? { ...h, [part]: v } : h)) }));
  const send = async (e) => {
    e?.preventDefault();
    if (sending || !CAN_SEND) return;
    setSending(true); setErr(''); setResetState('');
    try {
      const out = await sendRequest(f, task);
      setR(out);
      if (!out.ok) setErr(t('wx.unknownHost'));
      await onResult?.(out);
    } catch (x) {
      setErr(t('wx.sendFailed', { msg: x?.message || '' }));
    } finally {
      setSending(false);
    }
  };
  const reset = async () => {
    setResetState('busy');
    try { await resetSandbox(); setResetState('done'); } catch (x) { setResetState(''); setErr(t('wx.sendFailed', { msg: x?.message || '' })); }
  };
  const noBody = f.method === 'GET' || f.method === 'DELETE';
  return (
    <form className="wx-tester" onSubmit={send} aria-label={t('wx.tester')} data-testid="wx-tester">
      <div className="wx-reqline">
        <label className="sr-only" htmlFor={`${id}-m`}>{t('wx.method')}</label>
        <select id={`${id}-m`} className="wx-method-pick" data-m={f.method} value={f.method} onChange={(e) => set('method', e.target.value)} data-testid="wx-method">
          {METHODS.map((m) => <option key={m} value={m}>{m}</option>)}
        </select>
        <label className="sr-only" htmlFor={`${id}-u`}>{t('wx.url')}</label>
        <input id={`${id}-u`} className="wx-url-in" value={f.url} onChange={(e) => set('url', e.target.value)} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" inputMode="url" data-testid="wx-url" />
        <button type="submit" className="btn btn-ink wx-send" disabled={sending || !CAN_SEND} data-testid="wx-send"><IcPlay size={16} />{sending ? t('wx.sending') : t('wx.send')}</button>
      </div>
      <fieldset className="wx-headers">
        <legend className="dx-h">{t('wx.headers')}</legend>
        {f.headers.map((h, k) => (
          <div className="wx-hrow" key={k}>
            <input aria-label={`${t('wx.hName')} ${k + 1}`} placeholder={t('wx.hName')} value={h.name} onChange={(e) => setHeader(k, 'name', e.target.value)} spellCheck={false} autoCapitalize="off" data-testid={`wx-h-name-${k}`} />
            <input aria-label={`${t('wx.hValue')} ${k + 1}`} placeholder={t('wx.hValue')} value={h.value} onChange={(e) => setHeader(k, 'value', e.target.value)} spellCheck={false} autoCapitalize="off" data-testid={`wx-h-value-${k}`} />
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setF((x) => ({ ...x, headers: x.headers.filter((_, j) => j !== k) }))} aria-label={t('wx.removeHeader', { n: k + 1 })} data-testid={`wx-h-remove-${k}`}><IcX size={14} /></button>
          </div>
        ))}
        <button type="button" className="btn btn-outline btn-sm" onClick={() => setF((x) => ({ ...x, headers: [...x.headers, { name: '', value: '' }] }))} data-testid="wx-add-header"><IcPlus size={14} />{t('wx.addHeader')}</button>
      </fieldset>
      <div className="wx-bodyin">
        <label className="dx-h" htmlFor={`${id}-b`}>{t('wx.body')}</label>
        <textarea id={`${id}-b`} rows={noBody && !f.body ? 2 : 6} value={f.body} onChange={(e) => set('body', e.target.value)} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" data-testid="wx-body" />
        {noBody && <span className="xs muted">{t('wx.bodyNote')}</span>}
      </div>
      <div className="row g8 wrap wx-sandbox">
        <button type="button" className="btn btn-ghost btn-sm" onClick={reset} disabled={resetState === 'busy' || !CAN_SEND} data-testid="wx-reset"><IcRefresh size={14} />{resetState === 'busy' ? t('wx.resetting') : t('wx.reset')}</button>
        <span className="xs muted">{t('wx.sandbox')}</span>
      </div>
      {resetState === 'done' && <p className="xs wx-ok" role="status" data-testid="wx-reset-done">{t('wx.resetDone')}</p>}
      {!CAN_SEND && <p className="cx-feedback cx-feedback-hint" data-testid="wx-need-live"><IcInfo size={18} /><span>{t('wx.needLive')}</span></p>}
      {err && <p className="cx-feedback cx-feedback-wrong" role="alert" data-testid="wx-error">{err}</p>}
      <div aria-live="polite">{r?.response ? <Answer r={r} t={t} /> : !err && <p className="small muted">{t('wx.sendFirst')}</p>}</div>
    </form>
  );
}
