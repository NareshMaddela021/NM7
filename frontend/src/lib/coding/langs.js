// The four practice languages. Each problem has a typed signature (params [{ name, type }], returns) so the starter
// code and the test driver are made for every language from the same data, and the same JSON tests check them all.
// Types: int, long, double, string, bool, bigint (answers past 64 bits: Python int, JavaScript BigInt, Java / C++
// the digits as a String / string), and lists of them written with [] (long[], string[] ...). Lists can hold lists
// (long[][], string[][], bool[][]: grids, edge lists), and a ? after the item type means an item may be null
// (long?[]: a tree in level order, e.g. [1, null, 2]). Python gets None for null, JavaScript null.
// Python and JavaScript run in this browser; Java and C++ run on Nm7's code runner when it is on (runner.js).
import { parse } from './rawjson';

export const LANGS = [
  { id: 'python', label: 'Python', file: 'solution.py', browser: true },
  { id: 'javascript', label: 'JavaScript', file: 'solution.js', browser: true },
  { id: 'java', label: 'Java', file: 'Solution.java', browser: false },
  { id: 'cpp', label: 'C++', file: 'solution.cpp', browser: false },
];
export const LANG_IDS = LANGS.map((l) => l.id);
/** C is offered for Programming basics only (whole programs on the code runner), so Coding practice keeps four. */
export const C_LANG = { id: 'c', label: 'C', file: 'main.c', browser: false };
/** Programming basics: the languages in the picker, in this order (each problem has all five). */
export const BASICS_LANGS = [LANGS[0], C_LANG, LANGS[3], LANGS[2], LANGS[1]];
const ALL = [...LANGS, C_LANG];
/** The editor tab's file name for a whole program (Programming basics): Java's class is Main. */
export const BASICS_FILES = { python: 'main.py', c: 'main.c', cpp: 'main.cpp', java: 'Main.java', javascript: 'main.js' };
export const langById = (id) => ALL.find((l) => l.id === id) || LANGS[0];

/** The languages that run today (in this browser). Java, C++ and C need the code runner, which is not set up yet, so
 *  every coding picker shows them as "Java (coming soon)" and cannot pick them. */
export const RUNS_NOW = ['python', 'javascript'];
export const runsNow = (id) => RUNS_NOW.includes(id);
/** A picker's options from a language list: [{ id, label, disabled }] with the ones that do not run yet disabled. */
export const pickerOptions = (list) => list.map((l) => (runsNow(l.id) ? { id: l.id, label: l.label } : { id: l.id, label: `${l.label} (coming soon)`, disabled: true }));
/** The language to use from a wanted one: itself when it runs and is offered, else the first offered one that runs. */
export const runnableLang = (want, ids) => (runsNow(want) && ids.includes(want) ? want : ids.find(runsNow) || ids[0]);

/** even_or_odd -> evenOrOdd, div_3_and_7 -> div3And7 (the JavaScript, Java and C++ name). */
export const camel = (fn) => String(fn).replace(/_+([a-z0-9])/gi, (_, c) => c.toUpperCase());

/** A problem's parameters and answer type (older problems without them: every parameter a whole number). */
export function signature(p) {
  if (p.kind === 'stdio') return { params: [{ name: 'input', type: 'string' }], returns: 'string' }; // a whole program
  const params = p.params?.length ? p.params : String(p.sig || '').split(',').map((s) => s.trim()).filter(Boolean).map((name) => ({ name, type: 'long' }));
  return { params, returns: p.returns || 'long' };
}

/** The name the code must use in a language. */
export const fnName = (p, lang) => (lang === 'python' ? p.fn : camel(p.fn || ''));

/** The languages a problem can be written in: all four for the function problems, those with a starter and a
 *  solution for a whole-program (Programming basics) problem. */
export const langsOf = (p) => (p?.kind === 'stdio' ? BASICS_LANGS.filter((l) => p.langs?.[l.id]) : LANGS);

/** The item type of a list type (long[][] -> long[], long?[] -> long?). */
const base = (t) => String(t).replace(/\[\]$/, '');
const isList = (t) => String(t).endsWith('[]');
/** An item that may be null (long?). */
const nullable = (t) => String(t).endsWith('?');
/** The plain type without ? (long? -> long). */
const plain = (t) => String(t).replace(/\?$/, '');

const JS = { int: 'number', long: 'number', double: 'number', string: 'string', bool: 'boolean', bigint: 'bigint' };
const JAVA = { int: 'int', long: 'long', double: 'double', string: 'String', bool: 'boolean', bigint: 'String' };
const JAVA_BOXED = { int: 'Integer', long: 'Long', double: 'Double', string: 'String', bool: 'Boolean', bigint: 'String' };
const CPP = { int: 'int', long: 'long long', double: 'double', string: 'string', bool: 'bool', bigint: 'string' };

export function jsType(t) {
  if (isList(t)) { const item = jsType(base(t)); return `${item.includes('|') ? `(${item})` : item}[]`; }
  return nullable(t) ? `${JS[plain(t)] || 'any'}|null` : JS[t] || 'any';
}
export function javaType(t) {
  if (isList(t)) return `${javaType(base(t))}[]`;
  return nullable(t) ? JAVA_BOXED[plain(t)] || 'Object' : JAVA[t] || 'Object';
}
export function cppType(t) {
  if (isList(t)) return `vector<${cppType(base(t))}>`;
  return nullable(t) ? `optional<${CPP[plain(t)] || 'long long'}>` : CPP[t] || 'long long';
}

/** The empty function a person starts from, in one language. */
export function starterFor(p, lang) {
  if (p.kind === 'stdio') return String(p.langs?.[lang]?.starter ?? ''); // Programming basics: the problem's own starter
  const { params, returns } = signature(p);
  const name = fnName(p, lang);
  if (lang === 'javascript') {
    const doc = [...params.map((x) => ` * @param {${jsType(x.type)}} ${x.name}`), ` * @return {${jsType(returns)}}`];
    const big = /long|bigint/.test(returns) || params.some((x) => /long|bigint/.test(x.type));
    return `/**\n${doc.join('\n')}\n */\nfunction ${name}(${params.map((x) => x.name).join(', ')}) {\n  \n}\n${big ? '\n// Numbers bigger than 2^53 arrive as BigInt; return a BigInt for answers that big.\n' : ''}`;
  }
  if (lang === 'java') {
    return `class Solution {\n    public ${javaType(returns)} ${name}(${params.map((x) => `${javaType(x.type)} ${x.name}`).join(', ')}) {\n        \n    }\n}\n`;
  }
  if (lang === 'cpp') {
    return `#include <bits/stdc++.h>\nusing namespace std;\n\nclass Solution {\npublic:\n    ${cppType(returns)} ${name}(${params.map((x) => `${cppType(x.type)} ${x.name}`).join(', ')}) {\n        \n    }\n};\n`;
  }
  return `def ${p.fn}(${params.map((x) => x.name).join(', ')}):\n    pass\n`;
}

/* ---------- Java and C++ drivers (the code runner runs one program: the person's class, then the cases) ---------- */

const WHOLE = /^-?\d+$/;

/** Is a typed-in value right for the parameter type? '' when it is, else what is wrong (Java / C++ only). */
export function checkArg(type, text) {
  let n;
  try { n = parse(text); } catch { return 'is not a valid value'; }
  const ok = (t, x) => {
    if (isList(t)) return x.t === 'arr' && x.v.every((y) => ok(base(t), y));
    if (nullable(t)) return x.t === 'null' || ok(plain(t), x);
    if (t === 'int' || t === 'long') return x.t === 'num' && WHOLE.test(x.v);
    if (t === 'double') return x.t === 'num';
    if (t === 'bool') return x.t === 'bool';
    return x.t === 'str';
  };
  if (ok(type, n)) return '';
  const want = { int: 'a whole number', long: 'a whole number', double: 'a number', bool: 'true or false', string: 'text in "quotes"', bigint: 'text in "quotes"' };
  if (isList(base(type))) return 'should be a list of lists like [[1, 2], [3, 4]]';
  if (isList(type)) return nullable(base(type)) ? 'should be a list like [1, null, 2]' : 'should be a list like [1, 2]';
  return `should be ${want[plain(type)] || 'a value'}`;
}

function javaLit(type, n) {
  if (n.t === 'null') return 'null';
  if (isList(type)) return `new ${javaType(base(type))}[]{${n.v.map((x) => javaLit(base(type), x)).join(', ')}}`;
  type = plain(type);
  if (n.t === 'num') return type === 'long' ? `${n.v}L` : type === 'double' && WHOLE.test(n.v) ? `${n.v}.0` : n.v;
  if (n.t === 'str') return JSON.stringify(n.v);
  return String(n.v);
}

function cppLit(type, n) {
  if (n.t === 'null') return isList(type) ? `${cppType(type)}{}` : 'nullopt';
  if (isList(type)) return `${cppType(type)}{${n.v.map((x) => cppLit(base(type), x)).join(', ')}}`;
  type = plain(type);
  if (n.t === 'num') return type === 'long' ? `${n.v}LL` : type === 'double' && WHOLE.test(n.v) ? `${n.v}.0` : n.v;
  if (n.t === 'str') return `string(${JSON.stringify(n.v)})`;
  return String(n.v);
}

export const MARK = '@@NM7';

const JAVA_SHOW = `
class NM7Show {
    static String q(String x) {
        if (x == null) return "null";
        StringBuilder b = new StringBuilder("\\"");
        for (char c : x.toCharArray()) {
            if (c == '"' || c == '\\\\') b.append('\\\\').append(c);
            else if (c == '\\n') b.append("\\\\n");
            else if (c < 0x20) b.append(String.format("\\\\u%04x", (int) c));
            else b.append(c);
        }
        return b.append('"').toString();
    }
    static String s(long x) { return Long.toString(x); }
    static String s(int x) { return Integer.toString(x); }
    static String s(double x) { return Double.isFinite(x) ? Double.toString(x) : "null"; }
    static String s(boolean x) { return x ? "true" : "false"; }
    static String s(String x) { return q(x); }
    static String s(long[] a) { if (a == null) return "null"; StringBuilder b = new StringBuilder("["); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(","); b.append(s(a[i])); } return b.append("]").toString(); }
    static String s(int[] a) { if (a == null) return "null"; StringBuilder b = new StringBuilder("["); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(","); b.append(s(a[i])); } return b.append("]").toString(); }
    static String s(double[] a) { if (a == null) return "null"; StringBuilder b = new StringBuilder("["); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(","); b.append(s(a[i])); } return b.append("]").toString(); }
    static String s(boolean[] a) { if (a == null) return "null"; StringBuilder b = new StringBuilder("["); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(","); b.append(s(a[i])); } return b.append("]").toString(); }
    static String s(String[] a) { if (a == null) return "null"; StringBuilder b = new StringBuilder("["); for (int i = 0; i < a.length; i++) { if (i > 0) b.append(","); b.append(s(a[i])); } return b.append("]").toString(); }
    static String s(Object x) {
        if (x == null) return "null";
        if (x instanceof String) return q((String) x);
        if (x.getClass().isArray()) {
            StringBuilder b = new StringBuilder("[");
            for (int i = 0; i < java.lang.reflect.Array.getLength(x); i++) { if (i > 0) b.append(","); b.append(s(java.lang.reflect.Array.get(x, i))); }
            return b.append("]").toString();
        }
        if (x instanceof Double) return s(((Double) x).doubleValue());
        return String.valueOf(x);
    }
    static String err(Throwable e) {
        String at = "";
        for (StackTraceElement el : e.getStackTrace()) if ("Solution".equals(el.getClassName())) { at = "Line " + el.getLineNumber() + ": "; break; }
        return at + e;
    }
}
`;

const CPP_SHOW = `
namespace nm7show {
    std::string q(const std::string& x) {
        std::string b = "\\"";
        for (unsigned char c : x) {
            if (c == '"' || c == '\\\\') { b += '\\\\'; b += (char) c; }
            else if (c == '\\n') b += "\\\\n";
            else if (c < 0x20) { char t[8]; snprintf(t, sizeof t, "\\\\u%04x", c); b += t; }
            else b += (char) c;
        }
        return b + "\\"";
    }
    std::string s(long long x) { return std::to_string(x); }
    std::string s(int x) { return std::to_string(x); }
    std::string s(double x) { std::ostringstream o; o << std::setprecision(15) << x; std::string r = o.str(); return r; }
    std::string s(bool x) { return x ? "true" : "false"; }
    std::string s(const std::string& x) { return q(x); }
    template <class T> std::string s(const std::optional<T>& x) { return x ? s(*x) : std::string("null"); }
    template <class T> std::string s(const std::vector<T>& v) { std::string r = "["; for (size_t i = 0; i < v.size(); i++) { if (i) r += ","; r += s((T) v[i]); } return r + "]"; }
}
`;

/** The Java or C++ program for the code runner: the person's code, then a driver that runs each case. Each case
 * prints "@@NM7C k", then whatever the code printed, then "@@NM7R <answer as JSON>" or "@@NM7E <error>". */
export function driver(p, lang, code, cases) {
  const { params } = signature(p);
  const name = fnName(p, lang);
  const lines = cases.map((c, k) => {
    const args = params.map((x, j) => (lang === 'java' ? javaLit : cppLit)(x.type, parse(c.args[j] ?? 'null')));
    if (lang === 'java') {
      return `        System.out.println("${MARK}C ${k}");\n        try { System.out.println("\\n${MARK}R " + NM7Show.s(nm7.${name}(${args.join(', ')}))); } catch (Throwable e) { System.out.println("\\n${MARK}E " + NM7Show.err(e)); }`;
    }
    return `    std::cout << "${MARK}C ${k}" << std::endl;\n    try { auto r = nm7.${name}(${args.join(', ')}); std::cout << "\\n${MARK}R " << nm7show::s(r) << std::endl; } catch (const std::exception& e) { std::cout << "\\n${MARK}E " << e.what() << std::endl; } catch (...) { std::cout << "\\n${MARK}E error" << std::endl; }`;
  });
  if (lang === 'java') {
    return `${code}\n${JAVA_SHOW}\npublic class Main {\n    public static void main(String[] argv) {\n        Solution nm7 = new Solution();\n${lines.join('\n')}\n        System.out.flush();\n    }\n}\n`;
  }
  return `${code}\n#include <bits/stdc++.h>\n${CPP_SHOW}\nint main() {\n    Solution nm7;\n${lines.join('\n')}\n    return 0;\n}\n`;
}

/** The runner's output -> per case { got (JSON text) | null, out (printed), error }. */
export function readDriverOutput(stdout, count) {
  const rows = Array.from({ length: count }, () => ({ got: null, out: '', error: '', ran: false }));
  let k = -1;
  for (const line of String(stdout || '').split('\n')) {
    const at = line.indexOf(MARK);
    const before = at < 0 ? line : line.slice(0, at);
    const tag = at < 0 ? '' : line.slice(at + MARK.length);
    if (k >= 0 && before) rows[k].out += `${before}\n`;
    if (tag.startsWith('C ')) { k = Number(tag.slice(2)); if (rows[k]) rows[k].ran = true; else k = -1; }
    else if (tag.startsWith('R ') && rows[k]) rows[k].got = tag.slice(2).trim();
    else if (tag.startsWith('E ') && rows[k]) rows[k].error = tag.slice(2).trim();
    else if (k >= 0 && at < 0 && !before) rows[k].out += '\n';
  }
  rows.forEach((r) => { r.out = r.out.replace(/\n+$/, ''); });
  return rows;
}

/** The code in the box looks like the other language (Python typed with JavaScript picked, or the other way round):
 *  'python' | 'javascript' | null. Only clear signs count: a def line, or a function / const / let / var line. */
export function looksLike(lang, code) {
  const text = String(code || '');
  if (lang === 'javascript' && /^\s*def\s+\w+\s*\(.*\)\s*(->.*)?:\s*(#.*)?$/m.test(text)) return 'python';
  if (lang === 'python' && /^\s*(function\s*\*?\s*\w*\s*\(|(const|let|var)\s+\w+\s*=|console\.log\s*\()/m.test(text)) return 'javascript';
  if (lang !== 'java' && /^\s*public\s+class\s+\w+/m.test(text)) return 'java';
  if (lang !== 'c' && lang !== 'cpp' && /^\s*#include\s*<stdio\.h>/m.test(text) && !/\bcout\b|\bcin\b/.test(text)) return 'c';
  if (lang !== 'cpp' && /^\s*#include\s*<(iostream|bits\/stdc\+\+\.h)>/m.test(text)) return 'cpp';
  return null;
}
