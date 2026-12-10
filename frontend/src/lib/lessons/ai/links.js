// nm7 Courses I2, AI basics for everyone: its connections to the rest of nm7 (content/courses/ai/links.json). An AI
// literacy question (Placement aptitude) links the lessons that teach it, a Prompt practice kind links the prompting
// lessons, and the resume and interview prep pages suggest one lesson of chapter 5 (AI at work). Every link goes by id
// through the course plan and only to a live lesson (liveLessons): a lesson that isn't here is never linked.
// Home, Daily practice and Learning paths are in lib/lessons/links.js.
import LINKS from '../../../content/courses/ai/links.json';
import { liveLessons } from '../links';

export const AI_LINKS = LINKS;

/** The live lessons that teach an AI literacy question, at most `max` ([] for any other question). */
export const questionLessons = (qid, max = 2) => liveLessons(LINKS.questions[qid] || []).slice(0, max);

/** The live lessons behind a Prompt practice kind (better, missing, fix). */
export const promptLessons = (kind) => liveLessons(LINKS.prompts[kind] || []);

/** The lesson a page suggests (resumes, interview), or null when it isn't live. */
export const placeLesson = (place) => liveLessons(LINKS.places[place] ? [LINKS.places[place]] : [])[0] || null;
