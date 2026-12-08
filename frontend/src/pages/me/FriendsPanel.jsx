// Messages -> Friends (live only; backend app/social/friends.py). A friendship exists once both said yes (a request
// accepted, or a challenge link accepted). Friends can send only share cards (up to 20 a day), challenges, reactions
// (fire, clap, strong: icons with words, never emoji) and notes of up to 200 characters with no links; the server
// refuses anything else, links included. No files or photos. Every friend can be blocked or reported. "People you may
// know" are members of the same college; "Hide me" takes you out of other people's suggestions. A private card sent
// from a practice page (no public link) shows what the friend did with a button to the same page and quick reactions.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcClap, IcFlag, IcFlame, IcMuscle, IcUsers, IcX } from '../../components/icons';
import {
  CARD_TITLE, NOTE_MAX, REACTIONS, REPORT_REASONS, acceptRequest, cardButton, blockFriend, getFriends, getMessages, listShares, noteIssue,
  refreshFriendsUnread, removeFriend, reportFriend, saveFriendSettings, sendMessage, sendRequest, unblock,
} from '../../lib/shareCards';
import { fmtWhen } from './shared';
import '../../styles/social.css';

const ICON = { fire: IcFlame, clap: IcClap, muscle: IcMuscle };
const REACTION_NAME = Object.fromEntries(REACTIONS);

export function Reaction({ kind, size = 16 }) {
  const I = ICON[kind];
  return <span className="row g4 fr-reaction">{I && <I size={size} />}<span>{REACTION_NAME[kind] || kind}</span></span>;
}

/** A private card a friend sent from a practice page (no public link): what they did, the numbers, a button to the
 *  same page on nm7 (only pages on the allow-list, lib/shareCards cardRouteOk) and quick reactions. */
export function PrivateCard({ card, text, mine, onReact }) {
  const btn = cardButton(card);
  return (
    <span className="stack g4 fr-pcard" data-testid="fr-pcard">
      <strong className="small row g4">{card.kind === 'streak' && <IcFlame size={14} />}{CARD_TITLE[card.kind] || 'Card'}</strong>
      <span className="small">{card.action}</span>
      {(card.streak > 0 || card.points > 0 || card.score != null) && (
        <span className="xs muted" data-testid="fr-pcard-nums">
          {[card.streak > 0 && `Day ${card.streak} streak`, card.points > 0 && `+${card.points} points today`, card.score != null && `${card.score}${card.outOf === 100 ? '%' : card.outOf ? `/${card.outOf}` : ''}`].filter(Boolean).join(' · ')}
        </span>
      )}
      {text && <span className="small" style={{ whiteSpace: 'pre-wrap' }}>{text}</span>}
      {btn && <Link to={btn.to} className="btn btn-outline sc-btn" data-testid="fr-pcard-go">{btn.label}</Link>}
      {!mine && onReact && (
        <span className="row g4 wrap" role="group" aria-label="React to this card">
          {REACTIONS.map(([k, l]) => <button key={k} type="button" className="chip" onClick={() => onReact(k)} aria-label={`Send ${l}`} data-testid={`fr-pcard-react-${k}`}><Reaction kind={k} size={14} /></button>)}
        </span>
      )}
    </span>
  );
}

function Bubble({ m, friend, onReact }) {
  const privateCard = m.kind === 'card' && m.card && !m.card.code;
  return (
    <div className={`mbubble ${m.mine ? 'me' : 'them'}`} data-testid="fr-msg">
      {m.kind === 'note' && <span style={{ whiteSpace: 'pre-wrap' }}>{m.text}</span>}
      {m.kind === 'reaction' && <Reaction kind={m.reaction} />}
      {privateCard && <PrivateCard card={m.card} text={m.text} mine={m.mine} onReact={onReact} />}
      {m.kind === 'card' && !privateCard && <span className="stack g4"><strong className="small">Share card</strong><span className="small">{m.card.action}</span><Link to={m.card.url} className="small">Open the card</Link></span>}
      {m.kind === 'challenge' && <span className="stack g4"><strong className="small">Challenge</strong><span className="small">{m.challenge.title || 'A practice problem'}</span><Link to={`/me/challenge/${m.challenge.code}`} className="small">{m.mine ? 'See you vs them' : 'Accept the challenge'}</Link></span>}
      <span className="mbubble-meta">{m.mine ? 'You' : friend.name} · {fmtWhen(m.at)}</span>
    </div>
  );
}

function ReportDialog({ friend, onClose, onDone }) {
  const toast = useToast();
  const [reason, setReason] = useState('spam');
  const [note, setNote] = useState('');
  const [block, setBlock] = useState(true);
  const [busy, setBusy] = useState(false);
  const send = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { await reportFriend(friend.id, { reason, note, block }); toast?.('Thanks. Our team will look at it.'); onDone(); } catch (err) { toast?.(err.message); setBusy(false); }
  };
  return (
    <Dialog title={`Report ${friend.name}`} showTitle onClose={onClose}>
      <form className="stack g12" onSubmit={send} data-testid="fr-report-form">
        <label className="field"><span className="label">What happened?</span>
          <select className="input" value={reason} onChange={(e) => setReason(e.target.value)}>{REPORT_REASONS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
        <label className="field"><span className="label">Anything else (optional)</span>
          <textarea className="input" rows={3} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} /></label>
        <label className="row g8 small"><input type="checkbox" checked={block} onChange={(e) => setBlock(e.target.checked)} />Also block {friend.name}</label>
        <span className="xs muted">Our team sees your report, the reason and their last few messages to you.</span>
        <button type="submit" className="btn btn-signal" disabled={busy} data-testid="fr-report-send">Send report</button>
      </form>
    </Dialog>
  );
}

function Conversation({ friend, cardsLeft, onChanged }) {
  const toast = useToast();
  const [msgs, setMsgs] = useState(null);
  const [text, setText] = useState('');
  const [cards, setCards] = useState(null);
  const [card, setCard] = useState('');
  const [report, setReport] = useState(false);
  const end = useRef();
  const load = useCallback(() => getMessages(friend.id).then((r) => { setMsgs(r.messages); refreshFriendsUnread(); }, (e) => toast?.(e.message)), [friend.id, toast]);
  useEffect(() => { setMsgs(null); load(); }, [load]);
  useEffect(() => { end.current?.scrollIntoView?.({ block: 'nearest' }); }, [msgs?.length]);
  const issue = text ? noteIssue(text) : null;
  const post = async (body) => {
    try { const m = await sendMessage(friend.id, body); setMsgs((x) => [...(x || []), m]); onChanged?.(); return true; } catch (e) { toast?.(e.message); return false; }
  };
  const sendNote = async (e) => {
    e.preventDefault();
    if (noteIssue(text)) return;
    if (await post({ kind: 'note', text: text.trim() })) setText('');
  };
  const pickCards = () => { if (!cards) listShares().then(setCards, () => setCards([])); };
  const doBlock = async () => {
    if (!window.confirm(`Block ${friend.name}? You stop being friends and neither of you can message the other.`)) return;
    try { await blockFriend(friend.id); toast?.(`${friend.name} is blocked`); onChanged?.(true); } catch (e) { toast?.(e.message); }
  };
  const doRemove = async () => {
    if (!window.confirm(`Remove ${friend.name} from your friends? Your messages with them are deleted.`)) return;
    try { await removeFriend(friend.id); onChanged?.(true); } catch (e) { toast?.(e.message); }
  };
  return (
    <section className="mcard acc-chat" aria-label={`Messages with ${friend.name}`} data-testid="fr-chat">
      <header className="acc-chat-h">
        <span className="mavatar" aria-hidden="true">{friend.initials}</span>
        <span className="acc-thread-main"><strong>{friend.name}</strong>{friend.streak > 0 && <span className="xs muted" data-testid="fr-streak">{friend.streak}-day friend streak: you both practised</span>}</span>
        <span className="row g4 fr-tools">
          <button type="button" className="link-btn small" onClick={doRemove}>Remove</button>
          <button type="button" className="link-btn small" onClick={doBlock} data-testid="fr-block">Block</button>
          <button type="button" className="link-btn small row g4" onClick={() => setReport(true)} data-testid="fr-report"><IcFlag size={14} />Report</button>
        </span>
      </header>
      <div className="mchat acc-chat-body" aria-live="polite">
        {!msgs ? <Spinner /> : msgs.length === 0 ? <span className="small muted acc-chat-hi">Say well done with a reaction, or send a card.</span> : msgs.map((m) => <Bubble key={m.id} m={m} friend={friend} onReact={(k) => post({ kind: 'reaction', reaction: k })} />)}
        <span ref={end} />
      </div>
      <div className="acc-composer">
        <div className="row g8 wrap" role="group" aria-label="Reactions">
          {REACTIONS.map(([k, l]) => <button key={k} type="button" className="chip" onClick={() => post({ kind: 'reaction', reaction: k })} aria-label={`Send ${l}`} data-testid={`fr-react-${k}`}><Reaction kind={k} /></button>)}
        </div>
        <form className="acc-send" onSubmit={sendNote}>
          <label htmlFor="fr-note" className="sr-only">Note</label>
          <input id="fr-note" className="input" value={text} maxLength={NOTE_MAX + 50} onChange={(e) => setText(e.target.value)} placeholder="A short note (no links)" aria-invalid={issue ? 'true' : undefined} aria-describedby="fr-note-hint" data-testid="fr-note" />
          <button type="submit" className="btn btn-signal" disabled={!text.trim() || !!issue} data-testid="fr-send">Send</button>
        </form>
        <span id="fr-note-hint" className={`xs ${issue ? 'error' : 'faint'}`} data-testid="fr-note-hint">{issue || `${text.trim().length}/${NOTE_MAX} · Notes, reactions, cards and challenges only. No links, files or photos.`}</span>
        <div className="row g8 wrap">
          <label className="sr-only" htmlFor="fr-card">Send a card</label>
          <select id="fr-card" className="input fr-card" value={card} onFocus={pickCards} onClick={pickCards} onChange={(e) => setCard(e.target.value)} data-testid="fr-card">
            <option value="">{cards && !cards.length ? 'No cards yet: share a solve or your streak first' : 'Send one of my cards'}</option>
            {(cards || []).map((c) => <option key={c.code} value={c.code}>{c.action}</option>)}
          </select>
          <button type="button" className="btn btn-outline" disabled={!card || cardsLeft <= 0} onClick={async () => { if (await post({ kind: 'card', share: card })) setCard(''); }} data-testid="fr-card-send">Send card</button>
          <span className="xs muted">{cardsLeft} of 20 cards left today</span>
        </div>
      </div>
      {report && <ReportDialog friend={friend} onClose={() => setReport(false)} onDone={() => { setReport(false); onChanged?.(true); }} />}
    </section>
  );
}

function Settings({ s, onSaved }) {
  const toast = useToast();
  const save = async (patch) => {
    try { onSaved(await saveFriendSettings({ ...s, ...patch })); } catch (e) { toast?.(e.message); }
  };
  return (
    <details className="small fr-settings" data-testid="fr-settings">
      <summary>Friends settings</summary>
      <label className="row g8"><input type="checkbox" checked={s.emailNudges} onChange={(e) => save({ emailNudges: e.target.checked })} data-testid="fr-email" />Email me when friends send something I haven’t seen (at most once a day, never at night)</label>
      <label className="row g8"><input type="checkbox" checked={s.hidden} onChange={(e) => save({ hidden: e.target.checked })} data-testid="fr-hidden" />Hide me from “People you may know”</label>
    </details>
  );
}

export default function FriendsPanel() {
  const toast = useToast();
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [cur, setCur] = useState(null);
  const load = useCallback(() => getFriends().then((r) => { setD(r); setErr(''); }, (e) => setErr(e.message || 'Friends did not load.')), []);
  useEffect(() => { load(); }, [load]);
  if (err) return <p className="px-note bad" role="alert">{err}</p>;
  if (!d) return <Spinner />;
  const act = async (fn, msg) => { try { await fn(); if (msg) toast?.(msg); load(); refreshFriendsUnread(); } catch (e) { toast?.(e.message); } };
  const friend = d.friends.find((f) => f.id === cur) || null;
  return (
    <div className="stack g16" data-testid="friends-panel">
      {d.incoming.length > 0 && (
        <section className="mcard stack g8" aria-label="Friend requests">
          <strong className="small">Friend requests</strong>
          <ul className="stack g8 sc-plain">{d.incoming.map((p) => (
            <li key={p.id} className="row between g8 wrap" data-testid="fr-incoming"><span className="row g8"><span className="mavatar" aria-hidden="true">{p.initials}</span>{p.name}</span>
              <span className="row g8"><button type="button" className="btn btn-signal" onClick={() => act(() => acceptRequest(p.id), `You and ${p.name} are friends`)} data-testid="fr-accept">Accept</button>
                <button type="button" className="btn btn-outline" onClick={() => act(() => removeFriend(p.id))}>Decline</button></span></li>
          ))}</ul>
        </section>
      )}
      {d.friends.length === 0 ? (
        <section className="mcard stack g8" data-testid="fr-empty"><span className="row g8"><IcUsers size={18} /><strong>No friends yet</strong></span>
          <span className="small muted">Add people from your college below, or send a challenge after you solve a problem. You become friends once they accept.</span></section>
      ) : (
        <div className="acc-chatwrap">
          <nav aria-label="Friends" className="mcard acc-threads">
            <span className="mkicker">Friends</span>
            {d.friends.map((f) => (
              <button key={f.id} type="button" onClick={() => setCur(f.id)} aria-current={f.id === friend?.id ? 'true' : undefined} className="acc-thread" data-testid="fr-friend">
                <span className="mavatar" aria-hidden="true">{f.initials}</span>
                <span className="acc-thread-main"><strong className="small">{f.name}</strong><span className="xs muted acc-thread-last">{f.streak > 0 ? `${f.streak}-day friend streak` : f.last || 'Say hi'}</span></span>
                {f.unread > 0 && <span className="badge b-danger" aria-label={`${f.unread} unread`}>{f.unread}</span>}
              </button>
            ))}
          </nav>
          {friend ? <Conversation key={friend.id} friend={friend} cardsLeft={d.cardsLeftToday} onChanged={(gone) => { if (gone) setCur(null); load(); }} />
            : <section className="mcard acc-chat"><span className="small muted acc-chat-hi">Pick a friend to see your messages.</span></section>}
        </div>
      )}
      {d.outgoing.length > 0 && (
        <section className="mcard stack g8" aria-label="Requests you sent">
          <strong className="small">Requests you sent</strong>
          <ul className="stack g8 sc-plain">{d.outgoing.map((p) => (
            <li key={p.id} className="row between g8"><span className="small">{p.name} · waiting</span><button type="button" className="link-btn small" onClick={() => act(() => removeFriend(p.id))}>Cancel</button></li>
          ))}</ul>
        </section>
      )}
      {d.suggestions.length > 0 && (
        <section className="mcard stack g8" aria-label="People you may know" data-testid="fr-suggestions">
          <strong className="small">People you may know</strong>
          <ul className="stack g8 sc-plain">{d.suggestions.map((p) => (
            <li key={p.id} className="row between g8"><span className="row g8"><span className="mavatar" aria-hidden="true">{p.initials}</span><span className="stack"><span className="small">{p.name}</span><span className="xs muted">{p.why}</span></span></span>
              <button type="button" className="btn btn-outline" onClick={() => act(() => sendRequest(p.id), `Request sent to ${p.name}`)} data-testid="fr-add">Add friend</button></li>
          ))}</ul>
        </section>
      )}
      {d.blocked.length > 0 && (
        <details className="small"><summary>Blocked ({d.blocked.length})</summary>
          <ul className="stack g8 sc-plain">{d.blocked.map((p) => (
            <li key={p.id} className="row between g8"><span>{p.name}</span><button type="button" className="link-btn small row g4" onClick={() => act(() => unblock(p.id), `${p.name} is unblocked`)}><IcX size={14} />Unblock</button></li>
          ))}</ul>
        </details>
      )}
      <Settings s={d.settings} onSaved={(s) => setD((x) => ({ ...x, settings: s }))} />
    </div>
  );
}
