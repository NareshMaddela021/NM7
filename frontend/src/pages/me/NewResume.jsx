// My resumes -> "New resume": "How do you want to start?" (the builder's start cards), then a short name, then the
// builder. The new resume becomes "Editing now"; the others stay as they are. Imports (LinkedIn, an old resume,
// photos) run in the builder, which makes the new resume with this name once the details are read.
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Dialog } from '../../components/ui';
import { IcArrowLeft } from '../../components/icons';
import { useLang } from '../../lib/i18n';
import { addResume, blankResume, openInBuilder, uniqueName } from '../../lib/customerStore';
import { useJobProfile } from '../../lib/profileStore';
import { profileCompleteness, profileHasData, profileToResume } from '../../lib/jobProfile';
import { migrateLinks } from '../builder/schema';
import StartCards, { ME_READY_PATH, startOptions } from '../builder/StartCards';

const IMPORTS = new Set(['linkedin', 'resume', 'photos']);

/** The new resume's data and its name when left empty (imports: the builder makes the resume). */
export function newResumeFor(kind, { account, profile, source } = {}) {
  if (kind === 'profile') return { data: migrateLinks(profileToResume(profile, blankResume())), name: `${profile.personal?.headline?.trim() || 'Resume'} · from Job Profile` };
  if (kind === 'copy') return { data: source.data, name: `${source.name} (copy)` };
  if (kind === 'scratch') return { data: blankResume(account), name: 'New resume' }; // truly empty: only the account's name, email and phone
  return null;
}

export default function NewResume({ me, onClose }) {
  const [t] = useLang();
  const nav = useNavigate();
  const jp = useJobProfile();
  const profile = jp.available && profileHasData(jp.data) ? jp.data : null;
  const profilePct = profile ? profileCompleteness(profile).pct : null;
  const [kind, setKind] = useState(null); // the picked start
  const [source, setSource] = useState(null); // "Copy one of my resumes": which one
  const [name, setName] = useState('');
  const step = !kind ? 'pick' : kind === 'copy' && !source ? 'source' : 'name';
  const back = () => { if (step === 'name' && kind === 'copy') setSource(null); else { setKind(null); setSource(null); } };

  const create = (e) => {
    e.preventDefault();
    const typed = name.trim();
    if (IMPORTS.has(kind)) { nav(`/me/builder?start=${kind}`, { state: { newName: typed ? uniqueName(typed, me.resumes) : null } }); return; }
    const made = newResumeFor(kind, { account: me.account, profile, source });
    const id = addResume(uniqueName(typed || made.name, me.resumes), made.data);
    openInBuilder(id);
    nav('/me/builder', { state: { open: 'build' } });
  };
  const title = step === 'pick' ? 'How do you want to start?' : step === 'source' ? 'Which resume do you want to copy?' : 'Name your new resume';

  return (
    <Dialog title={title} onClose={onClose} wide panelStyle={{ maxWidth: 1000 }} overlayStyle={{ zIndex: 70 }}>
      <div className="nr-sheet stack g16" data-testid="new-resume">
        <div className="row between g8 nr-top">
          {step === 'pick'
            ? <button type="button" className="btn btn-ghost nr-back" onClick={onClose}><IcArrowLeft size={16} />Back</button>
            : <button type="button" className="btn btn-ghost nr-back" onClick={back}><IcArrowLeft size={16} />Back</button>}
          <strong className="nr-title">{title}</strong>
        </div>
        {step === 'pick' && <StartCards t={t} opts={startOptions({ profilePct, canCopy: me.resumes.length > 0 })} onPick={(k) => { if (k === 'ready') { nav(ME_READY_PATH); return; } setKind(k); setName(''); }} profilePct={profilePct} customer className="nr-grid" />}
        {step === 'source' && (
          <ul className="nr-list" aria-label="Your resumes">
            {me.resumes.map((r) => <li key={r.id}><button type="button" className="nr-pick" onClick={() => setSource(r)}><strong>{r.name}</strong>{r.active && <span className="xs muted">Editing now</span>}</button></li>)}
          </ul>
        )}
        {step === 'name' && (
          <form className="stack g12 nr-name" onSubmit={create}>
            <label htmlFor="nr-name" className="label">Resume name</label>
            <input id="nr-name" className="input" autoFocus maxLength={40} placeholder="For example: Data analyst" value={name} onChange={(e) => setName(e.target.value)} />
            <span className="xs muted">A short name helps when you keep one resume per kind of job. You can rename it later.</span>
            <button type="submit" className="btn btn-signal btn-lg" data-testid="new-resume-go">{IMPORTS.has(kind) ? 'Continue' : 'Create and open'}</button>
          </form>
        )}
      </div>
    </Dialog>
  );
}
