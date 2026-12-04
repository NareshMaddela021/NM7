import { describe, expect, it } from 'vitest';
import { NO_PHOTO_NOTE, PHOTO_TIP, photoFileError, withResumePhoto } from './profilePhoto';
import { photoSlot } from '../pages/builder/design';

const P = 'data:image/webp;base64,AAAA';
const portrait = { personal: { name: 'Asha' }, design: { preset: 'portrait' } };

describe('profile photo', () => {
  it('checks type and size before the crop screen', () => {
    expect(photoFileError({ type: 'image/png', size: 1000 })).toBeNull();
    expect(photoFileError({ type: 'image/webp', size: 5 * 1024 * 1024 })).toBeNull();
    expect(photoFileError({ type: 'image/gif', size: 1000 })).toMatch(/JPG, PNG or WebP/);
    expect(photoFileError({ type: 'image/jpeg', size: 5 * 1024 * 1024 + 1 })).toMatch(/over 5 MB/);
  });

  it('only templates with a photo slot print it', () => {
    expect(photoSlot({ preset: 'portrait' })).toBe(true);
    expect(photoSlot({ preset: 'classic' })).toBe(false);
    expect(photoSlot(undefined)).toBe(false);
  });

  it('keeps a resume copy only with the switch on and a photo slot', () => {
    expect(withResumePhoto({ ...portrait, showPhoto: true }, P).photo).toBe(P);
    expect(withResumePhoto({ ...portrait, showPhoto: false, photo: P }, P)).not.toHaveProperty('photo');
    expect(withResumePhoto({ ...portrait, showPhoto: true, design: { preset: 'classic' }, photo: P }, P)).not.toHaveProperty('photo');
    expect(withResumePhoto({ ...portrait, showPhoto: true, photo: 'old' }, null)).not.toHaveProperty('photo'); // removed
    const same = { ...portrait, showPhoto: true, photo: P };
    expect(withResumePhoto(same, P)).toBe(same); // nothing to save
    const off = { ...portrait, showPhoto: false };
    expect(withResumePhoto(off, P)).toBe(off);
  });

  it('says it is optional and why a photo may be left off', () => {
    expect(PHOTO_TIP).toBe('A clear, recent photo of your face, plain background. Optional.');
    expect(NO_PHOTO_NOTE).toBe('Many hiring systems read resumes better without a photo.');
  });
});
