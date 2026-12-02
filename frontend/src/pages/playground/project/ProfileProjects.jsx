// The playground projects someone published, listed on their public resume link (/r/<name>). Loaded lazily by the
// public resume page; shows nothing when there are none (or the server can't be reached).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../../../lib/i18n';
import { profileProjects } from '../../../lib/playground/project/api';
import { learnT } from '../ModeNav';

export default function ProfileProjects({ slug }) {
  const [, lang] = useLang();
  const t = learnT(lang);
  const [items, setItems] = useState([]);
  useEffect(() => {
    let off = false;
    profileProjects(slug).then((x) => { if (!off) setItems(x || []); }, () => {});
    return () => { off = true; };
  }, [slug]);
  if (!items.length) return null;
  return (
    <section className="card stack g8" aria-label={t('pgl.profile.title')} data-testid="pub-projects">
      <h2 style={{ fontSize: 18, margin: 0 }}>{t('pgl.profile.title')}</h2>
      <ul className="stack g4" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {items.map((p) => (
          <li key={p.pub} className="row g8">
            <Link to={`/playground/p/${encodeURIComponent(p.pub)}`}>{p.title}</Link>
            <span className="xs muted">{t(`pgl.lang.${p.language}`)}</span>
          </li>
        ))}
      </ul>
      <span className="xs faint">{t('pgl.profile.note')}</span>
    </section>
  );
}
