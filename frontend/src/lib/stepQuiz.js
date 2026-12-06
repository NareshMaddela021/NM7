// Learning paths 2.0: the practice quiz and hands-on tasks for each roadmap step (content/quizzes/<roadmap>.json:
// { passPct, steps: { s1: { questions: [{ id, level, q, code, options[4], answer, why }], tasks: [text] } } }).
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

export const QUIZZES = { 'ai-engineer': AI_ENGINEER, 'data-analyst': DATA_ANALYST, 'data-scientist': DATA_SCIENTIST, 'power-bi-developer': POWER_BI_DEVELOPER, 'data-engineer': DATA_ENGINEER, 'prompt-engineer': PROMPT_ENGINEER, 'full-stack-developer': FULL_STACK_DEVELOPER, 'backend-developer': BACKEND_DEVELOPER, 'software-tester': SOFTWARE_TESTER, 'cloud-engineer': CLOUD_ENGINEER, 'cyber-security-analyst': CYBER_SECURITY_ANALYST, 'soc-analyst': SOC_ANALYST, 'digital-marketing-executive': DIGITAL_MARKETING_EXECUTIVE, 'accountant': ACCOUNTANT, 'medical-coder': MEDICAL_CODER, 'bpo-support-executive': BPO_SUPPORT_EXECUTIVE, 'forward-deployed-engineer': FORWARD_DEPLOYED_ENGINEER, 'frontend-developer': FRONTEND_DEVELOPER, 'android-developer': ANDROID_DEVELOPER, 'ios-developer': IOS_DEVELOPER, 'flutter-react-native-developer': FLUTTER_REACT_NATIVE_DEVELOPER, 'dotnet-developer': DOTNET_DEVELOPER, 'php-wordpress-developer': PHP_WORDPRESS_DEVELOPER, 'game-developer': GAME_DEVELOPER, 'mis-executive': MIS_EXECUTIVE, 'data-annotation-ai-trainer': DATA_ANNOTATION_AI_TRAINER, 'devops-engineer': DEVOPS_ENGINEER, 'linux-system-administrator': LINUX_SYSTEM_ADMINISTRATOR, 'network-engineer': NETWORK_ENGINEER, 'site-reliability-engineer': SITE_RELIABILITY_ENGINEER, 'salesforce-developer': SALESFORCE_DEVELOPER, 'sap-consultant': SAP_CONSULTANT, 'ml-engineer': ML_ENGINEER, 'computer-vision-engineer': COMPUTER_VISION_ENGINEER };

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
