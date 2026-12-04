// "Fill from Job Profile" for the whole resume at once: one plan for every section the profile can feed, then the
// sections the person ticks are filled with the same per-section logic as "Fill from profile" (ProfileSync.fillSection),
// always in "add" mode. Rules:
// - nothing already on the resume is replaced or added twice (entries match by profile id or by their label; skills,
//   hobbies and strengths by their text);
// - entries switched off in the Job Profile are left out;
// - the summary and each contact field are only filled when empty;
// - contact details only when the resume shows Personal information;
// - "empty" mode fills only sections with nothing in them yet; "add" mode adds the new items to every section.
import { choices, current, fingerprint, fillSection, profileSectionOf } from './ProfileSync';
import { splitList, splitSkills } from './schema';

const lc = (s) => (s || '').toString().trim().toLowerCase();
export const PERSONAL_FIELDS = [['headline', 'headline'], ['email', 'email'], ['phone', 'phone'], ['location', 'city'], ['name', 'name']];
const LISTS = [['summary', 'Summary'], ['exp', 'Work experience'], ['edu', 'Education'], ['proj', 'Projects'], ['skills', 'Skills'], ['certs', 'Certifications'], ['ach', 'Achievements'], ['langs', 'Languages'], ['hobbies', 'Hobbies'], ['strengths', 'Strengths']];

/** Profile choices for a section without the entries switched off in the profile. */
function onChoices(section, p) {
  if (section === 'hobbies' || section === 'strengths') {
    const off = new Set((p.offLines?.[section] || []).map(lc));
    return choices(section, p).filter((o) => !off.has(lc(o.value)));
  }
  if (section === 'summary') return choices(section, p);
  const offIds = new Set([...(p[section] || []), ...(section === 'exp' ? p.intern || [] : []), ...(section === 'skills' ? p.skillGroups || [] : [])].filter((x) => x?.off).map((x) => x.pid));
  return choices(section, p).filter((o) => !offIds.has(o.key));
}

/** What the profile would add to one section: { picked, count } (count: entries, or single skills for Skills). */
function newFor(section, d, id, p) {
  const have = current(section, d, id);
  const opts = onChoices(section, p);
  if (section === 'summary') return have.length || !opts.length ? { picked: [], count: 0 } : { picked: [opts[0].value], count: 1 };
  if (section === 'hobbies' || section === 'strengths') {
    const known = new Set(splitList(d[section]).map(lc));
    const picked = opts.map((o) => o.value).filter((t) => !known.has(lc(t)));
    return { picked, count: picked.length };
  }
  if (section === 'skills') {
    const known = new Set((d.skillGroups || []).flatMap((g) => splitSkills(g.value).map(lc)));
    const picked = opts.map((o) => o.value).filter((g) => splitSkills(g.value).some((x) => !known.has(lc(x))));
    const count = new Set(picked.flatMap((g) => splitSkills(g.value).map(lc)).filter((x) => !known.has(x))).size;
    return { picked, count };
  }
  const seen = new Set(have.flatMap((x) => [x.pid, fingerprint(x)]).filter(Boolean));
  const picked = opts.map((o) => o.value).filter((x) => !seen.has(x.pid) && !seen.has(fingerprint(x)));
  return { picked, count: picked.length };
}

/** The contact fields the profile can fill (only empty ones, only while Personal information is shown). */
function personalFor(d, p) {
  if (d.hidden?.personal) return [];
  return PERSONAL_FIELDS.filter(([k]) => !(d.personal?.[k] || '').trim() && (p.personal?.[k] || '').trim()).map(([k]) => k);
}

/** The Job Profile has nothing a resume could use yet. */
export function profileIsEmpty(p) {
  if (!p) return true;
  if (['headline', 'phone', 'location'].some((k) => (p.personal?.[k] || '').trim())) return false;
  if ((p.summaries || []).some((s) => s.text?.trim())) return false;
  return !LISTS.some(([section]) => onChoices(section, p).length) && !(p.extra || []).some((x) => !x.off);
}

const unit = (section, n) => (section === 'summary' ? 'added' : section === 'skills' ? `${n}` : section === 'hobbies' || section === 'strengths' ? `${n} line${n === 1 ? '' : 's'}` : `${n} entr${n === 1 ? 'y' : 'ies'}`);

/** Every section the profile can add to: [{ id, section, label, count, text, empty, picked | fields }]. */
export function planFill(d, p, mode = 'empty') {
  if (!p) return [];
  const out = [];
  const fields = personalFor(d, p);
  if (fields.length) out.push({ id: 'personal', section: 'personal', label: 'Personal information', count: fields.length, text: fields.map((k) => PERSONAL_FIELDS.find(([f]) => f === k)[1]).join(', '), empty: true, fields });
  const ids = [...LISTS.map(([id]) => id), ...(d.custom || []).map((c) => c.id).filter((id) => profileSectionOf(id, d) === 'extra')];
  ids.forEach((id) => {
    const section = profileSectionOf(id, d);
    if (!section) return;
    const empty = current(section, d, id).length === 0;
    if (mode === 'empty' && !empty) return;
    const { picked, count } = newFor(section, d, id, p);
    if (!count) return;
    const label = id.startsWith('c_') ? (d.custom.find((c) => c.id === id)?.title || 'Activities') : LISTS.find(([k]) => k === id)[1];
    out.push({ id, section, label, count, text: unit(section, count), empty, picked });
  });
  return out;
}

/** The resume with the ticked plan rows filled (never replacing anything). */
export function applyFill(d, plan, ticked = plan.map((r) => r.id), p = null) {
  return plan.filter((r) => ticked.includes(r.id)).reduce((acc, r) => {
    if (r.section === 'personal') {
      const personal = { ...acc.personal };
      r.fields.forEach((k) => { if (!(personal[k] || '').trim()) personal[k] = p?.personal?.[k] || personal[k]; });
      return { ...acc, personal };
    }
    return fillSection(acc, r.id, r.section, r.picked, 'add');
  }, d);
}
