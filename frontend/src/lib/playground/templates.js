// Starter code for each playground language (Reset puts it back). `files` are in tab order; `editor` is the Monaco
// language of a file. Engines: frame = the sandboxed preview (preview.js), worker = a web worker (run.js).

export const LANGUAGES = [
  { id: 'web', label: 'HTML / CSS / JS', engine: 'frame' },
  { id: 'react', label: 'React (JSX)', engine: 'frame' },
  { id: 'javascript', label: 'JavaScript', engine: 'worker' },
  { id: 'typescript', label: 'TypeScript', engine: 'worker' },
];

const EDITOR = { html: 'html', css: 'css', js: 'javascript', jsx: 'javascript', ts: 'typescript', tsx: 'typescript', py: 'python', sql: 'sql' };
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
};

export const starter = (lang) => (TEMPLATES[lang] || TEMPLATES.javascript).map((f) => ({ ...f }));
export const languageOf = (id) => LANGUAGES.find((l) => l.id === id) || null;
export const DEFAULT_INPUT = { javascript: 'Ravi', typescript: 'Asha' };
