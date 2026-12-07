// What a ready resume prints: the PDF and the Word file never carry the "Sample - replace this" marker and never the
// weakness answer (it is kept outside the resume content, for mock interviews only).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';
import { unzipSync, strFromU8 } from 'fflate';
import * as pdfjs from 'pdfjs-dist/legacy/build/pdf.mjs';
import { buildResumePdf } from '../builder/resumePdf';
import { buildDocx } from '../builder/resumeDocx';
import { designOf } from '../builder/design';
import { readPdf, toLines } from '../../lib/import/pdfRead';
import { readyAnswers, readyRecord, sampleById } from '../../lib/readyResumes';
import { sampleParts } from '../../lib/readySample';

const FONTS = path.resolve(__dirname, '../../../public/fonts');
beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    const file = path.join(FONTS, path.basename(url));
    if (!fs.existsSync(file)) return { ok: false, status: 404 };
    return { ok: true, arrayBuffer: async () => fs.readFileSync(file).buffer.slice(0) };
  }));
});
afterEach(() => vi.unstubAllGlobals());

const WEAK = 'I hesitate to speak up in meetings';
const s = sampleById('bcom-accounting-finance');
const a = { ...readyAnswers(s, null, { name: 'Ravi Teja', email: 'ravi.teja@example.com' }), phone: '98765 43210', college: 'Lakeview College', linkedin: 'linkedin.com/in/ravi-teja', weakness: WEAK };
const { data, prep } = readyRecord(s, a);

describe('a ready resume in print', () => {
  it('has sample parts left (so the marker would show on screen) and the weakness only in the record', () => {
    expect(sampleParts(data).length).toBe(2);
    expect(prep.weakness).toBe(WEAK);
  });
  it('the PDF has the text but no marker and no weakness', async () => {
    const blob = await buildResumePdf({ data, design: designOf(data), photo: null, cover: null });
    const r = await readPdf(pdfjs, new Uint8Array(await blob.arrayBuffer()));
    const text = toLines(r.items).map((l) => l.text).join('\n');
    expect(text).toContain('Ravi Teja');
    expect(text).toContain('Financial statement analysis');
    expect(text).not.toMatch(/Sample - replace this|replace this/i);
    expect(text).not.toContain('hesitate');
  });
  it('the Word file has the text but no marker and no weakness', async () => {
    const blob = await buildDocx({ data, design: designOf(data), cover: null, photoPng: null });
    const xml = strFromU8(unzipSync(new Uint8Array(await blob.arrayBuffer()))['word/document.xml']);
    expect(xml).toContain('Financial statement analysis');
    expect(xml).not.toMatch(/replace this/i);
    expect(xml).not.toContain('hesitate');
  });
});
