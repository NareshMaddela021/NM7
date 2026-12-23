// Integrations (/me/integrations): the things a job seeker connects to Nm7, one card each, and the hard rules in plain
// words. The API (GET /api/me/integrations) lists the cards in order with a status: "soon" (Coming soon, no buttons),
// "off" or "on" ("unavailable": the login card's calm "Not available yet" while the server key is missing). Each live card has its own component in CARD_REGISTRY; a key without one (or any "soon" card) is
// drawn by SoonCard. A later step adds a card by adding it to the API's list and, when it goes live, one entry here.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../components/ui';
import { IcKey, IcLink, IcMail, IcMessage, IcSwap, IcUser } from '../../components/icons';
import { LIVE, http } from '../../services/http';
import { MeHead } from './MeLayout';
import { Chip, MeCard, Skel } from './kit';
import { VerifyLink } from './AutoApplyReplies';
import PlatformsCard from './PlatformsCard';
import SourcesCard from './SourcesCard';
import { ChromeHelperCard, SitePasswordCard } from './IntegrationsSitePassword';
import { E1_CARDS } from './IntegrationsConnect';
import ProfileImportCard from './ProfileImportCard';
import { SmartReplyCard } from './SmartReply';

/** What the page shows before the API answers, and in preview builds without an API: every card "Coming soon". */
export const DEFAULT_CARDS = [
  { key: 'address', title: 'Nm7 application address', line: 'Your own address for company job sites. Their mails come to Nm7 and to your email.' },
  { key: 'site_password', title: 'Your login for company job sites', line: 'One email and one password you choose for company job sites, kept locked and only for you to use.' },
  { key: 'chrome_helper', title: 'Chrome helper', line: 'The Nm7 Apply helper fills forms on your screen. You check and press Submit.' },
  { key: 'platforms', title: 'Job platforms', line: 'Naukri, Foundit, Hirist, IIMjobs, Instahyre: paste a job, get an apply kit, track it.' },
  { key: 'sources', title: 'Job sources', line: 'Choose where Nm7 looks for jobs for you.' },
  { key: 'profile_import', title: 'Profile import', line: 'Fill your resume from your LinkedIn PDF, a Naukri file or your public GitHub. You check every change first.' },
  { key: 'smart_reply', title: 'Draft replies', line: 'Get a short draft answer to a company’s mail in your Replies. You edit it and tap Send.' },
].map((c) => ({ ...c, status: 'soon' }));

/** The hard rules, in plain words (the same promises as the Privacy policy). */
export const RULES = {
  does: [
    'Gives you your own address for company job sites, only when you turn it on.',
    'Checks mails to that address for spam, sorts them and forwards them to your own email.',
    'Shows "verify your email" mails with the link, so you can open it yourself.',
    'Fills forms and prepares applications only when you ask, for you to check.',
    'Keeps one password you choose for company job sites, locked, only if you set one. You confirm it is you before it is shown, changed or deleted.',
    'Fills your resume from a LinkedIn PDF, a Naukri file or your public GitHub, only the changes you tick.',
    'Drafts a reply to a company that wrote to you. You edit it and tap Send.',
  ],
  never: [
    'Never asks for or keeps your Naukri, Foundit, LinkedIn or email password.',
    'Never signs in, signs up or applies anywhere by itself.',
    'Never presses Submit, solves a CAPTCHA, enters an OTP or ticks a consent box for you.',
    'Never opens or follows a link in your mails.',
    'Never messages a recruiter unless you tap to send it.',
  ],
  takeBack: [
    'Turn off any card here at any time. The address stops getting mail at once.',
    'Turning the address off deletes the mails it got. Mails are deleted after 180 days anyway.',
    'Delete your saved password at any time. It is gone at once.',
    'Deleting your account deletes the address, all its mails and your saved password.',
  ],
};

const LABEL_TEXT = { conversation: 'Conversation', task: 'Task', interview: 'Interview', offer: 'Offer', rejected: 'Rejected' };
const LABEL_TONE = { interview: 'ok', offer: 'ok', task: 'info', rejected: 'neutral', conversation: 'info' };
const fmtAt = (ms) => (ms ? new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : '');

const ICONS = { address: <IcMail />, site_password: <IcKey />, chrome_helper: <IcSwap />, platforms: <IcLink />, sources: <IcLink />, profile_import: <IcUser />, smart_reply: <IcMessage /> };

/** A card that is not live yet: its title, one line and "Coming soon". No buttons. */
export function SoonCard({ c }) {
  return (
    <MeCard icon={ICONS[c.key] || <IcLink />} title={c.title} actions={<Chip tone="neutral" testid={`int-soon-${c.key}`}>Coming soon</Chip>} testid={`int-card-${c.key}`} data-status="soon">
      <p className="small muted" style={{ margin: 0 }}>{c.line}</p>
    </MeCard>
  );
}

function Mails({ mails }) {
  if (!mails?.length) return <p className="small muted" style={{ margin: 0 }} data-testid="int-mails-empty">No mails yet. Use your address on a company job site and its mails show here.</p>;
  return (
    <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }} data-testid="int-mails">
      {mails.map((m) => (
        <li key={m.id} className="stack g4" style={{ borderTop: '1px solid var(--line)', paddingTop: 8 }} data-testid="int-mail">
          <span className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
            <strong className="small">{m.subject || '(no subject)'}</strong>
            {m.label && <Chip tone={LABEL_TONE[m.label]}>{LABEL_TEXT[m.label] || m.label}</Chip>}
          </span>
          <span className="xs muted">From {m.fromName || m.from} · {fmtAt(m.at)}{m.forwarded ? ' · sent to your email' : ''}</span>
          {m.snippet && <span className="small muted">{m.snippet}</span>}
          {m.verifyLink && <VerifyLink href={m.verifyLink} testid="int-mail-verify" />}
        </li>
      ))}
    </ul>
  );
}

/** Card 1: the Nm7 application address. Off: the consent text, a tick and Turn on. On: the address, Copy, Turn off and
 *  the newest mails. */
export function AddressCard({ c, busy, onOn, onOff, onCopy }) {
  const [agree, setAgree] = useState(false);
  const [sure, setSure] = useState(false);
  const on = c.status === 'on';
  return (
    <MeCard icon={ICONS.address} title={c.title} sub={c.line} testid="int-card-address" data-status={c.status}
      actions={<Chip tone={on ? 'ok' : 'neutral'} testid="int-address-state">{on ? 'On' : 'Off'}</Chip>}>
      {on ? (
        <div className="stack g12">
          <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
            <code className="small" style={{ wordBreak: 'break-all' }} data-testid="int-address">{c.address}</code>
            <button type="button" className="btn btn-outline" onClick={() => onCopy(c.address)} data-testid="int-address-copy">Copy</button>
          </div>
          <span className="xs muted">Use it on company job sites. Their mails come here and to {c.forwardTo || 'your email'}. Mails are kept {c.keepDays || 180} days.</span>
          <Mails mails={c.mails} />
          {sure ? (
            <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
              <span className="small">The address stops getting mail now and its mails are deleted.</span>
              <button type="button" className="btn btn-outline" disabled={busy} onClick={() => { setSure(false); onOff(); }} data-testid="int-address-off-yes">Yes, turn off</button>
              <button type="button" className="link-btn small" onClick={() => setSure(false)}>Keep it on</button>
            </div>
          ) : <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setSure(true)} data-testid="int-address-off">Turn off</button>}
        </div>
      ) : !c.emailConfirmed ? (
        <p className="small" style={{ margin: 0 }} data-testid="int-address-confirm">Confirm your email first, so mails can be forwarded to it. <Link to="/me/settings">Profile &amp; settings</Link></p>
      ) : (
        <div className="stack g8">
          <label className="row g8" style={{ alignItems: 'flex-start' }}>
            <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid="int-address-agree" />
            <span className="xs">{c.consent?.text}</span>
          </label>
          <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={busy || !agree} onClick={() => onOn()} data-testid="int-address-on">Turn on</button>
        </div>
      )}
    </MeCard>
  );
}

/** Live cards by key. A later step adds its card here when it goes live. */
export const CARD_REGISTRY = { address: AddressCard, site_password: SitePasswordCard, chrome_helper: ChromeHelperCard, platforms: PlatformsCard, sources: SourcesCard, ...E1_CARDS, profile_import: ProfileImportCard, smart_reply: SmartReplyCard };

export function IntegrationCard({ c, ...actions }) {
  const Card = c.status === 'soon' ? SoonCard : CARD_REGISTRY[c.key] || SoonCard;
  return <Card c={c} {...actions} />;
}

export function RulesPanel() {
  const list = (title, items, testid) => (
    <div className="stack g8" data-testid={testid}>
      <h3 className="small" style={{ margin: 0 }}>{title}</h3>
      <ul className="stack g4 small" style={{ margin: 0, paddingLeft: 18 }}>{items.map((x) => <li key={x}>{x}</li>)}</ul>
    </div>
  );
  return (
    <MeCard title="How Nm7 works with these" testid="int-rules">
      <div className="mgrid" style={{ gap: 16 }}>
        {list('What Nm7 does', RULES.does, 'int-rules-does')}
        {list('What Nm7 never does', RULES.never, 'int-rules-never')}
        {list('You can take it back', RULES.takeBack, 'int-rules-back')}
      </div>
      <span className="xs muted">More in our <Link to="/privacy">Privacy policy</Link>.</span>
    </MeCard>
  );
}

// Gmail + Google Calendar, Outlook and their connection card: not needed for now (owner, 23 Dec 2026), so not shown
export const HIDDEN_CARDS = ['google', 'microsoft', 'control'];

/** The page as drawn (no fetching), so it can be tested on its own. */
export function MeIntegrationsView({ cards, loading, ...actions }) {
  return (
    <div className="stack g16" data-testid="me-integrations">
      <MeHead title="Integrations" sub="Connect Nm7 to the places you look for jobs. You choose what to turn on, and you can turn it off any time." />
      {loading ? <Skel cards={2} label="Loading integrations" /> : (
        <div className="stack g12">{cards.filter((c) => !HIDDEN_CARDS.includes(c.key)).map((c) => <IntegrationCard key={c.key} c={c} {...actions} />)}</div>
      )}
      <RulesPanel />
    </div>
  );
}

export default function MeIntegrations() {
  const toast = useToast();
  const [cards, setCards] = useState(LIVE ? null : DEFAULT_CARDS);
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (LIVE) http('/api/me/integrations').then((d) => setCards(d.cards), () => setCards(DEFAULT_CARDS)); }, []);
  const act = async (path, opts, done) => {
    setBusy(true);
    try { setCards((await http(path, opts)).cards); if (done) toast(done); } catch (e) { toast(e.message || 'That did not work. Please try again.'); } finally { setBusy(false); }
  };
  const onCopy = async (addr) => { try { await navigator.clipboard.writeText(addr); toast('Address copied'); } catch { toast(`Copy this: ${addr}`); } };
  return (
    <MeIntegrationsView cards={cards || []} loading={!cards} busy={busy} onCopy={onCopy} onAct={act} onCards={setCards}
      onOn={() => act('/api/me/integrations/address', { method: 'POST', body: { consent: true } }, 'Your address is on')}
      onOff={() => act('/api/me/integrations/address', { method: 'DELETE' }, 'Your address is off')} />
  );
}
