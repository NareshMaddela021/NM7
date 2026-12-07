// SQL Practice navigation and progress: Previous / Next in a topic, the next live topic's first Easy problem, and
// solved problems per topic.
import { describe, expect, it } from 'vitest';
import { SQL_TOPICS, loadTopic, solvedPerTopic, sqlNeighbours, sqlNextTopicStart } from './index';

describe('SQL Practice navigation', () => {
  it('Previous / Next come from the topic list', () => {
    const list = [{ id: 'sql-select-e1' }, { id: 'sql-select-e2' }, { id: 'sql-select-e3' }];
    expect(sqlNeighbours(list, 'sql-select-e2')).toEqual({ prev: list[0], next: list[2] });
    expect(sqlNeighbours(list, 'sql-select-e1')).toEqual({ prev: null, next: list[1] });
    expect(sqlNeighbours(list, 'sql-select-e3')).toEqual({ prev: list[1], next: null });
    expect(sqlNeighbours(list, 'nope')).toEqual({ prev: null, next: null });
  });
  it('after a topic comes the next live topic, starting at its first Easy problem; nothing after the last', async () => {
    const live = SQL_TOPICS.filter((t) => t.live);
    if (live.length < 2) return;
    const start = await sqlNextTopicStart(live[0].id);
    const second = await loadTopic(live[1].id);
    expect(start.id).toBe(second.find((p) => p.level === 'easy').id);
    expect(await sqlNextTopicStart(live[live.length - 1].id)).toBeNull();
    expect(await sqlNextTopicStart('nope')).toBeNull();
  });
  it('counts solved problems per topic and ignores other ids', () => {
    const n = solvedPerTopic(['sql-select-e1', 'sql-select-m2', 'sql-joins-h1', 'two-sum', 'py-basics-1']);
    expect(n.select).toBe(2);
    expect(n.joins).toBe(1);
    expect(n.windows).toBe(0);
    expect(Object.keys(n)).toHaveLength(SQL_TOPICS.length);
  });
});
