// Aptitude, visually's course-only question sets (content/aptitude/extra): the same rules as every Placement aptitude
// topic file (lib/aptitude/validate.js, with the topic's own plan), ids that never clash with the 26 bank topics, and
// every set listed in extra/topics.json has its file.
import { describe, expect, it } from 'vitest';
import { checkTopicFile } from '../../../lib/aptitude/validate';
import EXTRA from './topics.json';
import BANK from '../topics.json';

const FILES = import.meta.glob('./questions/*.json', { eager: true, import: 'default' });
const byTopic = Object.fromEntries(Object.entries(FILES).map(([p, list]) => [p.split('/').pop().replace(/\.json$/, ''), list]));

describe('course-only aptitude sets', () => {
  it('every listed set has a file, every file is listed, none is a bank topic', () => {
    expect(Object.keys(byTopic).sort()).toEqual(EXTRA.topics.map((t) => t.id).sort());
    const bank = new Set(BANK.topics.map((t) => t.id));
    for (const t of EXTRA.topics) expect(bank.has(t.id), t.id).toBe(false);
  });
  it.each(EXTRA.topics.map((t) => [t.id, t]))('%s passes the bank checks', (id, meta) => {
    expect(checkTopicFile(byTopic[id], id, { meta })).toEqual([]);
  });
});
