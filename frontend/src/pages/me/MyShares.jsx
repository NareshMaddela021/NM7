// Settings -> My share cards (live only; backend app/social/shares.py): every card I made, with Delete. A deleted
// card's link and image answer 404 at once, and a photo added just for that card is deleted with it.
import { useEffect, useState } from 'react';
import { useToast } from '../../components/ui';
import { IcShare, IcTrash } from '../../components/icons';
import { deleteShare, listShares } from '../../lib/shareCards';
import { MeCard } from './kit';
import { fmtDay } from './shared';

export default function MyShares() {
  const toast = useToast();
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => { listShares().then(setRows, (e) => setErr(e.message || 'Your cards did not load.')); }, []);
  const remove = async (c) => {
    if (!window.confirm('Delete this card? Its link stops working for everyone.')) return;
    try { await deleteShare(c.code); setRows((x) => x.filter((r) => r.code !== c.code)); toast?.('Card deleted'); } catch (e) { toast?.(e.message); }
  };
  return (
    <MeCard as="section" id="s-shares" className="acc-sec" label="My share cards" icon={<IcShare />} title="My share cards" sub="Cards you shared from practice. Anyone with a card’s link can see it until you delete it.">
      {err ? <span className="small error">{err}</span> : !rows ? <span className="small muted" role="status">Loading…</span> : rows.length === 0 ? (
        <span className="small muted" data-testid="shares-empty">No cards yet. Share a solve, your Daily practice or your streak from the dashboard.</span>
      ) : (
        <ul className="mlist" data-testid="shares-list">
          {rows.map((c) => (
            <li key={c.code} className="mitem" data-testid="share-row">
              <span className="mitem-main"><span className="mitem-title">{c.action}</span><span className="mitem-meta">{fmtDay(c.createdAt)} · {c.views === 1 ? '1 view' : `${c.views} views`} · <a href={c.url} target="_blank" rel="noopener noreferrer">{c.short}</a></span></span>
              <span className="mitem-side"><button type="button" className="btn btn-outline row g4" onClick={() => remove(c)} data-testid="share-delete"><IcTrash size={16} />Delete</button></span>
            </li>
          ))}
        </ul>
      )}
    </MeCard>
  );
}
