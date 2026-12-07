// Ready resumes for freshers. /ready-resumes: search and course chips over the samples (content/readyResumes.json),
// each card shows the sample filled with the made-up Sai Varsha. /ready-resumes/:id: the four steps of
// "Use this resume" (ReadyWizard.jsx, pre-filled from the Job Profile, which it never writes), then the finished
// resume. Searches with no result are counted for Admin (the word only, see backend app/ready_searches.py). The list
// (ReadyPicker) and the steps (ReadyWizard) are shared with the dashboard's Ready resumes tab (me/MeTemplates).
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { usePageMeta } from '../../lib/meta';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { IcArrowRight, IcEdit, IcSearch, IcUser } from '../../components/icons';
import { demoResume, FILTERS, NO_RESULT, sampleById, sampleName, SEARCH_HINT, searchSamples, SUBTITLE } from '../../lib/readyResumes';
import { http } from '../../services/http';
import ResumePreview from '../builder/ResumePreview';
import { InView } from '../builder/ViewSwitch';
import { designOf } from '../builder/design';
import ReadyWizard from './ReadyWizard';
import '../../styles/ready.css';

/* ---------- the list ---------- */

/** Counts a search with no result once per word, after the person stops typing. */
function useMissLog(q, empty) {
  const sent = useRef(new Set());
  useEffect(() => {
    const w = q.trim().toLowerCase();
    if (!empty || w.length < 2 || sent.current.has(w)) return undefined;
    const t = setTimeout(() => { sent.current.add(w); http('/api/public/ready-resumes/missed', { method: 'POST', body: { q: w } }).catch(() => {}); }, 1500);
    return () => clearTimeout(t);
  }, [q, empty]);
}

export function ReadyList() {
  const nav = useNavigate();
  return (
    <>
      <Header />
      <main id="main" className="container stack g20 rr-page" data-testid="ready-list">
        <div className="stack g8">
          <h1 className="display" style={{ fontSize: 'clamp(30px, 5vw, 44px)' }}>Ready resumes for freshers</h1>
          <p className="lead" style={{ margin: 0 }}>{SUBTITLE}</p>
        </div>
        <ReadyPicker onPick={(s) => nav(`/ready-resumes/${s.id}`)} />
      </main>
      <SiteFooter />
    </>
  );
}

/** The search bar, course chips and sample cards (the public list and the dashboard's Ready resumes tab).
 * onPick(sample) runs on a card tap; preview: the card opens a large preview (the dashboard). */
export function ReadyPicker({ onPick, preview = false }) {
  const [q, setQ] = useState('');
  const [filter, setFilter] = useState('all');
  const found = useMemo(() => searchSamples(q, filter), [q, filter]);
  useMissLog(q, found.length === 0);
  return (
    <>
      <div className="rr-sticky stack g12">
        <label className="rr-search">
          <IcSearch size={18} />
          <span className="sr-only">Search ready resumes</span>
          <input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={SEARCH_HINT} data-testid="ready-search" />
        </label>
        <div className="rr-chips" role="group" aria-label="Course groups">
          {FILTERS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={filter === k} onClick={() => setFilter(k)}>{l}</button>)}
        </div>
      </div>
      {found.length ? (
        <ul className="rr-grid" aria-live="polite">
          {found.map((s) => (
            <li key={s.id}>
              <button type="button" className="rr-card" onClick={() => onPick(s)} aria-haspopup={preview ? 'dialog' : undefined} data-testid={`ready-${s.id}`}>
                <span className="rr-thumb" aria-hidden="true">
                  <InView height="100%"><div style={{ pointerEvents: 'none' }}><DemoPreview s={s} /></div></InView>
                </span>
                <strong>{sampleName(s)}</strong>
                <span className="small muted">{s.headline}</span>
                <span className="rr-go">{preview ? 'See it large' : 'Use this'} <IcArrowRight size={16} /></span>
              </button>
            </li>
          ))}
        </ul>
      ) : <NoReady />}
    </>
  );
}

export function DemoPreview({ s }) {
  const d = useMemo(() => demoResume(s), [s]);
  return <ResumePreview decorative data={d} design={designOf(d)} />;
}

function NoReady() {
  return (
    <div className="card stack g12" data-testid="ready-none" style={{ alignItems: 'flex-start' }}>
      <strong>{NO_RESULT}</strong>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <Link className="btn btn-signal btn-lg" to="/builder?start=scratch"><IcEdit size={18} />Start from scratch</Link>
        <Link className="btn btn-outline btn-lg" to="/me/profile"><IcUser size={18} />Use my Job Profile</Link>
      </div>
    </div>
  );
}

/* ---------- "Use this resume" on its own page ---------- */

/** /ready-resumes/:id: the four steps (ReadyWizard) with the resume beside them, then the finished resume. */
/** The browser title and description for one ready resume ("B.Tech ECE fresher resume"); an unknown id is a real
 * "not found" (not indexed), so search engines never see a found page with a not-found title. */
export function readyMeta(s) {
  if (!s) return { title: 'Page not found', description: 'This ready resume isn’t here.', noindex: true };
  const spec = /^(general|any)$/i.test(s.spec || '') ? '' : ` ${s.spec}`;
  const name = `${s.course}${spec} fresher resume`;
  return { title: name, description: `A ready ${name}${s.headline ? ` (${s.headline})` : ''}. Add your details in 4 steps and download it as PDF or Word, free on Nm7.` };
}

export function ReadyFlow() {
  const { id } = useParams();
  const s = sampleById(id);
  const nav = useNavigate();
  usePageMeta(readyMeta(s));
  if (!s) return <><Header /><main id="main" className="container stack g16 rr-page"><h1 className="display">This ready resume isn’t here</h1><NoReady /></main><SiteFooter /></>;
  return (
    <>
      <Header />
      <main id="main" className="container rr-page" data-testid="ready-flow">
        <h1 className="sr-only">{sampleName(s)}</h1>
        <ReadyWizard s={s} live onExit={() => nav('/ready-resumes')} />
      </main>
      <SiteFooter />
    </>
  );
}
