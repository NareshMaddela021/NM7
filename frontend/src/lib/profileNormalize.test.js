// Job Profile copy: the same clean-up on every path between a resume and the profile ("Copy from one of my resumes",
// "Upload my old resume", "Import from photos" and "Fill these into my resume"). One test per problem found on a real
// profile; all data here is made up.
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { blankResume } from './customerStore';
import { fillResumeFromProfile, mergeIntoProfile, normalizeProfile, resumeToProfileParts } from './jobProfile';
import { parseResume } from './import/resume';
import { reviewToResume, toReview } from './photoImport';
import { isPlaceholder, normPhone, splitSkillText } from './profileNormalize';
import { SchemaField } from '../pages/builder/Fields';

const user = { name: 'Test User', email: '', phone: '' };
const emptyP = () => normalizeProfile(null, user);
const resume = (patch) => ({ ...blankResume({ name: '' }), ...patch });
const copy = (p, d) => mergeIntoProfile(p, resumeToProfileParts(d));
/** Lines as the PDF reader gives them; "#" marks a heading. */
const lines = (rows) => rows.map((t, i) => ({ text: t.replace('#', ''), size: t.startsWith('#') ? 12 : 10, bold: t.startsWith('#'), x: 50, y: 40 + i * 14, page: 1 }));
const skillsOf = (p) => Object.fromEntries(p.skillGroups.filter((g) => g.value).map((g) => [g.label, g.value]));

describe('Job Profile copy clean-up', () => {
  it('1. multi-word skills are never split at a line wrap', () => {
    // a resume whose skill box holds wrapped lines
    const { profile } = copy(emptyP(), resume({ skillGroups: [{ id: 'g1', label: 'Data', value: 'Python, Machine\nLearning, Feature\nEngineering;\nAdvanced\nExcel' }] }));
    expect(skillsOf(profile).Data).toBe('Python, Machine Learning, Feature Engineering, Advanced Excel');
    // an uploaded file whose skills line wraps
    const R = parseResume(lines(['Test User', 'test.user@mail.test', '#Skills', 'Languages: Python, SQL, Machine', 'Learning, Feature', 'Engineering', 'Tools: Advanced', 'Excel, Git']));
    expect(R.data.skillGroups.map((g) => [g.label, g.value])).toEqual([['Languages', 'Python, SQL, Machine Learning, Feature Engineering'], ['Tools', 'Advanced Excel, Git']]);
    // one skill per line (no commas at all) stays one skill per line
    expect(splitSkillText('Python\nSQL\nPower BI')).toEqual(['Python', 'SQL', 'Power BI']);
    expect(splitSkillText('Machine\nLearning, SQL')).toEqual(['Machine Learning', 'SQL']);
  });

  it('2. duplicates go (case and punctuation ignored), trailing full stops go, ". Capital" separates', () => {
    expect(splitSkillText('FastAPI, FastAPI., Advanced Excel, advanced excel, MIS Reporting., PostgreSQL. JSON')).toEqual(['FastAPI', 'Advanced Excel', 'MIS Reporting', 'PostgreSQL', 'JSON']);
    expect(splitSkillText('Node.js, ASP.NET, Vue.js, Tools e.g. Jira, Python (Pandas, NumPy)')).toEqual(['Node.js', 'ASP.NET', 'Vue.js', 'Tools e.g. Jira', 'Python (Pandas, NumPy)']);
    const { profile } = copy(emptyP(), resume({ skillGroups: [{ id: 'g1', label: 'Tech', value: 'FastAPI, FastAPI.' }, { id: 'g2', label: 'Office', value: 'Advanced Excel, Advanced Excel' }] }));
    expect(skillsOf(profile)).toEqual({ Tech: 'FastAPI', Office: 'Advanced Excel' });
  });

  it('3. skills stay in the resume\'s own categories; same-name categories merge', () => {
    const d = resume({ skillGroups: [
      { id: 'core', label: 'Programming', value: 'Python, SQL' },
      { id: 'frameworks', label: 'AI / ML', value: 'LlamaIndex, Hugging Face' },
      { id: 'tools', label: 'Databases', value: 'MySQL, PostgreSQL' },
      { id: 'soft', label: 'Tools', value: 'Git, Google Colab' },
      { id: 'g9', label: 'soft  skills', value: 'Teamwork' },
      { id: 'g10', label: 'Soft Skills', value: 'Communication' },
    ] });
    const { profile } = copy(emptyP(), d);
    expect(skillsOf(profile)).toEqual({ Programming: 'Python, SQL', 'AI / ML': 'LlamaIndex, Hugging Face', Databases: 'MySQL, PostgreSQL', Tools: 'Git, Google Colab', 'Soft Skills / Domains': 'Teamwork, Communication' });
    expect(profile.skillGroups.filter((g) => /soft/i.test(g.label))).toHaveLength(1);
    // an uploaded file: a one-skill category keeps its name, and nothing is sorted into Core
    const R = parseResume(lines(['Test User', 'test.user@mail.test', '#Skills', 'AI/ML: LangChain, LlamaIndex,', 'Hugging Face', 'Databases: MySQL', 'Soft Skills: Teamwork', 'Soft skills: Communication']));
    expect(R.data.skillGroups.map((g) => [g.label, g.value])).toEqual([['AI/ML', 'LangChain, LlamaIndex, Hugging Face'], ['Databases', 'MySQL'], ['Soft Skills', 'Teamwork, Communication']]);
  });

  it('4. Present / Current / Till date / Now / Ongoing mean "I currently work here" with no end date', () => {
    const ends = ['Present', 'current', 'Till date', 'NOW', 'ongoing'];
    const { profile } = copy(emptyP(), resume({ exp: ends.map((to, i) => ({ company: `Company ${i}`, role: 'Analyst', from: '2026-08', to, current: false, description: '' })) }));
    expect(profile.exp.map((e) => [e.current, e.to])).toEqual(ends.map(() => [true, '']));
    const whole = copy(emptyP(), resume({ exp: [{ company: 'Acme', role: 'Analyst', from: 'Aug 2026 - Present', to: '', current: false }] })).profile.exp[0];
    expect(whole).toMatchObject({ from: '2026-08', to: '', current: true });
    const photo = toReview({ personal: {}, experience: [{ role: 'Driver', company: 'Test Transports', from: '2020', to: 'Ongoing', lines: [] }] });
    expect(reviewToResume(photo, blankResume({})).exp[0]).toMatchObject({ current: true, to: '' });
  });

  it('5. separators and spaces are trimmed at both ends of text fields', () => {
    const { profile } = copy(emptyP(), resume({
      personal: { ...blankResume({}).personal, name: 'Test User  ', headline: ' Data Analyst · ' },
      exp: [{ company: 'Acme Corp | ', role: 'Data Analyst · ', from: '2024-01', to: '2025-01', current: false, description: '' }],
      edu: [{ institution: 'Test Institute of Technology ', degree: '- B.Tech,', from: '', to: '2024', current: false }],
    }));
    const p = emptyP(); p.personal.name = '';
    const fresh = copy(p, resume({ personal: { ...blankResume({}).personal, name: 'Test User  ' } })).profile;
    expect(fresh.personal.name).toBe('Test User');
    expect(profile.personal.headline).toBe('Data Analyst');
    expect(profile.exp[0]).toMatchObject({ role: 'Data Analyst', company: 'Acme Corp' });
    expect(profile.edu[0]).toMatchObject({ institution: 'Test Institute of Technology', degree: 'B.Tech' });
  });

  it('6. Indian mobiles keep +91, other numbers stay; email case is never changed (and its box never capitalises)', () => {
    expect(normPhone('98765 43210')).toBe('+91 98765 43210');
    expect(normPhone('098765 43210')).toBe('+91 98765 43210');
    expect(normPhone('91 9876543210')).toBe('+91 98765 43210');
    expect(normPhone('+44 20 7946 0000')).toBe('+44 20 7946 0000');
    expect(normPhone('040 2345 6789')).toBe('040 2345 6789');
    const p = emptyP(); p.personal.phone = ''; p.personal.email = '';
    const { profile } = copy(p, resume({ personal: { ...blankResume({}).personal, email: 'test.user@mail.test', phone: '98765 43210' } }));
    expect(profile.personal).toMatchObject({ email: 'test.user@mail.test', phone: '+91 98765 43210' });
    // the other way: "Fill these into my resume"
    const back = fillResumeFromProfile(blankResume({}), { ...profile, personal: { ...profile.personal, phone: '98765 43210', email: 'test.user@mail.test' } });
    expect(back.personal).toMatchObject({ email: 'test.user@mail.test', phone: '+91 98765 43210' });
    // phone keyboards capitalise plain text boxes: email and link boxes say not to
    const html = renderToStaticMarkup(createElement(SchemaField, { field: { key: 'email', label: 'Email', type: 'email' }, idBase: 't', value: 'test.user@mail.test', onChange: () => {} }));
    expect(html).toMatch(/autoCapitalize="none"/i);
    expect(html).toMatch(/value="test\.user@mail\.test"/);
  });

  it('7. template placeholders are never imported', () => {
    expect(['[Company Name]', 'Your Name', 'Lorem ipsum dolor', 'sample@example.com', '98XXX XXXXX', '+91 XXXXX XXXXX'].every((v) => isPlaceholder(v))).toBe(true);
    expect(['Test User', 'Node.js', 'Max Planck Institute'].some((v) => isPlaceholder(v))).toBe(false);
    const p = emptyP(); p.personal.email = ''; p.personal.phone = ''; p.personal.name = '';
    const { profile } = copy(p, resume({
      personal: { ...blankResume({}).personal, name: 'Your Name', email: 'name@example.com', phone: '98XXX XXXXX' },
      proj: [{ title: 'Financial statement analysis of [Company Name]', description: '' }, { title: 'Sales Dashboard', description: 'Built it\n[Add a result here]' }],
      skillGroups: [{ id: 'g1', label: 'Skills', value: 'Python, [Skill 2]' }],
    }));
    expect(profile.personal).toMatchObject({ name: '', email: '', phone: '' });
    expect(profile.proj.map((x) => x.title)).toEqual(['Sales Dashboard']);
    expect(profile.proj[0].description).toBe('Built it');
    expect(skillsOf(profile)).toEqual({ Skills: 'Python' });
  });

  it('8. "only add what the profile doesn\'t have" compares cleaned values, so copying again adds nothing', () => {
    const first = resume({
      exp: [{ company: 'Acme Corp', role: 'Data Analyst', from: '2024-01', to: '', current: true, description: '' }],
      edu: [{ institution: 'Test University', degree: 'B.Tech', from: '', to: '2023', current: false }],
      proj: [{ title: 'Sales Dashboard', description: '' }], certs: [{ name: 'SQL Basics' }],
      skillGroups: [{ id: 'g1', label: 'Skills', value: 'FastAPI, Advanced Excel' }],
    });
    const again = resume({
      exp: [{ company: 'ACME Corp.', role: 'Data Analyst · ', from: '2024-01', to: 'Present', description: '' }],
      edu: [{ institution: 'Test University ', degree: 'B. Tech', from: '', to: '2023' }],
      proj: [{ title: 'Sales dashboard.', description: '' }], certs: [{ name: 'SQL basics' }],
      skillGroups: [{ id: 'g2', label: 'skills', value: 'fastapi., Advanced  Excel' }],
    });
    const { profile } = copy(emptyP(), first);
    const second = copy(profile, again);
    expect(second.added).toBe(0);
    expect(second.profile).toEqual(profile);
  });
});

describe('spot-check fixes', () => {
  it('returns the cleaned text of the skill it keeps', async () => {
    const { dedupeSkills } = await import('./profileNormalize');
    expect(dedupeSkills(['Python', 'python.', 'SQL ', ' SQL'])).toEqual(['Python', 'SQL']);
    expect(dedupeSkills(['Excel.', ' excel'])).toEqual(['Excel']);
  });
  it('leaves a made-up phone empty', async () => {
    const { normPhone } = await import('./profileNormalize');
    for (const p of ['77777 77777', '+91 99999 99999', '0000000000', '12345 67890', '+91 0123456789']) expect(normPhone(p)).toBe('');
    expect(normPhone('98765 43210')).toBe('+91 98765 43210');
    expect(normPhone('91234 56780')).toBe('+91 91234 56780');
  });
});
