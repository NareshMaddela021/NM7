// My resumes -> View: the resume full screen in its real template, read only. Phones pinch to zoom.
import { useToast, Dialog } from '../../components/ui';
import ResumePreview from '../builder/ResumePreview';
import { designOf, downloadResume } from './shared';

export default function ResumeView({ r, onClose, onEdit }) {
  const toast = useToast();
  return (
    <Dialog title={`View ${r.name}`} onClose={onClose} overlayStyle={{ padding: 0, zIndex: 70 }}
      panelStyle={{ maxWidth: 'none', width: '100vw', height: '100dvh', maxHeight: '100dvh', borderRadius: 0, padding: 0, gap: 0, overflow: 'hidden' }}>
      <div className="rv-bar">
        <button type="button" className="btn btn-outline" onClick={onClose}>Close</button>
        <strong className="rv-name">{r.name}</strong>
        <span className="row g8">
          <button type="button" className="btn btn-outline" onClick={onEdit}>Edit</button>
          <button type="button" className="btn btn-signal" onClick={async () => { if (await downloadResume(r.data, 'pdf', undefined, undefined, r.id)) toast('PDF ready'); }}>Download PDF</button>
        </span>
      </div>
      <div className="rv-scroll" data-testid="resume-view">
        <div className="rv-page"><ResumePreview data={r.data} design={designOf(r.data)} /></div>
      </div>
    </Dialog>
  );
}
