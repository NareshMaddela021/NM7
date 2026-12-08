// "Projects from learning paths" on the Job Profile: done tasks with proof that the person chose to show (Show on my
// Job Profile), with the task, its role and step, and the link, file or short answer. Read only: nothing here is
// written into the Job Profile. Used on the owner's Job Profile and in the expert's view of a shared Job Profile.
import { useEffect, useState } from 'react';
import ProofShown from './ProofShown';

export default function LearnProjects({ items, filePath, empty = null }) {
  const [info, setInfo] = useState(null);
  useEffect(() => {
    if (!items?.length) return undefined;
    let on = true;
    import('../lib/learnProjects').then((m) => on && setInfo(() => m.taskInfo));
    return () => { on = false; };
  }, [items?.length]);
  if (!items?.length) return empty;
  if (!info) return null;
  const rows = items.map((it) => ({ it, t: info(it.slug, it.taskId) })).filter((r) => r.t);
  if (!rows.length) return empty;
  return (
    <ul className="lp-learn-projects" aria-label="Projects from learning paths" data-testid="learn-projects">
      {rows.map(({ it, t }) => (
        <li key={`${it.slug}:${it.taskId}`}>
          <strong className="small">{t.text}</strong>
          <span className="xs muted">{t.role}{t.step ? ` · ${t.step}` : ''}</span>
          <ProofShown proof={it.proof} filePath={filePath} compact />
        </li>
      ))}
    </ul>
  );
}
