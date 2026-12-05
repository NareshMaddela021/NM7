// /me/templates: templates and ready resumes inside the dashboard (the side menu stays). Two tabs, kept in the URL:
// "Templates" (default; builder/TemplateGallery, the same gallery as the public /templates) and "Ready resumes"
// (?tab=ready; ready/ReadyPicker, the same list as /ready-resumes). A card opens it large in place. "Use this
// template" opens the builder with the person's details; "Use this resume" asks only name, college and location,
// then makes the resume (ready/useReadyCreate, the same step as the public flow) and opens it in the builder.
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Dialog } from '../../components/ui';
import { IcArrowLeft, IcArrowRight, IcX } from '../../components/icons';
import { useMe } from '../../lib/customerStore';
import { blankAnswers, sampleName } from '../../lib/readyResumes';
import TemplateGallery from '../builder/TemplateGallery';
import { DemoPreview, Field, Input, ReadyPicker, useReadyCreate } from '../ready/ReadyResumes';
import { MeHead } from './MeLayout';
import '../../styles/ready.css';

export const TABS = [['templates', 'Templates'], ['ready', 'Ready resumes']];
export const tabOf = (params) => (params.get('tab') === 'ready' ? 'ready' : 'templates');

export default function MeTemplates() {
  const [params, setParams] = useSearchParams();
  const tab = tabOf(params);
  const [open, setOpen] = useState(null); // the ready resume shown large
  return (
    <div className="stack g20 mt-page" data-testid="me-templates" data-tab={tab}>
      <MeHead title="Templates" sub={tab === 'ready' ? 'Ready resumes for freshers. Pick your course, add your details, and edit it in the builder.' : 'Pick a design. See it with the sample person or with your own details.'} />
      <div className="segmented mt-tabs" role="tablist" aria-label="Templates and ready resumes">
        {TABS.map(([k, l]) => <button key={k} type="button" role="tab" id={`mt-tab-${k}`} aria-controls="mt-panel" aria-selected={tab === k} onClick={() => setParams(k === 'templates' ? {} : { tab: k }, { replace: true })} data-testid={`mt-tab-${k}`}>{l}</button>)}
      </div>
      <div className="stack g20" role="tabpanel" id="mt-panel" aria-labelledby={`mt-tab-${tab}`}>
        {tab === 'ready' ? <ReadyPicker preview onPick={setOpen} /> : <TemplateGallery />}
      </div>
      {open && <ReadyUse s={open} onClose={() => setOpen(null)} />}
    </div>
  );
}

/** One ready resume, large; "Use this resume" asks name, college and location, then opens it in the builder. */
export function ReadyUse({ s, onClose, startAsk = false }) {
  const me = useMe();
  const nav = useNavigate();
  const make = useReadyCreate();
  const [ask, setAsk] = useState(startAsk);
  const [a, setA] = useState(() => ({ name: me.account?.name || '', college: '', city: '' }));
  const first = useRef();
  useEffect(() => { if (ask) first.current?.focus(); }, [ask]);
  const title = sampleName(s);
  const go = (e) => {
    e.preventDefault();
    if (!a.name.trim()) return;
    const made = make(s, { ...blankAnswers(s, me.account || {}), name: a.name, college: a.college, city: a.city }, title);
    if (made) nav('/builder', { state: { open: 'build' } });
  };
  return (
    <Dialog title={title} onClose={onClose} wide>
      <div className="row between g8" style={{ alignItems: 'flex-start' }}>
        <div className="stack g4">
          <strong style={{ fontSize: 20 }}>{title}</strong>
          <span className="xs muted">{s.headline}</span>
        </div>
        <button type="button" className="btn btn-icon mt-close" aria-label="Close" onClick={onClose}><IcX size={18} /></button>
      </div>
      {ask ? (
        <form className="stack g12" onSubmit={go} data-testid="ready-ask">
          <span className="small muted">Just three things. You can change everything in the builder.</span>
          <Field label="Full name"><input className="input" ref={first} value={a.name} onChange={(e) => setA({ ...a, name: e.target.value })} autoComplete="name" placeholder="Your full name" required data-testid="ready-ask-name" /></Field>
          <Field label="College"><Input value={a.college} onChange={(e) => setA({ ...a, college: e.target.value })} placeholder="College name" /></Field>
          <Field label="Location"><Input value={a.city} onChange={(e) => setA({ ...a, city: e.target.value })} autoComplete="address-level2" placeholder="For example: Guntur" /></Field>
          <div className="row g8 tpv-actions">
            <button type="submit" className="btn btn-ink btn-lg" disabled={!a.name.trim()} data-testid="ready-ask-go">Open in builder<IcArrowRight size={18} /></button>
            <button type="button" className="btn btn-outline btn-lg" onClick={() => setAsk(false)}><IcArrowLeft size={18} />Back</button>
          </div>
        </form>
      ) : (
        <>
          <div className="tpv-page rr-full" data-testid="ready-preview" tabIndex={0} role="region" aria-label="Resume preview, scroll to see all of it"><DemoPreview s={s} /></div>
          <div className="row g8 tpv-actions">
            <button type="button" className="btn btn-ink btn-lg" onClick={() => setAsk(true)} data-testid="ready-use">Use this resume</button>
            <button type="button" className="btn btn-outline btn-lg" onClick={onClose}>Close</button>
          </div>
        </>
      )}
    </Dialog>
  );
}
