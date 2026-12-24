// AI product management course (slug pm): the course's own files, each loaded only when its screen opens, the same way
// as the Prompt engineering course's (lib/pecourse/load.js): a lesson's course file (content/pmcourse/lessons/<id>.json:
// intro card, the practice tasks and the assignment), a Start here item (content/pmcourse/start/<id>.json) and the
// order (content/pmcourse/order.json). The course has no grand assignments, so there is no grand folder to load.
import { makeLoad } from '../dsacourse/load';

const LESSONS = import.meta.glob('../../content/pmcourse/lessons/*.json', { import: 'default' });
const START = import.meta.glob('../../content/pmcourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/pmcourse/order.json', { import: 'default' });

export const PM_LOAD = makeLoad({ LESSONS, GRAND: {}, START, ORDER }, '../../content/pmcourse');
