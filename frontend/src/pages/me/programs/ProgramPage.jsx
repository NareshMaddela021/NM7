// One role program (/me/role-programs/<id>): the hero (role, what it is, courses, lessons, Telugu videos, fresher
// pay) with the buy card, "Your path" (courses in order with their status, lessons done and one progress bar over the
// whole program), the role certificate, what the role does with its skills, and the other programs.
// The buy card: "Price coming soon" and a disabled "Get the full program" until Admin sets a price and payments are on
// (never a made-up price); then the existing checkout (POST /api/orders, plan "program:<id>", the amount from the
// server). Owned: "You own this program". Every course stays free on its own and no course page is locked here.
import { Link, useParams } from 'react-router-dom';
import { useState } from 'react';
import { Spinner, useToast } from '../../../components/ui';
import { IcArrowLeft, IcArrowRight, IcCap, IcCheckCircle } from '../../../components/icons';
import { CertLink } from '../CourseCertCard';
import { buy, payErrorLine } from '../../../lib/payMode';
import { coursePath } from '../../../lib/lessons';
import { BASE, firstLessonPath, programPath, statusText, useRolePrograms } from '../../../lib/rolePrograms';
import '../../../styles/me-kit.css';
import '../../../styles/role-programs.css';

const PILL = { done: 'mchip-ok', now: 'mchip-accent', next: 'mchip-neutral', locked: 'mchip-neutral', soon: 'mchip-warn' };
const rupees = (n) => `₹${Number(n).toLocaleString('en-IN')}`;

/** The buy card's state: 'owned' | 'buy' (a price and payments on) | 'soon' (no price yet, or payments off). */
export const buyState = (p) => (p.owned ? 'owned' : p.buyable && p.price ? 'buy' : 'soon');

export function BuyCard({ p, onBought }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const state = buyState(p);
  const tryPath = firstLessonPath(p.firstCourse);
  const current = p.steps.find((s) => s.status === 'now' && s.built);
  const get = async () => {
    if (busy || state !== 'buy') return;
    setBusy(true);
    try { await buy({ planId: `program:${p.id}` }); toast('Payment received. The program is yours.'); onBought?.(); } catch (e) { toast(payErrorLine(e)); } finally { setBusy(false); }
  };
  return (
    <div className="rp-buy" data-testid="rp-buy" data-state={state}>
      {state === 'owned' ? (
        <>
          <span className="rp-owned" data-testid="rp-owned"><IcCheckCircle size={22} />You own this program</span>
          <span className="small muted">All {p.courses} courses are yours. Follow the path below.</span>
          {current && <Link className="btn btn-ink" to={coursePath(current.id)} data-testid="rp-continue">Continue: {current.title}<IcArrowRight size={16} /></Link>}
        </>
      ) : (
        <>
          {state === 'buy'
            ? <div className="rp-price" data-testid="rp-price">{rupees(p.price)} <small>one price for all {p.courses} courses</small></div>
            : <div className="rp-price rp-price-soon" data-testid="rp-price-soon">Price coming soon <small>one price for all {p.courses} courses</small></div>}
          {state === 'buy' && <span className="rp-save" data-testid="rp-save">Cheaper than buying the courses one by one</span>}
          <button type="button" className="btn btn-ink" disabled={state !== 'buy' || busy} aria-disabled={state !== 'buy'} onClick={get} data-testid="rp-get">
            {busy && <Spinner />}{busy ? 'Waiting for your payment…' : 'Get the full program'}
          </button>
          {tryPath && <Link className="btn btn-outline" to={tryPath} data-testid="rp-try">Try lesson 1 free</Link>}
        </>
      )}
      <ul className="rp-bullets">
        <li>All {p.courses} courses unlocked with one purchase</li>
        <li>One progress bar across the whole path</li>
        <li>{p.name} certificate at the end</li>
      </ul>
    </div>
  );
}

function Step({ s, n }) {
  const pct = s.total ? Math.round((s.done * 100) / s.total) : 0;
  return (
    <li className="rp-step" data-status={s.status} data-testid={`rp-step-${s.id}`}>
      <span className="rp-num" aria-hidden="true">{n}</span>
      <div className="stack" style={{ minWidth: 0 }}>
        <h3 className="rp-step-title">
          {s.built ? <Link to={coursePath(s.id)}>{s.title}</Link> : s.title}
          {s.optional && <span className="mchip mchip-neutral rp-opt" data-testid="rp-optional">Optional</span>}
        </h3>
        <span className="rp-meta">{s.built ? `${s.total} lessons · ${s.about}` : s.about}{s.optional ? ' · never blocks the next course' : ''}</span>
        {s.built && <span className="rp-mini" role="progressbar" aria-valuemin={0} aria-valuemax={s.total} aria-valuenow={s.done} aria-label={`${s.title}: lessons done`}><span style={{ width: `${pct}%` }} /></span>}
      </div>
      <span className={`mchip ${PILL[s.status]} rp-pill`} data-testid="rp-pill">{statusText(s)}</span>
    </li>
  );
}

export function Path({ p }) {
  return (
    <section className="mcard mcard-flat stack g8" aria-labelledby="rp-path-h" data-testid="rp-path">
      <h2 className="mcard-title" id="rp-path-h">Your path</h2>
      <span className="mcard-sub">Courses open in order. Finish one to unlock the next.</span>
      <div className="rp-overall">
        <span className="mbar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={p.percent} aria-label="Program progress"><span style={{ width: `${p.percent}%` }} /></span>
        <div className="rp-overall-row"><span data-testid="rp-percent"><b>{p.percent}%</b> of the program done</span><span data-testid="rp-finished">{p.finished} of {p.courses} courses finished</span></div>
      </div>
      <ol className="rp-steps">{p.steps.map((s, i) => <Step key={s.id} s={s} n={i + 1} />)}</ol>
      <Certificate p={p} />
    </section>
  );
}

function Certificate({ p }) {
  const c = p.certificate || {};
  return (
    <div className="rp-end" data-earned={c.earned ? 'true' : 'false'} data-testid="rp-cert">
      <span className="rp-seal" aria-hidden="true"><IcCap size={24} /></span>
      <div className="stack g4" style={{ minWidth: 0 }}>
        <strong>{p.name} certificate{c.earned ? ': earned' : ''}</strong>
        <span className="small muted">Pass each course exam ({c.passMark || 85}%) and the final project. Your certificate goes on your nm7 resume.</span>
        {!c.earned && <span className="xs muted" data-testid="rp-cert-progress">{c.coursesWithCertificate || 0} of {c.coursesNeeded || 0} course certificates · Final project: coming soon</span>}
        {c.earned && c.code && <CertLink code={c.code} url={c.verifyUrl} testid="rp-cert-link" />}
      </div>
    </div>
  );
}

export default function ProgramPage() {
  const { id } = useParams();
  const { loading, error, data, reload } = useRolePrograms();
  const p = data?.programs.find((x) => x.id === id) || null;
  const back = <Link className="rp-back" to={BASE}><IcArrowLeft size={16} />All programs</Link>;
  if (loading) return <div className="stack g16">{back}<div className="row g8 muted small" role="status"><Spinner /> Loading the program…</div></div>;
  if (error) return <div className="stack g16">{back}<div className="mcard mcard-flat stack g8" role="alert"><strong>Couldn’t load this program</strong><span className="small muted">{error}</span><button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={reload}>Try again</button></div></div>;
  if (!p) return <div className="stack g16">{back}<p className="small" role="alert" data-testid="rp-missing">This program isn’t here.</p></div>;
  const others = data.programs.filter((x) => x.id !== p.id);
  return (
    <div className="stack g24" data-testid="rp-page">
      {back}
      <section className="rp-hero" aria-labelledby="rp-h1">
        <div className="stack g12" style={{ minWidth: 0 }}>
          <span className="rp-tag" data-testid="rp-tag">Role program · {p.courses} courses in one</span>
          <h1 className="display" id="rp-h1">{p.name} program</h1>
          <p className="rp-hero-line">{p.line}</p>
          <div className="rp-facts">
            <div className="rp-fact"><b>{p.courses}</b><span>courses</span></div>
            <div className="rp-fact"><b>{p.lessons}</b><span>lessons</span></div>
            <div className="rp-fact"><b>Telugu</b><span>videos, from zero</span></div>
            <div className="rp-fact" data-testid="rp-pay"><b>{p.pay}</b><span>typical fresher pay</span></div>
          </div>
        </div>
        <BuyCard p={p} onBought={reload} />
      </section>
      <div className="rp-grid">
        <Path p={p} />
        <aside className="rp-side">
          <section className="mcard mcard-flat stack g8" aria-labelledby="rp-does-h" data-testid="rp-does">
            <h2 className="mcard-title" id="rp-does-h">What a {p.name} does</h2>
            <span className="mcard-sub">{p.does}</span>
            <div className="rp-skills">{p.skills.map((k) => <span key={k}>{k}</span>)}</div>
          </section>
        </aside>
      </div>
      {others.length > 0 && (
        <section className="stack g12" aria-labelledby="rp-others-h" data-testid="rp-others">
          <h2 className="mcard-title" id="rp-others-h">Other programs</h2>
          <div className="rp-others">
            {others.map((o) => (
              <Link key={o.id} to={programPath(o.id)} className="rp-other" data-testid={`rp-other-${o.id}`}>
                <b>{o.name}</b><span>{o.courses} courses</span><span className="rp-own">You own {o.finished} of {o.courses}</span>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
