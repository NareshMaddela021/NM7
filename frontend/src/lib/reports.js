// G3: the monthly Nm7 Fresher Hiring Report: the words, numbers and JSON-LD shared by the app page
// (pages/reports/Reports.jsx) and the bot-ready first HTML (lib/seo/reportPage.js). Every number comes from the
// report's frozen snapshot (GET /api/public/reports/fresher-hiring/<month>); nothing here makes one up.
import { DEFAULT_IMAGE, ORIGIN } from './blog/seo.js';

export const REPORTS_PATH = '/reports';
export const REPORTS_TITLE = 'Nm7 reports: fresher hiring in India, from our own job data';
export const REPORTS_DESC = 'Monthly reports on fresher jobs posted on Nm7: top cities, roles, experience asked and salaries where stated, with the data to download.';
export const AUTHOR = 'Nm7 Research';
export const COMPANY = 'AsuraaX AI Private Limited';
const MONTH = /^20\d\d-(0[1-9]|1[0-2])$/;

export const monthOk = (m) => MONTH.test(String(m || ''));
export const reportPath = (m) => `/reports/fresher-hiring/${m}`;
export const csvPath = (m) => `${reportPath(m)}.csv`;
export const monthLabel = (m) => (monthOk(m) ? new Date(Date.UTC(Number(m.slice(0, 4)), Number(m.slice(5, 7)) - 1, 1)).toLocaleDateString('en-IN', { month: 'long', year: 'numeric', timeZone: 'UTC' }) : '');

const PCT_COL = /\(%\)$/;
const RUPEE_COL = /₹/;
/** One table cell as the page shows it: a dash for "not shown" (too few jobs, or no last month), 1,234 / 12.5% / ₹15,000. */
export function cell(v, column = '') {
  if (v === null || v === undefined || v === '') return '–';
  if (typeof v !== 'number') return String(v);
  if (RUPEE_COL.test(column)) return `₹${Math.round(v).toLocaleString('en-IN')}`;
  if (PCT_COL.test(column)) return `${v > 0 && /change/i.test(column) ? '+' : ''}${v.toLocaleString('en-IN', { maximumFractionDigits: 1 })}%`;
  return v.toLocaleString('en-IN');
}
/** The column header without the unit that each cell now carries. */
export const header = (c) => c.replace(/\s*\((%|₹ a month)\)$/, '').replace(/\s*\(₹ a month\)/, '');

/** The methodology section: where the data comes from and what counts, from the snapshot's own rules. */
export function methodology(d) {
  const r = d.rules || {};
  const t = d.totals || {};
  return [
    ['Source', `Job posts on Nm7 (nm7.si) only: jobs our job collector reads from companies' own careers pages each morning, jobs added by the Nm7 team and jobs posted by verified companies. A job counts in the month of its posting date in India time (${d.period?.start} to ${d.period?.end}). The numbers were frozen when the report was made and do not change afterwards.`],
    ['What counts as a fresher job', `An internship, or a job whose fewest years of experience asked is ${r.maxYears ?? 2} or less (0–2 years). Jobs with a senior title (Senior, Lead, Manager, Head and similar) are not counted, and jobs that say nothing about experience are not counted. Each job is placed in the band of the fewest years it asks for.`],
    ['What is left out', `Demo and test jobs (${(t.test ?? 0).toLocaleString('en-IN')} this month), jobs the Nm7 team did not approve, jobs closed after reports or removed on request (${(t.removed ?? 0).toLocaleString('en-IN')}), and duplicates.`],
    ['Duplicates', `The same company, job title and cities posted more than once (from two sources, or with two apply links) count once: ${(t.duplicate ?? 0).toLocaleString('en-IN')} copies were removed this month.`],
    ['Small groups', `A city, role family or job title is shown only with at least ${r.minRow ?? 5} fresher jobs. A salary range is shown only when at least ${r.minSalary ?? 10} jobs stated a salary.`],
    ['Salaries', `Only jobs that state a salary count; nothing is estimated. ${(t.salaryStated ?? 0).toLocaleString('en-IN')} of ${(t.fresher ?? 0).toLocaleString('en-IN')} fresher jobs stated one. Each job counts once at the middle of its own range, in rupees a month; we show the lower quarter, the median and the upper quarter.`],
    ['Month over month', d.prevSource === 'snapshot' ? 'Compared with the frozen numbers of the previous month’s report.' : 'Compared with the previous month, worked out with the same rules when this report was made.'],
    ['Limits', 'These are jobs posted on Nm7, not all jobs in India. The mix of companies and cities we collect from changes over time, so a change from last month can come from our sources as well as from hiring. A job in two cities counts in both cities. Many jobs do not state a salary.'],
  ];
}

const org = (origin) => ({ '@type': 'Organization', name: 'Nm7', url: origin, parentOrganization: { '@type': 'Organization', name: COMPANY } });

/** Article + Dataset (+ breadcrumbs) for a published report. */
export function reportJsonLd(d, origin = ORIGIN) {
  const url = `${origin}${reportPath(d.month)}`;
  const csv = `${origin}${csvPath(d.month)}`;
  const description = (d.summary || []).join(' ');
  const published = d.publishedAt || d.generatedAt;
  const author = { '@type': 'Organization', name: d.author || AUTHOR, url: `${origin}${REPORTS_PATH}` };
  return [
    {
      '@context': 'https://schema.org',
      '@type': 'Article',
      headline: d.title,
      description,
      image: [DEFAULT_IMAGE],
      datePublished: published,
      dateModified: published,
      author,
      publisher: { ...org(origin), logo: { '@type': 'ImageObject', url: DEFAULT_IMAGE } },
      mainEntityOfPage: { '@type': 'WebPage', '@id': url },
      about: 'Fresher and internship jobs in India',
    },
    {
      '@context': 'https://schema.org',
      '@type': 'Dataset',
      name: d.title,
      description: `${description} Counts of fresher jobs (internships and jobs asking 0–2 years) posted on Nm7 in ${d.label}, by city, role family, job title, experience asked and stated salary.`,
      url,
      creator: [org(origin), author],
      publisher: org(origin),
      temporalCoverage: `${d.period?.start}/${d.period?.end}`,
      spatialCoverage: { '@type': 'Place', name: 'India' },
      datePublished: published,
      isAccessibleForFree: true,
      keywords: ['fresher jobs', 'internships', 'India', 'hiring', 'entry-level jobs', 'salary'],
      variableMeasured: ['Fresher jobs', 'Share of fresher jobs', 'Change from last month', 'Jobs that stated a salary', 'Monthly salary (lower quarter, median, upper quarter)'],
      distribution: [{ '@type': 'DataDownload', encodingFormat: 'text/csv', contentUrl: csv, name: `${d.title} (CSV)` }],
    },
    {
      '@context': 'https://schema.org',
      '@type': 'BreadcrumbList',
      itemListElement: [['Home', `${origin}/`], ['Reports', `${origin}${REPORTS_PATH}`], [d.label, url]].map(([name, item], i) => ({ '@type': 'ListItem', position: i + 1, name, item })),
    },
  ];
}

/** The page title and description for a report. */
export const reportMeta = (d) => ({ title: `Fresher hiring in India, ${d.label}: Nm7 report`, description: (d.summary || [])[0] || REPORTS_DESC });
