// nm7 Courses (PR L3): the words the course page's certificate row needs for a course with an exam. Merged into
// COURSE_STRINGS (lib/lessons/strings.js), so useCourseT() finds them. Everything else (the exam and grand assignment
// pages, the grand assignment rows and the exam card, loaded after the course page) is in pageStrings.js. A missing
// Telugu or Hindi word falls back to English.
export const EXAM_STRINGS = {
  en: {
    'ex.certNeeds': 'Pass the course exam ({p}% or more) to get it.',
    'ex.certByExam': 'Passed the course exam with {p}%.',
  },
};
