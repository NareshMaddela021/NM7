// The new home page, "Hire in 60 minutes. Get hired fast." (/new-home for now, not indexed). Four equal audiences: companies, colleges,
// job seekers and students. The hero's tabs (?for=company|college|seeker|student) change the headline, the 3D shape,
// the glass widget and the main button. Scrolling morphs the shape to each section's own. Live numbers come only
// from the jobs API. To make this the home page, point the "/" route in App.jsx at this page (see the README).
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { LIVE } from '../../services/http';
import { pageQuery, placeText, postedAgo, salaryText, searchJobs } from '../../lib/jobBoard';
import { translate } from '../../lib/i18n';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import JobActions from '../../components/JobActions';
import { usePageMeta } from '../../lib/meta';
import { expertPlansShown } from '../../lib/pricing';
import { useAuth } from '../../lib/auth';
import { whenIdle } from '../../lib/idle';
import { joinLink } from '../../lib/signupRoles';
import ParticleStage from './ParticleStage';
import GlassWidget, { reducedMotion } from './GlassWidget';
import { AUDIENCES, EXPERIENCE_TEXT, FAQ, HERO_HEADLINE, HERO_HIGHLIGHT, HIRE_MINUTES, INTEGRATIONS, JOB_CHIPS, META, READY_HOME, SECTIONS, SUMMARY, TAGLINE, TRUST, audienceFor, structuredData, widgetFor } from './content';
import './newhome.css';
import { IcArrowRight } from '../../components/icons';

const en = (k, v) => translate('en', k, v);
// the ready resume cards and their samples: a chunk of their own, loaded once the section is drawn (PR RR)
const ReadyCards = lazy(() => import('./ReadyCards'));

/* ---------- live jobs: the totals for the widget, and the newest jobs ---------- */

/** { total, today, city, items, cities } from GET /api/jobs, or { failed: true }; null while loading. */
export function useLiveJobs() {
  const [live, setLive] = useState(null);
  useEffect(() => {
    if (!LIVE) { setLive({ failed: true }); return undefined; }
    let dead = false;
    // P2 speed: asked for once the hero has drawn (the widget shows its loading bars until then, as before)
    const cancel = whenIdle(() => Promise.all([searchJobs({}), searchJobs({ posted: '24h' })])
      .then(([all, today]) => { if (!dead) setLive({ total: all.total, today: today.total, city: all.cities?.[0] || '', items: all.items || [], cities: all.cities || [] }); })
      .catch(() => { if (!dead) setLive({ failed: true }); }), 1000);
    return () => { dead = true; cancel(); };
  }, []);
  return live;
}

/* ---------- which shape the dots show: the section in the middle of the screen ---------- */

const wideScreen = () => typeof window !== 'undefined' && window.matchMedia?.('(min-width: 960px)').matches;

function useSpot(root, drawn) {
  const [spot, setSpot] = useState({ id: 'hero', shape: '', side: 1 });
  const [wide, setWide] = useState(wideScreen);
  useEffect(() => {
    const mq = window.matchMedia?.('(min-width: 960px)');
    const on = () => setWide(mq.matches);
    mq?.addEventListener?.('change', on);
    return () => mq?.removeEventListener?.('change', on);
  }, []);
  useEffect(() => {
    if (!root.current || typeof IntersectionObserver === 'undefined') return undefined;
    const io = new IntersectionObserver((entries) => {
      const hit = entries.filter((e) => e.isIntersecting).pop();
      if (hit) {
        const el = hit.target;
        setSpot({ id: el.dataset.spot || '', shape: el.dataset.shape, side: Number(el.dataset.side || 1), dim: el.dataset.dim === '1' });
      }
    }, { rootMargin: '-45% 0px -45% 0px' });
    root.current.querySelectorAll('[data-shape]').forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [root, drawn]);
  return { spot, wide };
}

/** Cards slide in as they reach the screen (shown at once with "reduce motion" or without IntersectionObserver). */
function useReveal(root, drawn) {
  useEffect(() => {
    const els = root.current ? [...root.current.querySelectorAll('.nh-reveal')] : [];
    if (reducedMotion() || typeof IntersectionObserver === 'undefined') { els.forEach((el) => el.classList.add('is-in')); return undefined; }
    root.current.classList.add('nh-js');
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
    }), { rootMargin: '0px 0px -8% 0px' });
    els.filter((el) => !el.classList.contains('is-in')).forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [root, drawn]);
}

/* ---------- P2 speed: the first screen first ---------- */

/** How many of the page's `total` parts under the hero are drawn: none at first, so the hero (the text people see
 * first) paints at once, then one more each time the browser is idle. A link to a part (#faq) draws them all at once. */
export function useDrawn(total, win = typeof window !== 'undefined' ? window : null) {
  const [drawn, setDrawn] = useState(() => (!win || win.location.hash ? total : 0));
  useEffect(() => {
    if (drawn >= total || !win) return undefined;
    const next = () => setDrawn((n) => Math.min(total, n + 1));
    if (win.requestIdleCallback) { const id = win.requestIdleCallback(next, { timeout: 300 }); return () => win.cancelIdleCallback(id); }
    const id = win.setTimeout(next, 16);
    return () => win.clearTimeout(id);
  }, [drawn, total, win]);
  return drawn;
}

/** The headline with its key words in the purple gradient. */
function Headline() {
  const i = HERO_HEADLINE.indexOf(HERO_HIGHLIGHT);
  if (i < 0) return HERO_HEADLINE;
  return <>{HERO_HEADLINE.slice(0, i)}<span className="nh-grad">{HERO_HIGHLIGHT}</span>{HERO_HEADLINE.slice(i + HERO_HIGHLIGHT.length)}</>;
}

/** Organization, WebSite search box and FAQ structured data in the page head (removed when the page closes). */
function useStructuredData() {
  useEffect(() => {
    // the build already put the FAQPage in the raw HTML for robots (lib/seo/homeSsr.js): keep one copy, the app's
    document.querySelectorAll('script[data-nm7="home-faq"]').forEach((el) => el.remove());
    const tags = structuredData().map((d, i) => {
      const s = document.createElement('script');
      s.type = 'application/ld+json';
      s.id = `nh-ld-${i}`;
      s.textContent = JSON.stringify(d);
      document.head.appendChild(s);
      return s;
    });
    return () => tags.forEach((s) => s.remove());
  }, []);
}

/* ---------- pieces ---------- */


function Tabs({ current, onPick }) {
  const refs = useRef([]);
  const onKey = (e, i) => {
    const n = AUDIENCES.length;
    const to = { ArrowRight: (i + 1) % n, ArrowDown: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, ArrowUp: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    onPick(AUDIENCES[to].key);
    refs.current[to]?.focus();
  };
  return (
    <div className="nh-tabs" role="tablist" aria-label="Who are you?">
      {AUDIENCES.map((a, i) => {
        const on = a.key === current;
        return (
          <button key={a.key} ref={(el) => { refs.current[i] = el; }} type="button" role="tab" id={`nh-tab-${a.key}`} aria-selected={on} aria-controls="nh-panel"
            tabIndex={on ? 0 : -1} className="nh-tab" data-testid={`nh-tab-${a.key}`} onClick={() => onPick(a.key)} onKeyDown={(e) => onKey(e, i)}>
            {a.tab}
          </button>
        );
      })}
    </div>
  );
}

function JobSearch({ cities }) {
  const nav = useNavigate();
  const [q, setQ] = useState('');
  const [city, setCity] = useState('');
  const go = (e) => {
    e.preventDefault();
    const qs = pageQuery({ q: q.trim(), city: city.trim() });
    nav(`/jobs${qs ? `?${qs}` : ''}`);
  };
  return (
    <form className="nh-search" role="search" aria-label="Search jobs" onSubmit={go}>
      <label className="nh-field">
        <span>Role or skill</span>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. Data analyst, Java, Sales" maxLength={80} data-testid="nh-q" />
      </label>
      <label className="nh-field">
        <span>City</span>
        <input value={city} onChange={(e) => setCity(e.target.value)} placeholder="Any city" list="nh-cities" maxLength={60} data-testid="nh-city" />
        <datalist id="nh-cities">{cities.map((c) => <option key={c} value={c} />)}</datalist>
      </label>
      <button type="submit" className="nh-btn nh-btn-solid">Search jobs</button>
    </form>
  );
}

/** "Create free account" (signed out only): companies and colleges go to their own sign-up, job seekers and students
 * to /signup with their role in the link; without an audience, plain /signup. */
function JoinLink({ who, className = 'nh-btn nh-btn-line', testId }) {
  const { user } = useAuth();
  if (user) return null;
  return <Link to={joinLink(who)} className={className} data-testid={testId}>Create free account</Link>;
}

function Hero({ aud, onPick, live }) {
  const w = widgetFor(aud.key, live);
  return (
    <section className="nh-hero" data-shape={aud.shape} data-spot="hero" data-side="1" aria-labelledby="nh-h1">
      <span className="nh-sun" aria-hidden="true" />
      <span className="nh-bigword" aria-hidden="true">HIRED</span>
      <div className="nh-wrap nh-hero-in">
        <p className="nh-kicker nh-tagline" data-testid="nh-tagline">{TAGLINE}</p>
        <h1 id="nh-h1" className="nh-h1"><Headline /></h1>
        <p className="nh-sub nh-summary" data-testid="nh-summary">{SUMMARY}</p>
        <a href={`#${READY_HOME.id}`} className="nh-btn nh-btn-line nh-rr-jump" onClick={jumpToReady} data-testid="nh-ready-jump">{READY_HOME.heroButton}</a>
        <Tabs current={aud.key} onPick={onPick} />
        <div className="nh-panel" role="tabpanel" id="nh-panel" aria-labelledby={`nh-tab-${aud.key}`}>
          <div className="nh-panel-text">
            <h2 className="nh-headline" data-testid="nh-headline">{aud.headline}</h2>
            <p className="nh-sub">{aud.sub}</p>
            <div className="nh-cta-row">
              <Link to={aud.cta.to} className="nh-btn nh-btn-solid nh-btn-big" data-testid="nh-cta">{aud.cta.label}</Link>
              <JoinLink who={aud.key} className="nh-btn nh-btn-line nh-btn-big" testId="nh-join" />
            </div>
          </div>
          <GlassWidget w={w} audience={aud.key} />
        </div>
        <JobSearch cities={live?.cities || []} />
      </div>
    </section>
  );
}

/** The hero's "Get a ready resume, no login": scrolls to the ready resumes section and puts focus on its heading. The
 * section is the first part drawn after the hero; if it is not drawn yet, this tries again for a moment. */
export function jumpToReady(e, tries = 6) {
  const el = typeof document !== 'undefined' ? document.getElementById(READY_HOME.id) : null;
  e?.preventDefault?.();
  if (!el) { if (tries > 0) setTimeout(() => jumpToReady(null, tries - 1), 120); return; }
  el.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'start' });
  el.querySelector('h2')?.focus({ preventScroll: true });
}

/** "Ready resumes for freshers": the words and badges here, the search, chips and cards from ReadyCards (lazy). */
export function ReadyResumes() {
  return (
    <section id={READY_HOME.id} className="nh-sec" aria-labelledby="rr-home-h" data-testid="nh-ready">
      <div className="nh-wrap">
        <div data-shape="resume" data-side="1" data-dim="1" data-spot="ready">
          <p className="nh-kicker">{READY_HOME.kicker}</p>
          <h2 id="rr-home-h" className="nh-h2" tabIndex={-1}>{READY_HOME.title}</h2>
        </div>
        <p className="nh-sub" style={{ marginTop: 12 }}>{READY_HOME.line}</p>
        <ul className="nh-rr-badges" aria-label="What you get">{READY_HOME.badges.map((b) => <li key={b}>{b}</li>)}</ul>
        <Suspense fallback={<div className="nh-rr-wait" aria-hidden="true" />}><ReadyCards /></Suspense>
      </div>
    </section>
  );
}

function Cards({ cards }) {
  return (
    <div className="nh-cards">
      {cards.map((c, i) => (
        <article key={c.title} className="nh-card nh-reveal" style={{ '--i': i }}>
          <h3>{c.title}</h3>
          <p>{c.text}</p>
          {c.to && <Link to={c.to} className="nh-card-link">{c.link} <IcArrowRight size={16} /></Link>}
          {c.more && <p className="nh-card-more"><Link to={c.more.to}>{c.more.text}</Link></p>}
        </article>
      ))}
    </div>
  );
}

function AudienceSection({ s, side }) {
  return (
    <section id={s.id} className="nh-sec" data-side-layout={side > 0 ? 'right' : 'left'} aria-labelledby={`${s.id}-h`}>
      <div className="nh-wrap nh-sec-grid">
        <div className="nh-sec-body">
          <div data-shape={s.shape} data-side={side} data-spot={s.id}>
            <p className="nh-kicker">{s.kicker}</p>
            <h2 id={`${s.id}-h`} className="nh-h2">{s.title}</h2>
          </div>
          {s.flow && (
            <div className="nh-timeline nh-reveal">
              <ol className="nh-flow" aria-label={`The ${HIRE_MINUTES}-minute flow, from minute 0 to minute ${HIRE_MINUTES}`}>
                {s.flow.map((f, i) => <li key={f}><span className="nh-flow-n">{i + 1}</span>{f}</li>)}
              </ol>
              <div className="nh-time-bar" aria-hidden="true"><span>Minute 0</span><i /><span>Minute {HIRE_MINUTES}</span></div>
            </div>
          )}
          {s.journey && (
            <ol className="nh-journey" aria-label="The 360° journey">
              {s.journey.map((j, i) => (
                <li key={j.step} className="nh-reveal" style={{ '--i': i }} data-shape={j.shape} data-side={side} data-spot={`${s.id}-${i}`}>
                  <Link to={j.to}>
                    <span className="nh-j-n">{String(i + 1).padStart(2, '0')}</span>
                    <span className="nh-j-step">{j.step}</span>
                    <span className="nh-j-text">{j.text}</span>
                  </Link>
                </li>
              ))}
            </ol>
          )}
          <Cards cards={s.cards.filter((c) => !c.paid || expertPlansShown())} />
        </div>
        <div className="nh-sec-slot" aria-hidden="true" />
      </div>
    </section>
  );
}

function LiveJobs({ live }) {
  const [chip, setChip] = useState(null); // [label, filter]
  const [list, setList] = useState(null);
  const [hover, setHover] = useState(null);
  const cityChips = (live?.cities || []).slice(0, 4).map((c) => [c, { city: c }]);
  useEffect(() => {
    if (!chip) { setList(live?.items ? { items: live.items, total: live.total } : null); return undefined; }
    let dead = false;
    setList(null);
    searchJobs(chip[1]).then((r) => { if (!dead) setList({ items: r.items, total: r.total }); }).catch(() => { if (!dead) setList({ items: [], total: 0, failed: true }); });
    return () => { dead = true; };
  }, [chip, live]);
  const rows = (list?.items || []).slice(0, 6);
  const shown = hover && rows.find((j) => j.id === hover) ? rows.find((j) => j.id === hover) : rows[0];
  const all = `/jobs${chip ? `?${pageQuery(chip[1])}` : ''}`;
  return (
    <section id="live-jobs" className="nh-sec" aria-labelledby="live-h">
      <div className="nh-wrap">
        <div data-shape="briefcase" data-side="1" data-dim="1" data-spot="live">
          <p className="nh-kicker">Live jobs</p>
          <h2 id="live-h" className="nh-h2">The newest real jobs</h2>
        </div>
        {live?.failed ? (
          <p className="nh-muted">Live jobs show here. <Link to="/jobs">Open the job board</Link></p>
        ) : (
          <>
            <div className="nh-chips" role="group" aria-label="Filter the live jobs">
              {[...JOB_CHIPS, ...cityChips].map((c) => {
                const on = chip?.[0] === c[0];
                return <button key={c[0]} type="button" className="nh-chip" aria-pressed={on} onClick={() => setChip(on ? null : c)}>{c[0]}</button>;
              })}
            </div>
            <div className="nh-live">
              <ul className="nh-live-list" data-testid="nh-live-list" aria-busy={!list}>
                {!list && [0, 1, 2, 3].map((i) => <li key={i} className="nh-live-skel" aria-hidden="true"><i /><i /></li>)}
                {list && !rows.length && <li className="nh-muted">No jobs for this filter right now. <Link to="/jobs">See all jobs</Link></li>}
                {rows.map((j) => (
                  <li key={j.id} className="nh-live-item" data-testid="job-card">
                    <Link to={`/jobs/${j.slug}`} className="nh-live-row" data-testid="nh-live-row" onMouseEnter={() => setHover(j.id)} onFocus={() => setHover(j.id)}>
                      <span className="nh-live-title">{j.title}</span>
                      <span className="nh-live-meta">{[j.company?.name, placeText(j, en), EXPERIENCE_TEXT[j.experience]].filter(Boolean).join(' · ')}</span>
                      <span className="nh-live-when">{postedAgo(j.postedAt, en)}</span>
                    </Link>
                    <JobActions job={j} />
                  </li>
                ))}
              </ul>
              {shown && (
                <aside className="nh-live-detail nh-glass" aria-label="Job details" data-testid="nh-live-detail">
                  <p className="nh-kicker">{shown.company?.name}{shown.companyTrust?.level === 'verified' ? ' · Verified company' : ''}</p>
                  <h3>{shown.title}</h3>
                  <dl>
                    {placeText(shown, en) && <><dt>Where</dt><dd>{placeText(shown, en)}</dd></>}
                    <dt>Experience</dt><dd>{EXPERIENCE_TEXT[shown.experience] || '—'}</dd>
                    {salaryText(shown.salary) && <><dt>Salary</dt><dd>{salaryText(shown.salary)}</dd></>}
                    {!!shown.skills?.length && <><dt>Skills</dt><dd>{shown.skills.slice(0, 6).join(', ')}</dd></>}
                    {shown.fromCareersPage && <><dt>Source</dt><dd>Company careers page</dd></>}
                  </dl>
                  <Link to={`/jobs/${shown.slug}`} className="nh-card-link">View this job <IcArrowRight size={16} /></Link>
                </aside>
              )}
            </div>
            <Link to={all} className="nh-btn nh-btn-ghost">{list?.total ? `See all ${list.total.toLocaleString('en-IN')} jobs` : 'See all jobs'}</Link>
          </>
        )}
      </div>
    </section>
  );
}

function Trust() {
  return (
    <section id="trust" className="nh-sec" aria-labelledby="trust-h">
      <div className="nh-wrap">
        <div data-shape="badge" data-side="1" data-dim="1" data-spot="trust">
          <p className="nh-kicker">Trust and safety</p>
          <h2 id="trust-h" className="nh-h2">Safe for everyone who uses it</h2>
        </div>
        <Cards cards={TRUST} />
      </div>
    </section>
  );
}

/** Integrations, in a few plain lines: signed out, "Create free account" (sign up first); signed in, the page. */
function Integrations() {
  const { user } = useAuth();
  return (
    <section id="integrations" className="nh-sec" aria-labelledby="int-h" data-testid="nh-integrations">
      <div className="nh-wrap">
        <div data-shape="handshake" data-side="1" data-dim="1" data-spot="integrations">
          <p className="nh-kicker">{INTEGRATIONS.kicker}</p>
          <h2 id="int-h" className="nh-h2">{INTEGRATIONS.title}</h2>
        </div>
        <p className="nh-sub">{INTEGRATIONS.text}</p>
        <ul className="nh-sub">{INTEGRATIONS.points.map((p) => <li key={p}>{p}</li>)}</ul>
        <div className="nh-final-btns" style={{ justifyContent: 'flex-start' }}>
          {user
            ? <Link to={INTEGRATIONS.to} className="nh-btn nh-btn-solid" data-testid="nh-integrations-open">{INTEGRATIONS.link}</Link>
            : <Link to={joinLink('seeker')} className="nh-btn nh-btn-solid" data-testid="nh-integrations-join">Create free account</Link>}
        </div>
      </div>
    </section>
  );
}

const NODES = [
  ['Colleges', 'Run drives and share ready resumes, with consent.'],
  ['Students & job seekers', 'Learn, prove skills, build a resume and apply.'],
  ['Nm7', 'Matches, shortlists, interviews and offers.'],
  ['Companies', `Hire any role in ${HIRE_MINUTES} minutes.`],
];

function Connect() {
  return (
    <section id="how" className="nh-sec" aria-labelledby="how-h">
      <div className="nh-wrap">
        <div data-shape="handshake" data-side="-1" data-dim="1" data-spot="how">
          <p className="nh-kicker">How it connects</p>
          <h2 id="how-h" className="nh-h2">Colleges, people and companies, through Nm7</h2>
        </div>
        <ol className="nh-connect">
          {NODES.map(([name, text], i) => (
            <li key={name} className={`nh-node nh-reveal${name === 'Nm7' ? ' nh-node-hub' : ''}`} style={{ '--i': i }}>
              <strong>{name}</strong><span>{text}</span>
              {i < NODES.length - 1 && <i className="nh-link" aria-hidden="true" />}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function Faq() {
  return (
    <section id="faq" className="nh-sec" aria-labelledby="faq-h">
      <div className="nh-wrap">
        <div data-shape="sphere" data-side="1" data-dim="1" data-spot="faq">
          <p className="nh-kicker">Questions</p>
          <h2 id="faq-h" className="nh-h2">Answers for each of you</h2>
        </div>
        <div className="nh-faq">
          {FAQ.map(([group, qs]) => (
            <div key={group} className="nh-faq-group">
              <h3>{group}</h3>
              {qs.map(([q, a]) => (
                <details key={q} className="nh-faq-item">
                  <summary>{q}</summary>
                  <p>{a}</p>
                </details>
              ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

/** The last call to action above the footer (signed out only). */
function FinalJoin() {
  const { user } = useAuth();
  if (user) return null;
  return (
    <div className="nh-final-join">
      <p className="nh-sub">New here? It takes a minute.</p>
      <JoinLink className="nh-btn nh-btn-ink nh-btn-big" testId="nh-final-join" />
    </div>
  );
}

function FinalCall() {
  return (
    <section className="nh-final" aria-labelledby="final-h" data-shape="sphere" data-side="0" data-spot="final">
      <svg className="nh-wave" viewBox="0 0 1440 320" preserveAspectRatio="none" aria-hidden="true" focusable="false">
        <defs>
          <linearGradient id="nh-wave-g" x1="0" x2="1">
            <stop offset="0" stopColor="#5b52f0" /><stop offset="0.5" stopColor="#9b55f2" /><stop offset="1" stopColor="#ffb877" />
          </linearGradient>
        </defs>
        <g className="nh-wave-a"><path d="M0 180 C 240 120 480 240 720 180 S 1200 120 1440 180 S 1920 240 2160 180 S 2640 120 2880 180 V320 H0Z" fill="url(#nh-wave-g)" opacity="0.35" /></g>
        <g className="nh-wave-b"><path d="M0 220 C 240 260 480 160 720 220 S 1200 260 1440 220 S 1920 160 2160 220 S 2640 260 2880 220 V320 H0Z" fill="url(#nh-wave-g)" opacity="0.5" /></g>
      </svg>
      <div className="nh-wrap nh-final-in">
        <h2 id="final-h" className="nh-h2">Hiring, delivered fast.</h2>
        <p className="nh-sub">Pick where you start.</p>
        <div className="nh-final-btns">
          {AUDIENCES.map((a) => <Link key={a.key} to={a.cta.to} className="nh-btn nh-btn-solid">{a.cta.label}<span className="nh-btn-who">{a.who}</span></Link>)}
        </div>
        <FinalJoin />
      </div>
    </section>
  );
}


/* ---------- the page ---------- */

export default function NewHome() {
  const { pathname } = useLocation();
  // not indexed while it is a test page; indexed as soon as it is the home page
  usePageMeta(useMemo(() => ({ ...META, noindex: pathname !== '/' }), [pathname]));
  useStructuredData();
  const [params, setParams] = useSearchParams();
  const aud = audienceFor(params.get('for'));
  const pick = (key) => setParams((p) => { const n = new URLSearchParams(p); n.set('for', key); return n; }, { replace: true, preventScrollReset: true });
  const live = useLiveJobs();
  const root = useRef(null);
  const parts = [
    <ReadyResumes key="ready" />,
    ...SECTIONS.map((s, i) => <AudienceSection key={s.id} s={s} side={i % 2 === 0 ? 1 : -1} />),
    <LiveJobs key="live" live={live} />, <Integrations key="integrations" />, <Trust key="trust" />, <Connect key="connect" />, <Faq key="faq" />, <FinalCall key="final" />,
  ];
  const drawn = useDrawn(parts.length + 1); // + the footer
  const { spot, wide } = useSpot(root, drawn);
  useReveal(root, drawn);
  const shape = spot.id === 'hero' || !spot.shape ? aud.shape : spot.shape;
  const side = wide ? spot.side : 0;
  return (
    <div className="nh" ref={root}>
      <Header />
      <ParticleStage shape={shape} side={side} dim={!!spot.dim && wide} />
      <main id="main" className="nh-main">
        <Hero aud={aud} onPick={pick} live={live} />
        {parts.slice(0, drawn)}
      </main>
      {drawn > parts.length && <SiteFooter />}
    </div>
  );
}
