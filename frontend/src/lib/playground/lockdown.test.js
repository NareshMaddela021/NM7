import { describe, expect, it } from 'vitest';
import { BLOCKED, lockdown } from './lockdown';

// A stand-in for a worker's global scope: some things on the object itself, some on its prototype (like the browser).
function fakeScope() {
  const proto = { indexedDB: {}, caches: {}, BroadcastChannel: function BroadcastChannel() {}, importScripts() {} };
  const scope = Object.create(proto);
  Object.assign(scope, { fetch() {}, XMLHttpRequest() {}, WebSocket() {}, EventSource() {}, Worker() {}, postMessage() {}, Math });
  const navProto = { storage: {}, locks: {}, sendBeacon() {} };
  scope.navigator = Object.create(navProto);
  scope.navigator.userAgent = 'test';
  return scope;
}

describe('engine worker lockdown', () => {
  it('takes away the network, stored data, other tabs and more workers, wherever they live', () => {
    const s = fakeScope();
    expect(lockdown(s)).toEqual([]);
    for (const n of BLOCKED) expect(s[n], n).toBeUndefined();
    expect(s.navigator.storage).toBeUndefined();
    expect(s.navigator.locks).toBeUndefined();
    expect(s.navigator.sendBeacon).toBeUndefined();
    // the rest stays
    expect(s.Math).toBe(Math);
    expect(s.navigator.userAgent).toBe('test');
  });
  it('the code cannot put them back', () => {
    const s = fakeScope();
    lockdown(s);
    expect(() => { 'use strict'; s.fetch = () => 'mine'; }).toThrow();
    expect(s.fetch).toBeUndefined();
  });
  it('something that cannot be deleted is shadowed instead', () => {
    const s = fakeScope();
    Object.defineProperty(Object.getPrototypeOf(s), 'caches', { value: {}, configurable: false });
    expect(lockdown(s)).toEqual([]);
    expect(s.caches).toBeUndefined();
  });
});
