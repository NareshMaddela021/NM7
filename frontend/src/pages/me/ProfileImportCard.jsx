// Integrations, step E2 (I10): the Profile import card on /me/integrations. Three ways in: the LinkedIn profile PDF the
// person saved themselves, a file they downloaded from Naukri, or their GitHub username (public profile only). Files
// are read on the device by the resume import's readers; only the fields go to Nm7. Then a preview of every change,
// each with its own tick, and nothing is written until "Add the ticked changes". No passwords, no sign-in anywhere.
import { useState } from 'react';
import { IcUser } from '../../components/icons';
import { http } from '../../services/http';
import { changeText, importFields, tickedAtFirst } from '../../lib/profileImport';
import { Chip, MeCard } from './kit';

const API = '/api/me/integrations/import';

/** One change in the preview: its tick, what it does now and what it would be. */
function Change({ c, on, onTick }) {
  return (
    <li className="stack g4" style={{ borderTop: '1px solid var(--line)', paddingTop: 8 }} data-testid="pi-change" data-key={c.key}>
      <label className="row g8" style={{ alignItems: 'flex-start' }}>
        <input type="checkbox" checked={on} onChange={(e) => onTick(c.key, e.target.checked)} data-testid={`pi-tick-${c.key}`} />
        <span className="stack g4" style={{ minWidth: 0 }}>
          <strong className="small">{c.label}</strong>
          <span className="small" style={{ overflowWrap: 'anywhere' }}>{changeText(c)}</span>
          {c.kind === 'set' && c.replaces && <span className="xs muted" style={{ overflowWrap: 'anywhere' }} data-testid="pi-now">Now: {c.current}</span>}
        </span>
      </label>
    </li>
  );
}

/** The card as drawn (no fetching), so it can be tested on its own. */
export function ProfileImportView({ c, agree, setAgree, busy, error, preview, ticked, done, onFile, onGithub, onTick, onApply, onDiscard }) {
  const [user, setUser] = useState('');
  const needsTick = !c.hasConsent && !agree;
  return (
    <MeCard icon={<IcUser />} title={c.title} sub={c.line} testid="int-card-profile_import" data-status={c.status}
      actions={<Chip tone="ok" testid="pi-state">Ready</Chip>}>
      <div className="stack g12">
        {!c.hasConsent && (
          <label className="row g8" style={{ alignItems: 'flex-start' }}>
            <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid="pi-agree" />
            <span className="xs">{c.consent?.text}</span>
          </label>
        )}
        {preview ? (
          <div className="stack g8" data-testid="pi-preview">
            {preview.changes.length === 0 ? (
              <p className="small" style={{ margin: 0 }} data-testid="pi-nothing">Your resume already has everything in {preview.sourceText}.</p>
            ) : (
              <>
                <p className="small" style={{ margin: 0 }}>From {preview.sourceText}, into {preview.resume?.title || 'your resume'}. Tick what you want. Nothing changes until you confirm.</p>
                <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                  {preview.changes.map((x) => <Change key={x.key} c={x} on={ticked.includes(x.key)} onTick={onTick} />)}
                </ul>
                <div className="row g8" style={{ flexWrap: 'wrap' }}>
                  <button type="button" className="btn btn-primary" disabled={busy || ticked.length === 0} onClick={onApply} data-testid="pi-apply">Add the ticked changes</button>
                  <button type="button" className="btn btn-outline" disabled={busy} onClick={onDiscard} data-testid="pi-discard">Cancel</button>
                </div>
              </>
            )}
            {preview.changes.length === 0 && <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={onDiscard}>Import something else</button>}
          </div>
        ) : (
          <div className="stack g12">
            <div className="row g8" style={{ flexWrap: 'wrap' }}>
              <label className={`btn btn-outline ${busy || needsTick ? 'disabled' : ''}`} aria-disabled={busy || needsTick} data-testid="pi-linkedin">
                LinkedIn PDF
                <input type="file" accept="application/pdf,.pdf" className="sr-only" disabled={busy || needsTick} onChange={(e) => { onFile('linkedin_pdf', e.target.files?.[0]); e.target.value = ''; }} data-testid="pi-linkedin-input" />
              </label>
              <label className={`btn btn-outline ${busy || needsTick ? 'disabled' : ''}`} aria-disabled={busy || needsTick} data-testid="pi-naukri">
                Naukri file
                <input type="file" accept=".pdf,.doc,.docx,.txt,.rtf,.html,.htm,application/pdf" className="sr-only" disabled={busy || needsTick} onChange={(e) => { onFile('naukri', e.target.files?.[0]); e.target.value = ''; }} data-testid="pi-naukri-input" />
              </label>
            </div>
            <span className="xs muted">LinkedIn: on your profile, More, then Save to PDF. Naukri: download your profile from your Naukri account. Nm7 never asks for your password.</span>
            <form className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }} onSubmit={(e) => { e.preventDefault(); if (user.trim()) onGithub(user.trim()); }}>
              <label className="stack g4" style={{ flex: '1 1 180px', minWidth: 0 }}>
                <span className="small">GitHub username</span>
                <input className="input" value={user} maxLength={120} onChange={(e) => setUser(e.target.value)} placeholder="ravi-kumar" autoComplete="off" data-testid="pi-github-user" />
              </label>
              <button type="submit" className="btn btn-outline" disabled={busy || needsTick || !user.trim()} data-testid="pi-github">Read GitHub</button>
            </form>
            <span className="xs muted">Only your public profile and public repositories. Your top repositories become projects, their languages become skills.</span>
          </div>
        )}
        {busy && <span className="small muted" aria-live="polite" data-testid="pi-busy">Reading...</span>}
        {error && <span className="small" role="alert" style={{ color: 'var(--danger)' }} data-testid="pi-error">{error}</span>}
        {done && <span className="small" aria-live="polite" data-testid="pi-done">{done}</span>}
      </div>
    </MeCard>
  );
}

export default function ProfileImportCard({ c }) {
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [done, setDone] = useState('');
  const [preview, setPreview] = useState(null);
  const [ticked, setTicked] = useState([]);
  const [consented, setConsented] = useState(!!c.hasConsent);
  const run = async (fn) => {
    setBusy(true); setError(''); setDone('');
    try { await fn(); } catch (e) { setError(e?.message || 'That did not work. Please try again.'); } finally { setBusy(false); }
  };
  const show = (p) => { setPreview(p); setTicked(tickedAtFirst(p.changes)); setConsented(true); };
  const onFile = (source, file) => file && run(async () => {
    const R = source === 'linkedin_pdf'
      ? await (await import('../../lib/import')).importResume(file, 'linkedin')
      : await (await import('../../lib/import/naukri')).readNaukri(file);
    show(await http(`${API}/preview`, { method: 'POST', body: { source, fields: importFields(R.data), consent: agree } }));
  });
  const onGithub = (username) => run(async () => show(await http(`${API}/github`, { method: 'POST', body: { username, consent: agree } })));
  const onTick = (key, on) => setTicked((t) => (on ? [...new Set([...t, key])] : t.filter((k) => k !== key)));
  const onApply = () => run(async () => {
    const r = await http(`${API}/${preview.id}/apply`, { method: 'POST', body: { accept: ticked } });
    setPreview(null);
    setDone(`Added to your resume: ${r.applied.length} change${r.applied.length === 1 ? '' : 's'}. Open the builder to check it.`);
  });
  const onDiscard = () => run(async () => { if (preview?.id) await http(`${API}/${preview.id}`, { method: 'DELETE' }); setPreview(null); });
  return (
    <ProfileImportView c={{ ...c, hasConsent: consented }} agree={agree} setAgree={setAgree} busy={busy} error={error} preview={preview} ticked={ticked} done={done}
      onFile={onFile} onGithub={onGithub} onTick={onTick} onApply={onApply} onDiscard={onDiscard} />
  );
}
