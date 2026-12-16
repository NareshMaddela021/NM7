// Prompt challenges: the scorer (synonyms, case, word order, punctuation, inflections, the token part), the shared
// cases the server runs too (parity.json), and the data: every role file's schema, 20/20/10 per role, refTokens equal
// to the real token count, and every reference prompt scoring 90 or more on its own checklist.
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { countTokens } from 'gpt-tokenizer/encoding/cl100k_base';
import { PASS, hasPhrase, meets, scorePrompt, stem, tokenPoints, words } from './scoring';
import { practiseLink } from './links';
import PARITY from './parity.json';
import ROLES from '../../content/promptChallenges/roles.json';

const DIR = fileURLToPath(new URL('../../content/promptChallenges/', import.meta.url));
const read = (f) => JSON.parse(readFileSync(`${DIR}${f}`, 'utf8'));
const LIVE = ROLES.roles.filter((r) => r.status === 'live');
const FILES = LIVE.map((r) => read(`${r.id}.json`));
const ALL = FILES.flatMap((f) => f.challenges);

describe('the scorer', () => {
  it('runs the shared cases exactly like the server', () => {
    for (const [w, want] of PARITY.stems) expect(stem(w), w).toBe(want);
    for (const c of PARITY.phrases) expect(hasPhrase(words(c.prompt), c.phrase), JSON.stringify(c)).toBe(c.ok);
    for (const c of PARITY.scores) expect(tokenPoints(c.tokens, c.ref, c.met), JSON.stringify(c)).toBe(c.points);
  });

  const labels = { id: 'labels', concepts: [['billing', 'payment'], ['technical', 'bug'], ['account'], ['other']] };
  it('matches synonyms, case, word order, punctuation and inflections, never exact strings only', () => {
    expect(meets(words('Labels: BILLING, Technical, Account or OTHER.'), labels)).toBe(true);
    expect(meets(words('other / account / bug / payments'), labels)).toBe(true); // synonyms, plural, any order
    expect(meets(words('billing, technical, account'), labels)).toBe(false); // one concept group missing
    const sort = { id: 'task', concepts: [['classify', 'categorize', 'sort']] };
    for (const p of ['Categorise the email', 'categorized emails', 'Sorting each one', 'CLASSIFIED as', 'please sort']) expect(meets(words(p), sort), p).toBe(true);
    const line = { id: 'line', concepts: [['one line', 'single line']] };
    for (const p of ['Answer in one line.', 'a SINGLE-LINE answer', 'Keep it to 1 line', 'line: only one']) expect(meets(words(p), line), p).toBe(true);
    expect(meets(words('One reply. Then a lot of other words come before the line.'), line)).toBe(false); // too far apart
  });

  it('gives 25 token points at or below the reference length, falling off smoothly, scaled by must-haves met', () => {
    expect(tokenPoints(30, 30, 5)).toBe(25);
    expect(tokenPoints(10, 30, 5)).toBe(25);
    const falling = [30, 36, 45, 60, 90, 150].map((t) => tokenPoints(t, 30, 5));
    expect(falling).toEqual([25, 21, 17, 13, 8, 5]);
    expect(tokenPoints(30, 30, 2)).toBe(10);
    expect(tokenPoints(5, 30, 0)).toBe(0);
    expect(tokenPoints(0, 30, 5)).toBe(0);
  });

  it('scores 75 checklist + 25 tokens and lists the missed must-haves with hints', () => {
    const c = ALL.find((x) => x.id === 'ai-e01');
    const best = scorePrompt(c, c.reference, c.refTokens);
    expect(best).toMatchObject({ score: 100, checklist: 75, tokenPoints: 25, missed: [] });
    const part = scorePrompt(c, 'Classify the email as Billing, Technical, Account or Other.', 14);
    expect(part.checklist).toBe(30);
    expect(part.missed.map((m) => m.id)).toEqual(['one-line', 'reason', 'format']);
    expect(part.missed.every((m) => m.hint && m.text)).toBe(true);
    expect(scorePrompt(c, '', 0).score).toBe(0);
  });
});

describe('the challenge data', () => {
  it('has 15 roles, the live ones with a file, and no other files', () => {
    expect(ROLES.roles).toHaveLength(15);
    expect(LIVE.map((r) => r.id)).toEqual(['data-analyst', 'business-analyst', 'bi-analyst', 'data-scientist', 'data-engineer', 'ml-engineer', 'ai-genai-engineer', 'product-analyst', 'financial-analyst', 'data-quality-annotation', 'customer-support', 'hr-recruiter', 'developer', 'marketing', 'sales']);
    const files = readdirSync(DIR).filter((f) => f.endsWith('.json') && f !== 'roles.json').map((f) => f.replace('.json', '')).sort();
    expect(files).toEqual(LIVE.map((r) => r.id).sort());
  });

  it('all 15 roles are live: exactly 750 challenges, 20 Easy, 20 Medium and 10 Hard in each role', () => {
    expect(LIVE).toHaveLength(15);
    expect(ROLES.roles.filter((r) => r.status !== 'live')).toEqual([]);
    expect(ALL).toHaveLength(750);
    for (const f of FILES) {
      const n = (l) => f.challenges.filter((c) => c.level === l).length;
      expect([n('easy'), n('medium'), n('hard')], f.role).toEqual([20, 20, 10]);
    }
  });

  it('every role has 50 challenges: 20 Easy, 20 Medium, 10 Hard, in that order, with unique ids', () => {
    for (const f of FILES) {
      expect(f.challenges, f.role).toHaveLength(50);
      const n = (l) => f.challenges.filter((c) => c.level === l).length;
      expect([n('easy'), n('medium'), n('hard')], f.role).toEqual([20, 20, 10]);
      const order = f.challenges.map((c) => ['easy', 'medium', 'hard'].indexOf(c.level));
      expect(order, f.role).toEqual([...order].sort((a, b) => a - b));
      expect(f.title && f.line, f.role).toBeTruthy();
    }
    const ids = ALL.map((c) => c.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const c of ALL) expect(c.id).toMatch(c.level === 'easy' ? /^[a-z]+-e\d\d$/ : c.level === 'medium' ? /^[a-z]+-m\d\d$/ : /^[a-z]+-h\d\d$/);
  });

  it('every challenge follows the schema: 5 must-haves, 2 samples, 6 hidden, a made-up company', () => {
    for (const c of ALL) {
      for (const k of ['title', 'company', 'scenario', 'output', 'reference']) expect(typeof c[k] === 'string' && c[k].trim().length > 0, `${c.id}.${k}`).toBe(true);
      expect(c.company, c.id).toMatch(/made-up/);
      expect(c.samples, c.id).toHaveLength(2);
      expect(c.hidden, c.id).toHaveLength(6);
      expect([...c.samples, ...c.hidden].every((s) => typeof s === 'string' && s.trim()), c.id).toBe(true);
      expect(c.mustHaves, c.id).toHaveLength(5);
      expect(new Set(c.mustHaves.map((m) => m.id)).size, c.id).toBe(5);
      for (const m of c.mustHaves) {
        expect(m.text && m.hint, `${c.id}/${m.id}`).toBeTruthy();
        expect(m.concepts.length, `${c.id}/${m.id}`).toBeGreaterThan(0);
        for (const g of m.concepts) {
          expect(g.length, `${c.id}/${m.id}`).toBeGreaterThan(0);
          for (const syn of g) expect(words(syn).length, `${c.id}/${m.id}: "${syn}" has no words`).toBeGreaterThan(0);
        }
      }
    }
  });

  it('every reference prompt scores 90 or more on its own checklist', () => {
    const low = ALL.map((c) => [c.id, scorePrompt(c, c.reference, countTokens(c.reference)).score]).filter(([, s]) => s < PASS);
    expect(low).toEqual([]);
  });

  it('refTokens is the real token count of the reference prompt (run scripts/prompt-challenges.mjs after edits)', () => {
    const wrong = ALL.filter((c) => c.refTokens !== countTokens(c.reference)).map((c) => c.id);
    expect(wrong).toEqual([]);
  });

  it('a generic prompt meets none of the must-haves', () => {
    const generic = words('Please help me with this task and do a good job.');
    const hits = ALL.flatMap((c) => c.mustHaves.filter((m) => meets(generic, m)).map((m) => `${c.id}/${m.id}`));
    expect(hits).toEqual([]);
  });

  it('has the approved sample challenge as an Easy one', () => {
    const c = ALL.find((x) => x.title === 'Sort support emails in one line');
    expect(c).toMatchObject({ id: 'ai-e01', level: 'easy' });
  });
});

describe('links', () => {
  it('the AI basics "Prompting well" chapter links to Prompt challenges, other lessons do not', () => {
    expect(practiseLink({ id: 'ai-3-2', course: 'ai', chapter: 3 })).toMatchObject({ to: '/me/practice/prompts?tab=challenges' });
    expect(practiseLink({ id: 'ai-3-5', course: 'ai' })).not.toBeNull();
    expect(practiseLink({ id: 'ai-2-1', course: 'ai', chapter: 2 })).toBeNull();
    expect(practiseLink({ id: 'sql-3-3', course: 'sql', chapter: 3 })).toBeNull();
    expect(practiseLink(null)).toBeNull();
  });
});
