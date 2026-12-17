// nm7 Courses, the side playground for Git and GitHub basics (PR L2): the safe practice terminal (git/GitTerminal.jsx,
// a pretend Git in this browser) starting where this lesson's Try it starts, with no goals: type any command, nothing
// is checked or saved. Reset starts it again.
import { useMemo } from 'react';
import GitTerminal from '../git/GitTerminal';

export const freeTask = (lesson) => ({ id: `${lesson.id}-playground`, start: lesson.tryIt?.start || {}, goals: [] });

export default function GitPlayground({ lesson, t }) {
  const task = useMemo(() => freeTask(lesson), [lesson]);
  return <div className="pg-git" data-testid="pg-git"><GitTerminal task={task} t={t} /></div>;
}
