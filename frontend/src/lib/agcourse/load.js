// Agentic AI course: the course's own files, each loaded only when its screen opens, the same way as the GenAI
// engineering course's (lib/gecourse/load.js): a lesson's course file (content/agcourse/lessons/<id>.json: intro card,
// the practice items and the assignment), a Start here item (content/agcourse/start/<id>.json) and the order
// (content/agcourse/order.json). The course has no grand assignments, so there is no grand folder to load.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/agcourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/agcourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/agcourse/order.json', { import: 'default' });

export const AG_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/agcourse');
