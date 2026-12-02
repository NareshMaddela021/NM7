// Admin -> Auto Apply -> WhatsApp updates (backend/app/autoapply/wa.py): the switch (OFF until Meta approves the
// templates in docs/whatsapp/templates.md), the daily cap per person, the provider's keys (set / not set, never the
// values), and the counts: people on / stopped, messages and taps today and in 30 days.
import { useState } from 'react';
import { Kpi, Panel } from '../AdminUI';
import { Loading, http, useAction, useApi } from './common';

const API = '/api/admin/whatsapp-updates';
const LABEL = { verify: 'Codes', jobs_today: 'Daily jobs', question: 'Questions', reply: 'Reply alerts', week: 'Weekly', card: 'Job cards', approved: 'Approved', skipped: 'Skipped', stopped: 'Stop confirmations', tap_show: 'Show jobs taps', tap_a: 'Approve taps', tap_s: 'Skip taps', tap_stop: 'Stop taps' };
const list = (o) => Object.entries(o || {}).map(([k, v]) => `${LABEL[k] || k.replace(/_/g, ' ')} ${v}`).join(' · ') || 'none';

export default function WhatsAppUpdatesAdmin({ toast }) {
  const st = useApi(API);
  const [busy, run] = useAction(toast);
  const [ask, setAsk] = useState(false);
  const save = (body, msg) => run(async () => { await http(API, { method: 'PUT', body }); st.reload(); setAsk(false); }, msg);
  return (
    <Panel title="WhatsApp updates (job seekers)">
      <Loading st={st}>{(d) => (
        <div className="stack g12" data-testid="wa-admin">
          <span className="xs muted">Daily jobs with Approve / Skip for each, question and reply alerts, and the weekly summary, over the calling agent’s WhatsApp provider ({d.provider.label}{d.provider.ready ? '' : ', keys not set'}). Keep it OFF until every template in docs/whatsapp/templates.md is approved in WhatsApp Manager.</span>
          <div className="row g8" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
            <strong data-testid="wa-admin-state">{d.on ? 'WhatsApp updates are ON' : 'WhatsApp updates are OFF: nothing is sent'}</strong>
            {d.on
              ? <button type="button" className="btn btn-outline" disabled={busy} onClick={() => save({ on: false, perDay: d.perDay }, 'Turned off')} data-testid="wa-admin-off">Turn off</button>
              : !ask && <button type="button" className="btn btn-signal" disabled={busy} onClick={() => setAsk(true)} data-testid="wa-admin-on">Turn on</button>}
          </div>
          {ask && (
            <div className="row g8 well" role="alert" style={{ flexWrap: 'wrap' }}>
              <span className="small">Only turn this on once Meta has approved every template. People who opted in start getting messages on the next pass.</span>
              <button type="button" className="btn btn-signal" disabled={busy} onClick={() => save({ on: true, perDay: d.perDay }, 'Turned on')} data-testid="wa-admin-on-confirm">Templates are approved: turn on</button>
              <button type="button" className="link-btn small" onClick={() => setAsk(false)}>Cancel</button>
            </div>
          )}
          <label className="row g8" style={{ alignItems: 'center' }}>
            <span className="small">Messages a day per person (at most)</span>
            <select className="input" style={{ width: 80 }} value={d.perDay} disabled={busy} onChange={(e) => save({ on: d.on, perDay: Number(e.target.value) }, 'Saved')} data-testid="wa-admin-cap">
              {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
            </select>
          </label>
          <div className="kpis adx-kpis">
            <Kpi label="People on" value={d.people.on} sub={`${d.people.verified} proved a number`} />
            <Kpi label="Said STOP" value={d.people.stopped} sub="channel off" />
          </div>
          <span className="xs muted" data-testid="wa-admin-today">Last 24 hours: {list(d.today)}</span>
          <span className="xs muted">Last 30 days: {list(d.d30)}</span>
          <span className="xs muted">Provider keys: {Object.entries(d.provider.keys).map(([k, v]) => `${k} ${v ? 'set' : 'not set'}`).join(' · ') || 'test provider (no keys)'}. Webhook: {d.webhook}</span>
        </div>
      )}</Loading>
    </Panel>
  );
}
