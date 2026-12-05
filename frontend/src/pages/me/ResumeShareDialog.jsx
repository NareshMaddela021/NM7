// My resumes -> Share on one resume: the account's one public link (the same link and settings as Share link,
// /me/share), pointed at this resume. Off by default; phone and email hidden by default.
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { saveShare } from '../../lib/customerStore';
import { shareText, shareUrl } from '../../lib/shareLink';
import { shareTarget, trackShare } from '../../components/ShareButton';

const slugOf = (name) => (name || 'me').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 30) || 'my-resume';
const times = (n) => (n === 1 ? '1 view' : `${n} views`);

export default function ResumeShareDialog({ me, r, onClose }) {
  const toast = useToast();
  const sh = me.share || {};
  const shownId = sh.resumeId || me.resumes.find((x) => x.active)?.id;
  const onHere = !!sh.on && shownId === r.id;
  const other = sh.on && !onHere ? me.resumes.find((x) => x.id === shownId) : null;
  const [hide, setHide] = useState(sh.on ? !!(sh.hidePhone && sh.hideEmail) : true);
  const [busy, setBusy] = useState(false);
  const link = shareUrl(sh);
  const text = shareText();

  const save = async (patch, done) => {
    setBusy(true);
    try {
      try { await saveShare(patch); } catch (e) {
        if (e.status !== 409 || !patch.slug) throw e;
        await saveShare({ ...patch, slug: `${patch.slug}-${Math.random().toString(36).slice(2, 6)}` }); // the name is taken
      }
      if (done) toast(done);
    } catch (e) { toast(e.message || 'Not saved. Please try again.'); } finally { setBusy(false); }
  };
  const turnOn = () => save({ on: true, slug: sh.slug || slugOf(me.account?.name), resumeId: r.id, hidePhone: hide, hideEmail: hide }, 'Link turned on');
  const turnOff = () => save({ on: false }, 'Sharing stopped');
  const showHere = () => save({ resumeId: r.id }, 'Your link shows this resume now'); // same link, same settings
  const setHidden = (v) => { setHide(v); if (onHere) save({ hidePhone: v, hideEmail: v }); };
  const copy = async () => { try { await navigator.clipboard.writeText(link); trackShare('copy'); toast('Link copied'); } catch { toast(`Copy this: ${link}`); } };
  const app = (channel, label) => (
    <a className="btn btn-outline" href={shareTarget(channel, { url: link, text, title: 'My resume' })} target="_blank" rel="noopener noreferrer" onClick={() => trackShare(channel)}>{label}</a>
  );

  return (
    <Dialog showTitle title={`Share “${r.name}”`} onClose={onClose}>
      <div className="stack g12" data-testid="resume-share">
        <label className="sh-switch">
          <span className="mstack" style={{ gap: 4 }}>
            <strong>Link is {onHere ? 'on' : 'off'}</strong>
            <span className="mitem-meta">{onHere ? 'Anyone with the link can view and download this resume.' : 'Nobody can open a link to this resume right now.'}</span>
          </span>
          <input type="checkbox" role="switch" className="sh-toggle" aria-label="Share link" checked={onHere} disabled={busy} onChange={(e) => (e.target.checked ? turnOn() : turnOff())} data-testid="resume-share-toggle" />
        </label>
        {other && (
          <div className="stack g8" data-testid="resume-share-other">
            <span className="xs muted">Your link shows “{other.name}” now. You have one link; it can show one resume at a time.</span>
            <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={showHere} data-testid="resume-share-show-here">Show this resume on my link</button>
          </div>
        )}
        <label className="row g8 small sh-check"><input type="checkbox" checked={hide} disabled={busy} onChange={(e) => setHidden(e.target.checked)} data-testid="resume-share-hide" />Hide my phone and email on the shared page</label>
        {busy && <span className="row g8 xs muted" role="status"><Spinner /> Saving…</span>}
        {onHere && link && (
          <>
            <span className="sh-url mono" data-testid="resume-share-url" style={{ overflowWrap: 'anywhere' }}>{link.replace('https://', '')}</span>
            <div className="rs-apps">
              <button type="button" className="btn btn-signal" onClick={copy}>Copy link</button>
              {app('whatsapp', 'WhatsApp')}
              {app('linkedin', 'LinkedIn')}
              {app('email', 'Email')}
            </div>
            <span className="small">Opened {times(sh.viewCount ?? (sh.views || []).length)} so far.</span>
            <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start', color: 'var(--danger)' }} disabled={busy} onClick={turnOff}>Stop sharing</button>
          </>
        )}
        <span className="xs faint">ID numbers are never shown. More settings (link name, QR code, views per day) are in <Link to="/me/share" onClick={onClose}>Share link</Link>.</span>
      </div>
    </Dialog>
  );
}
