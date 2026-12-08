// "Projects from learning paths" on the Job Profile: done tasks with proof that the person chose to show (Show on my
// Job Profile), with the task, its role and step, the kind of proof, and the link, file or short answer. Read only: nothing here is
// written into the Job Profile. Used on the owner's Job Profile and in the expert's view of a shared Job Profile.
import { useEffect, useState } from 'react';
import ProofShown from './ProofShown';
import { PROOF_LABEL, proofKind } from '../lib/taskProof';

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
  const rows = items.map((it) => {
    const t = info(it.slug, it.taskId);
    const kind = t && proofKind(it.proof, t.proof);
    return { it, t, proof: kind ? { ...it.proof, type: kind } : null };
  }).filter((r) => r.t && r.proof);
  if (!rows.length) return empty;
  return (
    <ul className="lp-learn-projects" aria-label="Projects from learning paths" data-testid="learn-projects">
      {rows.map(({ it, t, proof }) => (
        <li key={`${it.slug}:${it.taskId}`}>
          <strong className="small">{t.text}</strong>
          <span className="xs muted">{t.role}{t.step ? ` · ${t.step}` : ''}</span>
          <span className="lp-tag lp-proof-type" data-testid="learn-project-kind">{PROOF_LABEL[proof.type]}</span>
          <ProofShown proof={proof} filePath={filePath} compact />
        </li>
      ))}
    </ul>
  );
}
