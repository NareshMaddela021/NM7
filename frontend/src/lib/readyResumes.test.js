import { describe, expect, it } from 'vitest';
import { blankAnswers, demoResume, FILTERS, readyResume, sampleById, sampleName, searchSamples, SAMPLES } from './readyResumes';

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
  it('names samples "[Course] · [Specialization], Fresher"', () => {
    expect(sampleName(s)).toBe('B.Com · Accounting & Finance, Fresher');
  });
  it('copies the sample project, certificates and hobbies; the internship only when filled in', () => {
    const a = { ...blankAnswers(s, { name: 'Ravi Kumar', email: 'ravi@example.com' }), phone: '9000000000', city: 'Guntur', college: 'ABC College' };
    const d = readyResume(s, a);
    expect(d.personal).toMatchObject({ name: 'Ravi Kumar', phone: '+91 9000000000', location: 'Guntur', headline: s.headline });
    expect(d.proj).toHaveLength(1); expect(d.proj[0].title).toContain('Financial statement analysis');
    expect(d.certs.map((c) => c.name)).toEqual(s.certificates.filter((c) => !/\[/.test(c)));
    expect(d.hobbies).toBe(s.hobbies.join(', ')); expect(d.hidden.hobbies).toBe(false);
    expect(d.exp).toEqual([]); expect(d.hidden.exp).toBe(true); expect(d.ach).toEqual([]);
    expect(d.readyIntern).toMatchObject({ role: 'Accounts Intern', lines: s.internship.lines });
    expect(d.langs).toEqual([]); expect(d.hidden.langs).toBe(true);
    expect(d.edu).toHaveLength(1); expect(d.edu[0].courses).toContain('GST');
    expect(d.order[d.order.length - 1]).toBe('decl');
    expect(d.decl).toMatchObject({ place: 'Guntur', name: 'Ravi Kumar' });
    expect(JSON.stringify(d)).not.toMatch(/Sai Varsha|saivarsha/);
  });
  it('every sample (all 43) makes a resume with objective, education, skills, project, certificates and hobbies', () => {
    expect(SAMPLES).toHaveLength(43);
    for (const x of SAMPLES) {
      const d = readyResume(x, { ...blankAnswers(x, { name: 'Ravi Kumar' }), college: 'ABC College', city: 'Guntur' });
      const why = x.id;
      expect(d.summary.trim(), why).toBeTruthy();
      expect(d.edu[0].institution, why).toBe('ABC College'); expect(d.edu[0].courses.length, why).toBeGreaterThan(0);
      expect(d.skillGroups.length, why).toBeGreaterThan(0);
      expect(d.proj.length, why).toBe(1); expect(d.proj[0].title, why).toBeTruthy(); expect(d.proj[0].description, why).toBeTruthy();
      expect(d.titles.proj, why).toBe(x.projectLabel || 'Project');
      const certs = (x.certificates || []).filter((c) => !/\[/.test(c));
      expect(certs.length, why).toBeGreaterThan(0);
      expect(d.certs.map((c) => c.name), why).toEqual(certs);
      expect(d.hobbies, why).toBeTruthy(); expect(d.hidden.hobbies, why).toBe(false);
      expect(d.exp, why).toEqual([]); // no placeholder internship lines in the resume
      expect(d.certs.some((c) => /\[/.test(c.name)), why).toBe(false);
      expect(d.hidden.langs, why).toBe(true);
      expect(d.order.at(-1), why).toBe('decl');
    }
  });
  it('adds ticked sections, at most 4 hobbies', () => {
    const a = blankAnswers(s, { name: 'Ravi' });
    a.project.on = true; a.intern = { ...a.intern, on: true, company: 'XYZ & Co', city: 'Guntur' };
    a.certs = ['Advanced Excel']; a.hobbies = ['Chess', 'Yoga', 'Cricket', 'Music', 'Dance'];
    const d = readyResume(s, a);
    expect(d.proj[0].title).toContain('Financial statement analysis');
    expect(d.exp[0]).toMatchObject({ company: 'XYZ & Co', employmentType: 'Internship', role: 'Accounts Intern' });
    expect(d.hobbies.split(', ')).toHaveLength(4);
  });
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
  it('uses the sample labels for project and internship, and adds a portfolio link', () => {
    const s = sampleById('bed');
    const a = blankAnswers(s, { name: 'Ravi' }); a.project = { ...a.project, on: true, title: 'ZP High School, Guntur' };
    expect(readyResume(s, a).titles.proj).toBe('Teaching practice');
    const dip = sampleById('diploma-mech');
    const b = blankAnswers(dip, { name: 'Ravi' }); b.intern = { ...b.intern, on: true, company: 'ABC Works' };
    expect(readyResume(dip, b).titles.exp).toBe('Apprenticeship / training');
    expect(readyResume(sampleById('bcom-general'), blankAnswers(sampleById('bcom-general'))).titles).toMatchObject({ exp: 'Internship', proj: 'Project' });
    const des = sampleById('bdes'); const c = { ...blankAnswers(des), link: 'behance.net/ravi' };
    expect(readyResume(des, c).links.portfolio).toBe('behance.net/ravi');
    expect(readyResume(sampleById('btech-cse'), { ...blankAnswers(sampleById('btech-cse')), link: 'x.com' }).links.portfolio).toBe('');
  });
  it('shows SSC (Class 10) and no Class 12 for diploma', () => {
    const s = sampleById('diploma-civil');
    const a = blankAnswers(s, { name: 'Ravi' });
    a.c12 = { skip: false, stream: 'MPC', board: 'State Board', year: '2021', pct: '80' };
    a.c10 = { skip: false, board: 'State Board', year: '2019', pct: '85' };
    const edu = readyResume(s, a).edu.map((e) => e.degree);
    expect(edu).toEqual(['Diploma', 'SSC (Class 10)']);
    expect(demoResume(s).edu.map((e) => e.degree)).toEqual(['Diploma', 'SSC (Class 10)']);
  });
  it('has no emoji or arrow symbols in the samples', () => {
    expect(JSON.stringify(SAMPLES)).not.toMatch(/[\u2190-\u21FF\u2700-\u27BF\u{1F300}-\u{1FAFF}]/u);
  });
});
