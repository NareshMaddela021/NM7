// The college area's own pages for two menu entries that had no page before (Plan DEMO-READY, D2), built from parts
// the Dashboard already has, with no new data:
//   Reports (/org/<id>/reports): Reports and exports (CollegeReports.jsx, Plan C C5): the readiness report PDF, the
//     student CSV, the NAAC / NIRF-friendly numbers with their CSV and the Monday email switch.
//   Company prep packs (/org/<id>/prep-packs): Drive prep sprints (CollegeSprints.jsx, Plan C C4) with the company
//     prep packs list open, so a pack is given to students as a sprint in one click.
// Both follow the same group, batch and department as the Dashboard, kept in the page address (?group=&batch=&dept=),
// so a link copied from the Dashboard opens the same view. The batch and department choices come from the readiness
// answer the Dashboard uses. The server decides who sees what, as on the Dashboard.
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useApi } from '../admin/live/common';
import { filtersFrom, readinessQuery } from './CollegeReadiness';
import { ct } from './collegeReadinessStrings';
import CollegeReports from './CollegeReports';
import CollegeSprints from './CollegeSprints';
import '../../styles/org-dashboard.css';

/** The page address filters and the batch / department choices (kept while the next answer loads). */
export function useCollegeFilters(base) {
  const [params, setParams] = useSearchParams();
  const filters = filtersFrom(params);
  const rd = useApi(`${base}/readiness/dashboard${readinessQuery(filters)}`);
  const [options, setOptions] = useState(null);
  if (rd.data?.options && rd.data.options !== options) setOptions(rd.data.options);
  const setFilter = (changes) => setParams((prev) => {
    const next = new URLSearchParams(prev);
    for (const [k, v] of Object.entries(changes)) { if (v) next.set(k, v); else next.delete(k); }
    return next;
  }, { replace: true });
  return { filters, options, setFilter, ready: !!rd.data, missing: rd.error?.status === 404 };
}

/** Group, batch and department pickers (pure). `groups`: [{id, name}]; `options`: {batches, departments} or null. */
export function FilterBar({ filters, groups, options, onChange }) {
  const t = ct();
  const { group, batch, dept } = filters;
  const deptValue = options?.departments.find((x) => x.toLowerCase() === dept.toLowerCase()) || dept;
  return (
    <div className="mcard"><div className="pld-filters" role="group" aria-label="Showing" data-testid="cp-filters">
      <label className="field pld-show"><span className="label">Showing</span>
        <select className="input" aria-label="Show" value={group} onChange={(e) => onChange({ group: e.target.value })} data-testid="cp-group">
          <option value="">Whole college</option>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      </label>
      {options && (options.batches.length > 0 || batch) && (
        <label className="field pld-show pld-show-s"><span className="label">{t('cr.batch')}</span>
          <select className="input" aria-label={t('cr.batch')} value={batch} onChange={(e) => onChange({ batch: e.target.value })} data-testid="cp-batch">
            <option value="">{t('cr.allBatches')}</option>
            {[...new Set([...options.batches.map(String), ...(batch ? [batch] : [])])].map((b) => <option key={b} value={b}>{b}</option>)}
          </select>
        </label>
      )}
      {options && (options.departments.length > 0 || dept) && (
        <label className="field pld-show pld-show-s"><span className="label">{t('cr.dept')}</span>
          <select className="input" aria-label={t('cr.dept')} value={deptValue} onChange={(e) => onChange({ dept: e.target.value })} data-testid="cp-dept">
            <option value="">{t('cr.allDepts')}</option>
            {[...new Set([...options.departments, ...(deptValue ? [deptValue] : [])])].map((x) => <option key={x} value={x}>{x}</option>)}
          </select>
        </label>
      )}
      {(group || batch || dept) && <button type="button" className="link-btn small pld-clear" onClick={() => onChange({ group: '', batch: '', dept: '' })} data-testid="cp-clear">{t('cr.clear')}</button>}
    </div></div>
  );
}

/** /org/<id>/reports */
export function ReportsPage({ base, groups }) {
  const { filters, options, setFilter, missing } = useCollegeFilters(base);
  return (
    <div className="stack g16" data-testid="cp-reports">
      <FilterBar filters={filters} groups={groups} options={options} onChange={setFilter} />
      {missing ? <p className="small muted">Reports are for colleges and institutes.</p> : <CollegeReports base={base} filters={filters} />}
    </div>
  );
}

/** /org/<id>/prep-packs */
export function PrepPacksPage({ base, groups }) {
  const { filters, options, setFilter, ready, missing } = useCollegeFilters(base);
  return (
    <div className="stack g16" data-testid="cp-packs">
      <FilterBar filters={filters} groups={groups} options={options} onChange={setFilter} />
      {missing ? <p className="small muted">Company prep packs are for colleges and institutes.</p> : (ready || options) && <CollegeSprints base={base} filters={filters} options={options} packsOpen />}
    </div>
  );
}
