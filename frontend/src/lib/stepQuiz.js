// Learning paths 2.0: the practice quiz and hands-on tasks for each roadmap step (content/quizzes/<roadmap>.json:
// { passPct, steps: { s1: { questions: [{ id, level, q, code, options[4], answer, why }], tasks: [{ text, proof }] } } };
// proof is github | file | link | text, see lib/taskProof.js).
// Pass mark 70%: 7 of 10, or 4 of 5 for the projects step. Options are shuffled on every attempt.
import AI_ENGINEER from '../content/quizzes/ai-engineer.json';
import DATA_ANALYST from '../content/quizzes/data-analyst.json';
import DATA_SCIENTIST from '../content/quizzes/data-scientist.json';
import POWER_BI_DEVELOPER from '../content/quizzes/power-bi-developer.json';
import DATA_ENGINEER from '../content/quizzes/data-engineer.json';
import PROMPT_ENGINEER from '../content/quizzes/prompt-engineer.json';
import FULL_STACK_DEVELOPER from '../content/quizzes/full-stack-developer.json';
import BACKEND_DEVELOPER from '../content/quizzes/backend-developer.json';
import SOFTWARE_TESTER from '../content/quizzes/software-tester.json';
import CLOUD_ENGINEER from '../content/quizzes/cloud-engineer.json';
import CYBER_SECURITY_ANALYST from '../content/quizzes/cyber-security-analyst.json';
import SOC_ANALYST from '../content/quizzes/soc-analyst.json';
import DIGITAL_MARKETING_EXECUTIVE from '../content/quizzes/digital-marketing-executive.json';
import ACCOUNTANT from '../content/quizzes/accountant.json';
import MEDICAL_CODER from '../content/quizzes/medical-coder.json';
import BPO_SUPPORT_EXECUTIVE from '../content/quizzes/bpo-support-executive.json';
import FORWARD_DEPLOYED_ENGINEER from '../content/quizzes/forward-deployed-engineer.json';
import FRONTEND_DEVELOPER from '../content/quizzes/frontend-developer.json';
import ANDROID_DEVELOPER from '../content/quizzes/android-developer.json';
import IOS_DEVELOPER from '../content/quizzes/ios-developer.json';
import FLUTTER_REACT_NATIVE_DEVELOPER from '../content/quizzes/flutter-react-native-developer.json';
import DOTNET_DEVELOPER from '../content/quizzes/dotnet-developer.json';
import PHP_WORDPRESS_DEVELOPER from '../content/quizzes/php-wordpress-developer.json';
import GAME_DEVELOPER from '../content/quizzes/game-developer.json';
import MIS_EXECUTIVE from '../content/quizzes/mis-executive.json';
import DATA_ANNOTATION_AI_TRAINER from '../content/quizzes/data-annotation-ai-trainer.json';
import DEVOPS_ENGINEER from '../content/quizzes/devops-engineer.json';
import LINUX_SYSTEM_ADMINISTRATOR from '../content/quizzes/linux-system-administrator.json';
import NETWORK_ENGINEER from '../content/quizzes/network-engineer.json';
import SITE_RELIABILITY_ENGINEER from '../content/quizzes/site-reliability-engineer.json';
import SALESFORCE_DEVELOPER from '../content/quizzes/salesforce-developer.json';
import SAP_CONSULTANT from '../content/quizzes/sap-consultant.json';
import ML_ENGINEER from '../content/quizzes/ml-engineer.json';
import COMPUTER_VISION_ENGINEER from '../content/quizzes/computer-vision-engineer.json';
import ROLE_3D_ARTIST_ANIMATOR from '../content/quizzes/3d-artist-animator.json';
import ACADEMIC_COUNSELLOR from '../content/quizzes/academic-counsellor.json';
import AUDIT_ASSOCIATE from '../content/quizzes/audit-associate.json';
import BANKING_ASSOCIATE from '../content/quizzes/banking-associate.json';
import BUSINESS_ANALYST from '../content/quizzes/business-analyst.json';
import CLINICAL_RESEARCH_ASSOCIATE from '../content/quizzes/clinical-research-associate.json';
import COMPANY_SECRETARY_ASSISTANT from '../content/quizzes/company-secretary-assistant.json';
import CONTENT_CREATOR_YOUTUBER from '../content/quizzes/content-creator-youtuber.json';
import CONTENT_WRITER from '../content/quizzes/content-writer.json';
import COPYWRITER from '../content/quizzes/copywriter.json';
import CREDIT_ANALYST from '../content/quizzes/credit-analyst.json';
import FINANCIAL_ANALYST from '../content/quizzes/financial-analyst.json';
import GRAPHIC_DESIGNER from '../content/quizzes/graphic-designer.json';
import GST_TAX_ASSISTANT from '../content/quizzes/gst-tax-assistant.json';
import HOTEL_FRONT_OFFICE_EXECUTIVE from '../content/quizzes/hotel-front-office-executive.json';
import HR_EXECUTIVE from '../content/quizzes/hr-executive.json';
import IMPORT_EXPORT_EXECUTIVE from '../content/quizzes/import-export-executive.json';
import INSIDE_SALES_EXECUTIVE from '../content/quizzes/inside-sales-executive.json';
import INSTRUCTIONAL_DESIGNER from '../content/quizzes/instructional-designer.json';
import INSURANCE_ADVISOR_UNDERWRITER from '../content/quizzes/insurance-advisor-underwriter.json';
import INVESTMENT_BANKING_ANALYST from '../content/quizzes/investment-banking-analyst.json';
import JOURNALIST_REPORTER from '../content/quizzes/journalist-reporter.json';
import LEGAL_ASSOCIATE from '../content/quizzes/legal-associate.json';
import LOGISTICS_EXECUTIVE from '../content/quizzes/logistics-executive.json';
import MANAGEMENT_TRAINEE from '../content/quizzes/management-trainee.json';
import ONLINE_TUTOR from '../content/quizzes/online-tutor.json';
import OPERATIONS_EXECUTIVE from '../content/quizzes/operations-executive.json';
import PAYROLL_EXECUTIVE from '../content/quizzes/payroll-executive.json';
import PERFORMANCE_MARKETING from '../content/quizzes/performance-marketing.json';
import PHARMA_QA_ASSOCIATE from '../content/quizzes/pharma-qa-associate.json';
import PROCUREMENT_EXECUTIVE from '../content/quizzes/procurement-executive.json';
import PRODUCT_DESIGNER from '../content/quizzes/product-designer.json';
import PRODUCT_MANAGER from '../content/quizzes/product-manager.json';
import PROJECT_COORDINATOR from '../content/quizzes/project-coordinator.json';
import RETAIL_STORE_MANAGER from '../content/quizzes/retail-store-manager.json';
import SALES_EXECUTIVE from '../content/quizzes/sales-executive.json';
import SCHOOL_TEACHER from '../content/quizzes/school-teacher.json';
import SEO_SPECIALIST from '../content/quizzes/seo-specialist.json';
import SOCIAL_MEDIA_MANAGER from '../content/quizzes/social-media-manager.json';
import SUPPLY_CHAIN_ANALYST from '../content/quizzes/supply-chain-analyst.json';
import TALENT_ACQUISITION from '../content/quizzes/talent-acquisition.json';
import TECHNICAL_SUPPORT_EXECUTIVE from '../content/quizzes/technical-support-executive.json';
import TECHNICAL_WRITER from '../content/quizzes/technical-writer.json';
import TRANSLATOR from '../content/quizzes/translator.json';
import TRAVEL_CONSULTANT from '../content/quizzes/travel-consultant.json';
import UI_UX_DESIGNER from '../content/quizzes/ui-ux-designer.json';
import VIDEO_EDITOR_MOTION_DESIGNER from '../content/quizzes/video-editor-motion-designer.json';
import WAREHOUSE_SUPERVISOR from '../content/quizzes/warehouse-supervisor.json';
import AUTOMOBILE_SERVICE_ENGINEER from '../content/quizzes/automobile-service-engineer.json';
import BIOMEDICAL_ENGINEER from '../content/quizzes/biomedical-engineer.json';
import CIVIL_SITE_ENGINEER from '../content/quizzes/civil-site-engineer.json';
import ELECTRICAL_ENGINEER from '../content/quizzes/electrical-engineer.json';
import EMBEDDED_ENGINEER from '../content/quizzes/embedded-engineer.json';
import EV_ENGINEER from '../content/quizzes/ev-engineer.json';
import HSE_ENGINEER from '../content/quizzes/hse-engineer.json';
import INSTRUMENTATION_ENGINEER from '../content/quizzes/instrumentation-engineer.json';
import IOT_ENGINEER from '../content/quizzes/iot-engineer.json';
import MECHANICAL_DESIGN_ENGINEER from '../content/quizzes/mechanical-design-engineer.json';
import PLC_SCADA_ENGINEER from '../content/quizzes/plc-scada-engineer.json';
import PROCESS_ENGINEER from '../content/quizzes/process-engineer.json';
import PRODUCTION_ENGINEER from '../content/quizzes/production-engineer.json';
import QUALITY_ENGINEER from '../content/quizzes/quality-engineer.json';
import QUANTITY_SURVEYOR from '../content/quizzes/quantity-surveyor.json';
import ROBOTICS_ENGINEER from '../content/quizzes/robotics-engineer.json';
import STRUCTURAL_DESIGN_ENGINEER from '../content/quizzes/structural-design-engineer.json';
import TELECOM_ENGINEER from '../content/quizzes/telecom-engineer.json';
import VLSI_ENGINEER from '../content/quizzes/vlsi-engineer.json';

export const QUIZZES = { 'ai-engineer': AI_ENGINEER, 'data-analyst': DATA_ANALYST, 'data-scientist': DATA_SCIENTIST, 'power-bi-developer': POWER_BI_DEVELOPER, 'data-engineer': DATA_ENGINEER, 'prompt-engineer': PROMPT_ENGINEER, 'full-stack-developer': FULL_STACK_DEVELOPER, 'backend-developer': BACKEND_DEVELOPER, 'software-tester': SOFTWARE_TESTER, 'cloud-engineer': CLOUD_ENGINEER, 'cyber-security-analyst': CYBER_SECURITY_ANALYST, 'soc-analyst': SOC_ANALYST, 'digital-marketing-executive': DIGITAL_MARKETING_EXECUTIVE, 'accountant': ACCOUNTANT, 'medical-coder': MEDICAL_CODER, 'bpo-support-executive': BPO_SUPPORT_EXECUTIVE, 'forward-deployed-engineer': FORWARD_DEPLOYED_ENGINEER, 'frontend-developer': FRONTEND_DEVELOPER, 'android-developer': ANDROID_DEVELOPER, 'ios-developer': IOS_DEVELOPER, 'flutter-react-native-developer': FLUTTER_REACT_NATIVE_DEVELOPER, 'dotnet-developer': DOTNET_DEVELOPER, 'php-wordpress-developer': PHP_WORDPRESS_DEVELOPER, 'game-developer': GAME_DEVELOPER, 'mis-executive': MIS_EXECUTIVE, 'data-annotation-ai-trainer': DATA_ANNOTATION_AI_TRAINER, 'devops-engineer': DEVOPS_ENGINEER, 'linux-system-administrator': LINUX_SYSTEM_ADMINISTRATOR, 'network-engineer': NETWORK_ENGINEER, 'site-reliability-engineer': SITE_RELIABILITY_ENGINEER, 'salesforce-developer': SALESFORCE_DEVELOPER, 'sap-consultant': SAP_CONSULTANT, 'ml-engineer': ML_ENGINEER, 'computer-vision-engineer': COMPUTER_VISION_ENGINEER, '3d-artist-animator': ROLE_3D_ARTIST_ANIMATOR, 'academic-counsellor': ACADEMIC_COUNSELLOR, 'audit-associate': AUDIT_ASSOCIATE, 'banking-associate': BANKING_ASSOCIATE, 'business-analyst': BUSINESS_ANALYST, 'clinical-research-associate': CLINICAL_RESEARCH_ASSOCIATE, 'company-secretary-assistant': COMPANY_SECRETARY_ASSISTANT, 'content-creator-youtuber': CONTENT_CREATOR_YOUTUBER, 'content-writer': CONTENT_WRITER, 'copywriter': COPYWRITER, 'credit-analyst': CREDIT_ANALYST, 'financial-analyst': FINANCIAL_ANALYST, 'graphic-designer': GRAPHIC_DESIGNER, 'gst-tax-assistant': GST_TAX_ASSISTANT, 'hotel-front-office-executive': HOTEL_FRONT_OFFICE_EXECUTIVE, 'hr-executive': HR_EXECUTIVE, 'import-export-executive': IMPORT_EXPORT_EXECUTIVE, 'inside-sales-executive': INSIDE_SALES_EXECUTIVE, 'instructional-designer': INSTRUCTIONAL_DESIGNER, 'insurance-advisor-underwriter': INSURANCE_ADVISOR_UNDERWRITER, 'investment-banking-analyst': INVESTMENT_BANKING_ANALYST, 'journalist-reporter': JOURNALIST_REPORTER, 'legal-associate': LEGAL_ASSOCIATE, 'logistics-executive': LOGISTICS_EXECUTIVE, 'management-trainee': MANAGEMENT_TRAINEE, 'online-tutor': ONLINE_TUTOR, 'operations-executive': OPERATIONS_EXECUTIVE, 'payroll-executive': PAYROLL_EXECUTIVE, 'performance-marketing': PERFORMANCE_MARKETING, 'pharma-qa-associate': PHARMA_QA_ASSOCIATE, 'procurement-executive': PROCUREMENT_EXECUTIVE, 'product-designer': PRODUCT_DESIGNER, 'product-manager': PRODUCT_MANAGER, 'project-coordinator': PROJECT_COORDINATOR, 'retail-store-manager': RETAIL_STORE_MANAGER, 'sales-executive': SALES_EXECUTIVE, 'school-teacher': SCHOOL_TEACHER, 'seo-specialist': SEO_SPECIALIST, 'social-media-manager': SOCIAL_MEDIA_MANAGER, 'supply-chain-analyst': SUPPLY_CHAIN_ANALYST, 'talent-acquisition': TALENT_ACQUISITION, 'technical-support-executive': TECHNICAL_SUPPORT_EXECUTIVE, 'technical-writer': TECHNICAL_WRITER, 'translator': TRANSLATOR, 'travel-consultant': TRAVEL_CONSULTANT, 'ui-ux-designer': UI_UX_DESIGNER, 'video-editor-motion-designer': VIDEO_EDITOR_MOTION_DESIGNER, 'warehouse-supervisor': WAREHOUSE_SUPERVISOR, 'automobile-service-engineer': AUTOMOBILE_SERVICE_ENGINEER, 'biomedical-engineer': BIOMEDICAL_ENGINEER, 'civil-site-engineer': CIVIL_SITE_ENGINEER, 'electrical-engineer': ELECTRICAL_ENGINEER, 'embedded-engineer': EMBEDDED_ENGINEER, 'ev-engineer': EV_ENGINEER, 'hse-engineer': HSE_ENGINEER, 'instrumentation-engineer': INSTRUMENTATION_ENGINEER, 'iot-engineer': IOT_ENGINEER, 'mechanical-design-engineer': MECHANICAL_DESIGN_ENGINEER, 'plc-scada-engineer': PLC_SCADA_ENGINEER, 'process-engineer': PROCESS_ENGINEER, 'production-engineer': PRODUCTION_ENGINEER, 'quality-engineer': QUALITY_ENGINEER, 'quantity-surveyor': QUANTITY_SURVEYOR, 'robotics-engineer': ROBOTICS_ENGINEER, 'structural-design-engineer': STRUCTURAL_DESIGN_ENGINEER, 'telecom-engineer': TELECOM_ENGINEER, 'vlsi-engineer': VLSI_ENGINEER };

export const quizFor = (slug, stepId) => QUIZZES[slug]?.steps?.[stepId] || null;
export const passMark = (n, pct = 70) => Math.ceil((pct * n) / 100 - 1e-9);
export const taskId = (stepId, i) => `${stepId}-task-${i + 1}`;

/** A new attempt: every question with its options in a random order (`answer` is the index in that order). */
export function newAttempt(questions, rand = Math.random) {
  return questions.map((q) => {
    const order = q.options.map((_, i) => i);
    for (let i = order.length - 1; i > 0; i -= 1) { const j = Math.floor(rand() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    return { ...q, options: order.map((i) => q.options[i]), answer: order.indexOf(q.answer) };
  });
}

/** What the step shows: { best: { pct, score, total, passed } | null, passed }. */
export function quizState(prog, stepId) {
  const best = prog?.quiz?.[stepId] || null;
  return { best, passed: !!best?.passed };
}
