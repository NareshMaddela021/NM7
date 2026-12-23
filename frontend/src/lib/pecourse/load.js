// Prompt engineering course: the course's own files, each loaded only when its screen opens, the same way as the
// Python course's (lib/pycourse/load.js): a lesson's course file (content/pecourse/lessons/<id>.json: intro card, the
// practice items and the assignment), a Start here item (content/pecourse/start/<id>.json) and the order
// (content/pecourse/order.json). The course has no grand assignments, so there is no grand folder to load.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/pecourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/pecourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/pecourse/order.json', { import: 'default' });

export const PE_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/pecourse');
