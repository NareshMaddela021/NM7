// Admin -> Setup -> Dashboard menu: the site's default menu for the /me dashboard, per role (Job seekers / Students),
// made with the same editor people use (pages/me/MenuEditor.jsx), with a live preview for computer and phone.
// Which menu a person sees: their own saved menu > this default > Nm7's built-in order. People who never changed their
// menu get the default at once; people with their own menu keep it, and their "Reset to default" gives this default.
// "Apply to everyone" clears every saved menu of the role (inline "Are you sure?"). /api/admin/me-menu (owner, two-step,
// audited). Menu order only: no personal data.
import { useEffect, useState } from 'react';
import { useToast } from '../../../components/ui';
import { IcMenu, IcMobile, IcMonitor } from '../../../components/icons';
import MenuEditor from '../../me/MenuEditor';
import { ME_NAV, MORE_GROUP, meGroups } from '../../me/MeLayout';
import { resolveMenu, sameMenu, toSaved, visibleGroups } from '../../../lib/meMenu';
import { phoneTabs, tabLabel } from '../../../lib/meTabs';
import { useSiteFlags } from '../../../lib/siteFlags';
import { Hero } from './SetupKit';
import { Loading, http, useAction, useApi } from './common';

export const ROLE_LABEL = { seeker: 'Job seekers', student: 'Students' };
const PEOPLE = { seeker: 'job seekers', student: 'students' };

export const ADMIN_COPY = {
  heading: 'Editing the default menu',
  line: 'Drag an item or use “Move to” to change its section. Press Save to make it the default.',
  done: 'Save',
  reset: 'Reset to Nm7 original',
  resetAsk: 'Are you sure? This puts back Nm7’s original menu. Press Save to keep it.',
  resetYes: 'Yes, reset',
  cancel: 'Discard changes',
};

const navOf = (k) => ME_NAV.find((n) => n[0] === k);

/** What people will see: the side menu on a computer, and the bottom bar with the More sheet on a phone. */
export function MenuPreview({ menu }) {
  const groups = visibleGroups(menu);
  const sheet = groups.map(([g, keys]) => [g, keys.filter((k) => !menu.tabs.includes(k))]).filter(([, keys]) => keys.length);
  return (
    <div className="dm-preview" data-testid="dm-preview">
      <section className="dm-pane" aria-label="Computer preview" data-testid="dm-preview-computer">
        <h3 className="dm-pane-h small"><IcMonitor size={16} />Computer</h3>
        <div className="dm-side">
          {groups.map(([g, keys]) => (
            <div key={g} className="dm-group">
              <span className="dm-group-h xs">{g === MORE_GROUP ? 'More (folded)' : g}</span>
              <ul className="dm-list">
                {keys.map((k) => { const [, , l, Ic] = navOf(k); return <li key={k} className="dm-item small"><Ic size={16} />{l}</li>; })}
              </ul>
            </div>
          ))}
        </div>
      </section>
      <section className="dm-pane" aria-label="Phone preview" data-testid="dm-preview-phone">
        <h3 className="dm-pane-h small"><IcMobile size={16} />Phone</h3>
        <div className="dm-phone">
          <div className="dm-sheet">
            <span className="xs muted">More sheet</span>
            {sheet.map(([g, keys]) => (
              <div key={g} className="dm-group">
                <span className="dm-group-h xs">{g}</span>
                <ul className="dm-list">{keys.map((k) => <li key={k} className="dm-item xs">{navOf(k)[2]}</li>)}</ul>
              </div>
            ))}
          </div>
          <ul className="dm-tabs" aria-label="Bottom bar" data-testid="dm-preview-tabs">
            {menu.tabs.map((k) => { const [, , l, Ic] = navOf(k); return <li key={k}><Ic size={18} /><span>{tabLabel(k, l)}</span></li>; })}
            <li><IcMenu size={18} /><span>More</span></li>
          </ul>
        </div>
      </section>
    </div>
  );
}

/** The page body once the defaults are loaded (exported for the render test). */
export function DashboardMenuEditor({ data: loaded, autoOn = false }) {
  const toast = useToast();
  const [busy, run] = useAction(toast || (() => {}));
  const [data, setData] = useState(loaded); // each change answers with the fresh defaults and counts
  const [role, setRole] = useState('seeker');
  const [askRole, setAskRole] = useState(null); // switching with unsaved changes: inline "Are you sure?"
  const [askAll, setAskAll] = useState(false); // "Apply to everyone": inline "Are you sure?"
  const [version, setVersion] = useState(0); // remounts the editor (after Save, Discard or a role switch)
  const opts = { defaultTabs: phoneTabs(autoOn), noTab: autoOn ? [] : ['auto'] };
  const defaults = meGroups(role === 'student');
  const original = resolveMenu(defaults, null, opts);
  const current = resolveMenu(defaults, data.default?.[role], opts);
  const [preview, setPreview] = useState(current);
  // the site flags load after the page: Auto Apply's switch changes the default bottom bar, so start again from it
  useEffect(() => { setPreview(current); setVersion((v) => v + 1); }, [autoOn]); // eslint-disable-line react-hooks/exhaustive-deps
  const dirty = !sameMenu(preview, current);
  const custom = data.customised?.[role] || 0;

  const switchTo = (r) => { setAskRole(null); setAskAll(false); setRole(r); setVersion((v) => v + 1); setPreview(resolveMenu(meGroups(r === 'student'), data.default?.[r], opts)); };
  const pick = (r) => { if (r === role) return; if (dirty) setAskRole(r); else switchTo(r); };
  const save = (menu) => run(async () => {
    const saved = sameMenu(menu, original) ? null : toSaved(menu);
    setData(await http('/api/admin/me-menu', { method: 'PUT', body: { role, saved } }));
    setPreview(menu);
    setVersion((v) => v + 1);
  }, `Default menu for ${PEOPLE[role]} saved`);
  const discard = () => { setPreview(current); setVersion((v) => v + 1); };
  const applyAll = () => run(async () => {
    setAskAll(false);
    setData(await http('/api/admin/me-menu/apply-all', { method: 'POST', body: { role, confirm: true } }));
  }, `Everyone in ${ROLE_LABEL[role]} now gets the default menu`);

  return (
    <div className="stack g16 dm">
      <section className="card stack g12" aria-labelledby="dm-role-h">
        <h2 id="dm-role-h" className="h3" style={{ margin: 0 }}>Menu for</h2>
        <div className="dm-roles" role="radiogroup" aria-label="Menu for" data-testid="dm-roles">
          {Object.entries(ROLE_LABEL).map(([r, l]) => (
            <button key={r} type="button" role="radio" aria-checked={role === r} className={`btn ${role === r ? 'btn-ink' : 'btn-outline'}`} onClick={() => pick(r)} data-testid={`dm-role-${r}`}>{l}</button>
          ))}
        </div>
        {askRole && (
          <div className="mm-ask row g8" role="group" aria-label="Unsaved changes" data-testid="dm-role-ask">
            <span className="small">Are you sure? Your changes to the {PEOPLE[role]} menu are not saved yet.</span>
            <button type="button" className="btn btn-signal" onClick={() => switchTo(askRole)}>Switch without saving</button>
            <button type="button" className="btn btn-outline" onClick={() => setAskRole(null)}>Stay</button>
          </div>
        )}
        <p className="small muted" style={{ margin: 0 }} data-testid="dm-status">
          {data.default?.[role] ? `${ROLE_LABEL[role]} get your saved default menu.` : `${ROLE_LABEL[role]} get Nm7’s original menu (no default saved yet).`}
          {' '}Which menu people see: their own saved menu, else this default, else Nm7’s original. People who never changed their menu get this default at once; people with their own menu keep it, and their “Reset to default” gives this default.
        </p>
      </section>
      <div className="dm-cols">
        <section className="card stack g12" aria-label="Default menu editor">
          <MenuEditor key={`${role}-${version}`} initial={current} resetTo={original} nav={ME_NAV} phone busy={busy} onDone={save} onCancel={discard} onChange={setPreview} copy={ADMIN_COPY} />
          {dirty && <p className="xs muted" style={{ margin: 0 }} data-testid="dm-dirty">Not saved yet: the preview shows your changes.</p>}
        </section>
        <section className="card stack g12" aria-labelledby="dm-prev-h">
          <h2 id="dm-prev-h" className="h3" style={{ margin: 0 }}>Live preview</h2>
          <MenuPreview menu={preview} />
        </section>
      </div>
      <section className="card stack g12" aria-labelledby="dm-all-h" data-testid="dm-apply">
        <h2 id="dm-all-h" className="h3" style={{ margin: 0 }}>Apply to everyone (optional)</h2>
        <p className="small" style={{ margin: 0 }} data-testid="dm-custom">{custom === 1 ? `1 of your ${PEOPLE[role]} has` : `${custom} of your ${PEOPLE[role]} have`} their own menu. They keep it unless you apply the default to everyone.</p>
        {dirty && <p className="xs muted" style={{ margin: 0 }}>Save your changes first: this applies the saved default.</p>}
        {!askAll ? (
          <div><button type="button" className="btn btn-outline" disabled={busy || dirty || custom === 0} onClick={() => setAskAll(true)} data-testid="dm-apply-all">Apply to everyone</button></div>
        ) : (
          <div className="mm-ask row g8" role="group" aria-label="Apply to everyone" data-testid="dm-apply-ask">
            <span className="small">Are you sure? This clears the saved menus of {custom} {PEOPLE[role]}, so they get the default menu. It can’t be undone.</span>
            <button type="button" className="btn btn-signal" disabled={busy} onClick={applyAll} data-testid="dm-apply-yes">Yes, apply to everyone</button>
            <button type="button" className="btn btn-outline" onClick={() => setAskAll(false)}>No</button>
          </div>
        )}
      </section>
    </div>
  );
}

export function LiveDashboardMenu() {
  const st = useApi('/api/admin/me-menu');
  const autoOn = useSiteFlags().autoApply;
  return (
    <div className="stack g16">
      <Hero icon={<IcMenu size={22} />} title="Dashboard menu" sub="The default menu of the job seeker and student dashboards: the order of items, their sections, what is hidden and the phone’s bottom bar." />
      <Loading st={st}>{(d) => <DashboardMenuEditor data={d} autoOn={!!autoOn} />}</Loading>
    </div>
  );
}
