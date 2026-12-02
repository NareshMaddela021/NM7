// The 10-minute check's strings (src/i18n/quick.json, English, Telugu and Hindi): their own file, loaded with the
// pages that show them, so the main bundle and the Easy dashboard's Telugu / Hindi strings stay within budget.
import QUICK from '../../i18n/quick.json';
import { translate, useLang } from '../../lib/i18n';

export const quickT = (lang) => (key, vars) => translate(lang, key, vars, QUICK);

/** (key, vars) => the string in the site's language (English when missing). */
export function useQuickT() {
  const [, lang] = useLang();
  return quickT(lang);
}
