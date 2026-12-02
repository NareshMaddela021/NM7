// Sample databases for the SQL engines: every run starts from a fresh copy (nothing the visitor changes is kept).
// Made-up students, companies, jobs and applications, small enough to read, big enough for JOIN / GROUP BY.

const STUDENTS = [
  [1, 'Asha Kumar', 'RV College of Engineering', 'Bengaluru', 8.4, 2025],
  [2, 'Ravi Shankar', 'Anna University', 'Chennai', 7.1, 2024],
  [3, 'Sai Varsha', 'JNTU Hyderabad', 'Hyderabad', 8.9, 2025],
  [4, 'Priya Nair', 'NIT Calicut', 'Kozhikode', 9.1, 2026],
  [5, 'Arjun Reddy', 'Osmania University', 'Hyderabad', 6.8, 2024],
  [6, 'Meena Iyer', 'PSG College of Technology', 'Coimbatore', 7.9, 2025],
  [7, 'Karan Singh', 'Delhi Technological University', 'Delhi', 8.2, 2026],
  [8, 'Fatima Sheikh', 'Pune University', 'Pune', 7.5, 2025],
];
const COMPANIES = [
  [1, 'Infosys', 'IT services', 'Bengaluru'], [2, 'Zoho', 'Software', 'Chennai'],
  [3, 'Flipkart', 'E-commerce', 'Bengaluru'], [4, 'Tata Consultancy Services', 'IT services', 'Mumbai'],
];
const JOBS = [
  [1, 1, 'Systems Engineer', 'Bengaluru', 3.6], [2, 2, 'Software Developer', 'Chennai', 5.5],
  [3, 3, 'Data Analyst', 'Bengaluru', 8.0], [4, 4, 'Assistant System Engineer', 'Hyderabad', 3.4],
  [5, 3, 'Frontend Engineer', 'Bengaluru', 12.0], [6, 2, 'Technical Support', 'Chennai', 4.0],
];
const APPLICATIONS = [
  [1, 1, 'shortlisted', '2026-10-02'], [1, 3, 'applied', '2026-10-05'], [2, 6, 'offer', '2026-09-20'],
  [3, 3, 'interview', '2026-10-01'], [3, 5, 'applied', '2026-10-08'], [4, 2, 'offer', '2026-09-28'],
  [5, 4, 'rejected', '2026-09-15'], [6, 1, 'applied', '2026-10-10'], [7, 5, 'interview', '2026-10-03'],
  [8, 3, 'shortlisted', '2026-10-06'], [8, 2, 'applied', '2026-10-09'],
];

const q = (v) => (typeof v === 'string' ? `'${v.replace(/'/g, "''")}'` : String(v));
const rows = (table, data) => `INSERT INTO ${table} VALUES\n${data.map((r) => `  (${r.map(q).join(', ')})`).join(',\n')};\n`;

const tables = (pg) => `
CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT NOT NULL, college TEXT, city TEXT, cgpa REAL, grad_year INTEGER);
CREATE TABLE companies (id INTEGER PRIMARY KEY, name TEXT NOT NULL, industry TEXT, city TEXT);
CREATE TABLE jobs (id INTEGER PRIMARY KEY, company_id INTEGER REFERENCES companies(id), title TEXT NOT NULL, city TEXT, salary_lpa REAL);
CREATE TABLE applications (student_id INTEGER REFERENCES students(id), job_id INTEGER REFERENCES jobs(id), status TEXT, applied_on ${pg ? 'DATE' : 'TEXT'});
${rows('students', STUDENTS)}${rows('companies', COMPANIES)}${rows('jobs', JOBS)}${rows('applications', APPLICATIONS)}`;

export const SAMPLE_SQLITE = tables(false);
export const SAMPLE_POSTGRES = tables(true);
export const SAMPLE_TABLES = ['students', 'companies', 'jobs', 'applications'];
export const MAX_ROWS = 500; // rows shown per result (the count says how many there were)
