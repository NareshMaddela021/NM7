// nm7 Courses G3, Git and GitHub basics: its links from other pages (content/courses/git/links.json). The Job Profile's
// GitHub link field nudges to the Show your work chapter (a GitHub profile recruiters notice), and the Projects page
// (internships and live projects) to putting a project live with a repository link. Only a live lesson is linked
// (liveLessons). Home, Daily practice and Learning paths are in lib/lessons/links.js.
import LINKS from '../../../content/courses/git/links.json';
import { liveLessons } from '../links';

export const GIT_LINKS = LINKS;

/** The Git lesson a page suggests (profile, projects), or null when it isn't live. */
export const gitPlaceLesson = (place) => liveLessons(LINKS.places[place] ? [LINKS.places[place]] : [])[0] || null;
