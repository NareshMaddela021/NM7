// "Projects from learning paths" on the Job Profile: the task text and the role and step it belongs to, for the done
// tasks with proof that the person chose to show (the server sends only slug, task id and proof). Loaded on demand,
// so the Job Profile pages don't carry every roadmap until there is something to show.
import { ROADMAPS, roleById } from './learnPaths';
import { QUIZZES } from './stepQuiz';
import { normTask } from './taskProof';

/** {role, step, text, proof (the suggested kind)} for a task id like "s3-task-2", or null when the roadmap or task is not there. */
export function taskInfo(slug, tid) {
  const m = /^(s\d{1,2})-task-(\d{1,2})$/.exec(tid || '');
  const road = ROADMAPS[slug];
  if (!m || !road) return null;
  const raw = QUIZZES[slug]?.steps?.[m[1]]?.tasks?.[Number(m[2]) - 1];
  if (raw === undefined) return null;
  const step = road.steps.find((s) => s.id === m[1]);
  const t = normTask(raw);
  return { role: roleById(slug)?.name || road.title, step: step ? `Step ${step.n}: ${step.title}` : '', text: t.text, proof: t.proof };
}
