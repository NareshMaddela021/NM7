// "Placement readiness" card strings (Plan C, college placement readiness; PR D1: the name used everywhere, and the
// Home block's strings, rd.home.* and rd.next.*). English only for now: Telugu and Hindi are left
// empty on purpose (hidden until translated), and a missing string falls back to English, like the other card
// string files (collegeAutoStrings.js). They live here, not in src/i18n/pages.json, so they load only with the card.
import { translate } from '../../lib/i18n';

export const RD_STRINGS = {
  en: {
    'rd.title': 'Placement readiness',
    'rd.sub': 'Your Placement readiness from your practice, resume and interview prep. Recent work (the last 60 days) counts more.',
    'rd.home.sub': 'One score from Coding, SQL, Aptitude, Resume and Interview.',
    'rd.home.score': 'Placement readiness score',
    'rd.home.noScore': 'Your score appears once 3 of the 5 parts have a score. Practise a little in each.',
    'rd.home.next': 'Next step: {thing}',
    'rd.home.weakest': 'Your weakest part is {part}.',
    'rd.home.details': 'See details',
    'rd.home.level': 'Level',
    'rd.home.health': 'Resume health',
    'rd.home.match': 'Job match',
    'rd.home.matchLine': 'Compare your resume with a job you want and see what is missing.',
    'rd.home.matchGo': 'Check a job match',
    'rd.home.skill': 'Skill check',
    'rd.home.points': 'Points',
    'rd.home.more': 'Everything about your Placement readiness',
    'rd.next.coding': 'Practise coding',
    'rd.next.sql': 'Practise SQL',
    'rd.next.aptitude': 'Practise aptitude',
    'rd.next.resume': 'Improve your resume score',
    'rd.next.interview': 'Practise an interview',
    'rd.overall': 'Overall',
    'rd.noData': 'Not enough data yet',
    'rd.noDataHelp': 'Practise a little more in this area and a score will appear.',
    'rd.points': 'Total points',
    'rd.week': 'This week',
    'rd.streak': 'Activity streak',
    'rd.days': '{n} days',
    'rd.days.one': '{n} day',
    'rd.pointsFrom': 'Where your points came from',
    'rd.noPoints': 'No points yet. Solve a practice problem to earn your first ones.',
    'rd.shared': 'Your college sees this because you chose to share: {colleges}.',
    'rd.notShared': 'Your college cannot see this.',
    'rd.plansTitle': 'Plans from your college',
    'rd.plansNone': 'Nothing assigned yet. Practice plans and drive prep sprints from your college will show here.',
    'rd.planFrom': 'From {college}',
    'rd.planDay': 'Day {day} of 14',
    'rd.planDayN': 'Day {n}',
    'rd.planFinished': 'Finished',
    'rd.planDone': '{pct}% done: {done} of {total} tasks, Daily practice on {daily} days',
    'rd.planToday': 'Today',
    'rd.planDaily': 'Finish today’s Daily practice set',
    'rd.planAll': 'See all 14 days',
    'rd.planTodayTitle': 'Today in your plan from your college',
    'rd.planDailyDone': 'Today’s Daily practice set is done too. Nice.',
    'rd.planDailyToo': 'Today’s Daily practice set above is part of your plan too.',
    'rd.how': 'How is this worked out?',
    'rd.how1': 'Each skill is scored 0 to 100 from things you already do on Nm7: Aptitude (aptitude practice, mock company tests, Aptitude course quizzes), Coding (coding practice, Programming basics, DSA course quizzes, contests), SQL (SQL practice, SQL course quizzes, the SQL contest), Resume (resume ATS score, Job Profile, LinkedIn check) and Interview (interview practice, skill checks, interview reviews).',
    'rd.how2': 'Work from the last 60 days counts more than older work. Overall is the average of the skills that have a score; it appears once 3 skills do.',
    'rd.how3': 'Bands: 75 and above Placement ready, 60 to 74 On track, 40 to 59 Building up, below 40 Getting started.',
    'rd.practice': 'Practice',
  },
  te: {},
  hi: {},
};

/** rt(lang)('rd.title') -> the string in that language, else English. */
export const rt = (lang = 'en') => (key, vars) => translate(lang, key, vars, RD_STRINGS);

/** Points sources as the activity card names them (lib/points.js SOURCE_NAME), kept here so the card stays small. */
export const RD_SOURCE_NAME = {
  coding: 'Coding',
  sql: 'SQL',
  mcq: 'Aptitude and technical MCQs',
  daily: 'Daily practice set',
  mock: 'Mock tests',
  proof: 'Learning-path tasks',
  essay: 'Essays',
  basics: 'Programming basics',
  contest: 'Contests',
  lesson: 'Courses lessons',
};
