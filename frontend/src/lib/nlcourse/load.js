// NLP course: the course's own files, each loaded only when its screen opens, the same way as the GenAI
// engineering course's (lib/gecourse/load.js): a lesson's course file (content/nlcourse/lessons/<id>.json: intro card,
// the practice items and the assignment), a Start here item (content/nlcourse/start/<id>.json) and the order
// (content/nlcourse/order.json). The course has no grand assignments, so there is no grand folder to load.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/nlcourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/nlcourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/nlcourse/order.json', { import: 'default' });

export const NL_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/nlcourse');
