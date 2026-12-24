// GenAI engineering course: the course's own files, each loaded only when its screen opens, the same way as the
// Python course's (lib/pycourse/load.js): a lesson's course file (content/gecourse/lessons/<id>.json: intro card, the
// practice items and the assignment), a Start here item (content/gecourse/start/<id>.json) and the order
// (content/gecourse/order.json). The course has no grand assignments, so there is no grand folder to load.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/gecourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/gecourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/gecourse/order.json', { import: 'default' });

export const GE_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/gecourse');
