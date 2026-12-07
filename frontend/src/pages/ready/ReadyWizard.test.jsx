// @vitest-environment happy-dom
// "Use this resume" (ReadyWizard): the four steps start from the Job Profile and never write it; LinkedIn must be a
// linkedin.com/in/ link; the result downloads without opening the builder; the weakness answer is saved with the
// resume record but never printed; guide text left in is marked "Sample - replace this" and a download asks first.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
globalThis.ResizeObserver ||= class { observe() {} disconnect() {} };

const calls = [];
vi.mock('../../services/http', async (real) => ({ ...(await real()), http: vi.fn(async (url, opts = {}) => { calls.push({ url, method: opts.method || 'GET' }); throw Object.assign(new Error('offline'), { status: 0 }); }) }));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: { id: 'c1', role: 'customer', name: 'NM' } }) }));
const profileStore = vi.hoisted(() => ({ data: null }));
vi.mock('../../lib/profileStore', async (orig) => ({
  ...(await orig()),
  useJobProfile: () => ({ loading: false, available: true, data: profileStore.data }),
  setJobProfile: vi.fn(), setPrivacy: vi.fn(), flushJobProfile: vi.fn(),
}));
vi.mock('../../lib/customerStore', async (orig) => ({
  ...(await orig()),
  useMe: () => ({ loading: false, account: { name: 'NM', email: 'login@example.com', phone: '7777777777' }, resumes: [] }),
  addResume: vi.fn(() => 'r9'), openInBuilder: vi.fn(), setResumeData: vi.fn(), updateResume: vi.fn(),
}));
vi.mock('../me/shared', async (orig) => ({ ...(await orig()), downloadResume: vi.fn(async () => true) }));

const { default: ReadyWizard } = await import('./ReadyWizard');
const PS = await import('../../lib/profileStore');
const CS = await import('../../lib/customerStore');
const { downloadResume } = await import('../me/shared');
const { normalizeProfile } = await import('../../lib/jobProfile');
const { sampleById } = await import('../../lib/readyResumes');
const { default: ResumePreview } = await import('../builder/ResumePreview');
const { designOf } = await import('../builder/design');

const PROFILE = normalizeProfile({
  personal: { name: 'Ravi Teja', email: 'ravi.teja@example.com', phone: '+919876543210', location: 'Hyderabad', level: '' },
  links: { linkedin: '', github: '', portfolio: '' },
  edu: [{ institution: 'Lakeview Engineering College', degree: 'B.Com', field: 'Accounting', from: '2022-06', to: '2025-04', current: false, grade: '8.1 CGPA' }],
  hobbies: 'Chess',
  summaries: [{ id: 's1', name: 'Main', text: 'A summary from the profile.' }],
});
const WEAK = 'I hesitate to speak up in meetings, so I now volunteer to present every week.';

let where = '';
function Where() { where = useLocation().pathname; return null; }
let box; let root;
function mount(s = sampleById('bcom-accounting-finance')) {
  box = document.createElement('div');
  document.body.appendChild(box);
  root = createRoot(box);
  act(() => root.render(<MemoryRouter initialEntries={['/me/templates']}><Where /><Routes><Route path="*" element={<ReadyWizard s={s} onExit={() => {}} />} /></Routes></MemoryRouter>));
}
const $ = (id) => box.querySelector(`[data-testid="${id}"]`);
const type = (id, v) => {
  const el = $(id);
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  act(() => { Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); });
};
const click = (id) => act(() => { $(id).click(); });
const chip = (testid, text) => [...box.querySelectorAll(`[data-testid="${testid}"] button`)].find((b) => b.textContent === text);
const toStep3 = () => { type('ready-linkedin', 'linkedin.com/in/ravi-teja'); click('ready-next'); click('ready-next'); };
const flush = () => act(async () => { await new Promise((r) => setTimeout(r, 0)); });

beforeEach(() => { calls.length = 0; profileStore.data = PROFILE; vi.clearAllMocks(); });
afterEach(() => { act(() => root.unmount()); box.remove(); });

const profileWrites = () => [
  ...PS.setJobProfile.mock.calls, ...PS.setPrivacy.mock.calls, ...PS.flushJobProfile.mock.calls,
  ...calls.filter((c) => c.url.startsWith('/api/me/job-profile') && c.method !== 'GET'),
];

/** Steps 1 to 4 with a valid LinkedIn link; extra(step) types more on a step first. */
function walk(extra = {}) {
  extra[1]?.();
  type('ready-linkedin', 'https://www.linkedin.com/in/ravi-teja');
  click('ready-next');
  extra[2]?.(); click('ready-next');
  extra[3]?.(); click('ready-next');
  extra[4]?.(); click('ready-next');
}

describe('Use this resume: the four steps', () => {
  it('starts every box from the Job Profile, not the login account or a sample person', () => {
    mount();
    expect($('ready-name').value).toBe('Ravi Teja');
    expect($('ready-email').value).toBe('ravi.teja@example.com');
    expect($('ready-phone').value).toBe('98765 43210');
    expect($('ready-city').value).toBe('Hyderabad');
    expect($('ready-level').value).toBe('Fresher (0–1 yr)'); // no level in the profile: a ready resume is for freshers
    expect($('ready-from-profile').textContent).toContain('your Job Profile stays as it is');
    expect(box.innerHTML).not.toMatch(/77777|login@example\.com|asuraa|saivarsha/);
    type('ready-linkedin', 'linkedin.com/in/ravi-teja'); click('ready-next');
    expect($('ready-college').value).toBe('Lakeview Engineering College');
    expect($('ready-degree').value).toBe('B.Com');
    expect($('ready-branch').value).toBe('Accounting');
    expect([$('ready-from').value, $('ready-to').value, $('ready-grade').value]).toEqual(['2022', '2025', '8.1 CGPA']);
    click('ready-next');
    expect($('ready-summary').value).toBe(sampleById('bcom-accounting-finance').objective.replace('B.Com (Accounting & Finance)', 'B.Com (Accounting)'));
    expect($('sample-badge')).not.toBeNull(); // the template's objective, filled with their degree and branch
  });

  it('LinkedIn is required and must be a linkedin.com/in/ profile link', () => {
    mount();
    click('ready-next');
    expect($('ready-step').textContent).toContain('Step 1 of 4');
    expect(box.textContent).toContain('Add your LinkedIn profile link');
    for (const bad of ['linkedin.com/company/acme', 'ravi-teja', 'https://linkedin.com/feed/']) {
      type('ready-linkedin', bad); click('ready-next');
      expect($('ready-step').textContent, bad).toContain('Step 1 of 4');
      expect(box.textContent).toContain('linkedin.com/in/your-name');
    }
    type('ready-linkedin', 'www.linkedin.com/in/ravi-teja'); click('ready-next');
    expect($('ready-step').textContent).toContain('Step 2 of 4');
  });

  it('never writes the Job Profile: not while filling in, not on save, not on download or Edit more in builder', async () => {
    mount();
    walk({ 1: () => type('ready-city', 'Guntur'), 3: () => type('ready-work-title', 'Ratio analysis of a listed company'), 4: () => type('ready-weakness', WEAK) });
    expect($('ready-done')).not.toBeNull();
    expect(CS.addResume).toHaveBeenCalledTimes(1);
    click('ready-pdf'); await flush();
    click('ready-builder');
    expect(profileWrites()).toEqual([]);
    expect(PS.setJobProfile).not.toHaveBeenCalled();
  });

  it('no ready resume code can write the Job Profile (it only reads it)', () => {
    const src = (f) => readFileSync(fileURLToPath(new URL(f, import.meta.url)), 'utf8');
    for (const f of ['./ReadyWizard.jsx', './ReadyResumes.jsx', '../me/MeTemplates.jsx', '../../lib/readyResumes.js', '../../lib/readySample.js']) {
      expect(src(f), f).not.toMatch(/setJobProfile|setPrivacy|flushJobProfile|mergeIntoProfile|resumeToProfileParts|saveEntryToProfile|api\/me\/job-profile/);
    }
  });

  it('downloads the PDF and the Word file from the result without opening the builder', async () => {
    mount();
    walk({ 3: () => { type('ready-work-title', 'Ratio analysis of a listed company'); type('ready-summary', 'My own objective for accounts roles.'); } });
    expect($('ready-sample-left')).toBeNull();
    click('ready-pdf'); await flush();
    click('ready-docx'); await flush();
    expect(downloadResume.mock.calls.map((c) => [c[1], c[4]])).toEqual([['pdf', 'r9'], ['docx', 'r9']]);
    expect(downloadResume.mock.calls[0][0].personal.name).toBe('Ravi Teja');
    expect(where).toBe('/me/templates');
    expect(CS.openInBuilder).not.toHaveBeenCalled();
    click('ready-builder'); // only when chosen
    expect(CS.openInBuilder).toHaveBeenCalledWith('r9');
    expect(where).toBe('/builder');
  });

  it('keeps the weakness with the saved resume record for mock interviews, and never prints it', async () => {
    mount();
    walk({ 4: () => type('ready-weakness', WEAK) });
    const [, data, extra] = CS.addResume.mock.calls[0];
    expect(extra).toEqual({ prep: { weakness: WEAK, purpose: 'mock_interview' } });
    expect(JSON.stringify(data)).not.toContain('hesitate');
    expect($('ready-result').textContent).not.toContain('hesitate');
    expect($('ready-weakness-kept')).not.toBeNull();
    click('ready-pdf'); click('ready-ask-anyway'); await flush();
    click('ready-docx'); click('ready-ask-without'); await flush();
    for (const c of downloadResume.mock.calls) expect(JSON.stringify(c), c[1]).not.toContain('hesitate');
  });

  it('marks guide text "Sample - replace this"; a download lists it first and can leave it out or go back', async () => {
    profileStore.data = normalizeProfile({ personal: { name: 'Ravi Teja', email: 'ravi.teja@example.com', phone: '9876543210' } });
    mount();
    walk({ 2: () => type('ready-college', 'Lakeview College') });
    expect($('ready-sample-left').textContent).toContain('Career objective');
    expect($('ready-sample-left').textContent).toContain('Project');
    expect(box.querySelectorAll('[data-testid="ready-result"] [data-testid="sample-mark"]')).toHaveLength(2);
    click('ready-pdf');
    expect(downloadResume).not.toHaveBeenCalled(); // asked first
    expect($('ready-sample-ask').textContent).toContain('Career objective');
    click('ready-ask-without'); await flush();
    const sent = downloadResume.mock.calls[0][0];
    expect(sent.summary).toBe(''); expect(sent.proj).toEqual([]);
    click('ready-docx'); click('ready-ask-back');
    expect($('ready-step').textContent).toContain('Step 3 of 4');
    expect($('sample-badge')).not.toBeNull();
    type('ready-work-title', 'Ratio analysis of a listed company'); type('ready-summary', 'My own objective.');
    click('ready-next'); click('ready-next');
    expect(CS.addResume).toHaveBeenCalledTimes(1); // the same resume changes
    expect(CS.setResumeData).toHaveBeenCalledWith('r9', expect.objectContaining({ summary: 'My own objective.' }));
    expect($('ready-sample-left')).toBeNull();
    expect(box.querySelectorAll('[data-testid="sample-mark"]')).toHaveLength(0);
  });

  it('the marker is only on screens that ask for it (the builder, the result), never in a plain render', () => {
    const s = sampleById('bcom-accounting-finance');
    mount(s);
    walk({});
    const data = CS.addResume.mock.calls[0][1];
    const plain = document.createElement('div'); document.body.appendChild(plain);
    const r2 = createRoot(plain);
    act(() => r2.render(<ResumePreview data={data} design={designOf(data)} loadFonts={false} />));
    expect(plain.textContent).not.toContain('Sample - replace this');
    expect(plain.textContent).toContain(data.proj[0].title);
    act(() => r2.unmount()); plain.remove();
  });
});

describe('Use this resume: pre-fill from the Job Profile', () => {
  const ece = sampleById('btech-ece');
  const withSkills = (value, extra = {}) => normalizeProfile({
    personal: { name: 'Ravi Teja', email: 'ravi.teja@example.com', phone: '+919876543210', level: 'Senior (6–10 yrs)' },
    edu: [{ institution: 'JNTU', degree: 'B.Tech', field: 'ECE', from: '2021-08', to: '2025-05' }],
    skillGroups: [{ id: 'core', label: 'Core', value }], ...extra,
  });

  it('Job Profile skills are suggestion chips under "From your Job Profile", none ticked; only ticked ones print, under Other skills', () => {
    profileStore.data = withSkills('FastAPI., FastAPI, Python, Machine, Learning, Machine Learning, Docker');
    mount(ece);
    toStep3();
    const box3 = $('ready-profile-skills');
    expect(box3.textContent).toContain('From your Job Profile');
    const names = [...box3.querySelectorAll('[data-testid="ready-profile-skill-chips"] button')].map((b) => b.textContent);
    expect(names).toEqual(['FastAPI', 'Machine Learning', 'Docker']); // one FastAPI, no full stop; Python is in the template as "Python (basics)"
    expect([...box3.querySelectorAll('button')].every((b) => b.getAttribute('aria-pressed') === 'false')).toBe(true);
    act(() => chip('ready-profile-skill-chips', 'Docker').click());
    expect(chip('ready-profile-skill-chips', 'Docker').getAttribute('aria-pressed')).toBe('true');
    click('ready-next'); click('ready-next');
    const data = CS.addResume.mock.calls[0][1];
    expect(data.skillGroups.at(-1)).toMatchObject({ label: 'Other skills', value: 'Docker' });
    expect(JSON.stringify(data.skillGroups)).not.toMatch(/FastAPI|Machine Learning/);
    expect(profileWrites()).toEqual([]);
  });

  it('at most 10 profile skills can be ticked, with a note when the limit is reached', () => {
    const many = Array.from({ length: 12 }, (_, i) => `Tool ${String.fromCharCode(65 + i)}`);
    profileStore.data = withSkills(many.join(', '));
    mount(ece);
    toStep3();
    expect($('ready-skill-limit')).toBeNull();
    many.slice(0, 10).forEach((x) => act(() => chip('ready-profile-skill-chips', x).click()));
    expect($('ready-skill-limit').textContent).toContain('You have picked 10');
    expect(chip('ready-profile-skill-chips', many[10]).disabled).toBe(true);
    act(() => chip('ready-profile-skill-chips', many[10]).click());
    click('ready-next'); click('ready-next');
    expect(CS.addResume.mock.calls[0][1].skillGroups.at(-1).value.split(', ')).toEqual(many.slice(0, 10));
  });

  it('the career objective starts as the template text (sample); the profile summary is a choice that toggles back', () => {
    profileStore.data = withSkills('Go', { summaries: [{ id: 's1', name: 'Main', text: 'My summary from the profile.' }] });
    mount(ece);
    toStep3();
    expect($('ready-summary').value).toBe(ece.objective);
    expect($('sample-badge')).not.toBeNull();
    expect($('ready-summary-switch').textContent).toBe('Use my Job Profile summary instead');
    click('ready-summary-switch');
    expect($('ready-summary').value).toBe('My summary from the profile.');
    expect($('sample-badge')).toBeNull(); // their own text is not sample
    expect($('ready-summary-switch').textContent).toBe('Use the template objective');
    click('ready-summary-switch');
    expect($('ready-summary').value).toBe(ece.objective);
    expect($('sample-badge')).not.toBeNull();
    click('ready-summary-switch');
    type('ready-summary', 'My summary, made shorter.');
    click('ready-next'); click('ready-next');
    const data = CS.addResume.mock.calls[0][1];
    expect(data.summary).toBe('My summary, made shorter.');
    expect($('ready-sample-left')?.textContent || '').not.toContain('Career objective');
    expect(profileWrites()).toEqual([]);
  });

  it('no profile summary: no switch button', () => {
    profileStore.data = withSkills('Go');
    mount(ece);
    toStep3();
    expect($('ready-summary-switch')).toBeNull();
  });

  it('a fresher template starts at Fresher even when the profile says another level; it can still be changed', () => {
    profileStore.data = withSkills('Go');
    mount(ece);
    expect($('ready-level').value).toBe('Fresher (0–1 yr)');
    act(() => { const el = $('ready-level'); el.value = 'Junior (1–3 yrs)'; el.dispatchEvent(new Event('change', { bubbles: true })); });
    expect($('ready-level').value).toBe('Junior (1–3 yrs)');
    walk({});
    expect(CS.addResume.mock.calls[0][1].personal.level).toBe('Junior (1–3 yrs)');
  });
});
