// Admin -> Jobs -> Companies: the companies behind the careers-page jobs (app/jobs/companies.py), most jobs first.
// One record per company name; a website only from the company's own site, and only when the address looks like the
// name ("To check" lists the others). Companies with the same checked website are shown as possible duplicates: a
// person merges a true duplicate (GSK / GSK Pharmaceuticals India) with one click, and can undo it.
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
  return (
    <div className="stack g12">
      <form className="row g8" style={{ flexWrap: 'wrap' }} onSubmit={(e) => { e.preventDefault(); setPage(1); setQuery(q); }}>
        <input className="input" style={{ maxWidth: 320 }} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search a company" aria-label="Search a company" />
        <button type="submit" className="btn btn-outline btn-sm">Search</button>
        <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={sync} data-testid="job-companies-sync">Update now</button>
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
  return (
    <li className="card stack g4 adx-row" data-testid="job-company-row">
      <div className="row g8" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
        <strong className="small">{c.name}</strong>
        <span className="xs muted">{c.jobs} open {c.jobs === 1 ? 'job' : 'jobs'}</span>
      </div>
      {c.aliases.length > 1 && <span className="xs muted">Also written: {c.aliases.filter((a) => a !== c.name).join(', ')}</span>}
      <span className="xs">
        {c.website ? <>Website: <a href={c.website} target="_blank" rel="noopener noreferrer nofollow">{c.website.replace('https://', '')}</a> ({FROM[c.websiteFrom] || 'set'})</>
          : c.websiteSuggested ? <>To check: its jobs link to <strong>{c.websiteSuggested.replace('https://', '')}</strong>, which may not be this company’s own site</>
            : <span className="muted">No website yet (its jobs are on a hiring system)</span>}
      </span>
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
