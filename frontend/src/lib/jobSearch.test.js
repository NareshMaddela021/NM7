// PR C: the /jobs search state in the address (shareable), older links, list filters, and the "Showing nearby" words.
import { describe, expect, it } from 'vitest';
import { counts, excludeState, filterCount, fromQuery, relaxedParts, sameExclusions, toQuery, toggle } from './jobSearch';

describe('the search in the address', () => {
  it('reads every filter, several values where it makes sense, and writes them back in a fixed order', () => {
    const s = fromQuery('?q=data+analyst&city=Hyderabad,Pune&experience=fresher,0_1&workType=remote,hybrid&jobType=internship&salary=300000&salaryMax=800000&posted=3d&company=Acme&skills=SQL,Excel&education=12th&sort=new');
    expect(s).toEqual({
      q: 'data analyst', city: ['Hyderabad', 'Pune'], experience: ['fresher', '0_1'], workType: ['remote', 'hybrid'], jobType: ['internship'],
      company: ['Acme'], skills: ['SQL', 'Excel'], salary: 300000, salaryMax: 800000, posted: '3d', education: '12th', sort: 'new',
    });
    expect(toQuery(s)).toBe('q=data+analyst&experience=fresher%2C0_1&city=Hyderabad%2CPune&workType=remote%2Chybrid&jobType=internship&salary=300000&salaryMax=800000&posted=3d&company=Acme&skills=SQL%2CExcel&education=12th&sort=new');
    expect(fromQuery(`?${toQuery(s)}`)).toEqual(s); // a shared link opens the same search
  });

  it('drops unknown values and keeps older links working', () => {
    const s = fromQuery('?experience=guru,8_plus&workType=space&salary=123&posted=1y&sort=random&education=phd&remote=true&city=Chennai');
    expect(s.experience).toEqual(['8_plus']);
    expect(s.workType).toEqual([]);
    expect(s.city).toEqual(['Chennai', 'remote']); // remote=true from an older API-style link
    expect(s.salary).toBeUndefined();
    expect(s.posted).toBeUndefined();
    expect(s.sort).toBeUndefined();
    expect(s.education).toBeUndefined();
    expect(fromQuery('?posted=6h').posted).toBe('6h');
    expect(toQuery(fromQuery(''))).toBe('');
  });

  it('turns list values on and off and counts the filters (not the words or the sort)', () => {
    let s = fromQuery('?q=java&sort=new');
    expect(filterCount(s)).toBe(0);
    s = toggle(s, 'city', 'Pune');
    s = toggle(s, 'city', 'Hyderabad');
    expect(s.city).toEqual(['Pune', 'Hyderabad']);
    s = toggle(s, 'city', 'Pune');
    expect(s.city).toEqual(['Hyderabad']);
    expect(filterCount({ ...s, salary: 300000 })).toBe(2);
  });

  it('reads facet counts', () => {
    expect(counts({ city: [{ value: 'Pune', count: 3 }] }, 'city')).toEqual({ Pune: 3 });
    expect(counts(undefined, 'city')).toEqual({});
  });

  it('says what was let go to find nearby jobs', () => {
    const t = (k) => ({ 'jobs.exp.1_3': '1–3 years', 'jobs.exp.5_8': '5–8 years' }[k] || k);
    const s = (k, v) => ({ 'js.relax.experience': `${v?.list}`, 'js.relax.remote': 'remote jobs', 'js.relax.dropped.salary_min': 'any salary', 'js.relax.dropped.city': 'other cities', 'js.relax.related': `related roles (${v?.list})`, 'js.relax.words': 'some of your words' }[k] || k);
    const parts = relaxedParts([
      { kind: 'experience', values: ['1_3', '5_8', 'not_stated'] }, { kind: 'dropped', filter: 'salary_min' }, { kind: 'remote' },
      { kind: 'dropped', filter: 'city' }, { kind: 'words', related: ['BPO / call centre'] },
    ], s, t);
    expect(parts).toEqual(['1–3 years, 5–8 years', 'any salary', 'remote jobs', 'other cities', 'related roles (BPO / call centre)']);
    expect(relaxedParts([{ kind: 'words', related: [] }], s, t)).toEqual(['some of your words']);
  });
});

describe('the Exclude filter saved as the default', () => {
  it('turns the saved default into the search state and compares exclusions', () => {
    expect(excludeState(null)).toEqual({});
    expect(excludeState({ excludeStaffing: false, excludeCompany: [], at: null })).toEqual({});
    expect(excludeState({ excludeStaffing: true, excludeCompany: ['Acme', 'Beta'] })).toEqual({ excludeStaffing: 'true', excludeCompany: ['Acme', 'Beta'] });
    expect(sameExclusions({ excludeStaffing: 'true', excludeCompany: ['acme', 'Beta'] }, { excludeStaffing: 'true', excludeCompany: ['beta', 'Acme'] })).toBe(true);
    expect(sameExclusions({ excludeStaffing: 'true' }, { excludeStaffing: '' })).toBe(false);
    expect(sameExclusions({ excludeCompany: ['Acme'] }, {})).toBe(false);
  });
});
