// DSA course mode (PLAN DSA-BEGINNER): small pieces the DSA screens share. The language switch (Python | JavaScript |
// Java | C++, lib/dsacourse/lang.js: picked once, remembered, the same in every code panel and the workspace; hidden
// in chapter 1, which is Python only) and the languages of a chapter.
import { COURSE_LANGS, useCourseLang } from '../../../../../lib/dsacourse/lang';

/** The languages a chapter's code is shown in: Python only in a Python chapter (DSA chapter 1, the Python course),
 *  JavaScript only in a JavaScript chapter (the JavaScript course), prompts only in a prompt chapter (the Prompt
 *  engineering course), else all four. */
const ONE_LANG = ['python', 'javascript', 'prompt'];
export const chapterLangs = (order, n) => {
  const lang = order?.chapters?.find((c) => c.n === n)?.lang;
  return ONE_LANG.includes(lang) ? [lang] : COURSE_LANGS.map((l) => l.id);
};

/** [lang, setLang] for the chapter of this item. */
export const useItemLang = (order, item) => useCourseLang(chapterLangs(order, item?.chapter));

/** The switch: one button per language, the picked one pressed. Hidden with one language. */
export function LangSwitch({ langs, value, onChange, label = 'Code language' }) {
  if (!langs || langs.length < 2) return null;
  return (
    <div className="dx-langs" role="group" aria-label={label} data-testid="dx-langs">
      {COURSE_LANGS.filter((l) => langs.includes(l.id)).map((l) => (
        <button key={l.id} type="button" className="cm-ibtn" aria-pressed={value === l.id} onClick={() => onChange(l.id)} data-testid={`dx-lang-${l.id}`}>{l.label}</button>
      ))}
    </div>
  );
}

export function Soon({ children }) {
  return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">{children}</div>;
}

/** Files a student downloads to try the lesson on their own computer (a kit's downloads: the Power BI course's sample
 *  dataset, served from public/), as plain links. Nothing when the course has none. */
export function Downloads({ files, title = 'Try it in Power BI Desktop: download the sample dataset', testid = 'cm-downloads' }) {
  if (!files?.length) return null;
  return (
    <div className="cm-callout" data-testid={testid}>
      <b>{title}</b>
      <ul className="cm-read-list">
        {files.map((f) => <li key={f.href}><a href={f.href} download>{f.label}</a></li>)}
      </ul>
    </div>
  );
}
