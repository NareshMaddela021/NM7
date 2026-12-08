// Hands-on task proof in learning paths: every task asks for one kind of proof, and a task can only be marked done
// once it has proof. The server checks the same rules (backend/app/seek/roadmap_proofs.py).
//
// Proof kinds: 'github' (a GitHub repo link), 'link' (any https link), 'file' (JPG, PNG or PDF up to 5 MB) and
// 'text' (a written answer of at least 40 words). Tasks in content/quizzes/<role>.json are {text, proof}; an old
// plain-string task is classified here with the same rules as scripts/paths/classify_task_proof.py (word
// boundaries, first match wins; that file's docstring lists the rules), and a test checks both give the same answer
// for every task. The suggested proof is only the default: the learner can choose another kind of proof.

const words = (...ws) => `\\b(?:${ws.join('|')})\\b`;
const NUM = '(?:\\d+|one|two|three|four|five|six|seven|eight|nine|ten)';
const LANG = [
  'python', 'javascript', 'typescript', 'java', 'kotlin', 'swift', 'dart', 'php', 'sql', 'html', 'css', 'bash',
  'shell', 'powershell', 'verilog', 'vhdl', 'systemverilog', 'apex', 'c\\+\\+', 'c#', 'go', 'rust', 'ruby', 'matlab',
  'arduino', 'react', 'flutter', 'node',
].join('|');
// taken out before matching: codes that are not programming, and job titles that name a language
const NOT_CODE_KINDS = [
  'fault', 'obd(?:-ii)?', 'dtc', 'error', 'trouble', 'diagnostic', 't', 'hs', 'icd(?:-10)?(?:-cm)?', 'cpt', 'gst',
  'hsn', 'sac', 'dress', 'bar', 'qr', 'zip', 'pin', 'postal', 'promo', 'discount', 'coupon', 'colou?r', 'status',
  'reason', 'response', 'ifsc', 'swift', 'sap',
];
const NOT_CODE = [
  `\\b(?:${NOT_CODE_KINDS.join('|')})[- ]codes?\\b`,
  '\\bcode ?books?\\b',
  '\\brag status\\b',
  `\\b(?:${LANG}|qa automation)(?: \\w+)? (?:developers?|engineers?|roles?|jobs?)\\b`,
].join('|');
const CODE_NEAR = `(?:programs?|scripts?|functions?|repo|repository|${LANG})`;
const CODE_CTX = [
  `\\bcodes?\\b(?:\\W+\\w+){0,3}?\\W+${CODE_NEAR}\\b`,
  `\\b${CODE_NEAR}\\b(?:\\W+\\w+){0,3}?\\W+codes?\\b`,
  '\\b(?:write|your|the|clean|working|sample|source|test|in) codes?\\b',
].join('|');
const SCRIPT = [
  '\\b(?:python|bash|shell|small|tiny|numpy|node|powershell|test|flow|automation|a|the) scripts? '
    + '(?:that|which|to|into|with|for (?:it|each|this))\\b',
  '\\b(?:python|bash|shell|numpy|powershell|test|flow|automation) scripts?\\b',
  '\\b(?:with|from|using|in) (?:a|your) (?:small |tiny )?scripts?\\b',
].join('|');
const TRAIN = '(?:^|and |, )train (?:a |your )?(?:[\\w-]+ ){0,2}?(?:models?|classifiers?)';
const CODING_WORDS = [
  'sql', 'mysql', 'postgres', 'postgresql', 'sqlite', 'urdf', 'ros', 'ros 2', 'ros2', 'rviz', 'gazebo', 'notebooks?',
  'jupyter', 'colab', 'python', 'in python', 'pandas', 'numpy', 'scikit-learn', 'sklearn', 'pytorch', 'tensorflow',
  'keras', 'javascript', 'typescript', 'react', 'angular', 'vue', 'next\\.js', 'node\\.js', 'nodejs', 'express',
  'django', 'flask', 'fastapi', 'spring boot', 'kotlin', 'swiftui', 'jetpack compose', 'flutter', 'dart',
  'react native', 'laravel', 'html', 'css', 'java', 'asp\\.net', 'git', 'github', 'repo', 'repos', 'repository',
  'unit tests?', 'integration tests?', 'widget tests?', 'ui tests?', 'selenium', 'playwright', 'cypress', 'pytest',
  'junit', 'xunit', 'dockerfile', 'docker', 'kubernetes', 'k8s', 'helm', 'terraform', 'ansible', 'serverless',
  'opencv', 'cv2', 'contours', 'flexbox', 'arduino', 'esp32', 'stm32', 'firmware', 'verilog', 'vhdl',
  'systemverilog', 'testbench', 'apex', 'lwc', 'programming', 'firebase', 'firestore', 'json', 'webhooks?',
  'middleware', '(?:two|three|\\d+) endpoints', 'error handler', 'background worker', 'circuit breaker',
  'pagination', 'paging 3', 'workmanager', 'riverpod', 'image_picker', 'serilog', 'ef core', 'mvc',
  'navigationstack', 'tabview', 'swift playground', 'pydantic', 'csv module',
  'read (?:a|\\d+ (?:[\\w-]+ ){0,3}?)csvs?', 'with classes', 'sealed class', 'data classes', 'structs', 'an enum',
  'async function', 'small function', 'abstract \\w+ class', 'ci/cd', 'airflow', 'prefect', 'dag', 'dbt',
  'great expectations', 'freertos', 'mutex', 'interrupt', 'the adc', 'with pwm', 'over uart', 'uart transmitter',
  'hpa', 'k6', 'rag', 'chroma', 'pgvector', 'embeddings', 'agent with', 'your agent', 'small agent', 'step limit',
  'fine-tune', 'transfer learning', 'resnet',
  TRAIN, 'platformer', 'game scene',
  'roll-a-ball', 'unity game', 'unreal engine', 'blueprints', 'cinemachine', 'netcode', 'prefabs',
  'scriptableobjects', 'gamemanager', 'object pooling', 'tilemap', 'merge conflict', 'alv', 'cds view', 'debugger',
  'breakpoint', 'hardfault', 'mlflow', 'mqtt (?:readings|broker)', 'influxdb', 'grep', 'custom event', 'undistort',
  'reprojection', 'run a detector', 'your detector', 'moveit 2', 'two pointers', 'hash maps', 'linked lists?',
  'analysis queries', 'dev and prod',
];
const CODING = words(...CODING_WORDS) + '|^implement\\b|(?<![\\w.])php\\b|(?<!\\w)(?:c\\+\\+|c#)(?!\\w)';
const TOOLS = words(
  'figma', 'canva', 'excel', 'google sheets?', 'sheets?', 'spreadsheets?', 'power bi', 'tableau', 'looker',
  'registers?', 'trackers?', 'bom', 'dashboards?', 'decks?', 'slides', 'powerpoint', 'pivots?', 'sumifs', 'countifs',
  'xlookup', 'vlookup', 'power query', 'record a macro', 'vba', 'formulas?',
) + '|\\b(?:make|build|create|in|pivot) (?:[\\w-]+ ){0,4}?tables?\\b(?! of)';
const DRAW_CALC = words(
  'draw', 'draws', 'sketch', 'sketches', 'sketched', 'diagrams?', 'handwritten', 'drawings of', 'redraw',
  'storyboard', 'calculate', 'calculates', 'hand calculations?', 'derive', 'derives', 'work out', 'works out',
  'simulate', 'simulated', 'simulator', 'method of joints', 'thevenin', 'rate analysis', 'take off', 'sculpt',
  'retopologi[sz]e', 'unwrap', 'uv layout', 'clean quads', 'render a still', 'bake', 'ladder logic', 'plc',
) + '|^model\\b|\\bmodel a simple\\b|^solve\\b|^size\\b|\\bsize (?:a|an|the)\\b|\\byour (?:\\w+ )?drawing\\b';
const WRITTEN = words(
  'list', 'lists', 'explain', 'explains', 'describe', 'describes', 'compare', 'compares', 'comparison', 'write',
  'writes', 'written', 'rewrite', 'note', 'notes', 'document', 'summari[sz]e', `in ${NUM} sentences`, 'table of',
);
const BUILD_APP = '\\b(?:build|rebuild|recreate|refactor|profile|dockeri[sz]e|containeri[sz]e|deploy|publish|upload|call|fetch'
  + '|add|implement|test|expose|serve)\\b(?:\\W+[\\w-]+){0,9}?\\W+(?:apps?|apis?|bots?)\\b'
  + '|\\byour (?:\\w+ )?(?:apps?|apis?|bots?)\\b';
const CAPTURE = words(
  'capture', 'captures', 'breadboard', 'multimeter', 'photograph', 'vernier', 'micrometer', 'oscilloscope',
  'on a bench', 'before and after photos',
);
const LAB = words(
  'selinux', 'packet tracer', 'gns3', 'vlans?', 'ospf', 'hsrp', 'routers', 'firewalld', 'ufw', 'fstab', 'lvm',
  'sysmon', 'audit logging', 'mfa', 'iam', 'snapshot', 'tallyprime', 'certification', 'record-triggered flow',
  'screen flow', 'permission set', 'custom object', 'developer edition', 'sign up for',
) + '|/etc/|/srv/';
/** [proof, rule name, regex] in order; the first match wins. */
export const PROOF_RULES = [
  ['file', 'on paper or by hand, then checked', '\\b(?:on paper|by hand)\\b.*\\bthen\\b'],
  ['github', 'code', CODE_CTX],
  ['github', 'a script', SCRIPT],
  ['github', 'coding words', CODING],
  ['file', 'on paper or by hand', words('on paper', 'by hand')],
  ['text', 'a written task', '^(?:write|draft|make a table of)\\b'],
  ['link', 'design tools and sheets', TOOLS],
  ['file', 'drawing and calculating', DRAW_CALC],
  ['text', 'written answers', WRITTEN],
  ['github', 'building an app or API', BUILD_APP],
  ['file', 'a capture or a photo of physical work', CAPTURE],
  ['file', 'a lab or admin setup', LAB],
  ['link', 'a site', words('site', 'website', 'blog', 'woocommerce')],
  ['file', 'a setup task', words(
  'install', 'installs', 'configure', 'configures', 'set up', 'sets up', 'ssh', 'static ip',
)],
].map(([proof, name, rx]) => [proof, name, new RegExp(rx)]);
const NOT_CODE_RX = new RegExp(NOT_CODE, 'g');
export const PROOFS = ['github', 'file', 'link', 'text'];

/** The proof a task's wording asks for (first rule that matches; 'link' when none does). */
export function classifyTask(text, why = false) {
  const t = String(text || '').toLowerCase().replace(NOT_CODE_RX, ' ');
  for (const [proof, name, rx] of PROOF_RULES) if (rx.test(t)) return why ? [proof, name] : proof;
  return why ? ['link', 'default'] : 'link';
}

/** A task from the content files: {text, proof}, also for an old plain string. */
export function normTask(t) {
  if (typeof t === 'string') return { text: t, proof: classifyTask(t) };
  const text = String(t?.text || '');
  return { text, proof: PROOFS.includes(t?.proof) ? t.proof : classifyTask(text) };
}

/* ---------- checks (the same on the server) ---------- */
export const MIN_WORDS = 40;
export const MAX_TEXT = 3000;
export const MAX_URL = 500;
export const MAX_FILE = 5 * 1024 * 1024;
export const FILE_TYPES = ['image/jpeg', 'image/png', 'application/pdf'];
export const GITHUB_RX = /^https:\/\/github\.com\/[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9._-]{1,100}(?:[/?#]\S*)?$/;

export const wordCount = (s) => String(s || '').trim().split(/\s+/).filter(Boolean).length;

export function isHttpsUrl(v) {
  const s = String(v || '').trim();
  if (!s || s.length > MAX_URL || /\s/.test(s)) return false;
  try {
    const u = new URL(s);
    return u.protocol === 'https:' && u.hostname.includes('.') && !u.username && !u.password;
  } catch { return false; }
}
export const isGithubUrl = (v) => GITHUB_RX.test(String(v || '').trim()) && String(v).trim().length <= MAX_URL;

/** '' when the value is good proof of this kind, else what to fix. */
export function proofError(kind, value) {
  const v = String(value || '').trim();
  if (kind === 'github') return isGithubUrl(v) ? '' : 'Add a GitHub repo link, for example https://github.com/you/project';
  if (kind === 'link') return isHttpsUrl(v) ? '' : 'Add a full https link, for example https://example.com/your-work';
  if (kind === 'text') {
    if (v.length > MAX_TEXT) return `Keep your answer under ${MAX_TEXT} characters.`;
    const n = wordCount(v);
    return n >= MIN_WORDS ? '' : `Write at least ${MIN_WORDS} words (${n} so far).`;
  }
  return 'Unknown proof.';
}

/** A file picked in the browser: JPG, PNG or PDF up to 5 MB (the server checks the bytes again). */
export function fileError(file) {
  if (!file) return 'Choose a file.';
  const typeOk = FILE_TYPES.includes(file.type) || /\.(jpe?g|png|pdf)$/i.test(file.name || '');
  if (!typeOk) return 'Add a JPG, PNG or PDF file.';
  if (file.size > MAX_FILE) return 'This file is over 5 MB. Add a smaller one.';
  if (!file.size) return 'This file is empty.';
  return '';
}

/* ---------- a task's saved state ---------- */

/** A task's saved value, also from before proofs ({done, github}): {done, proof, show, needsProof, github?}. */
/**
 * The kind of a saved proof: the kind the person chose, stored with it. An old proof saved without one falls back to
 * the task's suggested kind when its content fits that kind, else to the kind its content shows.
 */
export function proofKind(p, suggested) {
  if (!p || typeof p !== 'object') return null;
  if (PROOFS.includes(p.type)) return p.type;
  if (p.file && typeof p.file === 'object') return 'file';
  if (typeof p.text === 'string' && p.text.trim()) return 'text';
  const url = String(p.url || '').trim();
  if (!isHttpsUrl(url)) return null;
  if (suggested === 'link' || (suggested === 'github' && isGithubUrl(url))) return suggested;
  return isGithubUrl(url) ? 'github' : 'link';
}

export function normValue(v, suggested) {
  const x = v || {};
  const kind = proofKind(x.proof, suggested);
  let proof = kind ? { ...x.proof, type: kind } : null;
  let github;
  if (!proof && x.github) {
    const url = String(x.github).trim();
    if (isHttpsUrl(url)) proof = { type: isGithubUrl(url) ? 'github' : 'link', url };
    else github = url;
  }
  const done = !!x.done;
  return { done, proof, show: !!x.show && done && !!proof, needsProof: done && !proof, ...(github ? { github } : {}) };
}

/** 'none' (Not started), 'proof' (Proof added) or 'done' (Done). */
export const taskStatus = (v) => { const n = normValue(v); return n.done ? 'done' : n.proof ? 'proof' : 'none'; };
export const STATUS_LABEL = { none: 'Not started', proof: 'Proof added', done: 'Done' };
export const PROOF_LABEL = { github: 'GitHub link', link: 'Link', file: 'File', text: 'Written answer' };

/** "N of M done" for a step's tasks. */
export function stepTaskProgress(tasks, values, ids) {
  const m = tasks.length;
  const n = ids.filter((id) => normValue(values?.[id]).done).length;
  return { n, m, pct: m ? Math.round((100 * n) / m) : 0 };
}

export const fileSize = (b) => (b >= 1024 * 1024 ? `${(b / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);
