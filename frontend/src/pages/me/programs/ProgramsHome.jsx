// Learning > Programs (/me/role-programs): one card per role program, each with its one-line role, how many courses
// and lessons, my overall progress once started, how many of its courses I already finished ("You own a of N
// courses": a course finished anywhere counts in every program) and the typical fresher pay. A card opens the
// program's page (ProgramPage.jsx). Full width; one column on a phone. Data: lib/rolePrograms.js.
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { Spinner } from '../../../components/ui';
import { programPath, useRolePrograms } from '../../../lib/rolePrograms';
import '../../../styles/me-kit.css';
import '../../../styles/role-programs.css';

export function ProgramCard({ p }) {
  return (
    <Link to={programPath(p.id)} className="mcard mcard-flat rp-card" aria-label={`${p.name} program`} data-testid={`rp-card-${p.id}`}>
      <div className="row g8 between wrap">
        <h2 className="mcard-title">{p.name}</h2>
        {p.owned && <span className="mchip mchip-ok" data-testid="rp-card-owned">You own this program</span>}
      </div>
      <p className="mcard-sub">{p.line}</p>
      <div className="rp-card-facts">
        <span><b>{p.courses}</b> courses</span>
        <span><b>{p.lessons}</b> lessons</span>
        <span>Typical fresher pay <b>{p.pay}</b></span>
      </div>
      {p.started && (
        <div className="mbar-wrap" data-testid="rp-card-progress">
          <div className="mbar-row"><span className="mbar-label">{p.percent}% of the program done</span><span className="mbar-val">{p.lessonsDone} of {p.lessonsTotal} lessons</span></div>
          <span className="mbar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={p.percent} aria-label={`${p.name} progress`}><span style={{ width: `${p.percent}%` }} /></span>
        </div>
      )}
      <span className="rp-own" data-testid="rp-card-own">You own {p.finished} of {p.courses} courses</span>
    </Link>
  );
}

export default function ProgramsHome() {
  const { loading, error, data, reload } = useRolePrograms();
  return (
    <div className="stack g20" data-testid="rp-home">
      <MeHead title="Programs" sub="Every course a role needs, in the right order, with one progress bar and a role certificate at the end." purpose />
      {loading && <div className="row g8 muted small" role="status"><Spinner /> Loading the programs…</div>}
      {error && <div className="mcard mcard-flat stack g8" role="alert"><strong>Couldn’t load the programs</strong><span className="small muted">{error}</span><button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={reload}>Try again</button></div>}
      {data && (data.programs.length
        ? <div className="rp-cards">{data.programs.map((p) => <ProgramCard key={p.id} p={p} />)}</div>
        : <p className="muted small">No programs yet.</p>)}
    </div>
  );
}
