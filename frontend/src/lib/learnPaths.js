// Learning paths 2.0: the role list, search, the degree map, recommendations and roadmap progress maths.
// Data: content/learnPaths.json (roles, industries, degrees) and content/roadmaps/<id>.json (a ready roadmap).
import DATA from '../content/learnPaths.json';
import AI_ENGINEER from '../content/roadmaps/ai-engineer.json';
import DATA_ANALYST from '../content/roadmaps/data-analyst.json';
import DATA_SCIENTIST from '../content/roadmaps/data-scientist.json';
import POWER_BI_DEVELOPER from '../content/roadmaps/power-bi-developer.json';
import DATA_ENGINEER from '../content/roadmaps/data-engineer.json';
import PROMPT_ENGINEER from '../content/roadmaps/prompt-engineer.json';
import FULL_STACK_DEVELOPER from '../content/roadmaps/full-stack-developer.json';
import BACKEND_DEVELOPER from '../content/roadmaps/backend-developer.json';
import SOFTWARE_TESTER from '../content/roadmaps/software-tester.json';
import CLOUD_ENGINEER from '../content/roadmaps/cloud-engineer.json';
import CYBER_SECURITY_ANALYST from '../content/roadmaps/cyber-security-analyst.json';
import SOC_ANALYST from '../content/roadmaps/soc-analyst.json';
import DIGITAL_MARKETING_EXECUTIVE from '../content/roadmaps/digital-marketing-executive.json';
import ACCOUNTANT from '../content/roadmaps/accountant.json';
import MEDICAL_CODER from '../content/roadmaps/medical-coder.json';
import BPO_SUPPORT_EXECUTIVE from '../content/roadmaps/bpo-support-executive.json';
import FORWARD_DEPLOYED_ENGINEER from '../content/roadmaps/forward-deployed-engineer.json';
import FRONTEND_DEVELOPER from '../content/roadmaps/frontend-developer.json';
import ANDROID_DEVELOPER from '../content/roadmaps/android-developer.json';
import IOS_DEVELOPER from '../content/roadmaps/ios-developer.json';
import FLUTTER_REACT_NATIVE_DEVELOPER from '../content/roadmaps/flutter-react-native-developer.json';
import DOTNET_DEVELOPER from '../content/roadmaps/dotnet-developer.json';
import PHP_WORDPRESS_DEVELOPER from '../content/roadmaps/php-wordpress-developer.json';
import GAME_DEVELOPER from '../content/roadmaps/game-developer.json';
import MIS_EXECUTIVE from '../content/roadmaps/mis-executive.json';
import DATA_ANNOTATION_AI_TRAINER from '../content/roadmaps/data-annotation-ai-trainer.json';
import DEVOPS_ENGINEER from '../content/roadmaps/devops-engineer.json';
import LINUX_SYSTEM_ADMINISTRATOR from '../content/roadmaps/linux-system-administrator.json';
import NETWORK_ENGINEER from '../content/roadmaps/network-engineer.json';
import SITE_RELIABILITY_ENGINEER from '../content/roadmaps/site-reliability-engineer.json';
import SALESFORCE_DEVELOPER from '../content/roadmaps/salesforce-developer.json';
import SAP_CONSULTANT from '../content/roadmaps/sap-consultant.json';
import ML_ENGINEER from '../content/roadmaps/ml-engineer.json';
import COMPUTER_VISION_ENGINEER from '../content/roadmaps/computer-vision-engineer.json';
import ROLE_3D_ARTIST_ANIMATOR from '../content/roadmaps/3d-artist-animator.json';
import ACADEMIC_COUNSELLOR from '../content/roadmaps/academic-counsellor.json';
import AUDIT_ASSOCIATE from '../content/roadmaps/audit-associate.json';
import BANKING_ASSOCIATE from '../content/roadmaps/banking-associate.json';
import BUSINESS_ANALYST from '../content/roadmaps/business-analyst.json';
import CLINICAL_RESEARCH_ASSOCIATE from '../content/roadmaps/clinical-research-associate.json';
import COMPANY_SECRETARY_ASSISTANT from '../content/roadmaps/company-secretary-assistant.json';
import CONTENT_CREATOR_YOUTUBER from '../content/roadmaps/content-creator-youtuber.json';
import CONTENT_WRITER from '../content/roadmaps/content-writer.json';
import COPYWRITER from '../content/roadmaps/copywriter.json';
import CREDIT_ANALYST from '../content/roadmaps/credit-analyst.json';
import FINANCIAL_ANALYST from '../content/roadmaps/financial-analyst.json';
import GRAPHIC_DESIGNER from '../content/roadmaps/graphic-designer.json';
import GST_TAX_ASSISTANT from '../content/roadmaps/gst-tax-assistant.json';
import HOTEL_FRONT_OFFICE_EXECUTIVE from '../content/roadmaps/hotel-front-office-executive.json';
import HR_EXECUTIVE from '../content/roadmaps/hr-executive.json';
import IMPORT_EXPORT_EXECUTIVE from '../content/roadmaps/import-export-executive.json';
import INSIDE_SALES_EXECUTIVE from '../content/roadmaps/inside-sales-executive.json';
import INSTRUCTIONAL_DESIGNER from '../content/roadmaps/instructional-designer.json';
import INSURANCE_ADVISOR_UNDERWRITER from '../content/roadmaps/insurance-advisor-underwriter.json';
import INVESTMENT_BANKING_ANALYST from '../content/roadmaps/investment-banking-analyst.json';
import JOURNALIST_REPORTER from '../content/roadmaps/journalist-reporter.json';
import LEGAL_ASSOCIATE from '../content/roadmaps/legal-associate.json';
import LOGISTICS_EXECUTIVE from '../content/roadmaps/logistics-executive.json';
import MANAGEMENT_TRAINEE from '../content/roadmaps/management-trainee.json';
import ONLINE_TUTOR from '../content/roadmaps/online-tutor.json';
import OPERATIONS_EXECUTIVE from '../content/roadmaps/operations-executive.json';
import PAYROLL_EXECUTIVE from '../content/roadmaps/payroll-executive.json';
import PERFORMANCE_MARKETING from '../content/roadmaps/performance-marketing.json';
import PHARMA_QA_ASSOCIATE from '../content/roadmaps/pharma-qa-associate.json';
import PROCUREMENT_EXECUTIVE from '../content/roadmaps/procurement-executive.json';
import PRODUCT_DESIGNER from '../content/roadmaps/product-designer.json';
import PRODUCT_MANAGER from '../content/roadmaps/product-manager.json';
import PROJECT_COORDINATOR from '../content/roadmaps/project-coordinator.json';
import RETAIL_STORE_MANAGER from '../content/roadmaps/retail-store-manager.json';
import SALES_EXECUTIVE from '../content/roadmaps/sales-executive.json';
import SCHOOL_TEACHER from '../content/roadmaps/school-teacher.json';
import SEO_SPECIALIST from '../content/roadmaps/seo-specialist.json';
import SOCIAL_MEDIA_MANAGER from '../content/roadmaps/social-media-manager.json';
import SUPPLY_CHAIN_ANALYST from '../content/roadmaps/supply-chain-analyst.json';
import TALENT_ACQUISITION from '../content/roadmaps/talent-acquisition.json';
import TECHNICAL_SUPPORT_EXECUTIVE from '../content/roadmaps/technical-support-executive.json';
import TECHNICAL_WRITER from '../content/roadmaps/technical-writer.json';
import TRANSLATOR from '../content/roadmaps/translator.json';
import TRAVEL_CONSULTANT from '../content/roadmaps/travel-consultant.json';
import UI_UX_DESIGNER from '../content/roadmaps/ui-ux-designer.json';
import VIDEO_EDITOR_MOTION_DESIGNER from '../content/roadmaps/video-editor-motion-designer.json';
import WAREHOUSE_SUPERVISOR from '../content/roadmaps/warehouse-supervisor.json';
import AUTOMOBILE_SERVICE_ENGINEER from '../content/roadmaps/automobile-service-engineer.json';
import BIOMEDICAL_ENGINEER from '../content/roadmaps/biomedical-engineer.json';
import CIVIL_SITE_ENGINEER from '../content/roadmaps/civil-site-engineer.json';
import ELECTRICAL_ENGINEER from '../content/roadmaps/electrical-engineer.json';
import EMBEDDED_ENGINEER from '../content/roadmaps/embedded-engineer.json';
import EV_ENGINEER from '../content/roadmaps/ev-engineer.json';
import HSE_ENGINEER from '../content/roadmaps/hse-engineer.json';
import INSTRUMENTATION_ENGINEER from '../content/roadmaps/instrumentation-engineer.json';
import IOT_ENGINEER from '../content/roadmaps/iot-engineer.json';
import MECHANICAL_DESIGN_ENGINEER from '../content/roadmaps/mechanical-design-engineer.json';
import PLC_SCADA_ENGINEER from '../content/roadmaps/plc-scada-engineer.json';
import PROCESS_ENGINEER from '../content/roadmaps/process-engineer.json';
import PRODUCTION_ENGINEER from '../content/roadmaps/production-engineer.json';
import QUALITY_ENGINEER from '../content/roadmaps/quality-engineer.json';
import QUANTITY_SURVEYOR from '../content/roadmaps/quantity-surveyor.json';
import ROBOTICS_ENGINEER from '../content/roadmaps/robotics-engineer.json';
import STRUCTURAL_DESIGN_ENGINEER from '../content/roadmaps/structural-design-engineer.json';
import TELECOM_ENGINEER from '../content/roadmaps/telecom-engineer.json';
import VLSI_ENGINEER from '../content/roadmaps/vlsi-engineer.json';

export const INDUSTRIES = DATA.industries;
export const ROLES = DATA.roles;
export const DEGREES = DATA.degrees;
export const ROADMAPS = { 'ai-engineer': AI_ENGINEER, 'data-analyst': DATA_ANALYST, 'data-scientist': DATA_SCIENTIST, 'power-bi-developer': POWER_BI_DEVELOPER, 'data-engineer': DATA_ENGINEER, 'prompt-engineer': PROMPT_ENGINEER, 'full-stack-developer': FULL_STACK_DEVELOPER, 'backend-developer': BACKEND_DEVELOPER, 'software-tester': SOFTWARE_TESTER, 'cloud-engineer': CLOUD_ENGINEER, 'cyber-security-analyst': CYBER_SECURITY_ANALYST, 'soc-analyst': SOC_ANALYST, 'digital-marketing-executive': DIGITAL_MARKETING_EXECUTIVE, 'accountant': ACCOUNTANT, 'medical-coder': MEDICAL_CODER, 'bpo-support-executive': BPO_SUPPORT_EXECUTIVE, 'forward-deployed-engineer': FORWARD_DEPLOYED_ENGINEER, 'frontend-developer': FRONTEND_DEVELOPER, 'android-developer': ANDROID_DEVELOPER, 'ios-developer': IOS_DEVELOPER, 'flutter-react-native-developer': FLUTTER_REACT_NATIVE_DEVELOPER, 'dotnet-developer': DOTNET_DEVELOPER, 'php-wordpress-developer': PHP_WORDPRESS_DEVELOPER, 'game-developer': GAME_DEVELOPER, 'mis-executive': MIS_EXECUTIVE, 'data-annotation-ai-trainer': DATA_ANNOTATION_AI_TRAINER, 'devops-engineer': DEVOPS_ENGINEER, 'linux-system-administrator': LINUX_SYSTEM_ADMINISTRATOR, 'network-engineer': NETWORK_ENGINEER, 'site-reliability-engineer': SITE_RELIABILITY_ENGINEER, 'salesforce-developer': SALESFORCE_DEVELOPER, 'sap-consultant': SAP_CONSULTANT, 'ml-engineer': ML_ENGINEER, 'computer-vision-engineer': COMPUTER_VISION_ENGINEER, '3d-artist-animator': ROLE_3D_ARTIST_ANIMATOR, 'academic-counsellor': ACADEMIC_COUNSELLOR, 'audit-associate': AUDIT_ASSOCIATE, 'banking-associate': BANKING_ASSOCIATE, 'business-analyst': BUSINESS_ANALYST, 'clinical-research-associate': CLINICAL_RESEARCH_ASSOCIATE, 'company-secretary-assistant': COMPANY_SECRETARY_ASSISTANT, 'content-creator-youtuber': CONTENT_CREATOR_YOUTUBER, 'content-writer': CONTENT_WRITER, 'copywriter': COPYWRITER, 'credit-analyst': CREDIT_ANALYST, 'financial-analyst': FINANCIAL_ANALYST, 'graphic-designer': GRAPHIC_DESIGNER, 'gst-tax-assistant': GST_TAX_ASSISTANT, 'hotel-front-office-executive': HOTEL_FRONT_OFFICE_EXECUTIVE, 'hr-executive': HR_EXECUTIVE, 'import-export-executive': IMPORT_EXPORT_EXECUTIVE, 'inside-sales-executive': INSIDE_SALES_EXECUTIVE, 'instructional-designer': INSTRUCTIONAL_DESIGNER, 'insurance-advisor-underwriter': INSURANCE_ADVISOR_UNDERWRITER, 'investment-banking-analyst': INVESTMENT_BANKING_ANALYST, 'journalist-reporter': JOURNALIST_REPORTER, 'legal-associate': LEGAL_ASSOCIATE, 'logistics-executive': LOGISTICS_EXECUTIVE, 'management-trainee': MANAGEMENT_TRAINEE, 'online-tutor': ONLINE_TUTOR, 'operations-executive': OPERATIONS_EXECUTIVE, 'payroll-executive': PAYROLL_EXECUTIVE, 'performance-marketing': PERFORMANCE_MARKETING, 'pharma-qa-associate': PHARMA_QA_ASSOCIATE, 'procurement-executive': PROCUREMENT_EXECUTIVE, 'product-designer': PRODUCT_DESIGNER, 'product-manager': PRODUCT_MANAGER, 'project-coordinator': PROJECT_COORDINATOR, 'retail-store-manager': RETAIL_STORE_MANAGER, 'sales-executive': SALES_EXECUTIVE, 'school-teacher': SCHOOL_TEACHER, 'seo-specialist': SEO_SPECIALIST, 'social-media-manager': SOCIAL_MEDIA_MANAGER, 'supply-chain-analyst': SUPPLY_CHAIN_ANALYST, 'talent-acquisition': TALENT_ACQUISITION, 'technical-support-executive': TECHNICAL_SUPPORT_EXECUTIVE, 'technical-writer': TECHNICAL_WRITER, 'translator': TRANSLATOR, 'travel-consultant': TRAVEL_CONSULTANT, 'ui-ux-designer': UI_UX_DESIGNER, 'video-editor-motion-designer': VIDEO_EDITOR_MOTION_DESIGNER, 'warehouse-supervisor': WAREHOUSE_SUPERVISOR, 'automobile-service-engineer': AUTOMOBILE_SERVICE_ENGINEER, 'biomedical-engineer': BIOMEDICAL_ENGINEER, 'civil-site-engineer': CIVIL_SITE_ENGINEER, 'electrical-engineer': ELECTRICAL_ENGINEER, 'embedded-engineer': EMBEDDED_ENGINEER, 'ev-engineer': EV_ENGINEER, 'hse-engineer': HSE_ENGINEER, 'instrumentation-engineer': INSTRUMENTATION_ENGINEER, 'iot-engineer': IOT_ENGINEER, 'mechanical-design-engineer': MECHANICAL_DESIGN_ENGINEER, 'plc-scada-engineer': PLC_SCADA_ENGINEER, 'process-engineer': PROCESS_ENGINEER, 'production-engineer': PRODUCTION_ENGINEER, 'quality-engineer': QUALITY_ENGINEER, 'quantity-surveyor': QUANTITY_SURVEYOR, 'robotics-engineer': ROBOTICS_ENGINEER, 'structural-design-engineer': STRUCTURAL_DESIGN_ENGINEER, 'telecom-engineer': TELECOM_ENGINEER, 'vlsi-engineer': VLSI_ENGINEER };
export const TITLE = 'Learning paths';
export const SUBTITLE = 'Pick a job role. Follow a step-by-step roadmap with free resources and practice questions, and track your progress.';
export const SEARCH_HINT = 'Search a role or skill, e.g. Accountant, Python';
export const roleById = (id) => ROLES.find((r) => r.id === id) || null;
/** The "Trending now" row, in order: a plain list in content/learnPaths.json (trendingNow), easy to change. */
export const TRENDING_NOW = (DATA.trendingNow || []).map(roleById).filter(Boolean);
export const industryById = (id) => INDUSTRIES.find((i) => i.id === id) || null;
export const isReady = (r) => !!(r?.ready && ROADMAPS[r.id]);
export const metaLine = (r) => (isReady(r) ? `${r.meta.steps} steps · ${r.meta.topics} topics · ${r.meta.time}` : 'Roadmap coming soon');

/* ---------- search ---------- */

export const norm = (s) => String(s || '').toLowerCase().replace(/&/g, ' and ').replace(/\./g, '').replace(/[^a-z0-9]+/g, ' ').trim();

function within1(a, b) {
  if (a === b) return true;
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0; let j = 0; let edits = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) { i += 1; j += 1; continue; }
    edits += 1; if (edits > 1) return false;
    if (a.length > b.length) i += 1; else if (b.length > a.length) j += 1; else { i += 1; j += 1; }
  }
  return edits + (a.length - i) + (b.length - j) <= 1;
}

/** One typed word against a list of words: exact 3, start of a word 2, one typo (5+ letters) 1, none 0. */
function wordScore(w, words, joined) {
  if (words.includes(w)) return 3;
  if (words.some((x) => x.startsWith(w))) return 2;
  if (w.length >= 3 && joined.includes(w)) return 2; // "bcom" in "b com"
  if (w.length >= 5 && words.some((x) => x.length >= 4 && within1(w, x))) return 1;
  return 0;
}

const fields = (r) => {
  const ind = industryById(r.industry);
  const name = norm(r.name); const kw = norm([r.line, ...(r.keywords || []), ind?.name || ''].join(' '));
  return { name: name.split(' '), nameJ: name.replace(/ /g, ''), kw: kw.split(' '), kwJ: kw.replace(/ /g, '') };
};

/** Roles matching every typed word (name counts double), closest first; level and industry filters. */
export function searchRoles(q, { level = 'all', industry = 'all' } = {}, list = ROLES) {
  const pool = list.filter((r) => (level === 'all' || r[level]) && (industry === 'all' || r.industry === industry));
  const words = norm(q).split(' ').filter(Boolean);
  if (!words.length) return pool;
  return pool.map((r) => {
    const f = fields(r);
    let score = 0;
    for (const w of words) {
      const s = Math.max(wordScore(w, f.name, f.nameJ) * 2, wordScore(w, f.kw, f.kwJ));
      if (!s) return null;
      score += s;
    }
    return { r, score: score + (r.ready ? 0.5 : 0) };
  }).filter(Boolean).sort((a, b) => b.score - a.score).map((x) => x.r);
}

/* ---------- degree map ---------- */

const matchAlias = (text, items) => {
  const t = norm(text); if (!t) return null;
  const tj = t.replace(/ /g, '');
  return items.find((x) => [x.label, ...(x.aliases || [])].some((a) => { const n = norm(a); return n === t || n.replace(/ /g, '') === tj; }))
    || items.find((x) => (x.aliases || []).some((a) => { const n = norm(a); return n.length > 2 && ` ${t} `.includes(` ${n} `); }))
    || null;
};

/** The degree and branch ids from free text (a Job Profile's degree and field), or nulls. */
export function degreeFrom(degreeText, branchText) {
  const deg = matchAlias(degreeText, DEGREES) || (branchText ? DEGREES.find((d) => matchAlias(branchText, d.branches) && d.id !== 'any') : null);
  if (!deg) return { degree: null, branch: null };
  const br = matchAlias(branchText, deg.branches) || (deg.branches.length === 1 ? deg.branches[0] : null);
  return { degree: deg.id, branch: br?.id || null };
}

/** { core, switch, tech, degree, branch } for a degree and branch id. */
export function jobsFor(degreeId, branchId) {
  const deg = DEGREES.find((d) => d.id === degreeId); if (!deg) return null;
  const br = deg.branches.find((b) => b.id === branchId); if (!br) return null;
  return { degree: deg, branch: br, tech: br.tech ?? deg.tech, core: br.core.map(roleById).filter(Boolean), switch: br.switch.map(roleById).filter(Boolean) };
}

/** The latest education entry in a Job Profile (degree, field). */
export function profileEducation(profile) {
  const edu = (profile?.edu || []).filter((e) => (e.degree || '').trim() && !/^class\s*1[02]/i.test(e.degree));
  return edu[0] || null;
}

/** The role the person wants: the target role they set, else their Job Profile headline's role ("Data Analyst ·
 * SQL, Excel" -> "Data Analyst"). */
export function wantedRole(profile, targetRole = '') {
  const t = String(targetRole || '').trim();
  if (t) return t;
  const head = String(profile?.personal?.headline || '').split(/[·|]/)[0].trim();
  return head;
}

/** Up to 3 roles to suggest. PR D1: suggestions match the person's role: with a role they want (wantedRole) that
 * matches roles here, only those roles (best match first); without one, or when nothing matches it, the Job Profile
 * degree's core and switch roles. { roles, roleLabel (the role it is based on), degreeLabel, degree, branch }. */
export function recommend(profile, targetRole = '') {
  const e = profileEducation(profile);
  const { degree, branch } = e ? degreeFrom(e.degree, e.field) : { degree: null, branch: null };
  const jobs = degree && branch ? jobsFor(degree, branch) : null;
  const want = wantedRole(profile, targetRole);
  const matched = want ? searchRoles(want).slice(0, 3) : [];
  const degreeLabel = e ? [e.degree, e.field].filter(Boolean).join(' ') : '';
  if (matched.length) return { roles: matched, roleLabel: want, degreeLabel: '', degree, branch };
  const out = [];
  (jobs ? [...jobs.core, ...jobs.switch] : []).forEach((r) => { if (r && !out.includes(r)) out.push(r); });
  return { roles: out.slice(0, 3), roleLabel: '', degreeLabel, degree, branch };
}

/* ---------- roadmap progress ---------- */

/** The topics of a step that count, for a cloud choice (step 7 counts only the chosen cloud; AWS until one is picked). */
export function stepTopics(step, cloud = '') {
  if (step.clouds) return (step.clouds[cloud] || step.clouds.aws).topics;
  return step.groups.flatMap((g) => g.topics);
}

const projectDone = (p, links) => !!(links?.[p.id]?.github && links?.[p.id]?.demo);

/** A step's state with the person's progress: { total, done, pct, known, quick }. */
export function stepState(road, step, prog) {
  const level = road.levels.find((l) => l.id === (prog.level || 'fresher')) || road.levels[0];
  const auto = (level.known || []).includes(step.id) && !(prog.unknown || []).includes(step.id);
  const known = auto || (prog.known || []).includes(step.id);
  const topics = stepTopics(step, prog.cloud);
  const total = topics.length;
  const ticked = step.projects
    ? step.projects.filter((p) => projectDone(p, prog.projects)).length
    : topics.filter((t) => (prog.done || []).includes(t.id)).length;
  const done = known ? total : ticked;
  return { total, done, pct: total ? Math.round((100 * done) / total) : 0, known, auto, quick: (level.quick || []).includes(step.id) };
}

/** The whole roadmap: { total, done, pct, stepsDone, next, badge }. */
export function roadState(road, prog) {
  let total = 0; let done = 0; let stepsDone = 0; let next = null;
  road.steps.forEach((s) => {
    const st = stepState(road, s, prog);
    total += st.total; done += st.done; if (st.done === st.total) stepsDone += 1;
    if (!next && st.done < st.total) {
      const t = s.projects ? s.projects.find((p) => !projectDone(p, prog.projects)) : stepTopics(s, prog.cloud).find((x) => !(prog.done || []).includes(x.id));
      if (t) next = { topic: t.title, step: s.title, stepId: s.id };
    }
  });
  const pct = total ? Math.round((100 * done) / total) : 0;
  return { total, done, pct, stepsDone, next, badge: badgeFor(pct) };
}

/** "Continue learning": the 2.0 roadmaps this person has started, once at least one topic is ticked. Progress on
 *  roles without a roadmap (and the 1.0 paths) is kept, not shown; it comes back when the role gets its roadmap. */
export function continueLearning(progress) {
  return (progress || []).filter((p) => ROADMAPS[p.slug]).map((p) => {
    const st = roadState(ROADMAPS[p.slug], p);
    return { key: p.slug, to: `/me/learn/${p.slug}`, title: roleById(p.slug)?.name || ROADMAPS[p.slug].title, pct: st.pct, done: st.done, next: st.next?.topic };
  }).filter((s) => s.done > 0);
}

export const BADGES = [[100, 'Path complete'], [75, 'Almost job-ready'], [50, 'Halfway there'], [25, 'Getting started']];
export const badgeFor = (pct) => (BADGES.find(([n]) => pct >= n) || [])[1] || '';
