// Department coordinator strings (PR D): the Team page's coordinator form, the list's access chips, the read-only
// plan and seats card. English only for now: Telugu and Hindi are left empty on purpose and fall back to English,
// like the other college strings (collegeSprintStrings.js).
import { translate } from '../../lib/i18n';

export const CO_STRINGS = {
  en: {
    'co.name': 'Name',
    'co.departments': 'Departments',
    'co.allDepts': 'All departments',
    'co.someDepts': 'Only some departments',
    'co.addDept': 'Add a department',
    'co.addDeptHint': 'Type a department as students give it (for example CSE) and press Add.',
    'co.add': 'Add',
    'co.remove': 'Remove {d}',
    'co.noDepts': 'Choose at least one department.',
    'co.perms': 'What they can do',
    'co.permsHelp': 'They see only their departments’ students everywhere: Dashboard, at-risk list, sprints, test hall and reports.',
    'co.p.readiness': 'See readiness and points',
    'co.p.plans': 'Remind students and assign plans',
    'co.p.tests': 'Assign prep packs and create tests',
    'co.p.drives': 'Run hiring drives',
    'co.p.billing': 'See billing and seats',
    'co.edit': 'Edit access',
    'co.save': 'Save access',
    'co.cancel': 'Cancel',
    'co.saved': 'Access saved',
    'co.deptCount': '{n} departments',
    'co.offCount': '{n} of 5 switches on',
    'co.someDeptsRole': 'some departments',
    'co.planTitle': 'Plan and seats',
    'co.planSub': 'Your college’s plan and how much of it is used. Only the Owner can change the plan.',
    'co.plan': 'Plan',
    'co.ends': 'Ends {d}',
    'co.inviteTitle': 'Add a coordinator or viewer',
    'co.inviteSub': 'They get a one-time link by email (valid 7 days) and sign in with their own Nm7 account. Your plan sets how many coordinators you can have.',
    'co.coordHelp': 'A coordinator works with the students of their departments: readiness, reminders, plans, sprints and tests, as you allow below.',
    'co.viewerHelp': 'A viewer can see and print, but can’t change groups or settings.',
  },
  te: {},
  hi: {},
};

/** cs(lang)('co.name') -> the string in that language, else English. */
export const cs = (lang = 'en') => (key, vars) => translate(lang, key, vars, CO_STRINGS);

export const PERM_KEYS = ['readiness', 'plans', 'tests', 'drives', 'billing'];
export const PERM_DEFAULTS = { readiness: true, plans: true, tests: true, drives: false, billing: false };
