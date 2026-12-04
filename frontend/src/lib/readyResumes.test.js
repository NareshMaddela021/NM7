import { describe, expect, it } from 'vitest';
import { blankAnswers, demoResume, readyResume, sampleById, sampleName, searchSamples, SAMPLES } from './readyResumes';

const ids = (q, f) => searchSamples(q, f).map((s) => s.id);

describe('ready resumes search', () => {
  it('finds courses, short forms, typos and job words, closest first', () => {
    for (const q of ['B.Com', 'bcom', 'b.com', 'b com', 'accounts', 'tally', 'Accounts Executive', 'acounting']) expect(ids(q)[0]).toBe('bcom-accounting-finance');
    for (const q of ['ECE', 'ece', 'electronics', 'embeded', 'B.Tech ECE', 'vlsi']) expect(ids(q)[0]).toBe('btech-ece');
    for (const q of ['BBA', 'bba', 'sales', 'hr', 'marketing']) expect(ids(q)[0]).toBe('bba-general');
  });
  it('shows nothing for courses without a sample', () => {
    for (const q of ['nurse', 'mech', 'cse', 'comp sci', 'fashion design']) expect(ids(q)).toEqual([]);
  });
  it('filters by the chips', () => {
    expect(ids('', 'commerce')).toEqual(['bcom-accounting-finance']);
    expect(ids('', 'all')).toHaveLength(SAMPLES.length);
    expect(ids('bcom', 'engineering')).toEqual([]);
  });
});

describe('ready resume content', () => {
  const s = sampleById('bcom-accounting-finance');
  it('names samples "[Course] · [Specialization], Fresher"', () => {
    expect(sampleName(s)).toBe('B.Com · Accounting & Finance, Fresher');
  });
  it('leaves out every section the person did not tick, and never has the sample person', () => {
    const a = { ...blankAnswers(s, { name: 'Ravi Kumar', email: 'ravi@example.com' }), phone: '9000000000', city: 'Guntur', college: 'ABC College' };
    const d = readyResume(s, a);
    expect(d.personal).toMatchObject({ name: 'Ravi Kumar', phone: '+91 9000000000', location: 'Guntur', headline: s.headline });
    expect(d.proj).toEqual([]); expect(d.exp).toEqual([]); expect(d.certs).toEqual([]); expect(d.ach).toEqual([]);
    expect(d.hidden.hobbies).toBe(true); expect(d.langs).toEqual([]); expect(d.hidden.langs).toBe(true);
    expect(d.edu).toHaveLength(1); expect(d.edu[0].courses).toContain('GST');
    expect(d.decl).toMatchObject({ place: 'Guntur', name: 'Ravi Kumar' });
    expect(JSON.stringify(d)).not.toMatch(/Sai Varsha|saivarsha/);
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
  it('fills the list preview with the made-up person, phone masked, no brackets', () => {
    for (const x of SAMPLES) {
      const d = demoResume(x);
      expect(d.personal).toMatchObject({ name: 'Sai Varsha', phone: '+91 98XXX XXXXX', email: 'saivarsha@example.com' });
      const texts = []; const walk = (v) => (typeof v === 'string' ? texts.push(v) : v && typeof v === 'object' && Object.values(v).forEach(walk)); walk(d);
      expect(texts.filter((t) => /\[[^\]]*\]/.test(t))).toEqual([]);
    }
  });
});
