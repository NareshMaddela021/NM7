// SQL course mode (PR CM3), plan rule 2: no SQL course content uses a keyword or function before the lesson that
// teaches it, in the new course order (content/sqlcourse/order.json). The checker is rule2.js; rule2Files.js turns every
// content file into pieces (lessons, intro cards, topic intros, cheat sheets, quizzes, assignments, grand assignments,
// chapter quizzes and their explanations, the course exam, course coding questions and Start here).
import { describe, expect, it } from 'vitest';
import ORDER from '../../content/sqlcourse/order.json';
import { FORWARD, PREVIEW, TEACHES, piecesOf, teachingPlaces, violations, wordsInCode, wordsInProse } from './rule2.js';
import { allPieces, placesFrom } from './rule2Files.js';

const { lessons } = placesFrom(ORDER);
const places = teachingPlaces(lessons);
const PIECES = allPieces(ORDER);
const display = (i) => lessons[i]?.display ?? `place ${i}`;

describe('strict rule 2 over every SQL course content file', () => {
  it('reads every kind of content file', () => {
    const files = new Set(PIECES.map((p) => p.file.split(/[/ ]/)[0]));
    for (const kind of ['lessons', 'extras', 'intros', 'quizzes', 'grand', 'exam.json', 'backend', 'sqlcourse']) expect(files.has(kind), kind).toBe(true);
    expect(PIECES.some((p) => p.file.startsWith('sqlcourse/start/'))).toBe(true);
    expect(PIECES.some((p) => p.file.startsWith('sqlcourse/questions/'))).toBe(true);
    expect(PIECES.filter((p) => p.kind === 'code').length).toBeGreaterThan(500);
  });

  it('finds no SQL used before the lesson that teaches it', () => {
    const found = violations(PIECES, places).map((v) => `${v.file} ${v.path}: ${v.word} (taught in ${display(v.taught)}, used at ${display(v.place)})`);
    expect(found).toEqual([]);
  });

  it('every keyword is taught by a lesson in the course order', () => {
    const ids = new Set(lessons.map((l) => l.id));
    for (const k of TEACHES) expect(ids.has(k.lesson), `${k.word}: ${k.lesson}`).toBe(true);
    expect(places.get('typeof')).toBe(lessons.findIndex((l) => l.id === 'sql-1-types'));
    expect(display(places.get('CASE'))).toBe('2.7');
    expect(display(places.get('COALESCE'))).toBe('2.8');
    expect(display(places.get('EXISTS'))).toBe('5.3');
    expect(display(places.get('VIEW'))).toBe('5.9');
    expect(display(places.get('CREATE TABLE'))).toBe('8.1');
  });

  it('only lesson 1.1 uses the marked preview, in a Watch step', () => {
    const marked = PIECES.filter((p) => p.preview).map((p) => p.file);
    expect(marked.length).toBeGreaterThan(0);
    expect(new Set(marked)).toEqual(new Set(['lessons/sql-1-1.json']));
  });
});

describe('the rule 2 checker', () => {
  it('checks code word by word, but not inside text values, comments or quoted names', () => {
    expect(wordsInCode("SELECT name FROM t WHERE city = 'Pune OR Goa' -- ORDER BY later")).toEqual(['SELECT', 'FROM', 'WHERE']);
    expect(wordsInCode('SELECT "order" FROM t')).toEqual(['SELECT', 'FROM']);
    expect(wordsInCode('SELECT COUNT(*) FROM t GROUP BY dept')).toEqual(expect.arrayContaining(['COUNT', 'GROUP BY']));
  });
  it('checks prose for UPPERCASE keywords and backticks, and allows clearly marked forward mentions', () => {
    expect(wordsInProse('Filter the rows with WHERE.')).toEqual(['WHERE']);
    expect(wordsInProse('Use `select name from t where id = 1` here.')).toEqual(expect.arrayContaining(['WHERE']));
    expect(wordsInProse('Where do the rows go? Then pick them in order.')).toEqual([]);
    expect(wordsInProse('You will learn GROUP BY in the next lesson.')).toEqual([]);
    expect(FORWARD.test('Chapter 4: COUNT, SUM and GROUP BY')).toBe(true);
  });
  it('reports a keyword used before its lesson and skips hidden checks and marked previews', () => {
    const at = (id) => lessons.findIndex((l) => l.id === id);
    const lesson = {
      steps: [
        { text: 'Look.', sql: 'SELECT COUNT(*) FROM t', actions: [{ type: 'type', sql: 'SELECT * FROM t WHERE a = 1' }, { type: 'check', sql: 'SELECT 1 FROM t ORDER BY 1' }] },
        { text: `A first look. ${PREVIEW}`, actions: [{ type: 'type', sql: 'SELECT a FROM t GROUP BY a' }] },
      ],
    };
    const pieces = piecesOf(lesson, { file: 'x', place: at('sql-1-1') });
    expect(violations(pieces, places).map((v) => v.word)).toEqual(['WHERE']);
    expect(violations(piecesOf(lesson, { file: 'x', place: at('sql-2-1') }), places)).toEqual([]);
  });
});
