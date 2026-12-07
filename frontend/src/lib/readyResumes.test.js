import { describe, expect, it } from 'vitest';
import { demoResume, FILTERS, isFresherSample, linkedinOk, MAX_SKILL_PICKS, objectiveOf, profileSkillSuggestions, readyAnswers, readyRecord, readyResume, sampleById, sampleName, searchSamples, SAMPLES, splitChips } from './readyResumes';
import { isSample, sampleParts, withoutSample } from './readySample';
import { normalizeProfile } from './jobProfile';
import { buildSections } from '../pages/builder/resumeModel';
import { designOf } from '../pages/builder/design';

const ids = (q, f) => searchSamples(q, f).map((s) => s.id);

describe('ready resumes search', () => {
  it('finds courses, short forms, typos and job words, closest first', () => {
    for (const q of ['B.Com', 'bcom', 'b.com', 'b com', 'accounts', 'tally', 'Accounts Executive', 'acounting']) expect(ids(q)[0]).toBe('bcom-accounting-finance');
    for (const q of ['ECE', 'ece', 'electronics', 'embeded', 'B.Tech ECE', 'vlsi']) expect(ids(q)[0]).toBe('btech-ece');
    for (const q of ['BBA', 'bba', 'sales', 'hr']) expect(ids(q)[0]).toBe('bba-general');
    expect(ids('marketing')[0]).toBe('bba-marketing'); expect(ids('hr')).toContain('bba-hr');
  });
  it('shows nothing for courses without a sample', () => {
    for (const q of ['nurse', 'pilot', 'dentist', 'zzzz']) expect(ids(q)).toEqual([]);
  });
  it('filters by the chips', () => {
    expect(ids('', 'commerce')).toEqual(['bcom-accounting-finance', 'bcom-general', 'bcom-banking', 'bcom-computers']);
    expect(ids('', 'diploma')).toEqual(['diploma-mech', 'diploma-electrical', 'diploma-civil', 'diploma-computer']);
    for (const [f] of FILTERS.filter(([k]) => k !== 'all')) expect(ids('', f)).not.toContain('any-degree');
    expect(ids('', 'all')).toContain('any-degree');
    expect(ids('', 'all')).toHaveLength(SAMPLES.length);
    expect(ids('bcom', 'engineering')).toEqual([]);
  });
});

describe('ready resume content', () => {
  const s = sampleById('bcom-accounting-finance');
  const mine = (x, extra = {}) => ({ ...readyAnswers(x, null, { name: 'Ravi Kumar', email: 'ravi@example.com' }), phone: '90000 00000', city: 'Guntur', college: 'ABC College', linkedin: 'linkedin.com/in/ravi', ...extra });
  it('names samples "[Course] · [Specialization], Fresher"', () => {
    expect(sampleName(s)).toBe('B.Com · Accounting & Finance, Fresher');
  });
  it('makes the resume from the answers; with no project of their own the sample project stays, marked as sample', () => {
    const d = readyResume(s, mine(s));
    expect(d.personal).toMatchObject({ name: 'Ravi Kumar', phone: '+91 90000 00000', location: 'Guntur', headline: s.headline, level: 'Fresher (0–1 yr)' });
    expect(d.links.linkedin).toBe('linkedin.com/in/ravi');
    expect(d.proj).toHaveLength(1); expect(d.proj[0].title).toContain('Financial statement analysis');
    expect(isSample(d, 'proj', d.proj[0])).toBe(true);
    expect(isSample(d, 'summary', d.summary)).toBe(true); // the template's career objective
    expect(sampleParts(d).map((x) => x.kind)).toEqual(['summary', 'proj']);
    expect(d.certs).toEqual([]); // only certifications they have
    expect(d.exp).toEqual([]); expect(d.hidden.exp).toBe(true); expect(d.ach).toEqual([]);
    expect(d.edu).toHaveLength(1); expect(d.edu[0]).toMatchObject({ institution: 'ABC College', degree: 'B.Com', field: 'Accounting & Finance' }); expect(d.edu[0].courses).toContain('GST');
    expect(d.skillGroups.map((g) => g.label)).toEqual(s.skills.map((g) => g.label));
    expect(d.order.at(-1)).toBe('decl');
    expect(d.decl).toMatchObject({ place: 'Guntur', name: 'Ravi Kumar' });
    expect(JSON.stringify(d)).not.toMatch(/Sai Varsha|saivarsha/);
  });
  it('their own project, internship, objective, skills, certificates, hobbies and strengths replace the sample', () => {
    const a = mine(s, { work: { kind: 'project', title: 'GST filing tracker in Excel', line: 'Tracked 40 invoices a month.' }, summary: 'My own objective.' });
    a.skillsOff = [`${s.skills[0].label.toLowerCase()}|journal entries`]; a.skillsOwn = ['Zoho Books'];
    a.skillsSuggest = ['Power BI', 'SAP FICO']; // suggestions only print when ticked
    a.certs = ['Advanced Excel', 'My own course']; a.hobbies = ['Chess', 'Yoga', 'Cricket', 'Music', 'Dance']; a.strengths = ['A', 'B', 'C', 'D', 'E', 'F'];
    const d = readyResume(s, a);
    expect(sampleParts(d)).toEqual([]);
    expect(d.proj).toEqual([expect.objectContaining({ title: 'GST filing tracker in Excel', description: 'Tracked 40 invoices a month.' })]);
    expect(d.skillGroups[0].value).not.toContain('journal entries'); expect(d.skillGroups.at(-1)).toMatchObject({ label: 'Other skills', value: 'Zoho Books' });
    expect(d.certs.map((c) => c.name)).toEqual(['Advanced Excel', 'My own course']);
    expect(d.hobbies.split(', ')).toHaveLength(4); expect(d.strengths.split(', ')).toHaveLength(5);
    expect(d.hidden).toMatchObject({ hobbies: false, strengths: false });
    const intern = readyResume(s, mine(s, { work: { kind: 'internship', title: 'Accounts Intern, R K Rao', line: 'Entered vouchers.' } }));
    expect(intern.proj).toEqual([]); expect(intern.exp[0]).toMatchObject({ role: 'Accounts Intern, R K Rao', employmentType: 'Internship' }); expect(intern.hidden.exp).toBeFalsy();
  });
  it('an edit anywhere (the builder too) ends the sample mark; Download without them leaves those parts out', () => {
    const d = readyResume(s, mine(s));
    const edited = { ...d, proj: [{ ...d.proj[0], title: 'Ratio analysis of Infosys', description: 'Five ratios in Excel.' }] };
    expect(sampleParts(edited).map((x) => x.kind)).toEqual(['summary']);
    const out = withoutSample(d);
    expect(out.summary).toBe(''); expect(out.proj).toEqual([]); expect(out.sampleLeft).toBeUndefined();
    const items = buildSections(d, designOf(d)).main.flatMap((x) => x.items);
    expect(items.filter((it) => it.sample)).toHaveLength(2);
  });
  it('keeps the weakness out of the resume content (only in the record, for mock interviews)', () => {
    const r = readyRecord(s, mine(s, { weakness: 'I rush my answers, so I now pause and plan.' }));
    expect(r.prep).toEqual({ weakness: 'I rush my answers, so I now pause and plan.', purpose: 'mock_interview' });
    expect(JSON.stringify(r.data)).not.toContain('rush my answers');
    expect(readyRecord(s, mine(s)).prep).toBeNull();
  });
  it('every sample (all 43) makes a resume with objective, education, skills and a guide project', () => {
    expect(SAMPLES).toHaveLength(43);
    for (const x of SAMPLES) {
      const d = readyResume(x, mine(x));
      const why = x.id;
      expect(d.summary.trim(), why).toBeTruthy();
      expect(d.edu[0].institution, why).toBe('ABC College'); expect(d.edu[0].courses.length, why).toBeGreaterThan(0);
      expect(d.skillGroups.length, why).toBeGreaterThan(0);
      expect(d.proj.length, why).toBe(1); expect(d.proj[0].title, why).toBeTruthy(); expect(d.proj[0].description, why).toBeTruthy();
      expect(isSample(d, 'proj', d.proj[0]), why).toBe(true);
      expect(d.titles.proj, why).toBe(x.projectLabel || 'Project');
      expect(d.exp, why).toEqual([]);
      expect(d.hidden.langs, why).toBe(true);
      expect(d.order.at(-1), why).toBe('decl');
      expect(d.skillGroups.map((g) => g.value).join(', '), why).toBe(x.skills.map((g) => g.value).join(', ')); // all kept: the same text
    }
  });
  it('keeps commas inside brackets with their skill', () => {
    expect(splitChips('GST basics (invoices, GSTR-1 and GSTR-3B), TDS basics')).toEqual(['GST basics (invoices, GSTR-1 and GSTR-3B)', 'TDS basics']);
  });
});

describe('ready resume answers from the Job Profile', () => {
  const s = sampleById('btech-cse');
  const profile = normalizeProfile({
    personal: { name: 'Ravi Teja', email: 'ravi.teja@example.com', phone: '+919876543210', location: 'Hyderabad', level: 'Junior (1–3 yrs)' },
    links: { linkedin: 'https://www.linkedin.com/in/ravi-teja', github: 'github.com/ravi-teja', portfolio: 'raviteja.dev' },
    edu: [
      { institution: 'JNTU College of Engineering', degree: 'B.Tech', field: 'Computer Science', from: '2021-08', to: '2025-05', current: false, grade: '8.4 CGPA' },
      { institution: 'Sri Chaitanya', degree: 'Class 12', field: 'BIEAP', from: '', to: '2021-04', grade: '96%' },
      { institution: 'ZP High School', degree: 'SSC', field: 'BSEAP', from: '', to: '2019-04', grade: '9.8' },
    ],
    proj: [{ title: 'Bus pass app', description: 'Built it in React.\nUsed by 200 students.' }],
    skillGroups: [{ id: 'core', label: 'Core', value: 'Python, Go' }],
    certs: [{ name: 'AWS Cloud Practitioner' }], hobbies: 'Chess\nRunning', strengths: 'Quick learner, Team player',
    summaries: [{ id: 's1', name: 'Main', text: 'My summary from the profile.' }],
  }, { name: 'NM', email: 'login@example.com' });
  it('fills every step from the profile, not the account', () => {
    const a = readyAnswers(s, profile, { name: 'NM', email: 'login@example.com', phone: '7777777777' });
    expect(a).toMatchObject({
      name: 'Ravi Teja', email: 'ravi.teja@example.com', phone: '98765 43210', city: 'Hyderabad', level: 'Fresher (0–1 yr)', // a fresher template
      linkedin: 'https://www.linkedin.com/in/ravi-teja', github: 'github.com/ravi-teja', portfolio: 'raviteja.dev',
      college: 'JNTU College of Engineering', degree: 'B.Tech', branch: 'Computer Science', from: '2021', to: '2025', expected: false, grade: '8.4 CGPA',
      c12: { board: 'BIEAP', year: '2021', pct: '96' }, c10: { board: 'BSEAP', year: '2019', pct: '9.8' },
      work: { kind: 'project', title: 'Bus pass app', line: 'Built it in React.' },
      certs: ['AWS Cloud Practitioner'], hobbies: ['Chess', 'Running'], strengths: ['Quick learner', 'Team player'],
      summary: null, summaryFrom: 'template', profileSummary: 'My summary from the profile.', weakness: '',
    });
    expect(a.skillsSuggest).toEqual(['Go']); // Python is already one of the template's chips
    expect(a.skillsPicked).toEqual([]); expect(a.skillsOwn).toEqual([]); // suggestions, not ticked
    const d = readyResume(s, { ...a, summaryFrom: 'profile' });
    expect(d.summary).toBe('My summary from the profile.');
    expect(sampleParts(d)).toEqual([]);
    expect(d.personal.phone).toBe('+91 98765 43210');
    expect(d.edu.map((e) => e.degree)).toEqual(['B.Tech', 'Class 12', 'Class 10']);
  });
  it('without a profile: the account, a fresher level and empty boxes (no made-up contact details)', () => {
    const a = readyAnswers(s, null, { name: 'Asha', email: 'asha@example.com' });
    expect(a).toMatchObject({ name: 'Asha', email: 'asha@example.com', phone: '', city: '', level: 'Fresher (0–1 yr)', college: '', degree: 'B.Tech', branch: 'CSE', linkedin: '' });
  });
});

describe('LinkedIn link check', () => {
  it('accepts linkedin.com/in/<handle> with or without https:// and www', () => {
    for (const v of ['linkedin.com/in/ravi-kumar', 'www.linkedin.com/in/ravi-kumar', 'https://www.linkedin.com/in/ravi-kumar/', 'http://linkedin.com/in/ravi_k', 'https://in.linkedin.com/in/ravi']) expect(linkedinOk(v), v).toBe(true);
  });
  it('refuses anything else', () => {
    for (const v of ['', 'ravi', 'linkedin.com', 'linkedin.com/in/', 'linkedin.com/company/acme', 'https://linkedin.com/feed', 'facebook.com/in/ravi', 'linkedin.com/in/ravi kumar', 'linkedin.com.evil.io/in/ravi']) expect(linkedinOk(v), v).toBe(false);
  });
});

describe('ready resume previews', () => {
  it('fills each preview from its own course: no robot or embedded trainee outside ECE, achievements that fit', () => {
    const aiml = demoResume(sampleById('btech-cse-aiml'));
    expect(JSON.stringify(aiml)).not.toMatch(/Embedded|line-follower|8051/);
    expect(aiml.exp[0].role).toBe('CSE (AI & ML) Intern');
    for (const x of SAMPLES) {
      const d = demoResume(x);
      const ach = d.ach.map((a) => a.title).join(' ');
      if (x.filter !== 'commerce' && x.filter !== 'management') expect(ach, x.id).not.toMatch(/commerce/);
      if (x.id !== 'btech-ece') expect(JSON.stringify(d), x.id).not.toMatch(/line-follower|Embedded Systems Trainee|Lakeview Embedded Labs/);
    }
    expect(demoResume(sampleById('btech-mech')).ach[0].title).toMatch(/technical project expo/);
  });
  it('fills the list preview with the made-up person, phone masked, no brackets', () => {
    for (const x of SAMPLES) {
      const d = demoResume(x);
      expect(d.personal).toMatchObject({ name: 'Sai Varsha', phone: '+91 98XXX XXXXX', email: 'saivarsha@example.com' });
      const texts = []; const walk = (v) => (typeof v === 'string' ? texts.push(v) : v && typeof v === 'object' && Object.values(v).forEach(walk)); walk(d);
      expect(texts.filter((t) => /\[[^\]]*\]/.test(t))).toEqual([]);
    }
  });
});

describe('the 43 ready resumes', () => {
  it('has 43 samples with unique ids and every part filled', () => {
    expect(SAMPLES).toHaveLength(43);
    expect(new Set(SAMPLES.map((x) => x.id)).size).toBe(43);
    const filters = FILTERS.map(([k]) => k);
    for (const x of SAMPLES) {
      expect(x.headline, x.id).toBeTruthy(); expect(x.objective, x.id).toBeTruthy();
      expect(x.skills.length, x.id).toBeGreaterThan(0); expect(x.project?.title, x.id).toBeTruthy();
      expect(x.certificates.length, x.id).toBeGreaterThan(0); expect(x.hobbies.length, x.id).toBeGreaterThan(0);
      expect(x.college && x.university, x.id).toBeTruthy(); expect(filters, x.id).toContain(x.filter);
      expect(x.skills.map((g) => g.label.toLowerCase()), x.id).not.toContain('languages section');
    }
  });
  it('finds new courses by course, branch and job words', () => {
    expect(ids('cse')).toContain('btech-cse'); expect(ids('mech')).toContain('btech-mech'); expect(ids('mech')).toContain('diploma-mech');
    expect(ids('school teacher')[0]).toBe('bed'); expect(ids('llb')[0]).toBe('llb'); expect(ids('hotel management')[0]).toBe('bhm');
    expect(ids('polytechnic')).toHaveLength(4); expect(ids('bpo')[0]).toBe('any-degree');
  });
  it('uses the sample labels for project and internship, and keeps a portfolio link', () => {
    const s = sampleById('bed');
    const a = readyAnswers(s); a.work = { kind: 'project', title: 'ZP High School, Guntur', line: '' };
    expect(readyResume(s, a).titles.proj).toBe('Teaching practice');
    const dip = sampleById('diploma-mech');
    const b = readyAnswers(dip); b.work = { kind: 'internship', title: 'Trainee, ABC Works', line: '' };
    expect(readyResume(dip, b).titles.exp).toBe('Apprenticeship / training');
    expect(readyResume(sampleById('bcom-general'), readyAnswers(sampleById('bcom-general'))).titles).toMatchObject({ exp: 'Internship', proj: 'Project' });
    const des = sampleById('bdes'); const c = { ...readyAnswers(des), portfolio: 'behance.net/ravi' };
    expect(readyResume(des, c).links.portfolio).toBe('behance.net/ravi');
  });
  it('shows SSC (Class 10) and no Class 12 for diploma', () => {
    const s = sampleById('diploma-civil');
    const a = readyAnswers(s, null, { name: 'Ravi' });
    a.c12 = { board: 'State Board', year: '2021', pct: '80' };
    a.c10 = { board: 'State Board', year: '2019', pct: '85' };
    const edu = readyResume(s, a).edu.map((e) => e.degree);
    expect(edu).toEqual(['Diploma', 'SSC (Class 10)']);
    expect(readyResume(s, { ...a, schoolSkip: true }).edu.map((e) => e.degree)).toEqual(['Diploma']);
    expect(demoResume(s).edu.map((e) => e.degree)).toEqual(['Diploma', 'SSC (Class 10)']);
  });
  it('has no emoji or arrow symbols in the samples', () => {
    expect(JSON.stringify(SAMPLES)).not.toMatch(/[\u2190-\u21FF\u2700-\u27BF\u{1F300}-\u{1FAFF}]/u);
  });
});

describe('ready resume pre-fill: Job Profile skills, career objective, experience level', () => {
  const ece = sampleById('btech-ece');
  const prof = (skills, extra = {}) => normalizeProfile({ personal: { name: 'Ravi Teja', level: 'Mid (3–6 yrs)' }, skillGroups: [{ id: 'core', label: 'Core', value: skills }], ...extra });
  const suggest = (skills) => profileSkillSuggestions(ece, { skillGroups: [{ id: 'core', label: 'Core', value: skills }] });

  it('profile skills the template lacks are suggestions, not ticked, and print only when ticked, under Other skills', () => {
    const a = readyAnswers(ece, prof('FastAPI, Docker, Embedded C'));
    expect(a.skillsSuggest).toEqual(['FastAPI', 'Docker']); // Embedded C is in the template
    expect(a.skillsPicked).toEqual([]);
    const none = readyResume(ece, a);
    expect(none.skillGroups.map((g) => g.label)).not.toContain('Other skills');
    expect(JSON.stringify(none.skillGroups)).not.toMatch(/FastAPI|Docker/);
    const one = readyResume(ece, { ...a, skillsPicked: ['Docker'] });
    expect(one.skillGroups.at(-1)).toMatchObject({ label: 'Other skills', value: 'Docker' });
    expect(JSON.stringify(one.skillGroups)).not.toContain('FastAPI');
  });

  it('no more than 10 ticked skills print', () => {
    const many = Array.from({ length: 12 }, (_, i) => `Skill ${String.fromCharCode(65 + i)}`);
    expect(MAX_SKILL_PICKS).toBe(10);
    const d = readyResume(ece, { ...readyAnswers(ece, null), skillsPicked: many });
    expect(d.skillGroups.at(-1).value.split(', ')).toEqual(many.slice(0, 10));
  });

  it('cleans the suggestions: one spelling, no trailing full stops, nothing the template covers', () => {
    expect(suggest('FastAPI., FastAPI, fastapi, Docker.')).toEqual(['FastAPI', 'Docker']);
    // "Python (basics)", "MATLAB" and "Arduino" are template chips: compared without the bracket part, case or punctuation
    expect(suggest('Python, python., MATLAB, arduino, Python (advanced), Git')).toEqual(['Git']);
    for (const x of suggest('FastAPI., Docker., Data Analysis.')) expect(x).not.toMatch(/\.$/);
  });

  it('broken fragments from old copies are joined back or dropped when the profile has the full phrase; others stay', () => {
    expect(suggest('Machine, Learning, Feature, Engineering, Data, Visualization, Machine Learning, Feature Engineering, Data Visualization'))
      .toEqual(['Machine Learning', 'Feature Engineering', 'Data Visualization']);
    expect(suggest('Data Visualization, Data, Tableau')).toEqual(['Data Visualization', 'Tableau']);
    expect(suggest('Feature Engineering, Machine, Learning, SQL')).toEqual(['Feature Engineering', 'Machine', 'Learning', 'SQL']); // no full phrase: as they are
    expect(profileSkillSuggestions(ece, { skillGroups: [{ id: 'a', label: 'A', value: 'Machine, Learning, Docker' }, { id: 'b', label: 'B', value: 'Machine Learning' }] }))
      .toEqual(['Machine Learning', 'Docker']);
  });

  it('the career objective starts as the template objective (sample), with their degree and branch', () => {
    const a = readyAnswers(ece, prof('Go', { summaries: [{ id: 's1', name: 'Main', text: 'My own summary.' }], edu: [{ institution: 'JNTU', degree: 'B.E.', field: 'Electronics', from: '2021-08', to: '2025-05' }] }));
    expect(a.summaryFrom).toBe('template'); expect(a.profileSummary).toBe('My own summary.');
    const d = readyResume(ece, a);
    expect(d.summary).toBe(objectiveOf(ece, a));
    expect(d.summary.startsWith('B.E. Electronics graduate')).toBe(true);
    expect(sampleParts(d).map((x) => x.kind)).toContain('summary');
    const mine = readyResume(ece, { ...a, summaryFrom: 'profile' });
    expect(mine.summary).toBe('My own summary.');
    expect(sampleParts(mine).map((x) => x.kind)).not.toContain('summary');
    expect(readyResume(ece, { ...a, summaryFrom: 'profile', profileEdit: 'Edited summary.' }).summary).toBe('Edited summary.');
    expect(readyResume(ece, { ...a, summary: 'Edited objective.' }).summary).toBe('Edited objective.');
    // their own wording of the template's branch does not change the template's text
    expect(objectiveOf(ece, { degree: 'B.Tech', branch: 'ECE' })).toBe(ece.objective);
    expect(objectiveOf(ece, { degree: 'B.Tech', branch: 'Electronics and Communication Engineering' })).toBe(ece.objective);
  });

  it('every ready resume is a fresher template, so the level starts at Fresher whatever the profile says', () => {
    for (const x of SAMPLES) expect(isFresherSample(x), x.id).toBe(true);
    expect(readyAnswers(ece, prof('Go')).level).toBe('Fresher (0–1 yr)');
    expect(isFresherSample({ ...ece, level: 'Junior (1–3 yrs)' })).toBe(false);
    expect(readyAnswers({ ...ece, level: 'Junior (1–3 yrs)' }, prof('Go')).level).toBe('Mid (3–6 yrs)');
  });
});
