// Python course (PLAN PY): the course's own files, each loaded only when its screen opens, the same way as the DSA
// course's (lib/dsacourse/load.js): a lesson's course file (content/pycourse/lessons/<id>.json: intro card, the
// practice items and the assignment), a chapter's grand assignment (content/pycourse/grand/<chapter id>.json), a
// Start here item (content/pycourse/start/<id>.json) and the order (content/pycourse/order.json).
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/pycourse/lessons/*.json', { import: 'default' });
const GRAND = import.meta.glob('../../content/pycourse/grand/*.json', { import: 'default' });
const START = import.meta.glob('../../content/pycourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/pycourse/order.json', { import: 'default' });

export const PY_LOAD = makeLoad({ LESSONS, GRAND, START, ORDER }, '../../content/pycourse');
