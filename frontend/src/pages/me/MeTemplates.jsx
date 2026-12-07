// /me/templates: templates and ready resumes inside the dashboard (the side menu stays). Two tabs, kept in the URL:
// "Templates" (default; builder/TemplateGallery, the same gallery as the public /templates) and "Ready resumes"
// (?tab=ready; ready/ReadyPicker, the same list as /ready-resumes). A card opens it large in place. "Use this
// template" opens the builder with the person's details; "Use this resume" opens the four steps (ready/ReadyWizard,
// the same steps as the public flow, pre-filled from the Job Profile, which it never writes), then the finished
// resume with Download PDF, Download Word and Edit more in builder.
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Dialog } from '../../components/ui';
import { IcX } from '../../components/icons';
import { sampleName } from '../../lib/readyResumes';
import TemplateGallery from '../builder/TemplateGallery';
import { DemoPreview, ReadyPicker } from '../ready/ReadyResumes';
import ReadyWizard from '../ready/ReadyWizard';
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

/** One ready resume, large; "Use this resume" opens the four steps and then the finished resume, in the same dialog. */
export function ReadyUse({ s, onClose, startAsk = false }) {
  const [ask, setAsk] = useState(startAsk);
  const title = sampleName(s);
  return (
    <Dialog title={title} onClose={onClose} wide>
      <div className="row between g8" style={{ alignItems: 'flex-start' }}>
        <div className="stack g4">
          <strong style={{ fontSize: 20 }}>{title}</strong>
          <span className="xs muted">{s.headline}</span>
        </div>
        <button type="button" className="btn btn-icon mt-close" aria-label="Close" onClick={onClose}><IcX size={18} /></button>
      </div>
      {ask ? <ReadyWizard s={s} onExit={() => setAsk(false)} /> : (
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
