// Per-page JSON-LD for the public pages (round P4, AI search): BreadcrumbList for job, company, salary-guide and blog
// pages. Pure functions on the data the page already has, so the app (useStructuredData) and a pre-render can both
// call them. English names: the crumbs describe the URLs, not the reader's language.
import { breadcrumbJsonLd } from './structuredData.js';
import { jobTitle } from './jobTitle.js';

/** Home > Jobs > <job title> for nm7.si/jobs/<slug>. null without a job. */
export function jobBreadcrumbJsonLd(job) {
  if (!job?.slug) return null;
  return breadcrumbJsonLd([['Home', '/'], ['Jobs', '/jobs'], [jobTitle(job) || 'Job', `/jobs/${job.slug}`]]);
}

/** Home > Jobs > <company name> for nm7.si/companies/<slug> (the company page links back to the jobs list). */
export function companyBreadcrumbJsonLd(company, slug) {
  const s = slug || company?.slug;
  if (!company?.name || !s) return null;
  return breadcrumbJsonLd([['Home', '/'], ['Jobs', '/jobs'], [company.name, `/companies/${s}`]]);
}

/** Home > Salary guide (> <role>) for nm7.si/salaries and nm7.si/salaries/<role>. */
export function salaryBreadcrumbJsonLd(role) {
  return breadcrumbJsonLd([['Home', '/'], ['Salary guide', '/salaries'], ...(role?.id && role?.title ? [[role.title, `/salaries/${role.id}`]] : [])]);
}
