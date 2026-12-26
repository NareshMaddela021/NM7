// Aptitude course (id aptitude, PR APT-L): the course's own files, each loaded only when its screen opens, the same way
// as the Statistics course's (lib/stcourse/load.js): a lesson's course file (content/aptitudecourse/lessons/<id>.json:
// intro card, the 10 practice questions and the assignment, each a multiple-choice or number answer with its worked
// solution) and the order (content/aptitudecourse/order.json). No Start here, no grand assignments.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/aptitudecourse/lessons/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/aptitudecourse/order.json', { import: 'default' });

export const APT_LOAD = makeLoad({ LESSONS, GRAND: {}, START: {}, ORDER }, '../../content/aptitudecourse');
