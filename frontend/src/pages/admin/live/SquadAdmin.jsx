// Admin -> Settings -> Squad invites (backend app/me/squad.py): the switch (OFF by default), the monthly cap per
// inviter, invites sent (today, this month, all), rewards given / capped / flagged / refunded, and the latest ones. A
// reward is 5 extra Auto Apply applications a day for 7 days for both, on an invited friend's first paid purchase
// (taken back on a refund). A flagged one (the inviter's device, network, phone, UPI or card) is never blocked by
// itself: "Give anyway" starts the bonus days after a look.
import { useEffect, useState } from 'react';
import { useToast } from '../../../components/ui';
import { Loading, http, useAction, useApi } from './common';
import { IcHeart } from '../../../components/icons';

const FLAG = { same_device: 'inviter’s device', same_network: 'inviter’s network', disposable_email: 'throwaway email', same_phone: 'inviter’s phone', phone_used: 'phone used before', same_upi: 'inviter’s UPI ID', same_card: 'inviter’s card' };
const STATUS = { granted: 'Both given', capped: 'Friend only (inviter at cap)', flagged: 'Flagged', pending: 'Giving…', refunded: 'Refunded - taken back' };

export function SquadAdmin() {
  const toast = useToast();
  const st = useApi('/api/admin/squad');
  const [busy, run] = useAction(toast);
  const [f, setF] = useState(null);
  useEffect(() => { if (st.data) setF({ on: st.data.on, cap: String(st.data.monthlyCap) }); }, [st.data]);
  const capOk = /^\d+$/.test(f?.cap ?? '') && Number(f.cap) <= 100;
  const save = () => run(async () => { await http('/api/admin/squad', { method: 'PUT', body: { on: f.on, monthlyCap: Number(f.cap) } }); st.reload(); }, 'Squad invites saved');
  const grant = (r) => run(async () => {
    if (!window.confirm(`Give ${r.friend.name} and ${r.inviter.name} 5 extra Auto Apply applications a day for 7 days?`)) return;
    await http(`/api/admin/squad/${r.friendId}/grant`, { method: 'POST' });
    st.reload();
  }, 'Reward given');
  return (
    <section className="mcard as-sec" id="set-squad-invites" aria-label="Squad invites" data-testid="squad-admin">
      <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcHeart /></span><span className="mcard-ht"><h2 className="mcard-title">Squad invites</h2><span className="mcard-sub">WhatsApp invites with ready messages. A friend’s first paid purchase gives both 5 extra Auto Apply applications a day for 7 days; a refund takes it back. Starts only once Razorpay payments are live.</span></span></header>
      <Loading st={st}>{(d) => (
        <div className="stack g12">
          {f && (
            <div className="row g12" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
              <label className="row g8 small"><input type="checkbox" checked={f.on} onChange={(e) => setF({ ...f, on: e.target.checked })} data-testid="squad-on" />Turn on squad invites</label>
              <label className="row g8 small">Rewards per inviter a month <input className="input" type="number" inputMode="numeric" min={0} max={100} style={{ height: 38, width: 80 }} value={f.cap} aria-invalid={capOk ? undefined : 'true'} onChange={(e) => setF({ ...f, cap: e.target.value })} data-testid="squad-cap" /></label>
              <button type="button" className="btn btn-outline" disabled={busy || !capOk} onClick={save} data-testid="squad-save">Save</button>
            </div>
          )}
          <div className="mgrid-3">
            <div className="mstat"><span className="mstat-l">Invites today</span><strong className="mstat-v" data-testid="squad-today">{d.invites.today.invites}</strong><span className="xs muted">{d.invites.today.senders} people</span></div>
            <div className="mstat"><span className="mstat-l">Invites this month</span><strong className="mstat-v">{d.invites.month.invites}</strong><span className="xs muted">{d.invites.month.senders} people</span></div>
            <div className="mstat"><span className="mstat-l">Bonus weeks given</span><strong className="mstat-v" data-testid="squad-bonuses-given">{d.credits.bonuses}</strong><span className="xs muted">{d.credits.granted} both · {d.credits.capped} friend only · {d.credits.flagged} flagged · {d.credits.refunded} refunded</span></div>
          </div>
          {d.rows.length === 0 ? <span className="small muted">No rewards yet.</span> : (
            <div style={{ overflowX: 'auto' }}>
              <table className="table mtable"><thead><tr><th>Friend</th><th>Invited by</th><th>Purchased</th><th>Status</th><th /></tr></thead>
                <tbody>{d.rows.map((r) => (
                  <tr key={r.friendId} data-testid="squad-row">
                    <td className="small">{r.friend.name}<div className="xs muted" style={{ overflowWrap: 'anywhere' }}>{r.friend.email}</div></td>
                    <td className="small">{r.inviter.name}</td>
                    <td className="small">{new Date(r.at).toLocaleDateString('en-IN')}{r.orderId && <div className="xs muted">{r.orderId}</div>}</td>
                    <td className="small">{STATUS[r.status] || r.status}{r.flags.length > 0 && <div className="xs muted">{r.flags.map((x) => FLAG[x] || x).join(', ')}</div>}</td>
                    <td>{r.status === 'flagged' && <button type="button" className="btn btn-outline" style={{ minHeight: 32 }} disabled={busy} onClick={() => grant(r)} data-testid="squad-grant">Give anyway</button>}</td>
                  </tr>
                ))}</tbody></table>
            </div>
          )}
        </div>
      )}</Loading>
    </section>
  );
}
