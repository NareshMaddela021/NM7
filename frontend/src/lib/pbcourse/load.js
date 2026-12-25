// Power BI course (slug pb): the course's own files, each loaded only when its screen opens, the same way as the AI
// product management course's (lib/pmcourse/load.js): a lesson's course file (content/pbcourse/lessons/<id>.json: intro
// card, the practice tasks and the assignment), a Start here item (content/pbcourse/start/<id>.json) and the order
// (content/pbcourse/order.json). The course has no grand assignments, so there is no grand folder to load.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/pbcourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/pbcourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/pbcourse/order.json', { import: 'default' });

export const PB_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/pbcourse');
