// @vitest-environment happy-dom
// The Layouts choice in the editor settings (and the one picked on the Practice page before it moved there), and the
// course questions' notes for the Note-taking layout, kept per person and per question in this browser.
import { beforeEach, describe, expect, it } from 'vitest';
import { cleanPrefs, readEditorPrefs, writeEditorPrefs } from './editorPrefs';
import { MAX_NOTES, notesKey, readNotes, writeNotes } from './questionNotes';
import { currentUser } from './auth';

const practiceKey = () => `nm7-practice-prefs-v1:${currentUser()?.id || 'guest'}`;
beforeEach(() => localStorage.clear());

describe('the layout setting', () => {
  it('keeps a known layout and drops anything else', () => {
    expect(cleanPrefs({ layout: 'notes' }).layout).toBe('notes');
    expect(cleanPrefs({ layout: 'grid' }).layout).toBe('default');
    expect(cleanPrefs({}).layout).toBe('default');
  });
  it('takes the layout picked on the Practice page before, then its own', () => {
    localStorage.setItem(practiceKey(), JSON.stringify({ layout: 'debug' }));
    expect(readEditorPrefs().layout).toBe('debug');
    writeEditorPrefs({ ...readEditorPrefs(), layout: 'side' });
    expect(readEditorPrefs().layout).toBe('side');
  });
});

describe('course question notes', () => {
  it('are kept per person and per question, and capped', () => {
    expect(notesKey('dsa:a', 'u1')).not.toBe(notesKey('dsa:a', 'u2'));
    expect(notesKey('dsa:a', 'u1')).not.toBe(notesKey('dsa:b', 'u1'));
    writeNotes('dsa:a', 'remember the empty list');
    expect(readNotes('dsa:a')).toBe('remember the empty list');
    expect(readNotes('dsa:b')).toBe('');
    expect(writeNotes('dsa:a', 'x'.repeat(MAX_NOTES + 10)).length).toBe(MAX_NOTES);
    writeNotes('dsa:a', '');
    expect(localStorage.getItem(notesKey('dsa:a'))).toBeNull();
  });
});
