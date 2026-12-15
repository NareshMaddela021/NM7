// The home page's ready resume cards (PR RR): a course search, the course chips from content/readyResumes.json and 6
// cards, each a picture of the ready resume (public/home/ready/<id>.webp, made by scripts/home-images/make.mjs --ready)
// that opens its four steps (/ready-resumes/:id, no login needed). Loaded on its own after the hero (NewHome), so
// the samples never weigh on the page's first bundle. Searching here sends nothing to the server.
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcSearch } from '../../components/icons';
import { FILTERS, SAMPLES, sampleName, searchWithId } from '../../lib/readySearch';

export const HOME_CARDS = 6;
export const readyImage = (id) => `/home/ready/${id}.webp`;

export default function ReadyCards() {
  const [q, setQ] = useState('');
  const [filter, setFilter] = useState('all');
  const found = useMemo(() => searchWithId(q, filter), [q, filter]);
  const shown = found.slice(0, HOME_CARDS);
  return (
    <div className="nh-rr-body" data-testid="nh-ready-body">
      <label className="nh-rr-search">
        <IcSearch size={18} />
        <span className="sr-only">Search your course</span>
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search your course, e.g. B.Com, ECE, BBA" maxLength={60} data-testid="nh-ready-search" />
      </label>
      <div className="nh-chips nh-rr-chips" role="group" aria-label="Course groups">
        {FILTERS.map(([k, l]) => <button key={k} type="button" className="nh-chip" aria-pressed={filter === k} onClick={() => setFilter(k)}>{l}</button>)}
      </div>
      {shown.length ? (
        <ul className="nh-rr-row" aria-live="polite" data-testid="nh-ready-cards">
          {shown.map((s) => (
            <li key={s.id}>
              <Link to={`/ready-resumes/${s.id}`} className="nh-rr-card" data-testid={`nh-ready-${s.id}`}>
                <img className="nh-rr-img" src={readyImage(s.id)} width="240" height="210" loading="lazy" decoding="async" alt="" />
                <strong className="nh-rr-name">{sampleName(s)}</strong>
                <span className="nh-rr-head">{s.headline}</span>
                <span className="nh-rr-free">Free · no login</span>
                <span className="nh-card-link">Use this resume <IcArrowRight size={16} /></span>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="nh-muted" data-testid="nh-ready-none">No ready resume for this course yet. <Link to="/builder?start=scratch">Start from scratch</Link> or <Link to="/ready-resumes">see them all</Link>.</p>
      )}
      <Link to="/ready-resumes" className="nh-btn nh-btn-ghost" data-testid="nh-ready-all">See all {SAMPLES.length} ready resumes</Link>
    </div>
  );
}
