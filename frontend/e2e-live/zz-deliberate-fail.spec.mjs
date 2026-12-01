// THROWAWAY (reverted in the next commit): proves one failing test in one shard fails the combined e2e result.
import { expect, test } from '@playwright/test';

test('deliberate failure: the combined e2e result must go red', () => {
  expect(1 + 1).toBe(3);
});
