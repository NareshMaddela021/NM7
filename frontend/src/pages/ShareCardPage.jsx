// The public page of a share card, nm7.si/s/<code> (backend app/social/shares.py): only the card, "Try this problem"
// (when the card is about one) and "Start your own streak". Never indexed (noindex here and in vercel.json); link
// previews get the card through the API's preview page (vercel.json sends link-preview robots there). The link's
// ?ref=CODE is remembered for sign-up by main.jsx, like any referral link. A deleted card is a 404.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Logo } from '../components/Header';
import { Spinner } from '../components/ui';
import { usePageMeta } from '../lib/meta';
import { apiImage, publicShare } from '../lib/shareCards';
import '../styles/social.css';

export default function ShareCardPage() {
  const { code } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  const [src, setSrc] = useState('');
  usePageMeta({ title: d ? `${d.name} on Nm7` : 'Practice card', description: 'A practice streak shared from Nm7.', noindex: true });
  useEffect(() => {
    let alive = true;
    setD(null); setErr(null);
    publicShare(code).then((r) => { if (alive) { setD(r); setSrc(r.images.square); } }, (e) => alive && setErr(e));
    return () => { alive = false; };
  }, [code]);
  return (
    <main className="sc-page" data-testid="share-page">
      <Link to="/" className="sc-page-logo" aria-label="Nm7 home"><Logo /></Link>
      {err ? (
        <section className="stack g12 sc-page-box" data-testid="share-gone">
          <h1 className="display">{err.status === 404 ? 'This share isn’t here any more' : 'This page didn’t load'}</h1>
          <p className="muted">{err.status === 404 ? 'The person who shared it may have deleted it.' : err.message}</p>
          <Link to="/signup" className="btn btn-signal">Start your own streak</Link>
        </section>
      ) : !d ? <Spinner /> : (
        <section className="stack g16 sc-page-box">
          <h1 className="sr-only">{d.name}: {d.action}</h1>
          <img className="sc-page-img" src={src} alt={`${d.name}'s practice card: ${d.action}`} onError={() => { const api = apiImage(code); if (src !== api) setSrc(api); }} data-testid="share-img" />
          <div className="row g8 wrap sc-page-actions">
            {d.problem && <Link to={d.problem} className="btn btn-outline" data-testid="share-try">Try this problem</Link>}
            <Link to="/signup" className="btn btn-signal" data-testid="share-start">Start your own streak</Link>
          </div>
        </section>
      )}
    </main>
  );
}
