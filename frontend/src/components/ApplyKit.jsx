// "Make an apply kit for this job" on every job on a company's own site (apply method "link"): the job page and the
// job cards. POST /api/apply-kit/<job id> makes the same kit Auto Apply 2.0 makes for a Ready job (the tailored
// resume, reordered and rephrased only, the cover note and the ready answers) and puts the job in Jobs ready; a job
// that already has a kit gets that one back. Then, in plain words: open the company page and tap Fill in the Nm7 Apply
// helper (with "Add to Chrome" when the helper isn't paired and the store link is saved). Works with Auto Apply off.
// GET /api/apply-kit says whether to show the button at all (it is behind the 2.0 launch switch), once per page load
// and person. Signed out: the button invites sign-in (and comes back to the job). Nothing for companies or experts.
// The words are here (English, Telugu, Hindi), like JobActions.jsx.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcExternal } from './icons';
import { useAuth } from '../lib/auth';
import { useLang } from '../lib/i18n';
import { http } from '../services/http';

export const KIT_WORDS = {
  en: {
    make: 'Make an apply kit for this job', making: 'Making your kit…',
    askText: 'Sign in to get a resume tailored to this job, a cover note and ready answers.', signin: 'Sign in', create: 'Create free account',
    made: 'Your apply kit is ready. It’s in Jobs ready.', had: 'This job already has an apply kit. It’s in Jobs ready.',
    next: 'Next: open the company page and tap Fill in the Nm7 Apply helper. Check everything, then press Submit there yourself.',
    open: 'Open the company page', ready: 'See the kit in Jobs ready',
    noHelper: 'No Nm7 Apply helper yet?', addChrome: 'Add to Chrome', newTab: '(opens in a new tab)',
    soon: 'The Nm7 Apply helper is coming to the Chrome Web Store soon. Until then, copy from your kit in Jobs ready.',
    left: '{n} more kits today.', error: 'The kit could not be made. Please try again.',
  },
  te: {
    make: 'ఈ ఉద్యోగానికి అప్లై కిట్ తయారు చేయండి', making: 'మీ కిట్ తయారవుతోంది…',
    askText: 'ఈ ఉద్యోగానికి తగిన రెజ్యూమ్, కవర్ నోట్, సిద్ధమైన జవాబుల కోసం సైన్ ఇన్ చేయండి.', signin: 'సైన్ ఇన్', create: 'ఉచిత ఖాతా తెరవండి',
    made: 'మీ అప్లై కిట్ సిద్ధం. అది Jobs ready లో ఉంది.', had: 'ఈ ఉద్యోగానికి ఇప్పటికే అప్లై కిట్ ఉంది. అది Jobs ready లో ఉంది.',
    next: 'తర్వాత: కంపెనీ పేజీ తెరిచి Nm7 Apply helper లో Fill నొక్కండి. అన్నీ చూసుకుని, అక్కడ మీరే Submit నొక్కండి.',
    open: 'కంపెనీ పేజీ తెరవండి', ready: 'Jobs ready లో కిట్ చూడండి',
    noHelper: 'Nm7 Apply helper ఇంకా లేదా?', addChrome: 'Chrome కు జోడించండి', newTab: '(కొత్త ట్యాబ్‌లో తెరుచుకుంటుంది)',
    soon: 'Nm7 Apply helper త్వరలో Chrome Web Store లో వస్తుంది. అప్పటి వరకు Jobs ready లోని కిట్ నుంచి కాపీ చేయండి.',
    left: 'ఈ రోజు ఇంకా {n} కిట్లు.', error: 'కిట్ తయారు కాలేదు. మళ్లీ ప్రయత్నించండి.',
  },
  hi: {
    make: 'इस नौकरी के लिए अप्लाई किट बनाएं', making: 'आपकी किट बन रही है…',
    askText: 'इस नौकरी के हिसाब से रिज़्यूमे, कवर नोट और तैयार जवाब पाने के लिए साइन इन करें।', signin: 'साइन इन', create: 'मुफ़्त खाता बनाएं',
    made: 'आपकी अप्लाई किट तैयार है। यह Jobs ready में है।', had: 'इस नौकरी की अप्लाई किट पहले से है। यह Jobs ready में है।',
    next: 'आगे: कंपनी का पेज खोलें और Nm7 Apply helper में Fill दबाएं। सब जांच लें, फिर वहां Submit खुद दबाएं।',
    open: 'कंपनी का पेज खोलें', ready: 'Jobs ready में किट देखें',
    noHelper: 'Nm7 Apply helper अभी नहीं है?', addChrome: 'Chrome में जोड़ें', newTab: '(नए टैब में खुलेगा)',
    soon: 'Nm7 Apply helper जल्द ही Chrome Web Store पर आएगा। तब तक Jobs ready में अपनी किट से कॉपी करें।',
    left: 'आज {n} और किट।', error: 'किट नहीं बन पाई। फिर से कोशिश करें।',
  },
};

const MAKE_MS = 90_000; // tailoring may call the AI (up to about 40 s, one retry)

/** A job applied to on the company's own page (careers-site and collected jobs), open. */
export const companySiteJob = (job) => job?.apply?.method === 'link' && /^https?:\/\//.test(job.apply.url || '') && (job.status == null || job.status === 'active');

let cache = { key: '', promise: null };
/** Tests only. */
export const _resetKitStatus = () => { cache = { key: '', promise: null }; };

/** GET /api/apply-kit once per person (or signed out) and page load: null while loading or when it fails. */
export function useKitStatus(user) {
  const key = user ? `u:${user.id}` : 'out';
  const [s, setS] = useState(() => (cache.key === key ? cache.value ?? null : null));
  useEffect(() => {
    let live = true;
    if (cache.key !== key) cache = { key, promise: http('/api/apply-kit').then((v) => { cache.value = v; return v; }, () => null) };
    cache.promise.then((v) => { if (live) setS(v); });
    return () => { live = false; };
  }, [key]);
  return s;
}

/** The kit is made: what to do next, in plain words. */
export function KitDone({ d, w }) {
  return (
    <div className="card-sm stack g8" role="status" data-testid="kit-done" style={{ flexBasis: '100%' }}>
      <strong className="small">{d.reused ? w.had : w.made}</strong>
      {d.aiNote && <span className="xs" data-testid="kit-ai-note">{d.aiNote}</span>}
      <span className="small">{w.next}</span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        {d.kit.applyUrl && <a className="btn btn-ink btn-sm" href={d.kit.applyUrl} target="_blank" rel="noopener noreferrer nofollow" data-testid="kit-company">{w.open} <IcExternal size={14} /><span className="sr-only"> {w.newTab}</span></a>}
        <Link className="btn btn-outline btn-sm" to={d.readyPath} data-testid="kit-ready">{w.ready}</Link>
      </div>
      {!d.paired && (d.storeUrl ? (
        <span className="xs" data-testid="kit-helper">{w.noHelper} <a href={d.storeUrl} target="_blank" rel="noopener noreferrer" data-testid="kit-store">{w.addChrome}<span className="sr-only"> {w.newTab}</span></a></span>
      ) : <span className="xs muted" data-testid="kit-helper-soon">{w.soon}</span>)}
      {d.left < d.limit && <span className="xs muted">{w.left.replace('{n}', d.left)}</span>}
    </div>
  );
}

/** "Make an apply kit for this job" (the job page and the job cards). */
export default function ApplyKit({ job }) {
  const [, lang] = useLang();
  const w = KIT_WORDS[lang] || KIT_WORDS.en;
  const { user } = useAuth();
  const s = useKitStatus(user);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);
  const [err, setErr] = useState('');
  const [ask, setAsk] = useState(false);
  if (!companySiteJob(job) || !s?.on) return null;
  if (!user || !s.signedIn) {
    const next = encodeURIComponent(`/jobs/${job.slug}`);
    return (
      <div className="stack g8 job-kit" style={{ flexBasis: '100%' }}>
        <button type="button" className="btn btn-outline" aria-expanded={ask} onClick={() => setAsk(!ask)} data-testid="kit-make">{w.make}</button>
        {ask && (
          <div className="card-sm stack g8" data-testid="kit-ask">
            <span className="small">{w.askText}</span>
            <div className="row g8" style={{ flexWrap: 'wrap' }}>
              <Link className="btn btn-ink btn-sm" to={`/login?next=${next}`} data-testid="kit-signin">{w.signin}</Link>
              <Link className="btn btn-outline btn-sm" to={`/signup?next=${next}`} data-testid="kit-signup">{w.create}</Link>
            </div>
          </div>
        )}
      </div>
    );
  }
  if (user.role !== 'customer') return null;
  const make = async () => {
    setBusy(true); setErr('');
    try {
      const d = await http(`/api/apply-kit/${encodeURIComponent(job.id)}`, { method: 'POST', timeout: MAKE_MS });
      if (cache.value) cache.value = { ...cache.value, left: d.left, paired: d.paired };
      setDone(d);
    } catch (e) { setErr(e?.message || w.error); } finally { setBusy(false); }
  };
  return (
    <div className="stack g8 job-kit" style={{ flexBasis: '100%' }}>
      {!done && <button type="button" className="btn btn-outline" disabled={busy} aria-busy={busy} onClick={make} data-testid="kit-make">{busy ? w.making : w.make}</button>}
      {done && <KitDone d={done} w={w} />}
      {err && <span role="alert" className="xs" style={{ color: 'var(--danger)' }} data-testid="kit-error">{err}</span>}
    </div>
  );
}
