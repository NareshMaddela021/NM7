// JavaScript course: the course's own files, each loaded only when its screen opens, the same way as the Python
// course's (lib/pycourse/load.js): a lesson's course file (content/jscourse/lessons/<id>.json: intro card, the
// practice items and the assignment), a chapter's grand assignment (content/jscourse/grand/<chapter id>.json), a
// Start here item (content/jscourse/start/<id>.json) and the order (content/jscourse/order.json).
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/jscourse/lessons/*.json', { import: 'default' });
const GRAND = import.meta.glob('../../content/jscourse/grand/*.json', { import: 'default' });
const START = import.meta.glob('../../content/jscourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/jscourse/order.json', { import: 'default' });

export const JS_LOAD = makeLoad({ LESSONS, GRAND, START, ORDER }, '../../content/jscourse');
