// Learning paths 2.0: one role's roadmap (/me/learn/<role>). Steps with tick boxes that autosave to the account,
// a level (Fresher / Experienced 0-3 / 3+) that changes what counts, milestones, practice quizzes and hands-on tasks
// (StepQuiz.jsx), tips and free
// resources. Score: a step's % = ticked / its topics; overall = all ticked / all topics for the level. Step 7 counts
// only the cloud picked; a project ticks only with both a GitHub link and a live demo link.
import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { IcArrowLeft, IcBell, IcCheck, IcExternal, IcPlay, IcStar } from '../../../components/icons';
import { BADGES, ROADMAPS, isReady, roadState, roleById, stepState, stepTopics } from '../../../lib/learnPaths';
import { blankProgress, useRoadmap, useRoadmaps } from '../../../lib/roadmapStore';
import { MeHead } from '../MeLayout';
import Ring from './Ring';
import StepPractice from './StepQuiz';
import { CourseTasks } from '../courses/LessonLinks'; // nm7 Courses K3 and D3: an SQL or DSA step's course tasks (on nm7, done from lesson progress)
import { quizState } from '../../../lib/stepQuiz';
import '../../../styles/learn2.css';

const toggle = (list, x, on) => (on ? [...new Set([...(list || []), x])] : (list || []).filter((y) => y !== x));
const looksLikeLink = (v) => /^(https?:\/\/)?[^\s/]+\.[^\s]+$/i.test(v.trim());

function ComingSoon({ slug }) {
  const role = roleById(slug);
  const rm = useRoadmaps();
  const on = rm.notify.includes(slug);
  return (
    <div className="stack g16" data-testid="lp-soon">
      <MeHead title={role?.name || 'Learning path'} sub="Roadmap coming soon" />
      {role && <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} aria-pressed={on} onClick={() => rm.setNotify(slug, !on)}>{on ? <><IcCheck size={16} />We'll tell you</> : <><IcBell size={16} />Notify me</>}</button>}
      <Link to="/me/learn" className="lp-back"><IcArrowLeft size={16} /> All learning paths</Link>
    </div>
  );
}

function Resource({ r }) {
  const body = (
    <>
      <span className="lp-res-ic" aria-hidden="true">{r.kind === 'youtube' ? <IcPlay size={16} /> : r.kind === 'nm7' ? <IcStar size={16} /> : <IcExternal size={16} />}</span>
      <span className="stack g4" style={{ minWidth: 0 }}>
        <strong className="small">{r.title}</strong>
        <span className="xs muted">{r.kind === 'youtube' ? `YouTube · ${r.channel}` : r.note || (r.kind === 'nm7' ? 'On Nm7' : new URL(r.url).hostname.replace(/^www\./, ''))}</span>
      </span>
      {r.lang && <span className="lp-tag">{r.lang}</span>}
    </>
  );
  return r.kind === 'nm7'
    ? <Link className="lp-res" to={r.url}>{body}</Link>
    : <a className="lp-res" href={r.url} target="_blank" rel="noopener noreferrer">{body}<span className="sr-only"> (opens in a new tab)</span></a>;
}

export function Project({ p, links, onSave, demoLabel }) {
  const [gh, setGh] = useState(links?.github || '');
  const [demo, setDemo] = useState(links?.demo || '');
  const done = !!(links?.github && links?.demo);
  const bad = (v) => v.trim() && !looksLikeLink(v);
  const commit = () => { if (!bad(gh) && !bad(demo)) onSave({ github: gh.trim(), demo: demo.trim() }); };
  return (
    <div className={`lp-project${done ? ' done' : ''}`} data-testid={`lp-project-${p.id}`}>
      <div className="row g8" style={{ alignItems: 'center' }}>
        <span className="lp-dot sm" aria-hidden="true">{done ? <IcCheck size={12} /> : null}</span>
        <strong>{p.title}</strong>
      </div>
      <span className="small">{p.brief}</span>
      <div className="lp-two">
        <label className="field"><span className="label">GitHub link</span><input className="input" value={gh} onChange={(e) => setGh(e.target.value)} onBlur={commit} placeholder="github.com/you/project" aria-invalid={bad(gh) || undefined} /></label>
        <label className="field"><span className="label">{demoLabel || 'Live demo link'}</span><input className="input" value={demo} onChange={(e) => setDemo(e.target.value)} onBlur={commit} placeholder="your-app.example.com" aria-invalid={bad(demo) || undefined} /></label>
      </div>
      {(bad(gh) || bad(demo)) && <span className="error">Add a full link, for example github.com/you/project</span>}
      {(p.weak || p.strong) && (
        <div className="lp-lines">
          {p.weak && <span className="xs"><strong>Weak resume line:</strong> {p.weak}</span>}
          {p.strong && <span className="xs"><strong>Strong resume line:</strong> {p.strong}</span>}
        </div>
      )}
    </div>
  );
}

function Step({ road, step, st, prog, save, recordQuiz, taskAction, open, onToggle }) {
  const complete = st.done === st.total;
  const tick = (id, on) => save({ done: toggle(prog.done, id, on) });
  const topics = stepTopics(step, prog.cloud);
  return (
    <li className={`lp-step${complete ? ' done' : ''}`} id={`step-${step.id}`} data-testid={`lp-step-${step.n}`}>
      <button type="button" className="lp-step-head" aria-expanded={open} onClick={onToggle}>
        <span className="lp-dot" aria-hidden="true">{complete ? <IcCheck size={14} /> : step.n}</span>
        <span className="stack g4" style={{ flex: 1, minWidth: 0 }}>
          <strong className="lp-step-title">{step.title}{st.quick && <span className="lp-tag" style={{ marginLeft: 8 }}>Quick check</span>}{quizState(prog, step.id).passed && <span className="lp-tag lp-tag-pass" style={{ marginLeft: 8 }} data-testid={`lp-passed-${step.id}`}>Passed</span>}</strong>
          <span className="xs muted">{st.total} topics · {step.time}{st.known ? ' · marked as known' : ''}</span>
          <span className="lp-bar" aria-hidden="true"><span style={{ width: `${st.pct}%` }} /></span>
        </span>
        <span className="lp-step-pct">{st.pct}%</span>
      </button>
      {open && (
        <div className="lp-step-body stack g16">
          {st.quick && !st.known && <span className="small muted">You already code: skim these and tick what you know, or mark the whole step as known.</span>}
          {st.known ? (
            <div className="lp-known row g8">
              <span className="small">{st.auto ? 'Marked as known for Experienced 3+ yrs.' : 'You marked this step as known.'}</span>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => (st.auto ? save({ unknown: toggle(prog.unknown, step.id, true) }) : save({ known: toggle(prog.known, step.id, false) }))}>{st.auto ? 'I want to learn it' : 'Undo'}</button>
            </div>
          ) : (
            <>
              {step.note && <span className="small muted">{step.note}</span>}
              {step.clouds && (
                <div className="row g8" role="radiogroup" aria-label="Pick one cloud">
                  {Object.entries(step.clouds).map(([k, c]) => <button key={k} type="button" role="radio" className="chip" aria-checked={(prog.cloud || 'aws') === k} aria-pressed={(prog.cloud || 'aws') === k} onClick={() => save({ cloud: k })}>{c.label}</button>)}
                </div>
              )}
              {step.projects ? step.projects.map((p) => <Project key={p.id} p={p} demoLabel={step.demoLabel} links={prog.projects?.[p.id]} onSave={(l) => save({ projects: { ...(prog.projects || {}), [p.id]: l } })} />) : (
                (step.clouds ? [{ label: step.clouds[prog.cloud || 'aws'].label, topics }] : step.groups).map((g) => (
                  <fieldset key={g.label} className="lp-group">
                    <legend>{g.label}</legend>
                    {g.topics.map((t) => (
                      <label key={t.id} className="lp-topic" data-on={(prog.done || []).includes(t.id) || undefined}>
                        <input type="checkbox" checked={(prog.done || []).includes(t.id)} onChange={(e) => tick(t.id, e.target.checked)} data-testid={`lp-topic-${t.id}`} />
                        <span>{t.title}</span>
                      </label>
                    ))}
                  </fieldset>
                ))
              )}
              {!step.projects && <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => save({ known: toggle(prog.known, step.id, true) })} data-testid={`lp-know-${step.n}`}>I already know this step</button>}
            </>
          )}
          {step.milestone && <div className="lp-milestone" role="note"><strong>Milestone: jobs you can try now</strong><span className="small">{step.milestone}</span></div>}
          {step.framework && (
            <div className="stack g8"><strong className="small">Answer every design question in this order</strong>
              <ol className="lp-frame">{step.framework.split('->').map((x) => <li key={x}>{x.trim()}</li>)}</ol>
            </div>
          )}
          <StepPractice slug={road.id} step={step} prog={prog} recordQuiz={recordQuiz} taskAction={taskAction} />
          <CourseTasks step={step} />
          <details className="lp-tips">
            <summary>Pro tips, things to avoid, advanced edge</summary>
            <div className="lp-tip-cols">
              <div><strong className="small">Pro tips</strong><ul>{step.tips.pro.map((x) => <li key={x} className="small">{x}</li>)}</ul></div>
              <div><strong className="small">Things to avoid</strong><ul>{step.tips.avoid.map((x) => <li key={x} className="small">{x}</li>)}</ul></div>
              <div><strong className="small">Advanced edge</strong><ul>{step.tips.edge.map((x) => <li key={x} className="small">{x}</li>)}</ul></div>
            </div>
          </details>
          {step.resources.length > 0 && (
            <details className="lp-resources" open>
              <summary>{step.resources.every((r) => r.kind === 'nm7') ? 'Practise on Nm7' : 'Free resources and YouTube channels'}</summary>
              <div className="lp-res-grid">{step.resources.map((r) => <Resource key={r.url + r.title} r={r} />)}</div>
            </details>
          )}
        </div>
      )}
    </li>
  );
}

export default function Roadmap() {
  const { slug } = useParams();
  const role = roleById(slug);
  const road = isReady(role) ? ROADMAPS[slug] : null;
  if (!road) return <ComingSoon slug={slug} />;
  return <RoadmapPage road={road} />;
}

function RoadmapPage({ road }) {
  const toast = useToast();
  const { prog: loaded, save, saving, error, recordQuiz, taskAction } = useRoadmap(road.id);
  const prog = loaded || blankProgress(road.id);
  const level = prog.level || 'fresher';
  const state = useMemo(() => roadState(road, prog), [road, prog]);
  const steps = useMemo(() => road.steps.map((s) => ({ s, st: stepState(road, s, prog) })), [road, prog]);
  const [open, setOpen] = useState(null);
  useEffect(() => { if (loaded && open === null) setOpen(state.next?.stepId || road.steps[0].id); }, [loaded]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (error) toast(error); }, [error]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = (id) => { setOpen(id); requestAnimationFrame(() => document.getElementById(`step-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })); };
  const lv = road.levels.find((l) => l.id === level);
  return (
    <div className="stack g20 lp-road" data-testid="lp-roadmap">
      <Link to="/me/learn" className="lp-back"><IcArrowLeft size={16} /> All learning paths</Link>
      <section className="mcard lp-hero">
        <div className="stack g8" style={{ flex: 1, minWidth: 0 }}>
          <h1 className="display lp-hero-title">{road.title}</h1>
          <p className="small" style={{ margin: 0 }}>{road.line}</p>
          <p className="lp-motto">{road.motto}</p>
          <div className="lp-pills">
            <span className="lp-pill">{state.done} of {state.total} topics done</span>
            <span className="lp-pill">{state.stepsDone} of {road.steps.length} steps complete</span>
            <span className="lp-pill">Free resources only</span>
          </div>
        </div>
        <Ring pct={state.pct} size={112} stroke={10} label={`${state.pct}% done, ${state.done} of ${state.total}`}>
          <span className="stack" style={{ alignItems: 'center' }}><strong style={{ fontSize: 24 }}>{state.pct}%</strong><span className="xs muted">{state.done} of {state.total} done</span></span>
        </Ring>
      </section>

      <section className="stack g8" aria-label="Your level">
        <strong className="small">Your level</strong>
        <div className="lp-levels-pick" role="radiogroup" aria-label="Your level">
          {road.levels.map((l) => (
            <button key={l.id} type="button" role="radio" aria-checked={level === l.id} className="lp-level" onClick={() => save({ level: l.id })} data-testid={`lp-level-${l.id}`}>
              <strong>{l.label}</strong><span className="xs muted">{l.who}</span><span className="xs">{l.time}</span>
            </button>
          ))}
        </div>
        <span className="xs muted" aria-live="polite">{saving ? 'Saving…' : prog.started ? 'Saved to your account' : `${lv?.label}: ${lv?.time}`}</span>
      </section>

      {state.next && <p className="lp-next"><strong>Next up:</strong> {state.next.topic} · {state.next.step}</p>}
      <div className="lp-badges" aria-label="Badges">
        {[...BADGES].reverse().map(([n, name]) => <span key={n} className="lp-badge" data-on={state.pct >= n || undefined}>{state.pct >= n && <IcCheck size={14} />}{name} <span className="xs muted">{n}%</span></span>)}
      </div>
      {level === 'fresher' && <p className="lp-tip small">{road.freshersTip}</p>}

      <div className="lp-layout">
        <nav className="lp-nav" aria-label="Steps">
          <ol>{steps.map(({ s, st }) => <li key={s.id}><button type="button" aria-current={open === s.id || undefined} onClick={() => go(s.id)}><span>{s.n}. {s.title}</span><span className="xs muted">{st.pct}%</span></button></li>)}</ol>
        </nav>
        <ol className="lp-steps">
          {steps.map(({ s, st }) => <Step key={s.id} road={road} step={s} st={st} prog={prog} save={save} recordQuiz={recordQuiz} taskAction={taskAction} open={open === s.id} onToggle={() => setOpen(open === s.id ? '' : s.id)} />)}
        </ol>
      </div>

      <section className="mcard stack g8 lp-finish">
        <strong>When you finish, you can</strong>
        <ul className="lp-finish-list">{road.finish.map((x) => <li key={x}><IcCheck size={16} />{x}</li>)}</ul>
      </section>
    </div>
  );
}
