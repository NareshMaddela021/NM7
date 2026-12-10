// ATS check -> "Upload a file (PDF or Word)": the file is read in this browser by the same reader as "Rebuild my old
// resume" and the home page scan (lib/import), scored with the same checks, and thrown away. Nothing is uploaded and
// no AI is used. Only "Save this check" (score + file name) or "Make it an Nm7 resume" keeps anything.
import { applyImport } from '../../lib/import/apply';
import { blankResume } from '../../lib/customerStore';
import { completeResume } from '../builder/schema';
import { TEMPLATE_PRESETS } from '../builder/design';

export const UPLOAD = '__upload'; // the Resume dropdown's last option
export const ACCEPT = '.pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document';
export const UNREADABLE = 'We couldn’t read the text in this file. Try Snap photos or upload a Word file.';
const NO_TEXT = new Set(['scanned', 'password', 'unreadable']); // a scanned image or a locked / broken PDF

/** Reads the file into resume data (the reader's own errors keep their message; no text at all gets one message). */
export async function readUpload(file, read) {
  try {
    const R = await read(file, 'resume', () => {});
    return { fileName: R.fileName || file.name, data: toResume(R) };
  } catch (e) {
    if (NO_TEXT.has(e?.code)) throw Object.assign(new Error(UNREADABLE), { code: 'no_text' });
    throw Object.assign(new Error(e?.code ? e.message : 'Something went wrong while reading this file. Try another copy.'), { code: e?.code || 'error' });
  }
}

/** The reader's result as an editable Nm7 resume (the same steps as the builder's import, in its suggested template). */
export function toResume(R, account) {
  const base = completeResume(blankResume(account));
  const d = completeResume(applyImport(base, R.data, 'replace'));
  const preset = TEMPLATE_PRESETS[R.suggest] ? R.suggest : 'fresher';
  return { ...d, design: { ...TEMPLATE_PRESETS[preset].design, preset } };
}

/** Which builder section fixes each check (null: the template step). */
const FIX_AT = [
  [/^Name, email/, 'personal'], [/^LinkedIn/, 'links'], [/^Summary/, 'summary'], [/^Experience or projects/, 'exp'],
  [/^Results with numbers/, 'exp'], [/^Bullets/, 'exp'], [/^Add bullets/, 'proj'], [/skills/, 'skills'], [/^Education/, 'edu'], [/^Matches the job/, 'skills'],
];
export const sectionFor = (label) => FIX_AT.find(([re]) => re.test(label))?.[1] || null;
/** Where "Fix these in the builder" opens: the first check that needs work. */
export const builderLink = (sec) => (sec ? `/me/builder?start=section&sec=${sec}` : '/me/builder?start=templates');
export const resumeNameOf = (fileName) => `${(fileName || 'My file').replace(/\.(pdf|docx)$/i, '').slice(0, 40)} · from my file`;
/** "Save this check": only the score and the file name. */
export const savedCheckLabel = (company, fileName) => `${company.trim() || 'Saved check'} · ${fileName}`.slice(0, 120);
