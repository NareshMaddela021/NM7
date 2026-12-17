// Prompt challenges: where other parts of nm7 link to them. Kept free of content imports so a lesson page stays small.
// The AI basics course's "Prompting well" chapter (course "ai", lessons ai-3-1 to ai-3-5; the plan calls it Chapter 2)
// names Prompt challenges (as text, no link: PR L7 keeps students inside the course) in its Coding practice part
// (pages/me/courses/practise/InCoursePractise.jsx).
export const PROMPT_CHALLENGES_PATH = '/me/practice/prompts?tab=challenges'; // PR D1: the Real-work challenges tab of Prompts
export const PROMPTING_CHAPTER = { course: 'ai', chapter: 3 };

/** The Practise step's link for a lesson ({ to, text, line }), or null when the lesson is not in that chapter. */
export function practiseLink(lesson) {
  if (!lesson || lesson.course !== PROMPTING_CHAPTER.course) return null;
  const chapter = Number(lesson.chapter) || Number(String(lesson.id || '').split('-')[1]);
  if (chapter !== PROMPTING_CHAPTER.chapter) return null;
  return {
    to: PROMPT_CHALLENGES_PATH,
    text: 'Try Prompt challenges',
    line: 'Write prompts for real work tasks, see the exact token count and check them against a checklist. Free, no AI needed.',
  };
}
