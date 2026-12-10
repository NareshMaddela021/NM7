// Interview prep for an Auto Apply reply labelled "interview" (or a company's interview move): a card in the Replies
// inbox and on the tracker row, and the prep view (/me/auto-apply/v2?tab=prep&item=<id>, also linked from the alert
// email). It shows the role's practice questions (Nm7's screening question sets, in Telugu or Hindi where the set has
// them; else the common questions), the job's own skills and lines as the company wrote them, the company's page on
// Nm7 only when there is one (nothing is made up about a company), and optional AI likely questions from the job post
// (counted in the AI allowance, kept per job). Part of the Auto Apply 2.0 page's chunk; nothing scrolls sideways.
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { http } from '../../services/http';
import { translate, useLang } from '../../lib/i18n';
import REPLIES from '../../i18n/replies.json';
import { Empty, Skel } from './kit';

const BASE = '/api/me/auto-apply/v2';
// this chunk's strings (src/i18n/replies.json); the common questions come from the Easy dashboard's (pages.json)
export const useT = () => { const [tg, lang] = useLang(); return [(key, vars) => translate(lang, key, vars, REPLIES), lang, tg]; };

/** The card on an inbox entry or a tracker row. */
export function PrepCard({ onOpen, t }) {
  return (
    <div className="well stack g6" data-testid="aa2-prep-card">
      <strong className="small">{t('aa.prep.card.title')}</strong>
      <span className="xs muted aa2-wrap">{t('aa.prep.card.text')}</span>
      <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={onOpen} data-testid="aa2-prep-open">{t('aa.prep.card.open')}</button>
    </div>
  );
}

/** The prep view's body, from GET /prep/{id} (rendered on its own in the tests). */
export function PrepBody({ d, t, tg, onAi, busy, note }) {
  return (
    <div className="stack g12" data-testid="aa2-prep">
      <section className="mcard stack g8" aria-labelledby="aa2-prep-h">
        <h2 id="aa2-prep-h" className="mcard-title">{t('aa.prep.title')}</h2>
        <p className="small aa2-wrap" style={{ margin: 0 }}><strong>{d.job.title}</strong>{d.job.company ? <span className="muted"> · {d.job.company}</span> : null}</p>
        {d.invite && <p className="xs muted aa2-wrap" style={{ margin: 0 }} data-testid="aa2-prep-invite">{t('aa.prep.invite', { subject: d.invite.subject || '—' })}</p>}
      </section>
      {d.questions.length > 0 ? (
        <section className="mcard stack g8" data-testid="aa2-prep-role">
          <h3 className="mcard-title">{t('aa.prep.role.h', { role: d.role.role })}</h3>
          <p className="xs muted" style={{ margin: 0 }}>{t('aa.prep.role.note')}</p>
          {d.lang !== 'en' && d.questions.some((q) => q.lang === 'en') && <p className="xs muted" style={{ margin: 0 }} data-testid="aa2-prep-enonly">{t('aa.prep.role.enOnly')}</p>}
          <ol className="stack g6 small aa2-wrap" style={{ margin: 0, paddingLeft: 20 }}>{d.questions.map((q) => <li key={q.id} lang={q.lang}>{q.q}</li>)}</ol>
        </section>
      ) : (
        <section className="mcard stack g8" data-testid="aa2-prep-common">
          <h3 className="mcard-title">{t('aa.prep.common.h')}</h3>
          <p className="xs muted" style={{ margin: 0 }}>{t('aa.prep.common.note')}</p>
          <ol className="stack g6 small aa2-wrap" style={{ margin: 0, paddingLeft: 20 }}>{d.common.map((k) => <li key={k}>{tg(`simple.pr.${k}`)} <span className="xs muted">{tg(`simple.pr.${k}tip`)}</span></li>)}</ol>
        </section>
      )}
      {d.skills.length > 0 && (
        <section className="mcard stack g8" data-testid="aa2-prep-skills">
          <h3 className="mcard-title">{t('aa.prep.skills.h')}</h3>
          <ul className="stack g6 small aa2-wrap" style={{ margin: 0, paddingLeft: 20 }}>{d.skills.map((s) => <li key={s}>{t('aa.prep.skills.q', { skill: s })}</li>)}</ul>
        </section>
      )}
      {d.fromPost.length > 0 && (
        <section className="mcard stack g8" data-testid="aa2-prep-post">
          <h3 className="mcard-title">{t('aa.prep.post.h')}</h3>
          <p className="xs muted" style={{ margin: 0 }}>{t('aa.prep.post.note')}</p>
          <ul className="stack g4 small aa2-wrap" style={{ margin: 0, paddingLeft: 20 }}>{d.fromPost.map((x) => <li key={x}>{x}</li>)}</ul>
          {d.job.slug && <Link to={`/me/find-jobs/${d.job.slug}`} className="link-btn small" style={{ alignSelf: 'flex-start' }}>{t('aa.prep.post.open')}</Link>}
        </section>
      )}
      <section className="mcard stack g8" data-testid="aa2-prep-company">
        <h3 className="mcard-title">{t('aa.prep.company.h')}</h3>
        {d.companyPage ? (
          <>
            {d.companyPage.about && <p className="small aa2-wrap aa2-pre" style={{ margin: 0 }}>{d.companyPage.about}</p>}
            {d.companyPage.industry && <p className="xs muted" style={{ margin: 0 }}>{t('aa.prep.company.industry')}: {d.companyPage.industry}</p>}
            {d.companyPage.website && <p className="xs muted aa2-wrap" style={{ margin: 0 }}>{t('aa.prep.company.site')}: {d.companyPage.website}</p>}
            <Link to={`/companies/${d.companyPage.slug}`} className="link-btn small" style={{ alignSelf: 'flex-start' }} data-testid="aa2-prep-company-link">{t('aa.prep.company.open')}</Link>
          </>
        ) : <p className="small muted aa2-wrap" style={{ margin: 0 }} data-testid="aa2-prep-company-none">{t('aa.prep.company.none', { company: d.job.company || '—' })}</p>}
      </section>
      {(d.ai || d.aiOn) && (
        <section className="mcard stack g8" data-testid="aa2-prep-ai">
          <h3 className="mcard-title">{t('aa.prep.ai.h')}</h3>
          {d.ai ? (
            <>
              <p className="xs muted" style={{ margin: 0 }}>{t('aa.prep.ai.note')}</p>
              <ol className="stack g6 small aa2-wrap" style={{ margin: 0, paddingLeft: 20 }}>{d.ai.questions.map((q) => <li key={q}>{q}</li>)}</ol>
            </>
          ) : (
            <>
              <p className="xs muted" style={{ margin: 0 }}>{t('aa.prep.ai.what')}</p>
              <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={onAi} data-testid="aa2-prep-ai-make">{busy ? t('aa.prep.ai.busy') : t('aa.prep.ai.make')}</button>
              {note && <p className="xs muted" role="status" style={{ margin: 0 }} data-testid="aa2-prep-ai-off">{t('aa.prep.ai.off')}</p>}
            </>
          )}
        </section>
      )}
      <section className="mcard mcard-tight stack g8">
        {d.practice && <Link to={d.practice} className="btn btn-signal btn-sm" style={{ alignSelf: 'flex-start' }} data-testid="aa2-prep-practice">{t('aa.prep.practice')}</Link>}
        <span className="xs muted">{t('aa.prep.private')}</span>
      </section>
    </div>
  );
}

export default function Prep({ id, onBack }) {
  const [t, lang, tg] = useT();
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState('');
  const load = useCallback(() => http(`${BASE}/prep/${encodeURIComponent(id)}?lang=${lang}`).then(setD).catch(() => setD(false)), [id, lang]);
  useEffect(() => { load(); }, [load]);
  const ai = async () => {
    setBusy(true); setNote('');
    try {
      const r = await http(`${BASE}/prep/${encodeURIComponent(id)}/ai`, { method: 'POST', body: { lang } });
      if (r.ai) setD((x) => ({ ...x, ai: r.ai })); else setNote(r.note || 'off');
    } catch (x) { setNote(x.message || 'off'); } finally { setBusy(false); }
  };
  const back = <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={onBack} data-testid="aa2-prep-back">{t('aa.prep.back')}</button>;
  if (d === false) return <div className="stack g12">{back}<Empty compact title={t('aa.prep.title')} testid="aa2-prep-missing">{t('aa.prep.missing')}</Empty></div>;
  if (!d) return <Skel cards={2} />;
  return <div className="stack g12">{back}<PrepBody d={d} t={t} tg={tg} onAi={ai} busy={busy} note={note} /></div>;
}
