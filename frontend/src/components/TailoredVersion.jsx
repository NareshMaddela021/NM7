// The tailored version of the resume for one job (Auto Apply 2.0: app/autoapply/tailoring.py `public`): how it was
// made, what changed, the cover note, the ready answers and the summary on the resume. Shown in "What was sent" and
// the approval list (pages/me/AutoApplyV2.jsx) and on "Your first pick" (FirstPick.jsx). `w` gives the words in the
// person's language; English when it is left out.
const EN = {
  none: 'No tailored version yet.', ai: 'Tailored with AI, checked against your resume',
  rules: 'Your resume, reordered for this job (rules version)',
  blocked: ' · the AI draft added something not on your resume, so it was not used',
  cover: 'Cover note', answers: 'Ready answers', summary: 'Summary on the resume',
};

export default function TailoredVersion({ v, w = EN }) {
  if (!v) return <p className="xs muted" style={{ margin: 0 }}>{w.none}</p>;
  return (
    <div className="stack g8 aa2-version" data-testid="aa2-version">
      <span className="xs muted">{v.source === 'ai' ? w.ai : w.rules}{v.truth.blocked ? w.blocked : ''}</span>
      {v.changes.length > 0 && <ul className="xs aa2-plain">{v.changes.map((c) => <li key={c.kind}>{c.label}</li>)}</ul>}
      <strong className="small">{w.cover}</strong>
      <div className="aa2-note small" data-testid="aa2-cover">{v.coverNote.map((l, i) => <p key={i}>{l}</p>)}</div>
      {v.answers.length > 0 && (
        <>
          <strong className="small">{w.answers}</strong>
          <dl className="aa2-answers small">{v.answers.map((a) => <div key={a.question}><dt>{a.question}</dt><dd>{a.answer}</dd></div>)}</dl>
        </>
      )}
      {v.resume?.summary && <><strong className="small">{w.summary}</strong><p className="small" style={{ margin: 0 }}>{v.resume.summary}</p></>}
    </div>
  );
}
