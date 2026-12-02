// globalTeardown: signs the admin session out and deletes its saved browser state.
import { existsSync, readFileSync, rmSync } from 'node:fs';
import { request } from '@playwright/test';
import { ADMIN_STATE, SAMPLE_FILE } from './paths.mjs';

export default async function globalTeardown() {
  if (existsSync(ADMIN_STATE) && existsSync(SAMPLE_FILE)) {
    const { site, api } = JSON.parse(readFileSync(SAMPLE_FILE, 'utf8'));
    const ctx = await request.newContext({ baseURL: api, storageState: ADMIN_STATE, extraHTTPHeaders: { Origin: site } });
    await ctx.post('/api/auth/logout').catch(() => {});
    await ctx.dispose();
  }
  rmSync(ADMIN_STATE, { force: true });
}
