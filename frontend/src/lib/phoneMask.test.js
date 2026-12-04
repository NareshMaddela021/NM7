import { describe, expect, it } from 'vitest';
import { maskPhone, withMaskedPhone } from './phoneMask';

describe('masked phone numbers', () => {
  it('keeps the country code and the first 2 digits (same as the server)', () => {
    expect(maskPhone('+91 98765 43210')).toBe('+91 98XXX XXXXX');
    expect(maskPhone('+919876543210')).toBe('+91 98XXXXXXXX');
    expect(maskPhone('98765-43210')).toBe('98XXX-XXXXX');
    expect(maskPhone('+1 (415) 555-0100')).toBe('+1 (41X) XXX-XXXX');
    expect(maskPhone('')).toBe('');
  });
  it('masks it everywhere in the resume, email untouched', () => {
    const d = withMaskedPhone({ personal: { phone: '+91 98765 43210', email: 'a@example.com' }, summary: 'Call +91 98765 43210' });
    expect(JSON.stringify(d)).not.toContain('98765');
    expect(d.personal).toEqual({ phone: '+91 98XXX XXXXX', email: 'a@example.com' });
  });
});
