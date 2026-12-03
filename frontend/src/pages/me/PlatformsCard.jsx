// Integrations, the "Job platforms" card (Naukri, Foundit, Hirist, IIMjobs, Instahyre), the safe way. Off: the consent
// text, the platforms to tick and Turn on. On: the ticked platforms; "Make an apply kit" from a pasted job (the job text,
// and its link only as a reference: Nm7 never opens it or visits the site); the kit (resume PDF, cover note, answers,
// each with Copy) with "I applied"; the tracker cards from these platforms (one tap, or the platforms' "application
// submitted" mails to the Nm7 application address); and Turn off. The Chrome helper does nothing on these sites.
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../components/ui';
import { IcLink } from '../../components/icons';
import { API_BASE, http } from '../../services/http';
import { Chip, MeCard } from './kit';

const API = '/api/me/integrations/platforms';
export const PLATFORM_NAMES = { naukri: 'Naukri', foundit: 'Foundit', hirist: 'Hirist', iimjobs: 'IIMjobs', instahyre: 'Instahyre' };
const BLANK = { link: '', platform: '', title: '', company: '', description: '' };

async function copyText(value) {
  try { await navigator.clipboard.writeText(value); return true; } catch { return false; }
}

function CopyBtn({ value, label, toast }) {
  return (
    <button type="button" className="btn btn-outline btn-sm" onClick={async () => toast((await copyText(value)) ? `Copied: ${label}` : 'Couldn’t copy. Press and hold the text to copy it.')} aria-label={`Copy ${label}`} data-testid="plat-copy">Copy</button>
  );
}

async function downloadPdf(id) {
  const r = await fetch(`${API_BASE}${API}/kit/${id}/resume.pdf`, { credentials: 'include' });
  if (!r.ok) throw new Error('The resume couldn’t be made right now. Try again in a minute.');
  const name = (/filename="([^"]+)"/.exec(r.headers.get('content-disposition') || '') || [])[1] || 'Resume.pdf';
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement('a');
  a.href = url; a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

function Ticks({ platforms, value, onChange }) {
  return (
    <div className="row g12" style={{ flexWrap: 'wrap' }} data-testid="plat-ticks">
      {platforms.map((p) => (
        <label key={p.key} className="row g4 small" style={{ alignItems: 'center' }}>
          <input type="checkbox" checked={value.includes(p.key)} data-testid={`plat-tick-${p.key}`}
            onChange={(e) => onChange(e.target.checked ? [...value, p.key] : value.filter((k) => k !== p.key))} />
          {p.name}
        </label>
      ))}
    </div>
  );
}

/** One kit: the tailored resume (PDF), the cover note and the answers to copy, the job link to open, and "I applied". */
export function KitView({ kit, toast, onApplied, busy }) {
  const v = kit.version || {};
  const cover = (v.coverNote || []).join('\n');
  return (
    <div className="stack g12" style={{ borderTop: '1px solid var(--line)', paddingTop: 12 }} data-testid="plat-kit">
      <span className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <strong className="small">{kit.title} · {kit.company}</strong>
        <Chip tone="info">{kit.platformName}</Chip>
      </span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-outline btn-sm" onClick={() => downloadPdf(kit.id).then(() => toast('Saved to your downloads'), (e) => toast(e.message))} data-testid="plat-kit-pdf">Download resume (PDF)</button>
        {kit.link && <a className="btn btn-outline btn-sm" href={kit.link} target="_blank" rel="noopener noreferrer" data-testid="plat-kit-link">Open the job on {kit.platformName}</a>}
      </div>
      {(v.changes || []).length > 0 && (
        <ul className="stack g4 xs muted" style={{ margin: 0, paddingLeft: 18 }} data-testid="plat-kit-changes">{v.changes.map((c) => <li key={c.kind}>{c.label}</li>)}</ul>
      )}
      {cover && (
        <section className="stack g4" aria-label="Cover note">
          <span className="row g8" style={{ justifyContent: 'space-between', alignItems: 'center' }}><strong className="small">Cover note</strong><CopyBtn value={cover} label="cover note" toast={toast} /></span>
          <p className="small" style={{ margin: 0, whiteSpace: 'pre-wrap' }} data-testid="plat-kit-cover">{cover}</p>
        </section>
      )}
      {(v.answers || []).length > 0 && (
        <section className="stack g8" aria-label="Ready answers">
          <strong className="small">Ready answers</strong>
          <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {v.answers.map((a) => (
              <li key={a.question} className="row g8" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }} data-testid="plat-kit-answer">
                <span className="stack g4"><span className="xs muted">{a.question}</span><span className="small">{a.answer}</span></span>
                <CopyBtn value={a.answer} label={a.question} toast={toast} />
              </li>
            ))}
          </ul>
        </section>
      )}
      <span className="xs muted">Apply on {kit.platformName} yourself. Nm7 does not fill or send anything there.</span>
      {kit.applied ? <Chip tone="ok">In your tracker</Chip> : (
        <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => onApplied(kit)} data-testid="plat-kit-applied">I applied</button>
      )}
    </div>
  );
}

function KitForm({ c, busy, onMake }) {
  const [f, setF] = useState(BLANK);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const options = c.chosen?.length ? c.platforms.filter((p) => c.chosen.includes(p.key)) : c.platforms;
  const ready = f.title.trim().length >= 2 && f.company.trim() && f.description.trim().length >= 40 && (f.link.trim() || f.platform);
  return (
    <form className="stack g8" onSubmit={(e) => { e.preventDefault(); if (ready) onMake(f, () => setF(BLANK)); }} data-testid="plat-kit-form">
      <strong className="small">Make an apply kit</strong>
      <span className="xs muted">Copy the job from the platform and paste it here. Nm7 does not open the link or visit the site.</span>
      <label className="field"><span className="label small">Job link (optional)</span>
        <input className="input" value={f.link} onChange={set('link')} placeholder="https://www.naukri.com/job-listings-..." data-testid="plat-kit-link-in" /></label>
      <label className="field"><span className="label small">Platform</span>
        <select className="input" value={f.platform} onChange={set('platform')} data-testid="plat-kit-platform">
          <option value="">{f.link.trim() ? 'From the link' : 'Choose'}</option>
          {options.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
        </select></label>
      <label className="field"><span className="label small">Job title</span>
        <input className="input" value={f.title} onChange={set('title')} maxLength={120} data-testid="plat-kit-title" /></label>
      <label className="field"><span className="label small">Company</span>
        <input className="input" value={f.company} onChange={set('company')} maxLength={120} data-testid="plat-kit-company" /></label>
      <label className="field"><span className="label small">Job description</span>
        <textarea className="input" rows={5} value={f.description} onChange={set('description')} maxLength={20000} data-testid="plat-kit-desc" /></label>
      <span className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
        <button type="submit" className="btn btn-primary" disabled={busy || !ready} data-testid="plat-kit-make">Make apply kit</button>
        {c.kitLimit != null && <span className="xs muted" data-testid="plat-kits-left">{c.kitsLeft} of {c.kitLimit} kits left today</span>}
      </span>
    </form>
  );
}

function AddApplied({ c, busy, onAdd }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ platform: c.chosen?.[0] || '', company: '', role: '', link: '' });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  if (!open) return <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setOpen(true)} data-testid="plat-add-open">Add an application</button>;
  return (
    <form className="stack g8" onSubmit={(e) => { e.preventDefault(); onAdd(f, () => setOpen(false)); }} data-testid="plat-add-form">
      <label className="field"><span className="label small">Platform</span>
        <select className="input" value={f.platform} onChange={set('platform')} data-testid="plat-add-platform">
          <option value="">Choose</option>
          {c.platforms.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
        </select></label>
      <label className="field"><span className="label small">Company</span><input className="input" value={f.company} onChange={set('company')} maxLength={120} data-testid="plat-add-company" /></label>
      <label className="field"><span className="label small">Role</span><input className="input" value={f.role} onChange={set('role')} maxLength={120} /></label>
      <label className="field"><span className="label small">Job link (optional)</span><input className="input" value={f.link} onChange={set('link')} /></label>
      <span className="row g8"><button type="submit" className="btn btn-primary" disabled={busy || !f.platform || !f.company.trim()} data-testid="plat-add-save">Add to tracker</button>
        <button type="button" className="link-btn small" onClick={() => setOpen(false)}>Cancel</button></span>
    </form>
  );
}

function Tracker({ c }) {
  return (
    <section className="stack g8" aria-label="Your applications from job platforms" data-testid="plat-tracker">
      <strong className="small">Your applications from these platforms</strong>
      {c.applications?.length ? (
        <ul className="stack g4" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
          {c.applications.map((a) => (
            <li key={a.id} className="small" data-testid="plat-app">{a.role ? `${a.role} · ` : ''}{a.company} <span className="xs muted">· {a.platformName}{a.from === 'mail' ? ' · from a mail' : ''}</span></li>
          ))}
        </ul>
      ) : <span className="xs muted" data-testid="plat-tracker-empty">None yet. Tap I applied after you apply.</span>}
      <span className="xs muted" data-testid="plat-mail-hint">
        {c.addressOn
          ? 'Forward the platforms’ “application submitted” mails to your Nm7 address, and they are added here.'
          : 'Turn on your Nm7 application address above to add these from the platforms’ “application submitted” mails.'}
        {' '}All your applications are in <Link to="/me/jobs">My applications</Link>.
      </span>
    </section>
  );
}

/** The card. `onAct(path, opts, toastText)` sends a request that answers with the whole page and redraws it. */
export default function PlatformsCard({ c, busy: pageBusy, onAct }) {
  const toast = useToast();
  const [ticks, setTicks] = useState(c.chosen || []);
  const [agree, setAgree] = useState(false);
  const [sure, setSure] = useState(false);
  const [kit, setKit] = useState(null);
  const [busy, setBusy] = useState(false);
  const on = c.status === 'on';
  const refresh = () => onAct?.('/api/me/integrations');
  const run = async (fn) => {
    setBusy(true);
    try { await fn(); } catch (e) { toast(e.message || 'That did not work. Please try again.'); } finally { setBusy(false); }
  };
  const make = (f, done) => run(async () => {
    const d = await http(`${API}/kit`, { method: 'POST', body: f });
    setKit(d.kit); done();
    toast(d.aiNote || 'Your apply kit is ready');
    refresh();
  });
  const open = (id) => run(async () => setKit(await http(`${API}/kit/${id}`)));
  const applied = (k) => run(async () => {
    await http(`${API}/applied`, { method: 'POST', body: { kitId: k.id } });
    setKit({ ...k, applied: true }); toast('Added to your tracker'); refresh();
  });
  const add = (f, done) => run(async () => {
    await http(`${API}/applied`, { method: 'POST', body: f });
    done(); toast('Added to your tracker'); refresh();
  });
  const b = busy || pageBusy;
  return (
    <MeCard icon={<IcLink />} title={c.title} sub={c.line} testid="int-card-platforms" data-status={c.status}
      actions={<Chip tone={on ? 'ok' : 'neutral'} testid="plat-state">{on ? 'On' : 'Off'}</Chip>}>
      <div className="stack g12">
        <span className="xs muted" data-testid="plat-helper-note">{c.helperNote || 'The Chrome helper does nothing on these sites. It never fills forms there.'} Nm7 never asks for your password on these sites and never signs in or applies for you.</span>
        {!on ? (
          <div className="stack g8">
            <span className="small">Which job platforms do you use?</span>
            <Ticks platforms={c.platforms || []} value={ticks} onChange={setTicks} />
            <label className="row g8" style={{ alignItems: 'flex-start' }}>
              <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid="plat-agree" />
              <span className="xs">{c.consent?.text}</span>
            </label>
            <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={b || !agree}
              onClick={() => onAct(API, { method: 'PUT', body: { platforms: ticks, consent: true } }, 'Job platforms are on')} data-testid="plat-on">Turn on</button>
          </div>
        ) : (
          <>
            <div className="stack g8">
              <span className="small">Your platforms</span>
              <Ticks platforms={c.platforms || []} value={ticks} onChange={setTicks} />
              <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} disabled={b}
                onClick={() => onAct(API, { method: 'PUT', body: { platforms: ticks } }, 'Saved')} data-testid="plat-save">Save</button>
            </div>
            <KitForm c={c} busy={b} onMake={make} />
            {kit && <KitView kit={kit} toast={toast} busy={b} onApplied={applied} />}
            {c.kits?.length > 0 && (
              <section className="stack g4" aria-label="Your recent kits" data-testid="plat-kits">
                <strong className="small">Your recent kits</strong>
                <ul className="stack g4" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                  {c.kits.map((k) => (
                    <li key={k.id} className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }} data-testid="plat-kit-row">
                      <span className="small" style={{ flex: 1 }}>{k.title} · {k.company} <span className="xs muted">· {k.platformName}{k.applied ? ' · applied' : ''}</span></span>
                      <button type="button" className="link-btn small" onClick={() => open(k.id)} data-testid="plat-kit-open">Open</button>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            <Tracker c={c} />
            <AddApplied c={c} busy={b} onAdd={add} />
            <span className="xs muted">Pasted jobs and kits are kept {c.keepDays || 90} days.</span>
            {sure ? (
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="small">Your ticks, pasted jobs and kits are deleted now. Tracker cards stay.</span>
                <button type="button" className="btn btn-outline" disabled={b} onClick={() => { setSure(false); setKit(null); onAct(API, { method: 'DELETE' }, 'Job platforms are off'); }} data-testid="plat-off-yes">Yes, turn off</button>
                <button type="button" className="link-btn small" onClick={() => setSure(false)}>Keep it on</button>
              </div>
            ) : <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setSure(true)} data-testid="plat-off">Turn off</button>}
          </>
        )}
      </div>
    </MeCard>
  );
}
