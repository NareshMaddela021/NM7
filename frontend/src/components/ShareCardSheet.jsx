// "Share": make a card image on the server (backend app/social/shares.py), then share it. Step 1 picks the look:
// size (square or tall), theme (3), photo (my profile photo, initials, or a photo just for this card; the server strips
// its EXIF and keeps it only with this share) and "Show my college" (off unless ticked). Step 2 shows the card with an
// editable message: on a phone the phone's share sheet with the image file (navigator.canShare({ files })); on a
// laptop WhatsApp Web, LinkedIn, X, Telegram, Copy link and Download. The card never shows code or answers.
// First option: "Send to nm7 friends (private, no public link)" (FriendPicker): it sends the card inside nm7 and makes
// no share record or /s/ page. Only the outside apps, Copy link and Download (after "Make my card") make a public link.
import '../styles/social.css';
import { useEffect, useState } from 'react';
import { Dialog, Spinner, useToast } from './ui';
import { trackShare } from './ShareButton';
import { IcDownload, IcCopy, IcShare, IcUsers } from './icons';
import FriendPicker from './FriendPicker';
import { useProfilePhoto, photoFileError } from '../lib/profilePhoto';
import { SIZES, THEMES, cardFile, canShareFile, createShare, downloadFile, friendCardFor, laptopTargets, shareFile } from '../lib/shareCards';

const PUBLIC_NOTE = 'WhatsApp, other apps, Copy link and Download make a public link: anyone with it can see the card. Delete it any time in Settings, My share cards.';

const readAsDataUrl = (file) => new Promise((ok, bad) => {
  const r = new FileReader();
  r.onload = () => ok(r.result);
  r.onerror = () => bad(new Error('That photo could not be read.'));
  r.readAsDataURL(file);
});

/** The look of the card, before it is made. */
function Options({ f, set, hasPhoto, busy, onMake, error }) {
  const [photoErr, setPhotoErr] = useState('');
  const pick = async (e) => {
    const file = e.target.files?.[0];
    const issue = photoFileError(file);
    if (issue) { setPhotoErr(issue); return; }
    setPhotoErr('');
    set({ photo: 'upload', image: await readAsDataUrl(file) });
  };
  return (
    <form className="stack g12" onSubmit={(e) => { e.preventDefault(); onMake(); }} data-testid="sc-options">
      <fieldset className="stack g4 sc-fs"><legend className="label">Size</legend>
        <div className="row g8 wrap">{SIZES.map(([k, l]) => <label key={k} className="chip sc-choice"><input type="radio" name="sc-size" checked={f.size === k} onChange={() => set({ size: k })} />{l}</label>)}</div>
      </fieldset>
      <fieldset className="stack g4 sc-fs"><legend className="label">Theme</legend>
        <div className="row g8 wrap">{THEMES.map(([k, l]) => <label key={k} className="chip sc-choice"><span className={`sc-swatch sc-${k}`} aria-hidden="true" /><input type="radio" name="sc-theme" checked={f.theme === k} onChange={() => set({ theme: k })} data-testid={`sc-theme-${k}`} />{l}</label>)}</div>
      </fieldset>
      <fieldset className="stack g4 sc-fs"><legend className="label">Photo</legend>
        <div className="row g8 wrap">
          {hasPhoto && <label className="chip sc-choice"><input type="radio" name="sc-photo" checked={f.photo === 'profile'} onChange={() => set({ photo: 'profile', image: null })} />My profile photo</label>}
          <label className="chip sc-choice"><input type="radio" name="sc-photo" checked={f.photo === 'initials'} onChange={() => set({ photo: 'initials', image: null })} data-testid="sc-photo-initials" />My initials</label>
          <label className="chip sc-choice"><input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={pick} data-testid="sc-photo-file" />{f.photo === 'upload' ? 'Photo for this card added' : 'A photo just for this card'}</label>
        </div>
        <span className="xs muted">A photo added here is used only on this card and deleted with it. We remove its location and camera details.</span>
        {photoErr && <span className="error small" role="alert">{photoErr}</span>}
      </fieldset>
      <label className="row g8 small"><input type="checkbox" checked={f.showCollege} onChange={(e) => set({ showCollege: e.target.checked })} data-testid="sc-college" />Show my college</label>
      {error && <span className="error small" role="alert">{error}</span>}
      <button type="submit" className="btn btn-signal" disabled={busy} data-testid="sc-make">{busy ? <Spinner /> : null}Make my card</button>
      <span className="xs muted" data-testid="sc-public-note">{PUBLIC_NOTE}</span>
    </form>
  );
}

/** The made card: preview, the editable message and the ways to share. */
export function ShareStep({ card, size, nav, onDone }) {
  const toast = useToast();
  const [text, setText] = useState(card.message || '');
  const [file, setFile] = useState(null);
  const [src, setSrc] = useState('');
  const [err, setErr] = useState('');
  const [menu, setMenu] = useState(false);
  useEffect(() => {
    let alive = true;
    let url = '';
    cardFile(card.code, size).then((f) => {
      if (!alive) return;
      setFile(f);
      try { url = URL.createObjectURL(f); setSrc(url); } catch { /* no preview, sharing still works */ }
    }, (e) => alive && setErr(e.message));
    return () => { alive = false; if (url) URL.revokeObjectURL(url); };
  }, [card.code, size]);
  const phone = file && canShareFile(file, nav);
  const share = async () => {
    const how = await shareFile({ file, text, url: card.url }, nav);
    if (how === 'native') { trackShare('native'); onDone?.(); } else if (how === 'menu') setMenu(true);
  };
  const copy = async () => {
    trackShare('copy');
    try { await navigator.clipboard.writeText(`${text} ${card.url}`.trim()); toast?.('Link copied'); } catch { toast?.('Could not copy. Select the link and copy it.'); }
  };
  return (
    <div className="stack g12" data-testid="sc-share">
      <div className={`sc-preview sc-preview-${size}`}>{src ? <img src={src} alt={`Your card: ${card.action}`} data-testid="sc-img" /> : err ? <span className="small error">{err}</span> : <Spinner />}</div>
      <label className="field"><span className="label">Message</span>
        <textarea className="input" rows={3} maxLength={500} value={text} onChange={(e) => setText(e.target.value)} data-testid="sc-message" /></label>
      <span className="mono xs muted" style={{ overflowWrap: 'anywhere' }} data-testid="sc-url">{card.url.replace(/^https:\/\//, '')}</span>
      <span className="xs muted" data-testid="sc-public-note">This card has a public link. Anyone with it can see the card.</span>
      {phone && !menu ? (
        <button type="button" className="btn btn-signal" onClick={share} data-testid="sc-native"><IcShare size={16} />Share</button>
      ) : (
        <ul className="share-list" data-testid="sc-laptop">
          {laptopTargets({ text, url: card.url }).map(([k, label, href]) => (
            <li key={k}><a className="btn btn-outline" href={href} target="_blank" rel="noopener noreferrer" onClick={() => trackShare(k)} data-testid={`sc-${k}`}>{label}</a></li>
          ))}
          <li><button type="button" className="btn btn-outline" onClick={copy} data-testid="sc-copy"><IcCopy size={16} />Copy link</button></li>
          <li><button type="button" className="btn btn-outline" disabled={!file} onClick={() => downloadFile(file)} data-testid="sc-download"><IcDownload size={16} />Download</button></li>
        </ul>
      )}
    </div>
  );
}

/** The dialog. `what`: { kind, item?, title? } as POST /api/me/shares takes them. `start="friends"` opens on the
 *  friend picker (the practice panel's "Send to friends"). */
export default function ShareCardSheet({ what, onClose, start, nav = typeof navigator !== 'undefined' ? navigator : null }) {
  const friendCard = friendCardFor(what);
  const [friends, setFriends] = useState(start === 'friends' && !!friendCard);
  const photo = useProfilePhoto();
  const hasPhoto = !!photo?.photo;
  const [f, setF] = useState({ size: 'square', theme: 'violet', photo: 'initials', image: null, showCollege: false });
  const [picked, setPicked] = useState(false);
  useEffect(() => { if (hasPhoto && !picked) { setF((x) => ({ ...x, photo: 'profile' })); setPicked(true); } }, [hasPhoto, picked]);
  const [card, setCard] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (p) => { setPicked(true); setF((x) => ({ ...x, ...p })); };
  const make = async () => {
    setBusy(true); setError('');
    try {
      const body = { kind: what.kind, theme: f.theme, showCollege: f.showCollege, photo: f.photo };
      if (what.item) body.item = what.item;
      if (what.title) body.title = what.title;
      if (f.photo === 'upload') body.image = f.image;
      setCard(await createShare(body));
    } catch (e) { setError(e.message || 'The card was not made. Please try again.'); }
    setBusy(false);
  };
  if (friends) {
    return (
      <Dialog title="Send to nm7 friends" showTitle onClose={onClose}>
        <FriendPicker card={friendCard} onDone={onClose} onBack={start === 'friends' ? null : () => setFriends(false)} />
      </Dialog>
    );
  }
  return (
    <Dialog title={card ? 'Share your card' : 'Make a share card'} showTitle onClose={onClose}>
      {card ? <ShareStep card={card} size={f.size} nav={nav} onDone={onClose} /> : (
        <div className="stack g16">
          {friendCard && (
            <div className="stack g4 sc-friends">
              <button type="button" className="btn btn-signal" onClick={() => setFriends(true)} data-testid="sc-friends"><IcUsers size={16} />Send to nm7 friends (private, no public link)</button>
              <span className="xs muted">Only the friends you pick see it, in Messages.</span>
            </div>
          )}
          {friendCard && <span className="label">Or share outside nm7</span>}
          <Options f={f} set={set} hasPhoto={hasPhoto} busy={busy} onMake={make} error={error} />
        </div>
      )}
    </Dialog>
  );
}
