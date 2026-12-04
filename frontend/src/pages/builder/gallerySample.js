// The sample person in the template gallery and every template preview ("Sample" view): a complete
// software-engineer resume, so each of the templates shows a full page. Everyone and everything in it is made up
// (people, companies, the college). Only for showing templates: never saved, never a real user's resume, and not
// the preview-build demo customer (that one is INITIAL in schema.js). Phone masked, as on any page others see.
import { FIT_STEPS } from './design';
import { INITIAL } from './schema';

const lines = (...xs) => xs.join('\n');

export const GALLERY_SAMPLE = {
  ...INITIAL,
  personal: {
    ...INITIAL.personal,
    name: 'Sai Varsha',
    headline: 'Software Engineer · Java · Spring Boot · React · AWS',
    email: 'saivarsha@example.com',
    phone: '+91 98XXX XXXXX',
    location: 'Chennai, Tamil Nadu',
    level: 'Junior (1–3 yrs)',
  },
  links: { ...INITIAL.links, linkedin: 'linkedin.com/in/sai-varsha-example', github: 'github.com/sai-varsha-example' },
  summary: 'Software engineer with 2+ years of experience building backend services and web apps used by 3 lakh+ people a month. Strong in Java, Spring Boot, React and AWS. Cut API response time by 45% and payment failures by 30% at a fintech startup. Enjoys clean code, testing and owning features from design to production.',
  exp: [
    {
      company: 'Brightlane Fintech', role: 'Software Engineer', employmentType: 'Full-time', location: 'Chennai', from: '2024-07', to: '', current: true,
      description: lines(
        'Built 6 Spring Boot microservices for UPI and card payments handling 40,000+ transactions a day at 99.9% uptime.',
        'Cut average API response time from 820 ms to 450 ms (45%) with Redis caching and better SQL indexes.',
        'Reduced failed payments by 30% with automatic retries and clearer bank error handling.',
        'Moved 3 services to AWS (ECS, RDS, SQS), lowering server cost by Rs 1.8 lakh a year.',
        'Raised unit test coverage from 52% to 85% with JUnit and Mockito; review 10+ pull requests a week.',
      ),
    },
    {
      company: 'Northwind Retail', role: 'Software Engineer Intern', employmentType: 'Internship', location: 'Bengaluru', from: '2024-01', to: '2024-06', current: false,
      description: lines(
        'Built a React + TypeScript dashboard store managers use daily to track stock across 120 stores.',
        'Wrote Node.js REST APIs that replaced a manual Excel report, saving 6 hours a week.',
        'Fixed 25+ bugs and added Cypress tests for checkout.',
      ),
    },
  ],
  proj: [
    {
      title: 'QuickBite', tagline: 'Food ordering app', type: 'Personal', status: 'Completed', from: '', to: '', ongoing: false,
      tech: 'React, Spring Boot, PostgreSQL, Docker',
      description: lines(
        'Login, cart, Razorpay test payments and live order tracking with WebSockets.',
        'Handles 500 concurrent orders in load tests; deployed with Docker on AWS EC2 and GitHub Actions.',
      ),
      links: [{ url: 'github.com/sai-varsha-example/quickbite', label: 'GitHub' }],
    },
    {
      title: 'DevNotes', tagline: 'Markdown notes with search', type: 'Personal', status: 'Completed', from: '', to: '', ongoing: false,
      tech: 'Next.js, MongoDB, Elasticsearch',
      description: lines(
        'Tags, sharing and full-text search under 100 ms for 50,000 notes.',
        '120+ GitHub stars.',
      ),
      links: [{ url: 'github.com/sai-varsha-example/devnotes', label: 'GitHub' }],
    },
  ],
  edu: [{ institution: 'Lakeview Institute of Technology', degree: 'B.Tech', field: 'Computer Science and Engineering', from: '2020-08', to: '2024-05', current: false, grade: 'CGPA 8.6/10' }],
  skillGroups: [
    { id: 'core', label: 'Languages', value: 'Java, JavaScript, TypeScript, Python, SQL' },
    { id: 'frameworks', label: 'Backend', value: 'Spring Boot, Node.js, REST APIs, Microservices, Kafka' },
    { id: 'frontend', label: 'Frontend', value: 'React, Next.js, HTML, CSS, Tailwind' },
    { id: 'tools', label: 'Cloud & tools', value: 'AWS (EC2, ECS, RDS, S3, SQS), Docker, Git, GitHub Actions, Linux' },
    { id: 'db', label: 'Databases', value: 'PostgreSQL, MySQL, MongoDB, Redis' },
  ],
  certs: [
    { name: 'AWS Certified Developer - Associate', issuer: 'AWS', issueDate: '2025-03', expiryDate: '', credentialId: '', noExpiry: true, links: [] },
    { name: 'Oracle Certified Professional: Java SE 17 Developer', issuer: 'Other', issueDate: '2024-09', expiryDate: '', credentialId: '', noExpiry: true, links: [] },
  ],
  ach: [
    { title: 'Solved 600+ problems on LeetCode and coding-practice sites (top 8% contest rating)', type: '', date: '', issuer: '', description: '' },
    { title: 'Winner, college hackathon 2023, out of 140 teams, for a bus-tracking app', type: '', date: '2023-03', issuer: '', description: '' },
    { title: '‘Star Performer’ award at Brightlane Fintech, Q2 2025', type: '', date: '2025-07', issuer: '', description: '' },
  ],
  langs: [{ name: 'English', level: 'Fluent' }, { name: 'Tamil', level: 'Native' }, { name: 'Hindi', level: 'Professional' }],
  decl: { ...INITIAL.decl, place: 'Chennai' },
};

/** "Keep it to one page", step by step: the last achievement goes first, then the page is tightened the way the
 * builder's "Fit to one page" does it (FIT_STEPS), then the shortest cuts after that. CUTS are cumulative. */
const dropLast = (k, n = 1) => (d) => ({ ...d, [k]: d[k].slice(0, d[k].length - n) });
const bullets = (i, n) => (d) => ({ ...d, exp: d.exp.map((e, j) => (j === i ? { ...e, description: e.description.split('\n').slice(0, n).join('\n') } : e)) });
const CUTS = [dropLast('ach'), dropLast('ach'), bullets(1, 2), dropLast('proj'), bullets(0, 4), dropLast('ach'), bullets(1, 1)];

/** Per template: [cuts, fit steps], measured in a browser at A4 so every Sample page is full but not over one page. */
export const FIT = {
  fresher: [1, 7], campus: [1, 4], starter: [1, 4], kio: [1, 4], classic: [1, 5], formal: [6, 8], modern: [1, 7],
  stack: [1, 5], mono: [1, 4], impact: [1, 5], executive: [1, 5], accent: [1, 5], twocol: [1, 3], sidebar: [1, 3],
  care: [1, 5], academic: [1, 3], portrait: [1, 7],
};
const fitOf = (k) => FIT[k] || [0, 0];

export const sampleFor = (k) => CUTS.slice(0, fitOf(k)[0]).reduce((d, cut) => cut(d), GALLERY_SAMPLE);
export const sampleDesign = (k, design) => FIT_STEPS.slice(0, fitOf(k)[1]).reduce((s, step) => ({ ...s, ...step(s) }), design);
