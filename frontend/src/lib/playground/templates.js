// Starter code for each playground language (Reset puts it back). `files` are in tab order; `editor` is the Monaco
// language of a file. Engines: frame = the sandboxed preview (preview.js), worker = a web worker (run.js).

export const LANGUAGES = [
  { id: 'web', label: 'HTML / CSS / JS', engine: 'frame' },
  { id: 'react', label: 'React (JSX)', engine: 'frame' },
  { id: 'javascript', label: 'JavaScript', engine: 'worker' },
  { id: 'typescript', label: 'TypeScript', engine: 'worker' },
  { id: 'python', label: 'Python (pandas, NumPy, Matplotlib, scikit-learn)', engine: 'worker' },
  { id: 'sqlite', label: 'SQL (SQLite)', engine: 'worker' },
  { id: 'postgres', label: 'PostgreSQL', engine: 'worker' },
];

const EDITOR = { html: 'html', css: 'css', js: 'javascript', jsx: 'javascript', ts: 'typescript', tsx: 'typescript', py: 'python', sql: 'sql', java: 'java', cpp: 'cpp', c: 'cpp' };
export const editorLanguage = (name) => EDITOR[String(name).split('.').pop()] || 'plaintext';

export const TEMPLATES = {
  web: [
    { name: 'index.html', text: '<main>\n  <h1>Hello from Nm7</h1>\n  <p>Edit the HTML, CSS and JS tabs, then press Run.</p>\n  <button id="hi">Say hi</button>\n</main>\n' },
    { name: 'style.css', text: 'body {\n  font-family: system-ui, sans-serif;\n  margin: 24px;\n}\n\nh1 {\n  color: #4338ca;\n}\n\nbutton {\n  padding: 8px 16px;\n  border-radius: 8px;\n}\n' },
    { name: 'script.js', text: "document.getElementById('hi').addEventListener('click', () => {\n  console.log('Hi! This line is in the console below.');\n});\n" },
  ],
  react: [
    { name: 'App.jsx', text: "import { useState } from 'react';\nimport { createRoot } from 'react-dom/client';\n\nfunction App() {\n  const [count, setCount] = useState(0);\n  return (\n    <main style={{ fontFamily: 'system-ui', padding: 24 }}>\n      <h1>Hello, React</h1>\n      <button onClick={() => setCount(count + 1)}>Clicked {count} times</button>\n    </main>\n  );\n}\n\ncreateRoot(document.getElementById('root')).render(<App />);\n" },
    { name: 'style.css', text: 'button {\n  padding: 8px 16px;\n  border-radius: 8px;\n}\n' },
  ],
  javascript: [
    { name: 'main.js', text: "// prompt() reads one line from the Input box each time.\nconst name = prompt() ?? 'there';\nconsole.log(`Hello, ${name}!`);\n\nconst squares = [1, 2, 3, 4].map((n) => n * n);\nconsole.log('Squares:', squares);\n" },
  ],
  typescript: [
    { name: 'main.ts', text: "type Student = { name: string; marks: number[] };\n\nconst average = (s: Student): number => s.marks.reduce((a, b) => a + b, 0) / s.marks.length;\n\nconst asha: Student = { name: prompt() ?? 'Asha', marks: [78, 85, 92] };\nconsole.log(`${asha.name}'s average: ${average(asha).toFixed(1)}`);\n" },
  ],
  python: [
    { name: 'main.py', text: '# input() reads one line from the Input box.\nname = input("Your name: ")\nprint(f"Hello, {name}!")\n\n# pandas, NumPy, Matplotlib and scikit-learn load the first time you import them.\nimport pandas as pd\nimport matplotlib.pyplot as plt\n\nmarks = pd.DataFrame({"subject": ["Maths", "Physics", "English"], "marks": [88, 76, 92]})\nprint(marks)\nprint("Average:", marks["marks"].mean())\n\nmarks.plot.bar(x="subject", y="marks", legend=False, title="My marks")\nplt.tight_layout()\n' },
  ],
  sqlite: [
    { name: 'query.sql', text: '-- Sample tables: students, companies, jobs, applications (a fresh copy every run).\nSELECT s.name, j.title, c.name AS company, a.status\nFROM applications a\nJOIN students s ON s.id = a.student_id\nJOIN jobs j ON j.id = a.job_id\nJOIN companies c ON c.id = j.company_id\nORDER BY a.applied_on DESC;\n\nSELECT city, COUNT(*) AS students, ROUND(AVG(cgpa), 2) AS avg_cgpa\nFROM students GROUP BY city ORDER BY students DESC;\n' },
  ],
  postgres: [
    { name: 'query.sql', text: '-- Real PostgreSQL in your browser. Sample tables: students, companies, jobs, applications.\nSELECT c.name AS company, COUNT(a.*) AS applications,\n       COUNT(*) FILTER (WHERE a.status = \'offer\') AS offers\nFROM companies c\nJOIN jobs j ON j.company_id = c.id\nLEFT JOIN applications a ON a.job_id = j.id\nGROUP BY c.name\nORDER BY applications DESC;\n\nEXPLAIN SELECT * FROM students WHERE cgpa > 8;\n' },
  ],
};

export const starter = (lang) => (TEMPLATES[lang] || TEMPLATES.javascript).map((f) => ({ ...f }));
export const languageOf = (id) => LANGUAGES.find((l) => l.id === id) || null;
export const DEFAULT_INPUT = { javascript: 'Ravi', typescript: 'Asha', python: 'Priya' };
