// Excel course (slug excel): the course's own files, each loaded only when its screen opens, the same way as the
// Power BI course's (lib/pbcourse/load.js): a lesson's course file (content/excelcourse/lessons/<id>.json: intro card,
// the 10 practice tasks and the assignment, each a formula judged on nm7's own sheet), a Start here item
// (content/excelcourse/start/<id>.json) and the order (content/excelcourse/order.json). No grand assignments.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/excelcourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/excelcourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/excelcourse/order.json', { import: 'default' });

export const EXCEL_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/excelcourse');
