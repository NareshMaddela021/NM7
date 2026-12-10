// College Dashboard reports strings (Plan C, C5: readiness report PDF, student CSV, NAAC / NIRF-friendly numbers and
// the Monday email). English only for now: Telugu and Hindi are left empty on purpose and fall back to English, like
// the other readiness strings (collegeReadinessStrings.js). They load only with the college Dashboard.
import { translate } from '../../lib/i18n';

export const RP_STRINGS = {
  en: {
    'rp.title': 'Reports and exports',
    'rp.sub': 'For the group, batch and department picked above. Only students who joined and agreed to share with your college.',
    'rp.pdf': 'Download PDF',
    'rp.pdfHelp': 'A printable readiness report: key numbers, departments and skills, the ready bar, 8 weeks and top performers.',
    'rp.csv': 'Export CSV',
    'rp.csvHelp': 'One row per student: scores, band, points, last active, at-risk reasons, plan and sprint progress. Each export is written to your Activity log.',
    'rp.statsCsv': 'Numbers CSV',
    'rp.pdfDone': 'Report downloaded',
    'rp.csvDone': 'CSV downloaded',
    'rp.statsTitle': 'NAAC / NIRF-friendly numbers',
    'rp.statsNote': 'nm7 activity data, not official placement figures. Counts only, no names. Copy them into the official forms.',
    'rp.measure': 'Measure',
    'rp.value': 'Value',
    'rp.students': 'Students sharing with your college',
    'rp.ofSeats': '{n} of {seats} seats',
    'rp.active': 'Active this week',
    'rp.ready': 'Placement-ready (Overall 75+)',
    'rp.withPct': '{n} ({pct}%)',
    'rp.band': 'Readiness: {label}',
    'rp.recent': 'Practice activities, last 30 days',
    'rp.year': 'Practice activities, this academic year',
    'rp.days': 'Student practice days, this academic year',
    'rp.plans': 'Catch-up plans given, this academic year',
    'rp.sprints': 'Drive prep sprint places, this academic year',
    'rp.department': 'Department',
    'rp.deptStudents': 'Students',
    'rp.deptActive': 'Active',
    'rp.deptReady': 'Ready',
    'rp.deptAvg': 'Avg',
    'rp.noStudents': 'No students who share with your college in this view yet.',
    'rp.weeklyTitle': 'Monday email to me',
    'rp.weeklySub': 'Mondays from 9 AM IST: this week’s numbers, the change from last week, the at-risk count, the top 3 departments and a link here. Email only. Whole college, students who share only.',
    'rp.weeklyOn': 'On',
    'rp.weeklyOff': 'Off',
    'rp.weeklyLabel': 'Monday readiness email',
    'rp.weeklyLast': 'Last sent {date}',
    'rp.weeklyOnDone': 'Monday email turned on',
    'rp.weeklyOffDone': 'Monday email turned off',
    'rp.loadError': 'Reports couldn’t be loaded.',
  },
  te: {},
  hi: {},
};

/** rp(lang)('rp.title') -> the string in that language, else English. */
export const rp = (lang = 'en') => (key, vars) => translate(lang, key, vars, RP_STRINGS);
