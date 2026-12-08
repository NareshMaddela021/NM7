// "Send to nm7 friends (private, no public link)": pick friends (each with our friend streak), add a note of up to 200
// characters with no links (checked again on the server), and send the card inside nm7 (POST /api/me/friends/cards).
// It makes no public link. Each friend uses one of today's 20 cards. With no friends yet: "People you may know from
// your college" with Add; a card goes to them only after they accept (nothing is kept to send later).
import '../styles/social.css';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Spinner, useToast } from './ui';
import { IcFlame, IcUsers } from './icons';
import { NOTE_MAX, getFriends, noteIssue, refreshFriendsUnread, sendCard, sendRequest } from '../lib/shareCards';

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/** No friends yet: people from my college to add (the card goes only to friends who accepted). */
function Suggestions({ people }) {
  const toast = useToast();
  const [asked, setAsked] = useState({});
  const add = async (p) => {
    try { await sendRequest(p.id); setAsked((x) => ({ ...x, [p.id]: true })); toast?.(`Request sent to ${p.name}`); } catch (e) { toast?.(e.message); }
  };
  return (
    <div className="stack g8" data-testid="fp-empty">
      <span className="row g8"><IcUsers size={18} /><strong className="small">No friends on nm7 yet</strong></span>
      {people.length > 0 ? (
        <section className="stack g8" aria-label="People you may know from your college" data-testid="fp-suggestions">
          <strong className="small">People you may know from your college</strong>
          <ul className="stack g8 sc-plain">{people.map((p) => (
            <li key={p.id} className="row between g8">
              <span className="row g8"><span className="mavatar" aria-hidden="true">{p.initials}</span><span className="small">{p.name}</span></span>
              <button type="button" className="btn btn-outline sc-btn" disabled={asked[p.id]} onClick={() => add(p)} data-testid="fp-add">{asked[p.id] ? 'Request sent' : 'Add'}</button>
            </li>
          ))}</ul>
        </section>
      ) : <span className="small muted">Add friends in <Link to="/me/messages?tab=friends">Messages, Friends</Link>.</span>}
      <span className="xs muted">You can send them cards once they accept. Nothing is sent before that.</span>
    </div>
  );
}

/** `card`: { kind, item? } (lib/shareCards friendCardFor). `onDone(result)` after sending; `onBack` returns. */
export default function FriendPicker({ card, onDone, onBack }) {
  const toast = useToast();
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [picked, setPicked] = useState([]);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let alive = true;
    getFriends().then((r) => alive && setD(r), (e) => alive && setErr(e.message || 'Friends did not load.'));
    return () => { alive = false; };
  }, []);
  if (err) return <p className="error small" role="alert">{err}</p>;
  if (!d) return <Spinner />;
  const left = d.cardsLeftToday ?? 0;
  const over = picked.length > left;
  const issue = note.trim() ? noteIssue(note) : null;
  const toggle = (id) => setPicked((x) => (x.includes(id) ? x.filter((y) => y !== id) : [...x, id]));
  const send = async (e) => {
    e.preventDefault();
    if (!picked.length || over || issue) return;
    setBusy(true);
    try {
      const r = await sendCard({ to: picked, card, ...(note.trim() ? { note: note.trim() } : {}) });
      toast?.(`Sent to ${plural(r.sent, 'friend', 'friends')}${r.skipped ? `. ${plural(r.skipped, 'person', 'people')} could not get it` : ''}`);
      refreshFriendsUnread();
      onDone?.(r);
    } catch (ex) { toast?.(ex.message || 'The card was not sent. Please try again.'); setBusy(false); }
  };
  return (
    <form className="stack g12" onSubmit={send} data-testid="fp">
      <span className="xs muted">Private: only the friends you pick see it in Messages. No public link is made.</span>
      {d.friends.length === 0 ? <Suggestions people={d.suggestions || []} /> : (
        <>
          <fieldset className="stack g4 sc-fs"><legend className="label">Your friends</legend>
            <ul className="stack g4 sc-plain" data-testid="fp-friends">{d.friends.map((f) => (
              <li key={f.id}>
                <label className="row g8 fp-row">
                  <input type="checkbox" checked={picked.includes(f.id)} onChange={() => toggle(f.id)} data-testid="fp-pick" />
                  <span className="mavatar" aria-hidden="true">{f.initials}</span>
                  <span className="stack"><span className="small">{f.name}</span>
                    <span className="xs muted row g4" data-testid="fp-streak">{f.streak > 0 ? <><IcFlame size={12} />{f.streak}-day friend streak</> : 'No friend streak yet'}</span></span>
                </label>
              </li>
            ))}</ul>
          </fieldset>
          <label className="field"><span className="label">Note (optional)</span>
            <textarea className="input" rows={2} maxLength={NOTE_MAX + 50} value={note} onChange={(e) => setNote(e.target.value)} aria-invalid={issue ? 'true' : undefined} aria-describedby="fp-note-hint" data-testid="fp-note" /></label>
          <span id="fp-note-hint" className={`xs ${issue ? 'error' : 'faint'}`} data-testid="fp-note-hint">{issue || `${note.trim().length}/${NOTE_MAX} · No links`}</span>
          <span className={`small ${over ? 'error' : 'muted'}`} data-testid="fp-count">{picked.length} selected · {plural(left, 'card', 'cards')} left today{over ? '. Pick fewer friends: each one uses a card.' : ''}</span>
        </>
      )}
      <div className="row g8 wrap">
        {d.friends.length > 0 && <button type="submit" className="btn btn-signal" disabled={busy || !picked.length || over || !!issue} data-testid="fp-send">{busy ? <Spinner /> : <IcUsers size={16} />}{picked.length ? `Send to ${plural(picked.length, 'friend', 'friends')}` : 'Send'}</button>}
        {onBack && <button type="button" className="btn btn-ghost" onClick={onBack} data-testid="fp-back">Back</button>}
      </div>
    </form>
  );
}
