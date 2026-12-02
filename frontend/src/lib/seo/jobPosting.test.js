// Google's JobPosting rich result rules (developers.google.com/search/docs/appearance/structured-data/job-posting):
// required: title, description, datePosted, hiringOrganization (name), jobLocation (Place + PostalAddress) or
// jobLocationType TELECOMMUTE with applicantLocationRequirements; validThrough when the job has an end date.
// Recommended: employmentType, identifier, directApply, baseSalary (only when known), addressRegion / addressLocality.
import { describe, expect, it } from 'vitest';
import { jobIsOpen, jobPostingJsonLd, jobPostingProblems, jobPostingWarnings, regionFor } from './jobPosting';

const NOW = Date.parse('2026-12-01T00:00:00Z');
const JOB = {
  id: 'j1', slug: 'data-analyst-acme-1', displayTitle: 'Data Analyst', company: { name: 'Acme', website: 'https://acme.example', logo: 'https://acme.example/logo.png' },
  locations: ['Hyderabad'], remote: false, jobType: 'internship', experience: 'fresher', salary: { min: 20000, max: 20000, period: 'monthly' },
  status: 'active', postedAt: NOW - 86400000, closesAt: NOW + 86400000 * 10, description: 'Learn SQL.', skills: [],
};

describe('JobPosting against Google’s rules', () => {
  it('a full job has every required and recommended field', () => {
    const ld = jobPostingJsonLd(JOB, 'https://nm7.si', NOW);
    expect(jobPostingProblems(ld)).toEqual([]);
    expect(jobPostingWarnings(ld)).toEqual([]);
    for (const k of ['title', 'description', 'datePosted', 'validThrough', 'employmentType', 'hiringOrganization', 'jobLocation', 'directApply', 'identifier', 'baseSalary']) expect(ld, k).toHaveProperty(k);
    expect(ld.jobLocation).toEqual({ '@type': 'Place', address: { '@type': 'PostalAddress', addressLocality: 'Hyderabad', addressRegion: 'Telangana', addressCountry: 'IN' } });
    expect(ld.hiringOrganization).toEqual({ '@type': 'Organization', name: 'Acme', sameAs: 'https://acme.example', logo: 'https://acme.example/logo.png' });
    expect(ld.baseSalary.value).toEqual({ '@type': 'QuantitativeValue', value: 20000, unitText: 'MONTH' });
    expect(ld.directApply).toBe(false);
    expect(ld.employmentType).toBe('INTERN');
  });
  it('the checker catches what Google would reject', () => {
    expect(jobPostingProblems({ title: 'x', description: 'y', datePosted: 'not a date', hiringOrganization: {} })).toEqual(expect.arrayContaining(['jobLocation', 'hiringOrganization.name', 'datePosted']));
    expect(jobPostingProblems({ title: 'x', description: 'y', datePosted: '2026-01-01', hiringOrganization: { name: 'A' }, jobLocationType: 'TELECOMMUTE' })).toEqual(['applicantLocationRequirements']);
    expect(jobPostingProblems({ title: 'x', description: 'y', datePosted: '2026-01-01', hiringOrganization: { name: 'A' }, jobLocation: { '@type': 'Place', address: { '@type': 'PostalAddress', addressLocality: 'Pune' } } })).toEqual(['jobLocation.address.addressCountry']);
    expect(jobPostingWarnings({ title: 'x', jobLocation: { address: { addressLocality: 'Nowhere' } } })).toEqual(expect.arrayContaining(['employmentType', 'identifier', 'directApply', 'validThrough', 'baseSalary', 'jobLocation.address.addressRegion']));
  });
  it('closed or past its closing date: no markup (Google: remove it once the job has ended)', () => {
    expect(jobIsOpen(JOB, NOW)).toBe(true);
    expect(jobPostingJsonLd({ ...JOB, status: 'closed' }, 'https://nm7.si', NOW)).toBeNull();
    expect(jobPostingJsonLd({ ...JOB, closesAt: NOW - 1 }, 'https://nm7.si', NOW)).toBeNull();
  });
  it('states for addressRegion; unknown cities leave it out', () => {
    expect(regionFor('Bangalore')).toBe('Karnataka');
    expect(regionFor(' gurugram ')).toBe('Haryana');
    expect(regionFor('Atlantis')).toBe('');
  });
});
