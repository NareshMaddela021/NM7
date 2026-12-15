// @vitest-environment happy-dom
// Guest downloads of a ready resume (PR RR): the file is made in the browser with no server call at all, at most 10 a
// day on one device (a browser-side counter of the date and a number), and the counter works when storage is blocked.
import { beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../services/http', async (real) => ({ ...(await real()), LIVE: true, http: vi.fn(async (url) => { calls.push(url); return {}; }) }));
const saved = vi.hoisted(() => []);
vi.mock('../pages/builder/resumePdf', () => ({ buildResumePdf: vi.fn(async () => new Blob(['pdf'])), savePdf: vi.fn(async (b, name) => { saved.push(name); return 'saved'; }) }));
vi.mock('../pages/builder/resumeDocx', () => ({ buildDocx: vi.fn(async () => new Blob(['docx'])) }));

const G = await import('./guestDownloads');
const { exportGuestFile, GuestLimit } = await import('./downloads');
const data = { personal: { name: 'Priya Sharma' } };

beforeEach(() => { calls.length = 0; saved.length = 0; localStorage.clear(); sessionStorage.clear(); });

describe('guest download counter', () => {
  it('10 a day on this device, then none until the next day', () => {
    const day = new Date(2026, 11, 15, 10);
    expect(G.guestDownloadsLeft(day)).toBe(10);
    for (let i = 1; i <= 10; i += 1) expect(G.countGuestDownload(day)).toBe(i);
    expect(G.guestDownloadsLeft(day)).toBe(0);
    expect(G.guestDownloadsLeft(new Date(2026, 11, 16, 9))).toBe(10);
    expect(JSON.parse(localStorage.getItem('nm7-guest-downloads'))).toEqual({ day: '2026-12-15', n: 10 }); // only a date and a number
  });
  it('still counts when the browser blocks storage', () => {
    const get = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    const set = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    const day = new Date(2026, 11, 20, 10);
    for (let i = 0; i < 10; i += 1) G.countGuestDownload(day);
    expect(G.guestDownloadsLeft(day)).toBe(0);
    expect(G.carry.get()).toBeNull();
    expect(() => G.carry.set('x', {})).not.toThrow();
    get.mockRestore(); set.mockRestore();
  });
});

describe('exportGuestFile', () => {
  it('makes PDF and Word files in the browser with no server call, and stops after 10 today', async () => {
    for (let i = 0; i < 10; i += 1) await exportGuestFile({ data, design: {}, format: i % 2 ? 'docx' : 'pdf', check: false });
    expect(saved).toHaveLength(10);
    expect(saved[0]).toMatch(/Priya_Sharma.*\.pdf$/);
    expect(saved[1]).toMatch(/\.docx$/);
    await expect(exportGuestFile({ data, design: {}, format: 'pdf', check: false })).rejects.toBeInstanceOf(GuestLimit);
    expect(saved).toHaveLength(10);
    expect(calls).toEqual([]); // never /api/me/exports or anything else
  });
});
