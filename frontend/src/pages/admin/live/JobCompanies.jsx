// Admin -> Jobs -> Companies: the companies behind the careers-page jobs (app/jobs/companies.py), most jobs first.
// One record per company name; a website only from the company's own site, and only when the address looks like the
// name ("To check" lists the others). Companies with the same checked website are shown as possible duplicates: a
// person merges a true duplicate (GSK / GSK Pharmaceuticals India) with one click, and can undo it. Logos: only from
// the company's own checked website (or uploaded here); Replace, Fetch again, or Remove (a removed logo stays off).
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { Tabs } from '../AdminUI';
import { Loading, emptyIf, http, useAction, useApi } from './common';

const FROM = { apply: 'from its apply links', admin: 'set here' };

export default function JobCompanies() {
  const [view, setView] = useState('all');
  return (
    <div className="stack g12">
      <span className="small muted">One record per company name. Matching never uses the website (one careers site often serves several companies), so check possible duplicates here and merge true ones.</span>
      <Tabs label="Companies" tabs={[['all', 'All companies'], ['website_check', 'Website to check'], ['no_website', 'No website'], ['duplicates', 'Possible duplicates']]} value={view} onChange={setView} />
      {view === 'duplicates' ? <Duplicates /> : <CompanyList filter={view} key={view} />}
    </div>
  );
}

function CompanyList({ filter }) {
  const toast = useToast();
  const [q, setQ] = useState('');
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(1);
  const st = useApi(`/api/admin/job-companies?filter=${filter}&page=${page}&q=${encodeURIComponent(query)}`);
  const [busy, run] = useAction(toast);
  const sync = () => run(async () => { const r = await http('/api/admin/job-companies/sync', { method: 'POST' }); st.reload(); return r; }, 'Companies brought up to date');
  const writeAbout = () => run(async () => { const r = await http('/api/admin/job-companies/about/write', { method: 'POST' }); st.reload(); toast(`${r.written} About texts written, ${r.failed} not (20 at a time, most jobs first)`); });
  const fetchLogos = () => run(async () => { const r = await http('/api/admin/job-companies/logos/fetch', { method: 'POST' }); st.reload(); toast(`${r.fetched} logos found, ${r.failed} not found (20 at a time, most jobs first)`); });
  return (
    <div className="stack g12">
      <form className="row g8" style={{ flexWrap: 'wrap' }} onSubmit={(e) => { e.preventDefault(); setPage(1); setQuery(q); }}>
        <input className="input" style={{ maxWidth: 320 }} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search a company" aria-label="Search a company" />
        <button type="submit" className="btn btn-outline btn-sm">Search</button>
        <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={sync} data-testid="job-companies-sync">Update now</button>
        <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={fetchLogos} data-testid="job-companies-logos">Fetch missing logos</button>
        <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={writeAbout} data-testid="job-companies-about">Write missing About texts</button>
      </form>
      <Loading st={st} empty={emptyIf((d) => !d.items.length, filter === 'all' ? 'No companies yet. They appear after the job collector runs, or press Update now.' : 'Nothing here.')}>{(d) => (
        <>
          <span className="xs muted">{d.total} companies · page {d.page} of {d.pages}</span>
          <ul className="stack g8" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
            {d.items.map((c) => <CompanyRow key={c.key} c={c} onSaved={st.reload} />)}
          </ul>
          {d.pages > 1 && (
            <div className="row g8">
              <button type="button" className="btn btn-outline btn-sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
              <button type="button" className="btn btn-outline btn-sm" disabled={page >= d.pages} onClick={() => setPage(page + 1)}>Next</button>
            </div>
          )}
        </>
      )}</Loading>
    </div>
  );
}

export function CompanyRow({ c, onSaved }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [site, setSite] = useState(c.website || c.websiteSuggested || '');
  const save = (website) => run(async () => { await http(`/api/admin/job-companies/${encodeURIComponent(c.key)}`, { method: 'PUT', body: { website } }); onSaved(); }, website ? 'Website saved' : 'Website cleared');
  const base = `/api/admin/job-companies/${encodeURIComponent(c.key)}/logo`;
  const upload = (file) => {
    if (!file) return;
    if (file.size > 400_000) { toast('That image is too large (400 KB at most).'); return; }
    const r = new FileReader();
    r.onload = () => run(async () => { await http(base, { method: 'POST', body: { image: r.result } }); onSaved(); }, 'Logo replaced');
    r.readAsDataURL(file);
  };
  const refetch = () => run(async () => { await http(`${base}/fetch`, { method: 'POST' }); onSaved(); }, 'Logo fetched from its website');
  const removeLogo = () => window.confirm(`Remove ${c.name}’s logo? It stays off until you upload or fetch one again.`) && run(async () => { await http(base, { method: 'DELETE' }); onSaved(); }, 'Logo removed');
  return (
    <li className="card stack g4 adx-row" data-testid="job-company-row">
      <div className="row g8" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
        <span className="row g8" style={{ alignItems: 'center' }}>
          {c.logo ? <img src={c.logo} alt="" width="32" height="32" style={{ objectFit: 'contain' }} data-testid="job-company-logo" /> : <span className="job-logo" aria-hidden="true">{c.name.charAt(0).toUpperCase()}</span>}
          <strong className="small">{c.name}</strong>
        </span>
        <span className="xs muted">{c.jobs} open {c.jobs === 1 ? 'job' : 'jobs'}</span>
      </div>
      {c.aliases.length > 1 && <span className="xs muted">Also written: {c.aliases.filter((a) => a !== c.name).join(', ')}</span>}
      <span className="xs">
        {c.website ? <>Website: <a href={c.website} target="_blank" rel="noopener noreferrer nofollow">{c.website.replace('https://', '')}</a> ({FROM[c.websiteFrom] || 'set'})</>
          : c.websiteSuggested ? <>To check: its jobs link to <strong>{c.websiteSuggested.replace('https://', '')}</strong>, which may not be this company’s own site</>
            : <span className="muted">No website yet (its jobs are on a hiring system)</span>}
      </span>
      <span className="xs muted">
        Logo: {c.logo ? (c.logoFrom === 'admin' ? 'uploaded here' : 'from its website') : c.logoOff ? 'removed here (stays off)' : c.logoError ? `not found (${c.logoError})` : 'none yet'}
      </span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <label className="btn btn-outline btn-sm">Replace logo<input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={(e) => upload(e.target.files[0])} /></label>
        <button type="button" className="btn btn-outline btn-sm" disabled={busy || !c.website} onClick={refetch}>Fetch from website</button>
        {c.logo && <button type="button" className="btn btn-ghost btn-sm" disabled={busy} onClick={removeLogo}>Remove logo</button>}
      </div>
      <About c={c} onSaved={onSaved} />
      <form className="row g8" style={{ flexWrap: 'wrap' }} onSubmit={(e) => { e.preventDefault(); save(site); }}>
        <input className="input input-sm" style={{ maxWidth: 280 }} value={site} onChange={(e) => setSite(e.target.value)} placeholder="example.com" aria-label={`Website of ${c.name}`} />
        <button type="submit" className="btn btn-outline btn-sm" disabled={busy}>{c.websiteSuggested && !c.website && site === c.websiteSuggested ? 'Confirm website' : 'Save website'}</button>
        {c.website && <button type="button" className="btn btn-ghost btn-sm" disabled={busy} onClick={() => { setSite(''); save(''); }}>Clear</button>}
      </form>
    </li>
  );
}

function Duplicates() {
  const toast = useToast();
  const st = useApi('/api/admin/job-companies/duplicates');
  const [busy, run] = useAction(toast);
  const merge = (from, into) => run(async () => { await http('/api/admin/job-companies/merge', { method: 'POST', body: { from: from.key, into: into.key } }); st.reload(); }, `${from.name} merged into ${into.name}`);
  return (
    <Loading st={st} empty={emptyIf((d) => !d.length, 'No possible duplicates.')}>{(groups) => (
      <ul className="stack g8" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {groups.map((g) => (
          <li key={g.website} className="card stack g8 adx-row" data-testid="job-company-dup">
            <span className="small">Same website: <strong>{g.website.replace('https://', '')}</strong>. Merge only if these are one company written two ways, not sister brands.</span>
            {g.companies.slice(1).map((c) => (
              <div key={c.key} className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="small">{c.name} ({c.jobs} jobs), same website as {g.companies[0].name} ({g.companies[0].jobs} jobs)</span>
                <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => merge(c, g.companies[0])} data-testid="job-company-merge">Merge into {g.companies[0].name}</button>
              </div>
            ))}
          </li>
        ))}
      </ul>
    )}</Loading>
  );
}

const SIZES = ['1-50', '51-200', '201-1,000', '1,001-5,000', '5,001-10,000', '10,000+'];
const FACTS = [['industry', 'Industry'], ['size', 'Employees'], ['hq', 'Headquarters'], ['founded', 'Founded']];

/** About the company: the text and facts (AI-written from its own site, or written here), edit, write again, remove. */
export function About({ c, onSaved }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [edit, setEdit] = useState(false);
  const [f, setF] = useState({ about: c.about, industry: c.facts.industry || '', size: c.facts.size || '', hq: c.facts.hq || '', founded: c.facts.founded || '' });
  const base = `/api/admin/job-companies/${encodeURIComponent(c.key)}`;
  const save = () => run(async () => { await http(base, { method: 'PUT', body: { ...f, founded: f.founded ? Number(f.founded) : null } }); setEdit(false); onSaved(); }, 'About saved (the AI won’t replace it)');
  const write = () => run(async () => { await http(`${base}/about/write`, { method: 'POST' }); onSaved(); }, 'About written from its website');
  const remove = () => window.confirm(`Remove ${c.name}’s About text? It stays off until you write it again.`) && run(async () => { await http(`${base}/about`, { method: 'DELETE' }); onSaved(); }, 'About removed');
  const facts = FACTS.filter(([k]) => c.facts[k]).map(([k, label]) => `${label}: ${c.facts[k]}`).join(' · ');
  return (
    <div className="stack g4" data-testid="job-company-about">
      <span className="xs muted">
        About: {c.about ? (c.aboutFrom === 'admin' ? 'written here' : 'written by AI from its website') : c.aboutOff ? 'removed here (stays off)' : c.aboutError ? `not written (${c.aboutError})` : 'none yet'}
      </span>
      {c.about && !edit && <span className="small" style={{ whiteSpace: 'pre-line' }}>{c.about}</span>}
      {facts && !edit && <span className="xs">{facts}</span>}
      {c.aboutSources.length > 0 && !edit && <span className="xs muted">Sources: {c.aboutSources.map((u) => <a key={u} href={u} target="_blank" rel="noopener noreferrer nofollow" style={{ marginRight: 8 }}>{u.replace(/^https?:\/\//, '')}</a>)}</span>}
      {edit ? (
        <form className="stack g8" onSubmit={(e) => { e.preventDefault(); save(); }}>
          <textarea className="input" rows={3} maxLength={600} value={f.about} onChange={(e) => setF({ ...f, about: e.target.value })} aria-label={`About ${c.name}`} placeholder="2 or 3 short sentences on what the company does" />
          <div className="row g8" style={{ flexWrap: 'wrap' }}>
            <input className="input input-sm" style={{ maxWidth: 160 }} maxLength={40} value={f.industry} onChange={(e) => setF({ ...f, industry: e.target.value })} placeholder="Industry" aria-label="Industry" />
            <select className="input input-sm" style={{ maxWidth: 150 }} value={f.size} onChange={(e) => setF({ ...f, size: e.target.value })} aria-label="Employees">
              <option value="">Employees: not stated</option>
              {SIZES.map((x) => <option key={x} value={x}>{x}</option>)}
            </select>
            <input className="input input-sm" style={{ maxWidth: 180 }} maxLength={60} value={f.hq} onChange={(e) => setF({ ...f, hq: e.target.value })} placeholder="Headquarters" aria-label="Headquarters" />
            <input className="input input-sm" style={{ maxWidth: 100 }} inputMode="numeric" value={f.founded} onChange={(e) => setF({ ...f, founded: e.target.value.replace(/\D/g, '').slice(0, 4) })} placeholder="Founded" aria-label="Founded" />
          </div>
          <div className="row g8">
            <button type="submit" className="btn btn-signal btn-sm" disabled={busy}>Save</button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setEdit(false)}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="row g8" style={{ flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-outline btn-sm" onClick={() => setEdit(true)}>{c.about ? 'Edit About' : 'Write About'}</button>
          <button type="button" className="btn btn-outline btn-sm" disabled={busy || !c.website || c.aboutFrom === 'admin'} onClick={write}>Write with AI</button>
          {c.about && <button type="button" className="btn btn-ghost btn-sm" disabled={busy} onClick={remove}>Remove About</button>}
        </div>
      )}
    </div>
  );
}
