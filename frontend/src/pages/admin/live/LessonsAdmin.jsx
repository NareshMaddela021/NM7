// Admin -> Practice -> Courses (nm7 Courses K3; backend app/lessons/admin.py, "jobs" access, every change audit
// logged). Every course with its live lessons in order: students who finished each one, the average Try it runs, the
// drop-off from the lesson before, Hidden, and the fields with edited words (SQL, DSA, visually, Excel, How the web
// works and APIs and Aptitude, visually). Open a lesson to preview it (its steps, SQL and Try it (a DSA lesson's in
// Python; an Excel lesson's: the cell and the right formula, E3; a web lesson's: the request, W3; an Aptitude lesson's
// timed question with its answer), with the edited words laid over the file) and to:
//  - Hide it: it disappears for students (course page, links, Daily practice) and everyone's progress is kept.
//  - Edit its words: title, goal, step titles and narration, Guess questions and replies, recap lines, key points, Try it's task
//    and hints. Never the SQL, tables or expected rows (the server refuses those paths), so the checked results stay
//    true. An empty box puts the file's words back.
// Lessons are files keyed by id (frontend/src/content/courses); the overrides are laid over them by id.
// The SQL card links to its Lesson videos page (LessonVideosAdmin.jsx: upload each lesson's video to Cloudflare R2).
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, http, useAction, useApi } from './common';
import { LABELS } from '../../../lib/lessons/engine';
import { applyText, courseById, textFields } from '../../../lib/lessons';
import { loadLesson } from '../../../lib/lessons/load';
import { aiTryAnswer } from '../../../lib/lessons/ai/admin'; // AI basics (I2) Try it answers
import '../../../styles/me-kit.css';
import '../../../styles/admin-jobs.css';

/** Try it's solution to preview: SQL's is one query; a DSA lesson's is code per language (Python shown); a web lesson's
 *  is a request (method and address, headers, body: How the web works and APIs, W3). */
export const solutionText = (s) => {
  if (typeof s === 'string') return s;
  if (Array.isArray(s)) return s.map((x) => (typeof x === 'string' ? x : x?.hub ? `(on Practice GitHub: ${x.hub.do})` : `(edit ${x?.write})`)).join('\n'); // a Git lesson's commands (G3)
  if (s?.url) return [`${s.method} ${s.url}`, ...(s.headers || []).map((h) => `${h.name}: ${h.value}`), ...(s.body ? ['', s.body] : [])].join('\n');
  return s?.python || '';
};
/** Try it's right answer to preview: the solution, or an Excel lesson's formula with its cell ("G2 to G4: =SUMIF(...)", E3). */
export const tryItText = (t) => (t?.cell ? `${t.cell}${t.fill ? ` to ${t.fill}` : ''}: ${t.solution}` : solutionText(t?.solution));

/** An Aptitude lesson's Try it answer to preview: the right option, or the number with its unit. */
export const aptAnswerText = (t) => (t?.options ? t.options[t.answer] : `${t?.answer}${t?.unit ? ` ${t.unit}` : ''}`);

/** "40%" or a dash. */
const share = (v) => (v === null || v === undefined ? '—' : `${v}%`);

/** The words a save sends: only the fields changed from what is saved now ('' puts the file's words back). */
export function changedText(fields, saved, draft) {
  const out = {};
  for (const { path, value } of fields) {
    const now = saved[path] ?? '';
    const want = (draft[path] ?? now).trim();
    if (want === value.trim()) { if (now) out[path] = ''; continue; } // the same as the file: no override
    if (want !== now) out[path] = want;
  }
  return out;
}

function Preview({ lesson }) {
  return (
    <div className="stack g12" data-testid="ad-ls-preview">
      <div className="stack g4">
        <strong style={{ fontSize: 18 }}>{lesson.title}</strong>
        <span className="small muted">{lesson.goal}</span>
      </div>
      <ol className="stack g8" style={{ paddingLeft: 18, margin: 0 }}>
        {lesson.steps.map((st, i) => (
          <li key={i} className="stack g4">
            <span className="small"><strong>{LABELS[st.label] || st.label}: {st.title}</strong></span>
            <span className="small">{st.text}</span>
            {st.guess && <span className="small muted">Guess: {st.guess.question} ({st.guess.options.join(' / ')})</span>}
            {st.sql && <pre className="px-pre xs" style={{ margin: 0 }}>{st.sql}</pre>}
          </li>
        ))}
      </ol>
      <div className="stack g4"><strong className="small">Recap</strong><ul style={{ margin: 0, paddingLeft: 18 }}>{lesson.recap.map((r) => <li key={r} className="small">{r}</li>)}</ul></div>
      {lesson.keyPoints?.length > 0 && <div className="stack g4" data-testid="ad-ls-keypoints"><strong className="small">Key points</strong><ul style={{ margin: 0, paddingLeft: 18 }}>{lesson.keyPoints.map((k) => <li key={k} className="small">{k}</li>)}</ul></div>}
      {lesson.tryIt && lesson.scene === 'apt' && (
        <div className="stack g4" data-testid="ad-ls-apt-try"><strong className="small">Try it</strong><span className="small">{lesson.tryIt.question}</span><span className="small">Answer: {aptAnswerText(lesson.tryIt)} · {lesson.tryIt.seconds} s</span></div>
      )}
      {lesson.tryIt && lesson.scene !== 'apt' && <div className="stack g4"><strong className="small">Try it</strong><span className="small">{lesson.tryIt.task || lesson.tryIt.text}</span><pre className="px-pre xs" style={{ margin: 0 }} data-testid="ad-ls-solution">{lesson.scene === 'ai' ? aiTryAnswer(lesson.tryIt) : tryItText(lesson.tryIt)}</pre></div>}
    </div>
  );
}

function One({ id, course, ov, onBack, onSaved }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [file, setFile] = useState(undefined);
  const [draft, setDraft] = useState({});
  const saved = useMemo(() => ov?.text || {}, [ov]);
  useEffect(() => { let on = true; loadLesson(course, id).then((l) => on && setFile(l), () => on && setFile(null)); return () => { on = false; }; }, [course, id]);
  const fields = useMemo(() => (file ? textFields(file) : []), [file]);
  const shown = useMemo(() => (file ? applyText(file, { ...saved, ...draft }) : null), [file, saved, draft]);
  const save = (body, ok) => run(async () => { await http(`/api/admin/lessons/${encodeURIComponent(id)}`, { method: 'PUT', body }); setDraft({}); onSaved(); }, ok);
  const text = changedText(fields, saved, draft);
  return (
    <div className="stack g16" data-testid="ad-ls-one">
      <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={onBack}>All lessons</button>
      <div className="row g8 wrap" style={{ alignItems: 'center' }}>
        <strong>{id}</strong>
        {ov?.hidden && <span className="mchip mchip-neutral" data-testid="ad-ls-hidden">Hidden from students</span>}
        <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => save({ hidden: !ov?.hidden }, ov?.hidden ? 'Lesson shown' : 'Lesson hidden')} data-testid="ad-ls-hide">{ov?.hidden ? 'Show to students' : 'Hide from students'}</button>
        <span className="xs muted">Hiding keeps everyone’s progress.</span>
      </div>
      {file === undefined ? <p className="muted small" role="status">Loading the lesson...</p> : !file ? (
        <p className="small" role="alert">This lesson’s file isn’t in the app yet, so there is nothing to preview or edit.</p>
      ) : (
        <div className="row g16 wrap" style={{ alignItems: 'flex-start' }}>
          <section className="card stack g12" style={{ flex: '1 1 340px' }} aria-label="Preview"><Preview lesson={shown} /></section>
          <form className="card stack g8" style={{ flex: '1 1 340px' }} aria-label="Edit the words" onSubmit={(e) => { e.preventDefault(); if (Object.keys(text).length) save({ text }, 'Words saved'); }} data-testid="ad-ls-form">
            <strong className="small">Edit the words</strong>
            <span className="xs muted">Words only: the SQL, tables and expected rows can’t be edited, so the checked results stay true. Empty a box to put the file’s words back. No links.</span>
            {fields.map(({ path, value }) => (
              <label key={path} className="small stack g4">
                <span className="xs muted">{path}{saved[path] ? ' (edited)' : ''}</span>
                <textarea className="input" rows={path.endsWith('text') ? 3 : 1} maxLength={2000} value={draft[path] ?? saved[path] ?? value}
                  onChange={(e) => setDraft((d) => ({ ...d, [path]: e.target.value }))} data-testid={`ad-ls-field-${path}`} />
              </label>
            ))}
            <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy || !Object.keys(text).length} data-testid="ad-ls-save">Save words</button>
          </form>
        </div>
      )}
    </div>
  );
}

export function LiveLessons() {
  const st = useApi('/api/admin/lessons');
  const [open, setOpen] = useState(null);
  return (
    <div className="adx stack g16">
      <PageHead title="Courses" sub="nm7 Courses: completion and drop-off per lesson. Preview a lesson, hide it, or edit its words (never its SQL, formulas or rows)." />
      <Loading st={st}>{(d) => {
        if (open) {
          return <One id={open.id} course={open.course} ov={d.overrides[open.id]} onBack={() => setOpen(null)} onSaved={st.reload} />;
        }
        return (
          <div className="stack g16">
            {d.courses.map((c) => {
              const plan = courseById(c.id);
              return (
                <section key={c.id} className="card stack g8" data-testid={`ad-ls-course-${c.id}`}>
                  <div className="row g8 wrap" style={{ alignItems: 'center', justifyContent: 'space-between' }}>
                    <strong>{plan?.title || c.id}</strong>
                    {['sql', 'dsa', 'py', 'js', 'pe', 'ge', 'ag', 'pm', 'da', 'st', 'pb', 'excel', 'aptitude', 'ml', 'dl', 'nl', 'mlops'].includes(c.id) && <Link className="btn btn-outline btn-sm" to={`/admin/practice-courses/${c.id}/videos`} data-testid={c.id === 'sql' ? 'ad-ls-videos' : `ad-ls-videos-${c.id}`}>Lesson videos</Link>}
                  </div>
                  <span className="small muted">{c.lessons.length} of {c.planned} lessons live · {c.students} students with a lesson finished. Drop-off: of the students who finished the lesson before, the share who haven’t finished this one.</span>
                  <div style={{ overflowX: 'auto' }}>
                    <table className="table" data-testid="ad-ls-table">
                      <thead><tr><th scope="col">Lesson</th><th scope="col">Finished</th><th scope="col">Avg Try it runs</th><th scope="col">Drop-off</th><th scope="col">State</th></tr></thead>
                      <tbody>{c.lessons.map((l) => {
                        const info = plan?.lessons.find((x) => x.id === l.id);
                        return (
                          <tr key={l.id} data-testid={`ad-ls-row-${l.id}`}>
                            <td><button type="button" className="btn btn-ghost btn-sm" onClick={() => setOpen({ id: l.id, course: c.id })} data-testid={`ad-ls-open-${l.id}`}>{info ? `${info.chapter}.${info.n} ${info.title}` : l.id}</button></td>
                            <td>{l.done}</td>
                            <td>{l.avgTries ?? '—'}</td>
                            <td>{share(l.dropOff)}</td>
                            <td className="small">{[l.hidden && 'Hidden', l.edited && `${l.edited} edited`, info && !info.file && 'No file yet'].filter(Boolean).join(' · ') || 'Live'}</td>
                          </tr>
                        );
                      })}</tbody>
                    </table>
                  </div>
                </section>
              );
            })}
          </div>
        );
      }}</Loading>
    </div>
  );
}
