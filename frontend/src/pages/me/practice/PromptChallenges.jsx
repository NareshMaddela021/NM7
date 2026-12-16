// nm7 Practice, Prompt challenges: the roles (/me/practice/prompt-challenges: 15 job roles, the live ones with my
// progress, the others Coming later) and one role's challenges (/me/practice/prompt-challenges/:role: Easy 20,
// Medium 20, Hard 10, each with my best score). The challenge page is PromptChallenge.jsx. Free: no AI is called.
// PR D1: the roles are the Real-work challenges tab of Practice > Prompts (/me/practice/prompts?tab=challenges, the
// old address opens it); a role's page and its challenges keep their addresses.
import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, LIVE_ROLES, POINTS, ROLES, challengePath, loadRole, roleById, roleProgress, rolePath, useResults, useRole } from '../../../lib/promptChallenges';
import { PROMPT_CHALLENGES_PATH } from '../../../lib/promptChallenges/links';
import '../../../styles/prompt-challenges.css';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };
export const SUB = `Write prompts for real work tasks, see the exact token count, and check them against a checklist. Reach 90 on a challenge for +${POINTS} points. Free, no AI is used.`;

function useLiveFiles() {
  const [files, setFiles] = useState({});
  useEffect(() => {
    let on = true;
    Promise.all(LIVE_ROLES.map((r) => loadRole(r.id).then((f) => [r.id, f], () => [r.id, null])))
      .then((xs) => on && setFiles(Object.fromEntries(xs)));
    return () => { on = false; };
  }, []);
  return files;
}

export default function PromptChallenges() {
  return (
    <div className="stack g20" data-testid="pc-home">
      <MeHead title="Prompt challenges" sub={SUB} />
      <ChallengeRoles />
    </div>
  );
}

/** The roles to pick from, with my progress (the Real-work challenges tab of Prompts). */
export function ChallengeRoles() {
  const files = useLiveFiles();
  const { results } = useResults();
  return (
      <section className="stack g12" aria-labelledby="pc-roles-h" data-testid="pc-roles">
        <h2 className="mcard-title" id="pc-roles-h">Pick a role</h2>
        <ul className="pc-roles">
          {ROLES.map((r) => {
            const live = r.status === 'live';
            const f = files[r.id];
            const p = f ? roleProgress(f, results) : null;
            return (
              <li key={r.id}>
                {live ? (
                  <Link className="px-card pc-role" to={rolePath(r.id)} data-testid={`pc-role-${r.id}`}>
                    <strong className="px-card-title">{r.title}</strong>
                    {f?.line && <span className="small muted">{f.line}</span>}
                    <span className="xs muted" data-testid={`pc-progress-${r.id}`}>{p ? `${p.passed} of ${p.total} at 90 or more` : '50 challenges: 20 Easy, 20 Medium, 10 Hard'}</span>
                    <span className="lp-go row g4" style={{ fontWeight: 600 }}>Start <IcArrowRight size={16} /></span>
                  </Link>
                ) : (
                  <div className="px-card pc-role" data-testid={`pc-role-${r.id}`} data-later>
                    <span className="row g8"><span className="px-tag px-tag-soon">Coming later</span></span>
                    <strong className="px-card-title">{r.title}</strong>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      </section>
  );
}

export function PromptRole() {
  const { role } = useParams();
  const [params, setParams] = useSearchParams();
  const info = roleById(role);
  const { file, error } = useRole(role);
  const { results } = useResults();
  const level = LEVELS.includes(params.get('level')) ? params.get('level') : 'all';
  const back = <Link className="px-back" to={PROMPT_CHALLENGES_PATH} data-testid="pc-back"><IcArrowLeft size={16} />All roles</Link>;
  if (file === undefined && !error) return <div className="stack g12">{back}<p className="muted" role="status">Loading the challenges...</p></div>;
  if (!file) {
    return (
      <div className="stack g12">
        {back}
        <p className="mcard mcard-tight" role="alert">{error || (info ? `${info.title} challenges are coming later.` : 'This role isn\'t here.')}</p>
      </div>
    );
  }
  const shown = file.challenges.filter((c) => level === 'all' || c.level === level);
  const p = roleProgress(file, results);
  return (
    <div className="stack g20" data-testid="pc-rolepage">
      {back}
      <MeHead title={`${file.title}: prompt challenges`} sub={file.line} />
      <div className="row g12 wrap between">
        <div className="pc-levels" role="group" aria-label="Level">
          {['all', ...LEVELS].map((l) => (
            <button key={l} type="button" className="btn btn-outline btn-sm" aria-pressed={level === l} onClick={() => setParams(l === 'all' ? {} : { level: l }, { replace: true })} data-testid={`pc-level-${l}`}>{l === 'all' ? 'All' : LEVEL_NAME[l]}</button>
          ))}
        </div>
        <span className="small muted" data-testid="pc-role-progress">{p.passed} of {p.total} at 90 or more</span>
      </div>
      <ul className="pc-list" data-testid="pc-list">
        {shown.map((c) => {
          const r = results[c.id];
          return (
            <li key={c.id} className="pc-row" data-passed={r?.reached90 || undefined} data-testid={`pc-row-${c.id}`}>
              {r?.reached90 ? <IcCheckCircle size={18} label="Reached 90" /> : <IcEdit size={18} />}
              <span className="pc-row-t">{c.title}</span>
              <span className={`mchip ${CHIP[c.level]}`}>{LEVEL_NAME[c.level]}</span>
              {r ? <span className="small pc-row-best" data-testid={`pc-best-${c.id}`}>Best {r.best}</span> : <span />}
              <Link className={`btn btn-sm ${r?.reached90 ? 'btn-outline' : 'btn-ink'}`} to={challengePath(file.role, c.id)} data-testid={`pc-open-${c.id}`}>{r ? 'Improve' : 'Start'}<IcArrowRight size={14} /></Link>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
