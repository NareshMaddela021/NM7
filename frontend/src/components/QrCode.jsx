// A QR code for an authenticator app's otpauth:// link (admin setup, the Team and access invite page).
import { useEffect, useState } from 'react';

export default function QrCode({ text, size = 200 }) {
  const [src, setSrc] = useState('');
  useEffect(() => {
    let on = true;
    // Made in the browser: the authenticator secret never goes to another website.
    import('qrcode').then((m) => m.default.toDataURL(text, { width: size, margin: 1 })).then((u) => on && setSrc(u)).catch(() => {});
    return () => { on = false; };
  }, [text, size]);
  return src ? <img src={src} width={size} height={size} alt="QR code for your authenticator app" style={{ background: '#fff', borderRadius: 8, padding: 6 }} /> : <div style={{ width: size, height: size }} aria-busy="true" />;
}
