// Admin -> Practice -> Programs (backend app/roleprograms/router.py, "settings" access because it sets prices; every
// change audit logged). One row per role program: its price in rupees for the whole program (empty = not set: students
// see "Price coming soon" and can't buy), the fresher pay shown on its page (empty = the file's default) and whether
// students see it. A program is for sale only with a price and payments on (Settings: pricing visible and Razorpay);
// the order's amount is always this price, from the server. Single courses stay free and on their own.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, http, useAction, useApi } from './common';
import '../../../styles/me-kit.css';

const URL = '/api/admin/role-programs';

/** The body a save sends: price a whole number of rupees or null, pay text or null (the default), visible. */
export function programBody(d) {
  const price = String(d.price ?? '').trim();
  const pay = String(d.pay ?? '').trim();
  return { price: price === '' ? null : Math.round(Number(price)), pay: pay === '' || pay === d.payDefault ? null : pay, visible: !!d.visible };
}

/** A price box's problem, or '' (empty is fine: not set). */
export function priceProblem(v) {
  const s = String(v ?? '').trim();
  if (s === '') return '';
  const n = Number(s);
  return Number.isInteger(n) && n >= 1 && n <= 100000 ? '' : 'A whole number of rupees from 1 to 1,00,000, or empty.';
}

function Row({ r, onSaved }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [d, setD] = useState({ price: r.price ?? '', pay: r.pay, payDefault: r.payDefault, visible: r.visible });
  const bad = priceProblem(d.price);
  const save = () => run(async () => { await http(`${URL}/${encodeURIComponent(r.id)}`, { method: 'PUT', body: programBody(d) }); onSaved(); }, `${r.name} saved`);
  return (
    <tr data-testid={`ad-rp-${r.id}`}>
      <td><strong>{r.name}</strong><div className="xs muted">{r.courses} courses · {r.buyers} bought</div></td>
      <td>
        <label className="sr-only" htmlFor={`rp-price-${r.id}`}>{r.name} price in rupees</label>
        <input id={`rp-price-${r.id}`} className="input" inputMode="numeric" placeholder="Not set" value={d.price} onChange={(e) => setD({ ...d, price: e.target.value })} style={{ maxWidth: 130 }} data-testid={`ad-rp-price-${r.id}`} aria-invalid={!!bad} />
        {bad && <div className="xs" role="alert" style={{ color: 'var(--danger)' }}>{bad}</div>}
      </td>
      <td>
        <label className="sr-only" htmlFor={`rp-pay-${r.id}`}>{r.name} fresher pay</label>
        <input id={`rp-pay-${r.id}`} className="input" maxLength={40} value={d.pay} onChange={(e) => setD({ ...d, pay: e.target.value })} style={{ maxWidth: 160 }} data-testid={`ad-rp-pay-${r.id}`} />
      </td>
      <td><label className="small row g8"><input type="checkbox" checked={d.visible} onChange={(e) => setD({ ...d, visible: e.target.checked })} data-testid={`ad-rp-visible-${r.id}`} />Shown</label></td>
      <td><button type="button" className="btn btn-outline btn-sm" disabled={busy || !!bad} onClick={save} data-testid={`ad-rp-save-${r.id}`}>Save</button></td>
    </tr>
  );
}

export function LiveRolePrograms() {
  const st = useApi(URL);
  return (
    <div className="stack g16" data-testid="ad-rp">
      <PageHead title="Programs" sub="Role programs: one price for every course a role needs. Empty price: students see “Price coming soon”." />
      <Loading st={st}>
        {(data) => (
          <div className="stack g12">
            {!data.paymentsOn && <div className="well small" role="status" data-testid="ad-rp-payments-off">Payments are off (Settings: pricing hidden, or no Razorpay keys), so no program can be bought yet, even with a price.</div>}
            <div className="table-wrap" tabIndex={0} role="region" aria-label="Programs">
              <table className="table">
                <thead><tr><th scope="col">Program</th><th scope="col">Price (₹, whole program)</th><th scope="col">Fresher pay</th><th scope="col">Students see it</th><th scope="col"><span className="sr-only">Save</span></th></tr></thead>
                <tbody>{data.programs.map((r) => <Row key={`${r.id}:${r.price}:${r.pay}:${r.visible}`} r={r} onSaved={st.reload} />)}</tbody>
              </table>
            </div>
            <span className="xs muted">Single courses stay free and on their own. A program order is priced only from here; a refund takes the program away at once.</span>
          </div>
        )}
      </Loading>
    </div>
  );
}
