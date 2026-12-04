// The Job Profile photo (optional). Live: GET/PUT/DELETE /api/me/profile-photo; the server re-encodes it (400x400
// WebP, no EXIF/location) and keeps it private. Preview build and guests: this browser only.
// Others see it only through the owner's switches: a resume with "Show photo on this resume" (on a template with a
// photo slot, see photoSlot), the shared page switch, or the expert when personal information is allowed.
import { useSyncExternalStore } from 'react';
import { LIVE, http } from '../services/http';
import { currentUser, onSignOut } from './auth';
import { photoSlot } from '../pages/builder/design';

export const PHOTO_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const PHOTO_MAX = 5 * 1024 * 1024;
export const PHOTO_TIP = 'A clear, recent photo of your face, plain background. Optional.';
export const NO_PHOTO_NOTE = 'Many hiring systems read resumes better without a photo.';

/** The resume's own copy of the photo (what companies, Auto Apply and prints get): only with "Show photo on this
 * resume" on and a template with a photo slot; otherwise none. Returns the same object when nothing changes. */
export function withResumePhoto(d, photo) {
  const want = d?.showPhoto && photoSlot(d.design) && photo ? photo : null;
  if ((d?.photo || null) === want) return d;
  if (want) return { ...d, photo: want };
  const { photo: _gone, ...rest } = d;
  return rest;
}

/** null when the file is fine, else what to tell the person. */
export function photoFileError(f) {
  if (!f) return 'Please choose a photo.';
  if (!PHOTO_TYPES.includes(f.type)) return 'Please choose a JPG, PNG or WebP photo.';
  if (f.size > PHOTO_MAX) return 'That photo is over 5 MB. Try a smaller one.';
  return null;
}

/** The cropped 400x400 photo as WebP (JPEG where the browser can't make WebP). */
export function toUploadUrl(canvas) {
  const webp = canvas.toDataURL('image/webp', 0.85);
  return webp.startsWith('data:image/webp') ? webp : canvas.toDataURL('image/jpeg', 0.85);
}

let state = { for: undefined, photo: null, loading: false, saving: false, error: null };
const subs = new Set();
const set = (patch) => { state = { ...state, ...patch }; subs.forEach((f) => f()); };
const owner = () => { const u = currentUser(); return u ? (u.role === 'customer' ? u.id : null) : 'guest'; };
const server = (id) => LIVE && id && id !== 'guest';
const key = (id) => `asuraa-photo-v1:${id}`;

async function load(id) {
  if (!server(id)) {
    let photo = null;
    try { photo = id ? localStorage.getItem(key(id)) : null; } catch { /* ignore */ }
    set({ loading: false, photo });
    return;
  }
  try {
    const r = await http('/api/me/profile-photo');
    if (state.for === id) set({ loading: false, photo: r.photo || null });
  } catch (e) {
    if (state.for === id) set({ loading: false, photo: null, error: e.status === 404 ? null : e.message });
  }
}

function snapshot() {
  const id = owner();
  if (id !== state.for) { state = { for: id, photo: null, loading: !!id, saving: false, error: null }; if (id) queueMicrotask(() => load(id)); }
  return state;
}
onSignOut(() => { state = { ...state, for: undefined, photo: null }; subs.forEach((f) => f()); });

export const useProfilePhoto = () => useSyncExternalStore((f) => { subs.add(f); return () => subs.delete(f); }, snapshot, snapshot);

/** Saves the cropped photo; resolves to the stored data URL. */
export async function saveProfilePhoto(url) {
  const id = snapshot().for;
  if (!id) throw new Error('Please sign in first.');
  set({ saving: true, error: null });
  try {
    let photo = url;
    if (server(id)) photo = (await http('/api/me/profile-photo', { method: 'PUT', body: { image: url } })).photo;
    else { try { localStorage.setItem(key(id), url); } catch { /* ignore */ } }
    set({ saving: false, photo });
    return photo;
  } catch (e) {
    set({ saving: false, error: e.message || 'We couldn’t save your photo. Please try again.' });
    throw e;
  }
}

/** Removes it everywhere (the server also drops every resume copy). */
export async function removeProfilePhoto() {
  const id = snapshot().for;
  if (!id) return;
  set({ saving: true, error: null });
  try {
    if (server(id)) await http('/api/me/profile-photo', { method: 'DELETE' });
    else { try { localStorage.removeItem(key(id)); } catch { /* ignore */ } }
    set({ saving: false, photo: null });
  } catch (e) {
    set({ saving: false, error: e.message || 'We couldn’t remove your photo. Please try again.' });
    throw e;
  }
}
