// nm7 Courses, How the web works and APIs: draws one picture of a web lesson (lib/lessons/web/play.js). Left, the stage:
// the address bar (it types itself out, with the https lock), the network boxes (browser, DNS, server, database, CDN,
// login service) with a labelled message flying from one to another (the box it reaches glows), the list of this
// step's messages (for screen readers and reduced motion too) and what the browser shows. Right (below on phones): the
// On the wire panel (the real request and response text, method, status and header names marked) and the timing bar
// (DNS, connect, request, server, download). prefers-reduced-motion turns the flying and typing off: the same steps,
// each shown at its end.
import { IcBook, IcColumns, IcGlobe, IcGrid, IcKey, IcLock, IcMonitor, IcAlert } from '../../../components/icons';
import { statusClass, timingParts, wireLines } from '../../../lib/lessons/web/play';
import '../../../styles/web-course.css';

const NODE_ICON = { browser: IcMonitor, dns: IcBook, server: IcGrid, db: IcColumns, cdn: IcGlobe, auth: IcKey };

export const nodeLabel = (lesson, kind, t) => lesson?.labels?.[kind] || t(`wx.node.${kind}`);

export function AddressBar({ address, typing, t }) {
  return (
    <div className="wx-bar" data-testid="wx-address">
      <span className="wx-lock" data-lock={address.lock || undefined} title={address.lock ? t('wx.secure') : t('wx.notSecure')}>
        {address.lock ? <IcLock size={14} label={t('wx.secure')} /> : <span className="sr-only">{t('wx.notSecure')}</span>}
      </span>
      {address.lock && <span className="wx-scheme" aria-hidden="true">https://</span>}
      <span key={`${address.text}:${typing ? 1 : 0}`} className="wx-url" data-typing={typing || undefined} style={{ '--len': address.text.length }} aria-label={`${t('wx.address')}: ${address.text}`}>{address.text}</span>
    </div>
  );
}

/** One HTTP message as text, with the method, the status code and the header names marked. */
export function WireText({ text, label, testid }) {
  const lines = wireLines(text);
  return (
    <figure className="wx-wire-part">
      <figcaption className="dx-h">{label}</figcaption>
      <pre className="wx-pre" data-testid={testid}>
        {lines.map((l, i) => {
          let inner;
          if (l.kind === 'start' && l.method) inner = <><b className="wx-method" data-m={l.method}>{l.method}</b> <span className="wx-path">{l.path}</span> <span className="wx-ver">{l.version}</span></>;
          else if (l.kind === 'start') inner = <><span className="wx-ver">{l.version}</span> <b className="wx-status" data-c={statusClass(l.status)}>{l.status}</b> <span className="wx-reason">{l.reason}</span></>;
          else if (l.kind === 'header') inner = <><b className="wx-hname">{l.name}</b>: <span className="wx-hval">{l.value}</span></>;
          else inner = l.text || '';
          return <span key={i} className="wx-line" data-kind={l.kind}>{inner}{'\n'}</span>;
        })}
      </pre>
    </figure>
  );
}

export function Wire({ wire, t }) {
  return (
    <section className="wx-wire" aria-label={t('wx.wire')} data-testid="wx-wire">
      <h3 className="dx-h">{t('wx.wire')}</h3>
      {!wire?.request && !wire?.response && <p className="small muted">{t('wx.wireEmpty')}</p>}
      {wire?.request && <WireText text={wire.request} label={t('wx.request')} testid="wx-wire-request" />}
      {wire?.response && <WireText text={wire.response} label={t('wx.response')} testid="wx-wire-response" />}
    </section>
  );
}

export function Timing({ timing, t }) {
  const { parts, total, all } = timingParts(timing);
  return (
    <section className="wx-timing" aria-label={t('wx.timing')} data-testid="wx-timing">
      <h3 className="dx-h">{t('wx.timing')}</h3>
      <div className="wx-tbar" aria-hidden="true">
        {parts.map((p) => <span key={p.part} className="wx-tseg" data-part={p.part} data-off={!p.shown || undefined} style={{ width: `${(p.ms / (all || 1)) * 100}%` }} />)}
      </div>
      <ul className="wx-tlist">
        {parts.map((p) => (
          <li key={p.part} data-off={!p.shown || undefined}><i className="wx-tdot" data-part={p.part} />{t(`wx.t.${p.part}`)} <span className="wx-tms">{t('wx.ms', { n: p.ms })}</span></li>
        ))}
      </ul>
      <p className="small wx-ttotal" data-testid="wx-timing-total">{t('wx.total', { n: total })}</p>
    </section>
  );
}

function Page({ page, t }) {
  const kind = page?.kind || 'blank';
  return (
    <div className="wx-page" data-kind={kind} aria-label={t('wx.page')} data-testid="wx-page">
      {kind === 'blank' && <span className="small muted">{t('wx.pageBlank')}</span>}
      {kind === 'loading' && <><span className="wx-skel" /><span className="wx-skel" /><span className="sr-only">{t('wx.pageLoading')}</span></>}
      {kind === 'cards' && (page.items || []).map((c) => <span key={c.title} className="wx-card"><b>{c.title}</b><span className="xs muted">{c.meta}</span></span>)}
      {kind === 'error' && <span className="wx-perr"><IcAlert size={16} />{page.text}</span>}
      {kind === 'text' && <span className="wx-ptext">{page.text}</span>}
    </div>
  );
}

export default function WebScene({ lesson, view, fx, t }) {
  const nodes = view.nodes || lesson.nodes;
  const msg = view.msg;
  const from = msg ? nodes.indexOf(msg.from) : -1;
  const to = msg ? nodes.indexOf(msg.to) : -1;
  const last = view.log?.[view.log.length - 1];
  const name = (k) => nodeLabel(lesson, k, t);
  return (
    <div className="cx-scene wx-scene" data-scene="web" data-testid="cx-scene">
      <div className="wx-stage">
        {view.address && <AddressBar address={view.address} typing={view.typing} t={t} />}
        <div className="wx-net" style={{ '--n': nodes.length }} aria-label={t('wx.stage')} data-testid="wx-net">
          <ol className="wx-nodes">
            {nodes.map((k) => {
              const Ic = NODE_ICON[k];
              const glow = msg ? msg.to === k : false;
              return (
                <li key={k} className="wx-node" data-kind={k} data-glow={glow ? msg.kind : undefined} data-got={!msg && last?.to === k ? true : undefined} data-testid={`wx-node-${k}`}>
                  <span className="wx-node-ic"><Ic size={22} /></span>
                  <span className="wx-node-l">{name(k)}</span>
                  {view.notes?.[k] && <span className="wx-note" data-testid={`wx-note-${k}`}>{view.notes[k]}</span>}
                </li>
              );
            })}
          </ol>
          {msg && from >= 0 && to >= 0 && (
            <span key={fx?.fly || 0} className="wx-msg" data-kind={msg.kind} style={{ '--from': from, '--to': to }} aria-hidden="true" data-testid="wx-msg">{msg.label}</span>
          )}
        </div>
        <section aria-label={t('wx.messages')}>
          {view.log?.length > 0 ? (
            <ol className="wx-log" data-testid="wx-log">
              {view.log.map((m, i) => (
                <li key={i} data-kind={m.kind}><span className="wx-log-who">{t('wx.msgFromTo', { from: name(m.from), to: name(m.to) })}</span><span className="wx-log-l">{m.label}</span></li>
              ))}
            </ol>
          ) : <p className="xs muted wx-log-none">{t('wx.noMessages')}</p>}
        </section>
        <Page page={view.page} t={t} />
      </div>
      <div className="wx-side">
        <Wire wire={view.wire} t={t} />
        {view.timing && <Timing timing={view.timing} t={t} />}
      </div>
    </div>
  );
}
