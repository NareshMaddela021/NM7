// "Fill from Job Profile": one button that fills every section at once (the per-section "Fill from profile" stays).
// A small dialog lists what each section would get, all ticked; "Fill empty sections only" (default) or "Add to every
// section". Nothing already typed is replaced or added twice (lib: builder/fillAll.js). Undo for 10 seconds.
// With an empty Job Profile the button says so and opens /me/profile. Not shown in the expert workspace (no profile).
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Dialog, useToast } from '../../components/ui';
import { applyFill, planFill, profileIsEmpty } from './fillAll';

export default function FillAll({ d, setD, profile }) {
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState('empty');
  const [off, setOff] = useState({}); // unticked rows
  if (!profile) return null;
  if (profileIsEmpty(profile)) {
    return <Link to="/me/profile" className="btn btn-outline bld-fillall" data-testid="fill-all">Fill your Job Profile first</Link>;
  }
  const plan = planFill(d, profile, mode);
  const ticked = plan.filter((r) => !off[r.id]).map((r) => r.id);
  const fill = () => {
    const before = d;
    setD(applyFill(d, plan, ticked, profile));
    setOpen(false);
    const n = ticked.length;
    toast?.(`Filled ${n} section${n === 1 ? '' : 's'}`, () => setD(before), 10_000);
  };
  return (
    <>
      <button type="button" className="btn btn-outline bld-fillall" onClick={() => { setMode('empty'); setOff({}); setOpen(true); }} data-testid="fill-all">Fill from Job Profile</button>
      {open && (
        <Dialog showTitle title="Fill my resume from my Job Profile" onClose={() => setOpen(false)}>
          <fieldset className="stack g4" style={{ border: 0, padding: 0, margin: 0 }}>
            <legend className="small strong" style={{ marginBottom: 4 }}>Which sections</legend>
            <label className="check small"><input type="radio" name="fa-mode" checked={mode === 'empty'} onChange={() => setMode('empty')} />Fill empty sections only</label>
            <label className="check small"><input type="radio" name="fa-mode" checked={mode === 'add'} onChange={() => setMode('add')} />Add to every section (keeps what’s there)</label>
          </fieldset>
          {plan.length === 0 ? (
            <span className="small muted" data-testid="fill-all-none">{mode === 'empty' ? 'Every section that your Job Profile can fill already has something in it. Choose “Add to every section” to add what’s new.' : 'This resume already has everything from your Job Profile.'}</span>
          ) : (
            <fieldset className="stack g4" style={{ border: 0, padding: 0, margin: 0 }} data-testid="fill-all-plan">
              <legend className="small muted" style={{ marginBottom: 4 }}>What will be added. Nothing you typed is replaced.</legend>
              {plan.map((r) => (
                <label key={r.id} className="check small" style={{ minHeight: 36 }}>
                  <input type="checkbox" checked={!off[r.id]} onChange={(e) => setOff({ ...off, [r.id]: !e.target.checked })} />
                  <span>{r.label}: {r.text}</span>
                </label>
              ))}
            </fieldset>
          )}
          <div className="row g8">
            <button type="button" className="btn btn-outline" onClick={() => setOpen(false)}>Cancel</button>
            <button type="button" className="btn btn-ink" disabled={!ticked.length} onClick={fill} data-testid="fill-all-go">Fill my resume</button>
          </div>
        </Dialog>
      )}
    </>
  );
}
