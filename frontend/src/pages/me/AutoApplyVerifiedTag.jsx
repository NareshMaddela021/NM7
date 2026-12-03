// Auto Apply 2.0 -> Rules: "Add my Verified tag" (the 10-minute check's tag, app/autoapply/verified.py). OFF by default;
// ticking it is the person's consent to show their current tag (role, score, date, verification link) with every Auto
// Apply application to a matching job, on every channel. Shown only when they have a tag. English only.
import { useEffect, useState } from 'react';
import { http } from '../../services/http';

const BASE = '/api/me/auto-apply/v2/verified-tag';
const STATUS = { verified: 'Verified', review: 'Being checked by our team', held: 'On hold', expired: 'Ended' };

const day = (ms) => (ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '');

/** One tag in words: "Data Analyst: Verified, 84/100, until 1 Mar 2027". */
export function tagLine(t) {
  const bits = [STATUS[t.status] || t.status];
  if (t.status === 'verified') bits.push(`${t.score}/100`, `until ${day(t.expiresAt)}`);
  return `${t.role || t.test}: ${bits.join(', ')}`;
}

export function VerifiedTagView({ d, busy, onChange }) {
  if (!d || !(d.tags || []).length) return null;
  const current = d.tags.some((t) => t.status === 'verified');
  return (
    <section className="mcard stack g8" aria-labelledby="aa2-vtag-h" data-testid="aa2-vtag">
      <h2 id="aa2-vtag-h" className="mcard-title">Verified tag</h2>
      <label className={`aa2-mode ${d.on ? 'on' : ''}`}>
        <input type="checkbox" checked={d.on} disabled={busy} onChange={(e) => onChange(e.target.checked)} data-testid="aa2-vtag-on" />
        <span className="stack g4">
          <strong className="small">Add my Verified tag</strong>
          <span className="xs muted">Auto Apply adds your tag from the 10-minute check (skill, score, date and a link to check it) to each application for a matching job: on Nm7, by email, on company forms and in your apply kits. Only while the tag is valid. Turn this off any time.</span>
        </span>
      </label>
      <ul className="xs muted aa2-plain" style={{ margin: 0 }}>
        {d.tags.map((t) => <li key={t.test}>{tagLine(t)}</li>)}
      </ul>
      {!current && <p className="xs muted" style={{ margin: 0 }}>No tag is valid right now, so nothing is added.</p>}
    </section>
  );
}

export default function VerifiedTagSetting({ toast }) {
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { http(BASE).then(setD).catch(() => setD(null)); }, []);
  const change = async (on) => {
    setBusy(true);
    try { setD(await http(BASE, { method: 'PUT', body: { on } })); toast(on ? 'Your Verified tag will be added' : 'Your Verified tag won’t be added'); } catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  return <VerifiedTagView d={d} busy={busy} onChange={change} />;
}
