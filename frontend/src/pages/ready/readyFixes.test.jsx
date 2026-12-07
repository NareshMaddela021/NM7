// @vitest-environment happy-dom
// Ready resume fixes: no "Add your first job" placeholder after the Declaration, and a dialog locks the page scroll.
import { describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { Dialog } from '../../components/ui';
import ResumePreview from '../builder/ResumePreview';
import { designOf } from '../builder/design';
import { readyAnswers, readyResume, sampleById } from '../../lib/readyResumes';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
globalThis.ResizeObserver ||= class { observe() {} disconnect() {} };

function mount(el) {
  const box = document.createElement('div');
  document.body.appendChild(box);
  const root = createRoot(box);
  act(() => root.render(el));
  return { box, unmount: () => { act(() => root.unmount()); box.remove(); } };
}

describe('ready resumes fixes', () => {
  it('a fresher resume from a sample shows no "Add your first job" placeholder after the Declaration', () => {
    const s = sampleById('btech-cse-aiml');
    const d = readyResume(s, { ...readyAnswers(s, null, { name: 'Ravi Kumar' }), college: 'ABC College', city: 'Guntur' });
    const { box, unmount } = mount(<ResumePreview data={d} design={designOf(d)} hints loadFonts={false} />);
    const text = box.textContent;
    expect(text).not.toContain('Add your first job');
    expect(text).toContain(d.proj[0].title);
    expect(text.toLowerCase()).toContain('declaration');
    unmount();
  });
  it('a dialog locks the page scroll while open and gives it back when closed', () => {
    const { unmount } = mount(<Dialog title="Preview" onClose={() => {}}><button type="button">Close</button></Dialog>);
    expect(document.body.style.overflow).toBe('hidden');
    unmount();
    expect(document.body.style.overflow).toBe('');
  });
});
