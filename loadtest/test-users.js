// How the load test recognises a test user, the same way backend/app/core/testusers.py does, for however many test
// users Admin made: test user n always has the id uuid5(NAMESPACE_URL, "https://nm7.si/test-user/<n, 3 digits>")
// and an address on @test.nm7.invalid. The load test refuses to run if a signed-in account fails either check.
// backend/tests/test_loadtest.py checks that KNOWN below matches the backend's ids.
import crypto from 'k6/crypto';

export const TEST_DOMAIN = '@test.nm7.invalid';

const NAMESPACE_URL = '6ba7b811-9dad-11d1-80b4-00c04fd430c8';

const hexBytes = (hex) => hex.match(/../g).map((h) => parseInt(h, 16));

/** Test user n's fixed id (a version-5 UUID, like Python's uuid.uuid5). */
export function uidOf(n) {
  const name = `https://nm7.si/test-user/${String(n).padStart(3, '0')}`;
  const bytes = [...hexBytes(NAMESPACE_URL.replace(/-/g, '')), ...[...name].map((c) => c.charCodeAt(0))];
  const hash = hexBytes(crypto.sha1(new Uint8Array(bytes).buffer, 'hex')).slice(0, 16);
  hash[6] = (hash[6] & 0x0f) | 0x50; // version 5
  hash[8] = (hash[8] & 0x3f) | 0x80; // RFC 4122 variant
  const h = hash.map((b) => b.toString(16).padStart(2, '0')).join('');
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

// a few ids from the backend: the load test checks uidOf against them before it signs anyone in
export const KNOWN = {
  1: 'f23adb95-6149-5877-a97b-5862e7c656ca',
  100: '5213f8c7-f819-5fd3-8de6-9ef745ce79d6',
  200: 'dc269eed-ceca-5dd7-aa9e-1b45cd877af0',
};

/** A signed-in account is a test user only if it is test user n by id AND has a test address. */
export function isTestUser(n, who) {
  return (
    Number.isInteger(n) && n >= 1 && who && who.id === uidOf(n) &&
    String(who.email || '').toLowerCase().endsWith(TEST_DOMAIN) && who.role === 'customer'
  );
}
