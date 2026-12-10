// ATS & job match: "Match a job" (job post -> score /100, what to fix, a tailored copy: JobMatch.jsx) and "ATS check"
// (score any resume with the expert rules, missing keywords, the score trend).
import { lazy, Suspense, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../../components/ui';
import { useMe, setMe, addResume, openInBuilder, activeResume } from '../../lib/customerStore';
import { atsScore } from '../../lib/atsScore';
import { MeHead } from './MeLayout';
import { ScoreTrend, fmtShort, fmtDay } from './shared';
import { Bar, Chip, ScoreRing, StickyBar } from './kit';
import '../../styles/me-resume.css';
import { IcCamera, IcCheck, IcTarget, IcUpload, IcX } from '../../components/icons';
import { Spinner } from '../../components/ui';
import { ACCEPT, UPLOAD, builderLink, readUpload, resumeNameOf, savedCheckLabel, sectionFor } from './atsUpload';

const JobMatch = lazy(() => import('./JobMatch'));
const TABS = [['match', 'Match a job'], ['ats', 'ATS check']];

export default function MeAts() {
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') === 'ats' ? 'ats' : 'match';
  return (
    <>
      <MeHead title="ATS & job match" sub="Paste a job post to see how well your resume fits it and what to fix. Or check any resume with the rules our experts use." />
      <div className="segmented ats-tabs" role="tablist" aria-label="ATS & job match" style={{ alignSelf: 'flex-start' }}>
        {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => setParams(k === 'match' ? {} : { tab: k }, { replace: true })}>{l}</button>)}
      </div>
      {tab === 'match' ? <Suspense fallback={null}><JobMatch /></Suspense> : <AtsCheck />}
    </>
  );
}

function AtsCheck() {
  const me = useMe();
  const nav = useNavigate();
  const toast = useToast();
  const [rid, setRid] = useState(activeResume(me).id);
  const [jd, setJd] = useState('');
  const [company, setCompany] = useState('');
  const [role, setRole] = useState('');
  const [table, setTable] = useState(false);
  // an uploaded file: { reading } -> { fileName, data } or { error, code }. Kept in this tab only, never stored.
  const [up, setUp] = useState(null);
  const fileRef = useRef();
  const pickFile = () => fileRef.current?.click();
  const onFile = async (f) => {
    if (!f) return;
    setUp({ reading: true, fileName: f.name }); setRid(UPLOAD);
    try {
      const { importResume } = await import('../../lib/import/index');
      setUp(await readUpload(f, importResume));
    } catch (e) { setUp({ error: e.message, code: e.code }); }
  };
  const uploaded = rid === UPLOAD && up?.data ? { id: null, name: up.fileName, data: up.data } : null;
  const r = uploaded || me.resumes.find((x) => x.id === rid) || me.resumes[0];
  const res = atsScore(r.data, jd);
  // the uploaded file as a new Nm7 resume (the builder's rebuild import); open: also go to the builder at that section
  const makeResume = (open, sec) => {
    const id = addResume(resumeNameOf(up.fileName), up.data);
    if (open) { openInBuilder(id); nav(builderLink(sec)); return; }
    toast('Saved as a new resume in My resumes'); setRid(id); setUp(null);
  };
  const firstFix = [...res.checks].filter((c) => !c.ok).map((c) => sectionFor(c.label)).find(Boolean) || null;
  const m = res.match;
  const hist = me.checks.filter((c) => c.resumeId === r.id).sort((a, b) => a.at - b.at);
  const points = [...hist.map((c) => ({ score: c.score, label: `${fmtDay(c.at)} · ${c.label}`, short: fmtShort(c.at) })), { score: atsScore(r.data).score, label: 'Now', short: 'Now' }];
  const tailor = () => {
    const name = `${role.trim() || 'Job'}${company.trim() ? ` – ${company.trim()}` : ''}`;
    const id = addResume(name, r.data, { jd }); // an uploaded file becomes a resume here too
    openInBuilder(id);
    toast(`Copy “${name}” made — add the missing keywords you really have`);
    nav('/me/builder', { state: { open: 'build' } });
  };

  return (
    <>
      <div className="mgrid-2 ats-layout">
        <section className="mcard ats-result" aria-label="Result">
          {rid === UPLOAD && up?.reading && <div className="row g8 muted" role="status"><Spinner /> Reading your resume...</div>}
          {rid === UPLOAD && up?.error && (
            <div className="ats-up-err stack g8" role="alert">
              <strong>{up.error}</strong>
              <span className="row g8">
                {up.code === 'no_text' && <button type="button" className="btn btn-signal" onClick={() => nav('/me/builder?start=photos')}><IcCamera size={16} />Snap photos</button>}
                <button type="button" className="btn btn-outline" onClick={pickFile}>Upload another file</button>
              </span>
            </div>
          )}
          {uploaded && (
            <div className="ats-up-banner" data-testid="ats-upload-banner">
              <span className="mstack" style={{ gap: 2 }}><strong>{up.fileName}</strong><span className="mitem-meta">Read on this device and not stored. Fix it in the builder to make changes.</span></span>
              <button type="button" className="btn btn-signal" onClick={() => makeResume(true, firstFix)}>Fix these in the builder</button>
            </div>
          )}
          {!(rid === UPLOAD && !uploaded) && <>
          <div className="ats-hero">
            <ScoreRing value={res.score} label={jd.trim() ? 'ATS score for this job' : 'ATS score'} size={140} />
            <div className="mstack" style={{ gap: 6 }}>
              <span className="mkicker">{jd.trim() ? 'For this job' : 'General check'}</span>
              <strong className="ats-verdict">{res.score >= 80 ? 'Ready to send' : res.score >= 60 ? 'Almost there' : 'Needs some work'}</strong>
              <span className="mitem-meta">{res.score} / 100 {jd.trim() ? 'for this job' : '· general'} · {res.checks.filter((c) => c.ok).length} of {res.checks.length} checks passed</span>
            </div>
          </div>
          <ul className="mlist ats-checks">
            {res.todo.map((c) => (
              <li key={c.label} className="ats-check todo" data-testid="ats-todo">
                <span className="ats-check-ic" aria-hidden="true">!</span>
                <span className="mstack" style={{ gap: 2 }}><span className="ats-check-l"><strong>{c.label}</strong></span><span className="mitem-meta">{c.tip}</span></span>
                <button type="button" className="btn btn-outline ats-fix" onClick={() => (uploaded ? makeResume(true, 'proj') : (openInBuilder(r.id), nav(builderLink('proj'))))} aria-label={`Fix: ${c.label}`} data-testid="ats-todo-fix">Fix</button>
              </li>
            ))}
            {[...res.checks].sort((a, b) => a.ok - b.ok).map((c) => (
              <li key={c.label} className={`ats-check ${c.ok ? 'ok' : 'todo'}`}>
                <span className="ats-check-ic" aria-hidden="true">{c.ok ? <IcCheck size={14} /> : '!'}</span>
                <span className="mstack" style={{ gap: 2 }}><span className="ats-check-l"><strong>{c.label}</strong> <span className="sr-only">{c.ok ? 'passed' : 'needs work'}</span></span>{!c.ok && <span className="mitem-meta">{c.tip}</span>}</span>
                {uploaded && !c.ok
                  ? <button type="button" className="btn btn-outline ats-fix" onClick={() => makeResume(true, sectionFor(c.label))} aria-label={`Fix ${c.label} in the builder`}>Fix</button>
                  : <Chip tone={c.ok ? 'ok' : 'warn'}>{c.ok ? 'Done' : 'Fix'}</Chip>}
              </li>
            ))}
          </ul>
          {m.keywords.length > 0 && (
            <div className="mstack ats-kw" style={{ gap: 8 }}>
              <strong>Job keywords · {m.found.length} of {m.keywords.length} found</strong>
              <Bar value={m.found.length} max={m.keywords.length} label="Keywords found" tone={m.found.length / m.keywords.length >= 0.7 ? 'ok' : 'warn'} />
              <div className="mrow" style={{ gap: 6 }}>
                {m.found.map((k) => <span key={k} className="badge b-success"><IcCheck size={14} /> {k}</span>)}
                {m.missing.map((k) => <span key={k} className="badge b-danger"><IcX size={14} /> {k}</span>)}
              </div>
              <span className="mitem-meta">Add a missing keyword only if you really have that skill — interviewers ask about it.</span>
            </div>
          )}
          </>}
        </section>

        <section className="mcard" aria-label="Check">
          <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcTarget /></span><span className="mcard-ht"><h2 className="mcard-title">What to check</h2><span className="mcard-sub">Pick a resume. Paste a job post to score it for that job.</span></span></header>
          <div className="field"><label htmlFor="ats-r" className="label">Resume</label>
            <select id="ats-r" className="input" value={rid === UPLOAD ? UPLOAD : r.id} onChange={(e) => { const v = e.target.value; if (v === `${UPLOAD}:new` || (v === UPLOAD && !up?.data)) pickFile(); else setRid(v); }}>
              {me.resumes.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              {up?.data && <option value={UPLOAD}>File: {up.fileName}</option>}
              <option value={up?.data ? `${UPLOAD}:new` : UPLOAD}>Upload a file (PDF or Word)</option>
            </select>
            <button type="button" className="link-btn ats-upload" onClick={pickFile} data-testid="ats-upload"><IcUpload size={16} />Or upload a resume file</button>
            <span className="xs faint">PDF or Word (.docx), up to 5 MB. Read on this device, not stored.</span>
            <input ref={fileRef} type="file" accept={ACCEPT} className="sr-only" tabIndex={-1} aria-hidden="true" onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = ''; }} data-testid="ats-file" /></div>
          <div className="mfields-body">
            <div className="field"><label htmlFor="ats-c" className="label">Company · optional</label><input id="ats-c" className="input" value={company} onChange={(e) => setCompany(e.target.value)} /></div>
            <div className="field"><label htmlFor="ats-role" className="label">Role · optional</label><input id="ats-role" className="input" value={role} onChange={(e) => setRole(e.target.value)} /></div>
          </div>
          <div className="field"><label htmlFor="ats-jd" className="label">Job description · optional</label><textarea id="ats-jd" className="input" rows={7} value={jd} onChange={(e) => setJd(e.target.value)} placeholder="Paste the full job post here." /></div>
          <StickyBar label="Check actions">
            <button type="button" className="btn btn-signal" disabled={!jd.trim()} onClick={tailor}>Tailor a copy for this job</button>
            <button type="button" className="btn btn-outline" disabled={rid === UPLOAD && !uploaded} onClick={() => { setMe((s) => ({ checks: [...s.checks, { at: Date.now(), score: atsScore(r.data).score, resumeId: r.id, label: uploaded ? savedCheckLabel(company, up.fileName) : company || 'Saved check' }] })); toast(uploaded ? 'Saved the score and file name (not the file)' : 'Saved to your history'); }}>Save this check</button>
            {uploaded && <button type="button" className="btn btn-outline" onClick={() => makeResume(false)}>Make it an Nm7 resume</button>}
          </StickyBar>
        </section>
      </div>

      {!uploaded && rid !== UPLOAD && <section className="mcard" aria-label="Score trend">
        <div className="mspread"><span className="mcard-ht"><h2 className="mcard-title">ATS score over time</h2><span className="mcard-sub">{r.name}</span></span><button type="button" className="btn btn-outline" onClick={() => setTable(!table)}>{table ? 'Chart' : 'Table'}</button></div>
        {table ? (
          <table className="table small mtable"><thead><tr><th>When</th><th>Score</th></tr></thead><tbody>{points.map((p, i) => <tr key={i}><td data-label="When">{p.label}</td><td data-label="Score">{p.score}</td></tr>)}</tbody></table>
        ) : <ScoreTrend points={points} />}
      </section>}
    </>
  );
}
