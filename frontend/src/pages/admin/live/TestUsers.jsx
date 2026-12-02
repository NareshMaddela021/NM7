// Admin -> Settings -> "Test users" (owner only): made-up people for checking the live site with many different
// accounts, 100 at first and up to 200 with "Add 100 more" (the server never lets there be more than 200). Create, add
// more, open one (a one-time link signs this browser in as that person), remove. Creating, adding and removing each
// ask once, on the page. They are marked demo: left out of the numbers and the customers list, never emailed, never
// shown to a real company.
// Backend: backend/app/admin/test_users.py. All on the page, no pop-up dialogs.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { Loading, http, useAction, useApi } from './common';
import { IcUsers } from '../../../components/icons';

const KIND = { student: 'Student', fresher: 'Fresher', experienced: 'Experienced', senior: 'Senior' };
const RESUME = { none: 'No resume', started: 'Started', full: 'Complete' };

/** "No test users yet" or "100 of 200 test users". */
export function countText(d) {
  return d.count === 0 ? 'No test users yet' : `${d.count} of ${d.total} test users`;
}

/** How many "Add more" would add (never past the total). */
export function toAdd(d) {
  return Math.max(0, Math.min(d.batch || 100, d.total - d.count));
}

/** What the on-page check says before each action. */
export function askText(d, ask) {
  const batch = d.batch || 100;
  if (ask === 'create') return d.count === 0
    ? `This creates ${batch} test users. You will have ${batch} of ${d.total}.`
    : `This removes all ${d.count} test users and everything they made, then creates ${batch} fresh ones. You will have ${batch} of ${d.total}.`;
  if (ask === 'more') return `This adds ${toAdd(d)} more test users. You will have ${d.count + toAdd(d)} of ${d.total}.`;
  if (ask === 'remove') return `This removes all ${d.count} test users and everything they made (resumes, applications, saved jobs).`;
  return '';
}

const DO = { create: 'Create', more: 'Add them', remove: 'Remove' };

/** The page part that shows the count, the buttons and the on-page check (props only, so it can be tested). */
export function TestUsersPanel({ d, busy, ask, setAsk, onCreate, onMore, onRemove, onOpen, onRepair }) {
  const go = { create: onCreate, more: onMore, remove: onRemove }[ask];
  return (
    <div className="stack g8">
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <strong className="small" data-testid="test-users-count">{countText(d)}</strong>
        {!ask && <button type="button" className="btn btn-signal" disabled={busy} onClick={() => setAsk('create')} data-testid="test-users-create">{d.count === 0 ? `Create ${d.batch || 100} test users` : 'Start fresh (create again)'}</button>}
        {!ask && d.more && <button type="button" className="btn btn-signal" disabled={busy} onClick={() => setAsk('more')} data-testid="test-users-more">Add {toAdd(d)} more</button>}
        {!ask && d.count > 0 && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => setAsk('remove')} data-testid="test-users-remove">Remove test users</button>}
        {!ask && d.count > 0 && <button type="button" className="link-btn small" disabled={busy} onClick={onRepair} data-testid="test-users-repair" title="Only test users made with No resume, and only resumes with nothing typed in">Clear empty resumes of No resume users</button>}
      </div>
      {ask && (
        <div className="row g8 well" role="alert" style={{ flexWrap: 'wrap' }} data-testid="test-users-ask">
          <span className="small">{askText(d, ask)}</span>
          <button type="button" className="btn btn-signal" disabled={busy} onClick={go} data-testid={`test-users-${ask}-confirm`}>{DO[ask]}</button>
          <button type="button" className="link-btn small" disabled={busy} onClick={() => setAsk(null)}>Cancel</button>
        </div>
      )}
      {d.count > 0 && (
        <div style={{ overflow: 'auto', maxHeight: 420 }}>
          <table className="table mtable"><thead><tr><th>No.</th><th>Name</th><th>Kind</th><th>Looking for</th><th>City</th><th>Resume</th><th /></tr></thead>
            <tbody>{d.users.map((u) => (
              <tr key={u.id} data-testid="test-user-row">
                <td className="small as-num" data-label="No.">{u.n}</td>
                <td className="small">{u.name}{u.opened && <span className="badge b-neutral" style={{ marginLeft: 6 }}>Used</span>}</td>
                <td className="small" data-label="Kind">{KIND[u.kind] || u.kind}{u.years > 0 ? `, ${u.years} yrs` : ''}</td>
                <td className="small" data-label="Looking for">{u.role}</td>
                <td className="small" data-label="City">{u.city}</td>
                <td className="small" data-label="Resume">{RESUME[u.resume] || u.resume}</td>
                <td><button type="button" className="btn btn-outline" style={{ minHeight: 32 }} disabled={busy} onClick={() => onOpen(u.n)} data-testid="test-user-open">Open</button></td>
              </tr>
            ))}</tbody></table>
        </div>
      )}
    </div>
  );
}

export function TestUsers() {
  const toast = useToast();
  const st = useApi('/api/admin/test-users');
  const [busy, run] = useAction(toast);
  const [ask, setAsk] = useState(null); // 'create' | 'more' | 'remove': each asks once, on the page
  const done = () => { setAsk(null); st.reload(); };
  const create = () => run(async () => { await http('/api/admin/test-users', { method: 'POST' }); done(); }, '100 test users are ready');
  const more = () => run(async () => { const r = await http('/api/admin/test-users/more', { method: 'POST' }); done(); return r; }, 'Test users added');
  const remove = () => run(async () => { await http('/api/admin/test-users', { method: 'DELETE' }); done(); }, 'Test users removed');
  const repair = () => run(async () => { const r = await http('/api/admin/test-users/repair-resumes', { method: 'POST' }); st.reload(); toast(r.removed ? `${r.removed} empty resumes removed` : 'No empty resumes found'); });
  const open = (n) => run(async () => { const r = await http(`/api/admin/test-users/${n}/open`, { method: 'POST' }); window.location.assign(r.path); });
  return (
    <section className="mcard as-sec" id="set-test-users" aria-label="Test users" data-testid="test-users">
      <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcUsers /></span><span className="mcard-ht"><h2 className="mcard-title">Test users</h2></span></header>
      <span className="xs muted">Up to 200 made-up people for checking the site, 100 at a time: students, freshers, experienced and senior people, with no resume, a started one or a complete one. Not counted in your numbers, never emailed, never shown to a real company, and they can’t apply to a real company’s job on Nm7. Opening one shows the site as that person; you stay signed in as admin and Back to Admin at the top brings you back.</span>
      <Loading st={st}>{(d) => (
        <TestUsersPanel d={d} busy={busy} ask={ask} setAsk={setAsk} onCreate={create} onMore={more} onRemove={remove} onOpen={open} onRepair={repair} />
      )}</Loading>
    </section>
  );
}
