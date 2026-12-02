// Where the journeys keep their files. .state holds the admin's browser state and the sample: never uploaded.
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
export const STATE = join(here, '.state');
export const ADMIN_STATE = join(STATE, 'admin.json');
export const SAMPLE_FILE = join(STATE, 'sample.json');
export const REPORT = join(here, '..', 'journeys-report'); // the report: Markdown, HTML, screenshots (uploaded)
export const RESULTS = join(REPORT, 'results');
export const SHOTS = join(REPORT, 'shots');
