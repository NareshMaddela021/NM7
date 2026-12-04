// The Job Profile photo spot: a round photo (or the first letter), Add photo / Change / Remove, and a simple
// circle crop (drag + zoom) before it is saved (400x400 WebP). Phones: Take photo or Choose from gallery; desktop: a
// file picker. Used in the Job Profile's Basics card and in the builder's Personal info.
import { useEffect, useState } from 'react';
import { useToast } from '../../components/ui';
import { IcCamera, IcTrash, IcUpload } from '../../components/icons';
import PhotoEditor, { DEFAULT_ADJ } from '../builder/PhotoEditor';
import { PHOTO_TIP, PHOTO_TYPES, photoFileError, removeProfilePhoto, saveProfilePhoto, toUploadUrl, useProfilePhoto } from '../../lib/profilePhoto';

const ACCEPT = PHOTO_TYPES.join(',');
const coarse = () => typeof window !== 'undefined' && !!window.matchMedia?.('(pointer: coarse)').matches;

function Pick({ label, capture, onFile, icon: Icon, testid }) {
  return (
    <label className="btn btn-outline btn-sm pph-btn" data-testid={testid}>
      {Icon && <Icon size={16} />}{label}
      <input type="file" accept={ACCEPT} className="sr-only" {...(capture ? { capture } : {})}
        onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) onFile(f); }} />
    </label>
  );
}

export default function ProfilePhoto({ name = '', size = 96, tip = true }) {
  const toast = useToast();
  const { photo, saving, error } = useProfilePhoto();
  const [phone, setPhone] = useState(false);
  useEffect(() => { setPhone(coarse()); }, []);
  const [choosing, setChoosing] = useState(false); // phone: "Change" shows the two ways
  const [editing, setEditing] = useState(null); // the picked file as a data URL
  const [err, setErr] = useState('');
  const [sure, setSure] = useState(false);

  const onFile = (f) => {
    const bad = photoFileError(f);
    setErr(bad || '');
    setChoosing(false);
    if (bad) return;
    const r = new FileReader();
    r.onload = () => setEditing(r.result);
    r.onerror = () => setErr('We couldn’t read that photo. Try another one.');
    r.readAsDataURL(f);
  };
  const onSave = async (_jpeg, _adj, canvas) => {
    try {
      await saveProfilePhoto(toUploadUrl(canvas));
      setEditing(null);
      toast('Photo saved');
    } catch (e) { setErr(e.message || 'We couldn’t save your photo. Please try again.'); }
  };
  const remove = async () => {
    setSure(false);
    try { await removeProfilePhoto(); toast('Photo removed'); } catch (e) { setErr(e.message || 'We couldn’t remove your photo.'); }
  };

  const picks = phone ? (
    <>
      <Pick label="Take photo" capture="user" icon={IcCamera} onFile={onFile} testid="pp-camera" />
      <Pick label="Choose from gallery" icon={IcUpload} onFile={onFile} testid="pp-gallery" />
    </>
  ) : <Pick label={photo ? 'Change' : 'Add photo'} icon={photo ? null : IcUpload} onFile={onFile} testid="pp-file" />;

  return (
    <div className="pph" data-testid="profile-photo">
      <span className="pph-circle" style={{ width: size, height: size, fontSize: Math.round(size * 0.38) }}>
        {photo ? <img src={photo} alt="Your profile photo" width={size} height={size} /> : <span aria-hidden="true">{(name.trim()[0] || '?').toUpperCase()}</span>}
      </span>
      <div className="pph-side">
        <div className="pph-actions">
          {!photo && picks}
          {photo && !sure && (
            <>
              {phone ? (choosing ? picks : <button type="button" className="btn btn-outline btn-sm pph-btn" onClick={() => setChoosing(true)} data-testid="pp-change">Change</button>) : picks}
              <button type="button" className="btn btn-ghost btn-sm pph-btn pph-remove" onClick={() => setSure(true)} disabled={saving} data-testid="pp-remove"><IcTrash size={16} />Remove</button>
            </>
          )}
          {photo && sure && (
            <span className="pph-sure" role="group" aria-label="Remove your photo">
              <span className="small">Remove your photo from your profile and every resume?</span>
              <button type="button" className="btn btn-sm pph-btn pph-remove" onClick={remove} data-testid="pp-remove-yes">Remove</button>
              <button type="button" className="btn btn-ghost btn-sm pph-btn" onClick={() => setSure(false)}>Cancel</button>
            </span>
          )}
        </div>
        {(err || error) && <span role="alert" className="error small">{err || error}</span>}
        {tip && <span className="xs muted">{PHOTO_TIP}</span>}
      </div>
      {editing && (
        <PhotoEditor simple src={editing} initial={DEFAULT_ADJ} shape="circle" saving={saving}
          onSave={onSave} onClose={() => setEditing(null)} />
      )}
    </div>
  );
}
