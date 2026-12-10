// "Your first pick" (Auto Apply 2.0, backend app/autoapply/firstpick.py): the one open job that fits the person best,
// with its apply kit made: the job, the tailored resume (TailoredVersion, the same view as "What was sent"), its ATS
// score and "Apply now".
//   - a job on Nm7 or by email: Apply now asks "Send it?" and only "Yes, send it" sends it (Approve each), through
//     Auto Apply's own send path (POST /api/first-pick/<id>/send);
//   - a job on the company's own site: Apply now opens the company page, then the apply kit's own next step (KitDone:
//     tap Fill in the Nm7 Apply helper, Add to Chrome).
// No match: said plainly, with a link to Jobs. Behind the 2.0 launch switch (GET /api/first-pick says "on").
// Shown on My dashboard while the person has no apply kit yet (a tap makes it), and for the quick start's end screen:
// <FirstPick auto /> makes it at once. Job seekers only. Words here (English, Telugu, Hindi), like ApplyKit.jsx.
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { KIT_WORDS, KitDone } from './ApplyKit';
import TailoredVersion from './TailoredVersion';
import { IcExternal } from './icons';
import { useAuth } from '../lib/auth';
import { dashLink, useInDash } from '../lib/dashPaths';
import { useLang } from '../lib/i18n';
import { http } from '../services/http';
import '../styles/me-aa2.css';

const WORDS = {
  en: {
    title: 'Your first pick', intro: 'Nm7 finds the open job that fits you best and makes its apply kit: a resume tailored to the job, a cover note and ready answers.',
    find: 'Find my best job', finding: 'Finding your best job and making its kit…', match: 'Match {n}', ats: 'ATS score {n}/100',
    none: 'No open job matches your resume and your choices well enough right now. New jobs come in every day.', jobs: 'See all jobs', apply: 'Apply now', sendQ: 'Send it?', yes: 'Yes, send it', notNow: 'Not now', sending: 'Sending…',
    sent: 'Sent. You can follow it in your tracker.', tracker: 'Open my tracker', queued: 'Today’s limit is used, so it goes out with the next run.',
    skipped: 'Nm7 couldn’t send this one for you. You can still apply from the job page.', ready: 'Nm7 can’t send this one for you, so it’s in Jobs ready for you to apply.',
    applied: 'Applied', closed: 'This job has closed.', error: 'Something went wrong. Please try again.',
    resume: 'Your tailored resume', newTab: '(opens in a new tab)',
    v: { none: 'No tailored version yet.', ai: 'Tailored with AI, checked against your resume', rules: 'Your resume, reordered for this job (rules version)',
      blocked: ' · the AI draft added something not on your resume, so it was not used', cover: 'Cover note', answers: 'Ready answers', summary: 'Summary on the resume' },
  },
  te: {
    title: 'మీ మొదటి ఎంపిక', intro: 'మీకు బాగా సరిపోయే ఓపెన్ ఉద్యోగాన్ని Nm7 కనుగొని దాని అప్లై కిట్ తయారు చేస్తుంది: ఆ ఉద్యోగానికి తగిన రెజ్యూమ్, కవర్ నోట్, సిద్ధమైన జవాబులు.',
    find: 'నాకు సరైన ఉద్యోగం కనుగొనండి', finding: 'మీకు సరైన ఉద్యోగం వెతికి కిట్ తయారు చేస్తోంది…', match: 'సరిపోలిక {n}', ats: 'ATS స్కోర్ {n}/100',
    none: 'ప్రస్తుతం మీ రెజ్యూమ్‌కు, మీ ఎంపికలకు బాగా సరిపోయే ఓపెన్ ఉద్యోగం లేదు. ప్రతి రోజు కొత్త ఉద్యోగాలు వస్తాయి.', jobs: 'అన్ని ఉద్యోగాలు చూడండి', apply: 'ఇప్పుడే అప్లై చేయండి', sendQ: 'పంపాలా?', yes: 'అవును, పంపండి', notNow: 'ఇప్పుడు కాదు', sending: 'పంపుతోంది…',
    sent: 'పంపబడింది. మీ ట్రాకర్‌లో చూడవచ్చు.', tracker: 'నా ట్రాకర్ తెరవండి', queued: 'ఈ రోజు పరిమితి అయిపోయింది, కాబట్టి తర్వాతి రన్‌లో వెళ్తుంది.',
    skipped: 'Nm7 దీన్ని మీ కోసం పంపలేకపోయింది. ఉద్యోగ పేజీ నుంచి మీరు అప్లై చేయవచ్చు.', ready: 'Nm7 దీన్ని మీ కోసం పంపలేదు, కాబట్టి మీరు అప్లై చేయడానికి ఇది Jobs ready లో ఉంది.',
    applied: 'అప్లై చేశారు', closed: 'ఈ ఉద్యోగం మూసివేయబడింది.', error: 'ఏదో తప్పు జరిగింది. మళ్లీ ప్రయత్నించండి.',
    resume: 'మీ తగిన రెజ్యూమ్', newTab: '(కొత్త ట్యాబ్‌లో తెరుచుకుంటుంది)',
    v: { none: 'ఇంకా తగిన వెర్షన్ లేదు.', ai: 'AI తో తయారైంది, మీ రెజ్యూమ్‌తో సరిచూశాం', rules: 'మీ రెజ్యూమ్, ఈ ఉద్యోగానికి క్రమం మార్చాం (నియమాల వెర్షన్)',
      blocked: ' · AI డ్రాఫ్ట్ మీ రెజ్యూమ్‌లో లేనిది జోడించింది, కాబట్టి దాన్ని వాడలేదు', cover: 'కవర్ నోట్', answers: 'సిద్ధమైన జవాబులు', summary: 'రెజ్యూమ్‌లోని సారాంశం' },
  },
  hi: {
    title: 'आपकी पहली पसंद', intro: 'Nm7 आपके लिए सबसे सही खुली नौकरी ढूंढकर उसकी अप्लाई किट बनाता है: उस नौकरी के हिसाब से रिज़्यूमे, कवर नोट और तैयार जवाब।',
    find: 'मेरे लिए सबसे सही नौकरी ढूंढें', finding: 'आपके लिए सही नौकरी ढूंढकर किट बन रही है…', match: 'मैच {n}', ats: 'ATS स्कोर {n}/100',
    none: 'अभी कोई खुली नौकरी आपके रिज़्यूमे और आपकी पसंद से ठीक से मेल नहीं खाती। हर दिन नई नौकरियां आती हैं।', jobs: 'सभी नौकरियां देखें', apply: 'अभी अप्लाई करें', sendQ: 'भेजें?', yes: 'हां, भेजें', notNow: 'अभी नहीं', sending: 'भेजा जा रहा है…',
    sent: 'भेज दिया। आप इसे अपने ट्रैकर में देख सकते हैं।', tracker: 'मेरा ट्रैकर खोलें', queued: 'आज की सीमा पूरी हो गई, इसलिए यह अगले रन में जाएगा।',
    skipped: 'Nm7 इसे आपके लिए नहीं भेज पाया। आप नौकरी के पेज से अप्लाई कर सकते हैं।', ready: 'Nm7 इसे आपके लिए नहीं भेज सकता, इसलिए यह अप्लाई करने के लिए Jobs ready में है।',
    applied: 'अप्लाई किया', closed: 'यह नौकरी बंद हो गई है।', error: 'कुछ गड़बड़ हुई। फिर से कोशिश करें।',
    resume: 'आपका तैयार रिज़्यूमे', newTab: '(नए टैब में खुलेगा)',
    v: { none: 'अभी कोई तैयार वर्ज़न नहीं है।', ai: 'AI से बना, आपके रिज़्यूमे से जांचा गया', rules: 'आपका रिज़्यूमे, इस नौकरी के लिए क्रम बदला गया (नियमों वाला वर्ज़न)',
      blocked: ' · AI ड्राफ़्ट ने कुछ ऐसा जोड़ा जो आपके रिज़्यूमे में नहीं है, इसलिए वह इस्तेमाल नहीं हुआ', cover: 'कवर नोट', answers: 'तैयार जवाब', summary: 'रिज़्यूमे का सारांश' },
  },
};

const MAKE_MS = 90_000; // the kit's tailoring may call the AI (like ApplyKit.jsx)
const TRACKER = '/me/auto-apply/v2?tab=tracker';
const DONE = ['applied', 'sent', 'opened', 'form_queued'];

/** What happened after "Yes, send it", in plain words. */
function SendResult({ state, w }) {
  if (DONE.includes(state)) return <span className="small" role="status" data-testid="fp-sent">{w.sent} <Link to={TRACKER}>{w.tracker}</Link></span>;
  const text = { queued: w.queued, ready: w.ready }[state] || w.skipped;
  return <span className="small" role="status" data-testid="fp-result" data-state={state}>{text}</span>;
}

/** The pick: the job, the tailored resume, its ATS score and Apply now. */
export function PickCard({ p: first, w, kw }) {
  const dash = useInDash(); // the job opens inside the dashboard from /me (PR G)
  const [p, setP] = useState(first);
  const [ask, setAsk] = useState(false);
  const [busy, setBusy] = useState(false);
  const [opened, setOpened] = useState(false);
  const [result, setResult] = useState('');
  const [err, setErr] = useState('');
  const send = async () => {
    setBusy(true); setErr('');
    try {
      const d = await http(`/api/first-pick/${encodeURIComponent(p.id)}/send`, { method: 'POST', body: { agree: true } });
      setResult(d.state); setP(d.pick || p); setAsk(false);
    } catch (e) { setErr(e?.message || w.error); } finally { setBusy(false); }
  };
  const byNm7 = p.channel !== 'one_tap';
  const open = !p.closed && (byNm7 ? p.state === 'waiting_approval' : p.state === 'ready');
  return (
    <div className="stack g12" data-testid="fp-pick" data-channel={p.channel}>
      <div className="stack g4">
        <Link to={dash ? `/me/find-jobs/${p.job.slug}` : `/jobs/${p.job.slug}`} className="aa2-title" data-testid="fp-job"><strong>{p.job.title}</strong></Link>
        <span className="xs muted aa2-wrap">{[p.job.company, p.job.place].filter(Boolean).join(' · ')}</span>
        <span className="row g8" style={{ flexWrap: 'wrap' }}>
          {p.score != null && <span className="badge b-neutral" data-testid="fp-match">{w.match.replace('{n}', p.score)}</span>}
          {p.ats != null && <span className="badge b-neutral" data-testid="fp-ats">{w.ats.replace('{n}', p.ats)}</span>}
          {DONE.includes(p.state) && <span className="badge b-ok" data-testid="fp-applied">{w.applied}</span>}
        </span>
        {p.reasons?.length > 0 && <span className="xs muted aa2-wrap">{p.reasons.join(' · ')}</span>}
      </div>
      {p.aiNote && <span className="xs" data-testid="fp-ai-note">{p.aiNote}</span>}
      <details>
        <summary className="small">{w.resume}</summary>
        <TailoredVersion v={p.version} w={w.v} />
      </details>
      {p.closed && <span className="small" data-testid="fp-closed">{w.closed}</span>}
      {open && byNm7 && !ask && <button type="button" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} onClick={() => setAsk(true)} data-testid="fp-apply">{w.apply}</button>}
      {open && byNm7 && ask && (
        <div className="card-sm stack g8" role="group" aria-label={w.sendQ} data-testid="fp-confirm">
          <strong className="small">{w.sendQ}</strong>
          <span className="small">{p.sendText}</span>
          <div className="row g8" style={{ flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-signal btn-sm" disabled={busy} aria-busy={busy} onClick={send} data-testid="fp-yes">{busy ? w.sending : w.yes}</button>
            <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => setAsk(false)} data-testid="fp-no">{w.notNow}</button>
          </div>
        </div>
      )}
      {open && !byNm7 && !opened && p.kit?.applyUrl && (
        <a className="btn btn-signal" style={{ alignSelf: 'flex-start' }} href={p.kit.applyUrl} target="_blank" rel="noopener noreferrer nofollow" onClick={() => setOpened(true)} data-testid="fp-apply">
          {w.apply} <IcExternal size={14} /><span className="sr-only"> {w.newTab}</span>
        </a>
      )}
      {open && !byNm7 && opened && <KitDone d={{ ...p, reused: false, aiNote: '' }} w={kw} />}
      {result && <SendResult state={result} w={w} />}
      {err && <span role="alert" className="xs" style={{ color: 'var(--danger)' }} data-testid="fp-error">{err}</span>}
    </div>
  );
}

/** "Your first pick". auto: make it at once (the quick start's end screen); else a tap makes it. */
export default function FirstPick({ auto = false }) {
  const dash = useInDash();
  const [, lang] = useLang();
  const w = WORDS[lang] || WORDS.en;
  const kw = KIT_WORDS[lang] || KIT_WORDS.en;
  const { user } = useAuth();
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const started = useRef(false);
  const seeker = user?.role === 'customer';
  const make = async () => {
    started.current = true;
    setBusy(true); setErr('');
    try { setS(await http('/api/first-pick', { method: 'POST', timeout: MAKE_MS })); } catch (e) { setErr(e?.message || w.error); } finally { setBusy(false); }
  };
  useEffect(() => {
    if (!seeker) return undefined;
    let live = true;
    http('/api/first-pick').then((d) => { if (live) setS(d); }, () => {});
    return () => { live = false; };
  }, [seeker, user?.id]);
  useEffect(() => {
    if (auto && s?.on && !s.pick && !s.hasKit && !s.none && !started.current) make();
  }, [auto, s]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!seeker || !s?.on) return null;
  if (!s.pick && s.hasKit && !s.none) return null; // the person already has an apply kit: nothing to pick
  return (
    <section className="card stack g12" aria-labelledby="fp-h" data-testid="first-pick">
      <h2 id="fp-h" className="h3" style={{ margin: 0 }}>{w.title}</h2>
      {s.pick ? <PickCard p={s.pick} w={w} kw={kw} /> : s.none ? (
        <div className="stack g8" data-testid="fp-none">
          <span className="small">{w.none}</span>
          <Link className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} to={dash ? dashLink(s.jobsPath || '/jobs') : s.jobsPath || '/jobs'} data-testid="fp-jobs">{w.jobs}</Link>
        </div>
      ) : (
        <div className="stack g8">
          <span className="small">{w.intro}</span>
          <button type="button" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} aria-busy={busy} onClick={make} data-testid="fp-find">{busy ? w.finding : w.find}</button>
        </div>
      )}
      {err && <span role="alert" className="xs" style={{ color: 'var(--danger)' }} data-testid="fp-error">{err}</span>}
    </section>
  );
}
