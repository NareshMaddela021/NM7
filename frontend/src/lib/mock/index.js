// Mock company tests: the pieces the pages share. The server (backend/app/seek/mock) runs the test: it picks the
// questions, keeps the section clock, refuses late answers and marks everything; the browser only shows what it gets,
// counts down from the time left the server sent, and autosaves.
import { aptTopicById } from '../aptitude';
import { topicById as codingTopicById } from '../coding';

/** The palette states of a question: flagged for review, answered, skipped (seen, no answer) or not visited yet. */
export const PALETTE = [
  ['answered', 'Answered'],
  ['skipped', 'Skipped'],
  ['flagged', 'Flagged for review'],
  ['not-visited', 'Not visited'],
];

/** One question's palette state. A flagged question counts as flagged whether answered or not. */
export function paletteState(item) {
  if (item.flagged) return 'flagged';
  if (item.choice !== null && item.choice !== undefined) return 'answered';
  return item.visited ? 'skipped' : 'not-visited';
}

/** { answered, skipped, flagged, 'not-visited' } for a section's items. */
export function paletteCounts(items) {
  const out = Object.fromEntries(PALETTE.map(([k]) => [k, 0]));
  for (const x of items) out[paletteState(x)] += 1;
  return out;
}

/** The question map's own state (the map marks a flag separately): 'answered', 'skipped' or undefined. */
export const mapState = (x) => (x.choice !== null && x.choice !== undefined ? 'answered' : x.visited ? 'skipped' : undefined);

/** The local moment a section ends: the time left the server sent, counted from when its answer arrived. Only this
 *  difference is used, never the browser's own date, so a wrong clock on the phone changes nothing. */
export const endsAt = (remainingMs, receivedAt) => receivedAt + Math.max(0, Number(remainingMs) || 0);
/** Whole seconds left until `end` (0 once it has passed). */
export const secondsLeft = (end, nowMs) => Math.max(0, Math.ceil((end - nowMs) / 1000));

export const KIND_NAME = { aptitude: 'Aptitude', verbal: 'Verbal', coding: 'Coding' };

/** The practice page for a topic of the report (aptitude topic page at the level missed most, or the coding topic). */
export function practiceLink(kind, topic, level) {
  if (kind === 'coding') return codingTopicById(topic) ? `/me/practice/coding?topic=${encodeURIComponent(topic)}` : '/me/practice/coding';
  if (!aptTopicById(topic)) return '/me/practice/aptitude';
  return `/me/practice/aptitude/${encodeURIComponent(topic)}${level ? `?level=${level}` : ''}`;
}

/** A topic's name for the report. */
export const topicName = (kind, topic) => (kind === 'coding' ? codingTopicById(topic)?.name : aptTopicById(topic)?.name) || topic;

/** The weak topics of a report (the server marks a topic weak under 60% right), weakest first, each with its name and
 *  the practice page to open. */
export function weakTopics(report) {
  return (report?.topics || [])
    .filter((t) => t.weak)
    .map((t) => ({ ...t, name: topicName(t.kind, t.topic), to: practiceLink(t.kind, t.topic, t.level) }));
}

/** Counts leaving the test: a tab switch (the page becomes hidden) and leaving full screen (after being in it).
 *  Warnings only: onEvent('tab' | 'fullscreen') is all it does. Returns the clean-up function. */
export function watchHonesty(doc, onEvent) {
  if (!doc?.addEventListener) return () => {};
  let wasFull = !!doc.fullscreenElement;
  const vis = () => { if (doc.visibilityState === 'hidden') onEvent('tab'); };
  const full = () => {
    const now = !!doc.fullscreenElement;
    if (wasFull && !now) onEvent('fullscreen');
    wasFull = now;
  };
  doc.addEventListener('visibilitychange', vis);
  doc.addEventListener('fullscreenchange', full);
  return () => { doc.removeEventListener('visibilitychange', vis); doc.removeEventListener('fullscreenchange', full); };
}

/** "45 min" or "1 h 55 min". */
export function minutes(seconds) {
  const m = Math.round((Number(seconds) || 0) / 60);
  return m >= 60 ? `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`;
}
