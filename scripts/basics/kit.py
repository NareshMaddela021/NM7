"""Helpers for writing a Programming basics topic (scripts/basics/topics/NN-<topic>.py). See build.py for the rules.

    P("type" | "fix" | "change" | "write", title, text, solution, tests=[input texts], hints=[2], mistake="...",
      starter="broken or old code" (fix / change: required), files={"name.txt": "text"}, notes="")
    predict(question, code, [4 options], answer index, why)   # what does this print? (checked by running it)
    bug(question, code, [4 options], answer index, why)       # spot the bug
"""

TYPES = ("type", "fix", "change", "write")


def P(kind, title, text, solution, tests=None, hints=(), mistake="", starter=None, files=None, notes=""):
    assert kind in TYPES, kind
    return {
        "type": kind,
        "title": title,
        "text": text.strip("\n"),
        "solution": solution.strip("\n") + "\n",
        "tests": list(tests) if tests is not None else [""],
        "hints": list(hints),
        "mistake": mistake,
        "starter": None if starter is None else starter.strip("\n") + "\n",
        "files": files,
        "notes": notes,
    }


def predict(q, code, options, answer, why):
    return {"kind": "predict", "q": q, "code": code.strip("\n"), "options": list(options), "answer": answer, "why": why}


def bug(q, code, options, answer, why):
    return {"kind": "bug", "q": q, "code": code.strip("\n"), "options": list(options), "answer": answer, "why": why}


# ---------- C, C++, Java and JavaScript (scripts/basics/langs/NN-<topic>.py; see build.py) ----------
#
#   X(c=..., cpp=..., java=..., javascript=..., start=None, text=None, hints=None, mistake=None, notes=None, own=False)
# One problem in the four languages, in the same order as the topic's Python PROBLEMS. Each code is a whole program
# (C(), CPP() and JAVA() below write the usual first and last lines). start: the Fix it / Change it starter, either
# whole programs {lang: code} or replacements [(old, new), ...] made in each solution (the old text must be there).
# text / hints / mistake / notes: one value for all four languages or {lang: value}; the Python text, hints and
# mistake are used where a language has none (title: a language's own title, when the Python one does not fit) (the build refuses Python words like print( in them). own=True: this
# language prints something else than Python (its own expected output; the text must then be the language's own).

LANGS = ("c", "cpp", "java", "javascript")


def X(c, cpp, java, javascript, start=None, text=None, hints=None, mistake=None, notes=None, own=False, title=None):
    return {"code": {"c": c, "cpp": cpp, "java": java, "javascript": javascript}, "start": start, "text": text,
            "hints": hints, "mistake": mistake, "notes": notes, "own": own, "title": title}  # fmt: skip


def per(value, lang):
    """A value given once for all four languages, or per language."""
    if isinstance(value, dict) and set(value) <= set(LANGS) | {"*"}:
        return value.get(lang, value.get("*"))
    return value


def _indent(body, n):
    lines = body.strip("\n").split("\n")
    return "\n".join((" " * n + line) if line.strip() else "" for line in lines)


_C_INC = [
    ("string.h", r"\b(strlen|strcpy|strncpy|strcmp|strncmp|strcat|strchr|strstr|strtok|memset|memcpy|strcspn)\b"),
    ("stdlib.h", r"\b(atoi|atof|atol|abs|malloc|calloc|free|qsort|exit|rand|srand|strtol|strtod)\s*\("),
    ("math.h", r"\b(sqrt|pow|fabs|floor|ceil|round|fmod|log10|log)\s*\("),
    ("ctype.h", r"\b(isdigit|isalpha|isupper|islower|toupper|tolower|isspace|isalnum|ispunct)\s*\("),
    ("stdbool.h", r"\b(bool|true|false)\b"),
    ("limits.h", r"\b(INT_MAX|INT_MIN|LLONG_MAX|LLONG_MIN)\b"),
    ("time.h", r"\b(mktime|time|difftime|localtime|gmtime|strftime)\s*\(|\bstruct tm\b"),
]
_CPP_INC = [
    ("string", r"\b(string|getline|to_string|stoi|stod|stol)\b"),
    ("vector", r"\bvector\b"),
    ("algorithm", r"\b(sort|stable_sort|reverse|max_element|min_element|count|find|swap|min|max|all_of|any_of|unique|count_if|fill)\s*[(<]"),
    ("cmath", r"\b(sqrt|pow|abs|floor|ceil|round|fabs|fmod|log10|hypot)\s*\("),
    ("iomanip", r"\b(setprecision|fixed|setw|setfill)\b"),
    ("map", r"\bmap\s*<"),
    ("unordered_map", r"\bunordered_map\b"),
    ("set", r"\bset\s*<"),
    ("unordered_set", r"\bunordered_set\b"),
    ("sstream", r"\b(stringstream|istringstream|ostringstream)\b"),
    ("fstream", r"\b(ifstream|ofstream|fstream)\b"),
    ("numeric", r"\b(accumulate|iota|gcd)\s*\("),
    ("cctype", r"\b(isdigit|isalpha|isupper|islower|toupper|tolower|isspace|isalnum|ispunct)\s*\("),
    ("climits", r"\b(INT_MAX|INT_MIN|LLONG_MAX|LLONG_MIN)\b"),
    ("utility", r"\bpair\s*<"),
    ("tuple", r"\b(tie|make_tuple)\s*\(|\btuple\s*<"),
    ("stdexcept", r"\b(runtime_error|invalid_argument|out_of_range|logic_error)\b"),
    ("ctime", r"\b(mktime|time|difftime|localtime|gmtime|strftime)\s*\(|\btm\b"),
    ("random", r"\b(mt19937|uniform_int_distribution|random_device)\b"),
]
_JAVA_UTIL = ("Scanner", "ArrayList", "List", "HashMap", "Map", "HashSet", "Set", "LinkedHashMap", "TreeMap", "TreeSet",
              "Arrays", "Collections", "LinkedList", "ArrayDeque", "Deque", "Random", "Iterator", "LinkedHashSet",
              "Objects", "Locale", "Stack", "Queue", "Comparator")  # fmt: skip
_JAVA_IO = ("File", "FileReader", "FileWriter", "BufferedReader", "BufferedWriter", "PrintWriter", "IOException",
            "InputStreamReader", "FileNotFoundException")  # fmt: skip


def _incs(code, table, extra):
    import re

    out = [h for h, rx in table if re.search(rx, code)]
    return out + [h for h in extra if h not in out]


def C(body, top="", inc=()):
    """A whole C program: the includes it needs, then top (functions, structs), then main with body inside."""
    full = (top.strip("\n") + "\n" if top.strip() else "") + body
    heads = ["stdio.h"] + _incs(full, _C_INC, inc)
    parts = ["\n".join(f"#include <{h}>" for h in heads)]
    if top.strip():
        parts.append(top.strip("\n"))
    parts.append("int main(void) {\n" + _indent(body, 4) + "\n    return 0;\n}")
    return "\n\n".join(parts) + "\n"


def CPP(body, top="", inc=()):
    """A whole C++ program: the includes it needs and using namespace std, then top, then main with body."""
    full = (top.strip("\n") + "\n" if top.strip() else "") + body
    heads = ["iostream"] + _incs(full, _CPP_INC, inc)
    parts = ["\n".join(f"#include <{h}>" for h in heads) + "\nusing namespace std;"]
    if top.strip():
        parts.append(top.strip("\n"))
    parts.append("int main() {\n" + _indent(body, 4) + "\n    return 0;\n}")
    return "\n\n".join(parts) + "\n"


def JAVA(body, top="", after="", throws=None):
    """A whole Java program: the imports it needs, public class Main (first, as the runner wants) with top (static
    methods) and main with body inside, then after (other classes)."""
    import re

    full = "\n".join((top, body, after))
    own = set(re.findall(r"\bclass\s+(\w+)", full))  # a class the program defines itself is never imported
    util = [n for n in _JAVA_UTIL if n not in own and re.search(rf"\b{n}\b", full)]
    io = [n for n in _JAVA_IO if re.search(rf"\b{n}\b", full)]
    big = [n for n in ("BigInteger", "BigDecimal") if re.search(rf"\b{n}\b", full)]
    more = [f"java.util.stream.{n}" for n in ("IntStream", "Collectors", "Stream") if re.search(rf"\b{n}\b", full)]
    more += [f"java.time.{n}" for n in ("LocalDate", "DayOfWeek") if re.search(rf"\b{n}\b", full)]
    more += [f"java.time.temporal.{n}" for n in ("ChronoUnit",) if re.search(rf"\b{n}\b", full)]
    heads = [f"import java.util.{n};" for n in util] + [f"import java.io.{n};" for n in io] + [f"import java.math.{n};" for n in big]
    heads += [f"import {n};" for n in more]
    if throws is None:
        throws = "IOException" if io else ""
    if throws and "IOException" in throws and "IOException" not in io:
        heads.append("import java.io.IOException;")
    sig = "public static void main(String[] args)" + (f" throws {throws}" if throws else "")
    inner = (_indent(top, 4) + "\n\n" if top.strip() else "") + f"    {sig} {{\n" + _indent(body, 8) + "\n    }"
    parts = (["\n".join(heads)] if heads else []) + ["public class Main {\n" + inner + "\n}"]
    if after.strip():
        parts.append(after.strip("\n"))
    return "\n\n".join(parts) + "\n"


def JS(body):
    return body.strip("\n") + "\n"


JS_LINES = 'const lines = require("fs").readFileSync(0, "utf8").split("\\n");'


def reads(lang, spec, first=True, mut=()):
    """The usual lines that read input, one value per line: spec like "i:a i:b d:price w:name l:text" (int, double,
    one word, a whole line). JavaScript takes lines[0], lines[1], ... in order."""
    items = [x.split(":") for x in spec.split()]
    out, prev = [], None
    if lang == "java" and first:
        out.append("Scanner sc = new Scanner(System.in);")
    if lang == "javascript" and first:
        out.append(JS_LINES)
    for k, (t, name) in enumerate(items):
        if lang == "c":
            if t == "i":
                out.append(f"int {name};\nscanf(\"%d\", &{name});")
            elif t == "d":
                out.append(f"double {name};\nscanf(\"%lf\", &{name});")
            elif t == "w":
                out.append(f"char {name}[100];\nscanf(\"%99s\", {name});")
            elif t == "c":
                out.append(f"char {name};\nscanf(\" %c\", &{name});")
            else:
                out.append(f"char {name}[200];\nscanf(\" %199[^\\n]\", {name});")
        elif lang == "cpp":
            if t in "id":
                out.append(f"{'int' if t == 'i' else 'double'} {name};\ncin >> {name};")
            elif t == "w":
                out.append(f"string {name};\ncin >> {name};")
            elif t == "c":
                out.append(f"char {name};\ncin >> {name};")
            else:
                out.append(f"string {name};\ngetline(cin >> ws, {name});")
        elif lang == "java":
            if t == "i":
                out.append(f"int {name} = sc.nextInt();")
            elif t == "d":
                out.append(f"double {name} = sc.nextDouble();")
            elif t == "w":
                out.append(f"String {name} = sc.next();")
            elif t == "c":
                out.append(f"char {name} = sc.next().charAt(0);")
            else:
                if prev not in (None, "l"):
                    out.append("sc.nextLine();")
                out.append(f"String {name} = sc.nextLine();")
        else:
            if t in "id":
                out.append(f"{'let' if name in mut else 'const'} {name} = Number(lines[{k}]);")
            elif t == "c":
                out.append(f"const {name} = lines[{k}][0];")
            else:
                out.append(f"{'let' if name in mut else 'const'} {name} = lines[{k}];")
        prev = t
    return "\n".join(out)


# ---------- one body for all four languages (the if / loop syntax is the same) ----------
#   say("text")            prints the text and a new line
#   sayf("Profit %d", e)   prints a C-style format (%d, %s, %c, %.2f) with its values, and a new line
#   sayn(e)                prints one value and a new line
#   saw("text") / sawf("%d ", e)   the same without the new line
# int and double declarations become let in JavaScript; bool becomes boolean in Java.


def _args(s):
    out, depth, cur, q = [], 0, "", None
    for ch in s:
        if q:
            cur += ch
            if ch == q and not cur.endswith("\\" + q):
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _calls(code, name):
    """(start, end, inner) of each name(...) call in code."""
    import re

    for m in list(re.finditer(rf"\b{name}\(", code))[::-1]:
        i, depth, q = m.end(), 1, None
        while depth:
            ch = code[i]
            if q:
                if ch == q and code[i - 1] != "\\":
                    q = None
            elif ch in "\"'":
                q = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            i += 1
        yield m.start(), i, code[m.end() : i - 1]


def _fmt_parts(fmt):
    import re

    return re.split(r"(%(?:\.\d+)?[dsfc]|%\d+d)", fmt)


def _print(lang, fmt, vals, nl):
    import re

    if lang == "c":
        inner = f'"{fmt}{chr(92) + "n" if nl else ""}"' + "".join(", " + v for v in vals)
        return f"printf({inner})"
    parts, k, pieces = _fmt_parts(fmt), 0, []
    for j, part in enumerate(parts):
        if j % 2 == 0:
            if part:
                pieces.append(("lit", part))
        else:
            v = vals[k]
            k += 1
            m = re.fullmatch(r"%\.(\d+)f", part)
            w = re.fullmatch(r"%(\d+)d", part)
            if w:
                n = w.group(1)
                v = {"cpp": f"setw({n}) << {v}", "java": f'String.format("%{n}d", {v})', "javascript": f"String({v}).padStart({n})"}[lang]
            elif m:
                prec = m.group(1)
                if lang == "cpp":
                    v = f"fixed << setprecision({prec}) << {v}"
                elif lang == "java":
                    v = f'String.format("%.{prec}f", {v})'
                else:
                    v = f"({v}).toFixed({prec})"
            pieces.append(("val", v))
    if lang == "cpp":
        body = " << ".join(f'"{p}"' if t == "lit" else p for t, p in pieces) or '""'
        return f"cout << {body}" + (" << endl" if nl else "")
    if not pieces:
        pieces = [("lit", "")]
    joined = " + ".join(f'"{p}"' if t == "lit" else (f"({p})" if re.search(r"[-+*/%<>=?]", p) and lang in ("java", "javascript") else p) for t, p in pieces)
    if pieces[0][0] == "val" and len(pieces) > 1:
        joined = '"" + ' + joined
    if lang == "java":
        return ("System.out.println(" if nl else "System.out.print(") + joined + ")"
    return ("console.log(" + joined + ")") if nl else ("process.stdout.write(" + ("String(" + joined + ")" if pieces[0][0] == "val" and len(pieces) == 1 else joined) + ")")


def tpl(code, lang):
    """One body written once (C-style) as the code of one language."""
    import re

    for name, nl in (("sayf", True), ("sawf", False), ("say", True), ("saw", False), ("sayn", True), ("sawn", False)):
        for a, b, inner in _calls(code, name):
            args = _args(inner)
            if name in ("say", "saw"):
                fmt, vals = args[0][1:-1].replace("%", "%%") if lang == "c" else args[0][1:-1], []
                rep = _print(lang, fmt, vals, nl) if lang != "c" else f'printf("{fmt}{chr(92) + "n" if nl else ""}")'
            elif name in ("sayn", "sawn"):
                rep = _print(lang, "%d", args, nl) if lang != "javascript" else (f"console.log({args[0]})" if nl else f"process.stdout.write(String({args[0]}))")
            else:
                rep = _print(lang, args[0][1:-1], args[1:], nl)
            code = code[:a] + rep + code[b:]
    for a, b, inner in _calls(code, "INSTR"):
        x, y = _args(inner)
        rep = {"c": f"strchr({x}, {y}) != NULL", "cpp": f"string({x}).find({y}) != string::npos", "java": f"{x}.indexOf({y}) >= 0",
               "javascript": f"{x}.includes({y})"}[lang]  # fmt: skip
        code = code[:a] + rep + code[b:]
    code = re.sub(r"\bARR (\w+) = \{(.*?)\};", lambda m: {"c": f"int {m.group(1)}[] = {{{m.group(2)}}};", "cpp": f"int {m.group(1)}[] = {{{m.group(2)}}};",
                                                           "java": f"int[] {m.group(1)} = {{{m.group(2)}}};", "javascript": f"const {m.group(1)} = [{m.group(2)}];"}[lang], code)  # fmt: skip
    code = re.sub(r"\bSTR (\w+) = ", lambda m: {"c": f"char {m.group(1)}[100] = ", "cpp": f"string {m.group(1)} = ", "java": f"String {m.group(1)} = ",
                                                 "javascript": f"let {m.group(1)} = "}[lang], code)  # fmt: skip

    def each(m):
        ind, v, s = m.group(1), m.group(2), m.group(3)
        return {"c": f"{ind}for (int i = 0; {s}[i] != '\\0'; i++) {{\n{ind}    char {v} = {s}[i];", "cpp": f"{ind}for (char {v} : {s}) {{",
                "java": f"{ind}for (char {v} : {s}.toCharArray()) {{", "javascript": f"{ind}for (const {v} of {s}) {{"}[lang]  # fmt: skip

    code = re.sub(r"(?m)^( *)FOREACH\((\w+), (\w+)\) \{", each, code)

    def nums(m):
        ind, kind, v = m.group(1), m.group(2), m.group(3)
        if kind == "NUMS":
            return {"c": f"{ind}int {v};\n{ind}while (scanf(\"%d\", &{v}) == 1) {{", "cpp": f"{ind}int {v};\n{ind}while (cin >> {v}) {{",
                    "java": f"{ind}for (String piece : sc.nextLine().trim().split(\" \")) {{\n{ind}    int {v} = Integer.parseInt(piece);",
                    "javascript": f"{ind}for (const piece of lines[pos++].trim().split(\" \")) {{\n{ind}    const {v} = Number(piece);"}[lang]  # fmt: skip
        return {"c": f"{ind}char {v}[100];\n{ind}while (scanf(\"%99s\", {v}) == 1) {{", "cpp": f"{ind}string {v};\n{ind}while (cin >> {v}) {{",
                "java": f"{ind}for (String {v} : sc.nextLine().trim().split(\" \")) {{",
                "javascript": f"{ind}for (const {v} of lines[pos++].trim().split(\" \")) {{"}[lang]  # fmt: skip

    code = re.sub(r"(?m)^( *)READ(NUMS|WORDS)\((\w+)\) \{", nums, code)
    for name, forms in (("LEN", {"c": "(int) strlen({0})", "cpp": "(int) {0}.size()", "java": "{0}.length()", "javascript": "{0}.length"}),
                        ("AT", {"c": "{0}[{1}]", "cpp": "{0}[{1}]", "java": "{0}.charAt({1})", "javascript": "{0}[{1}]"}),
                        ("SET", {"c": "strcpy({0}, {1})", "cpp": "{0} = {1}", "java": "{0} = {1}", "javascript": "{0} = {1}"})):
        for a, b, inner in _calls(code, name):
            code = code[:a] + forms[lang].format(*_args(inner)) + code[b:]

    def readi(m):
        ind, t, v = m.group(1), m.group(2), m.group(3)
        if t == "word":
            return {"c": f"{ind}char {v}[100];\n{ind}scanf(\"%99s\", {v});", "cpp": f"{ind}string {v};\n{ind}cin >> {v};",
                    "java": f"{ind}String {v} = sc.next();", "javascript": f"{ind}let {v} = lines[pos++];"}[lang]  # fmt: skip
        fmt = "%d" if t == "int" else "%lf"
        jt = "Int" if t == "int" else "Double"
        return {"c": f"{ind}{t} {v};\n{ind}scanf(\"{fmt}\", &{v});", "cpp": f"{ind}{t} {v};\n{ind}cin >> {v};",
                "java": f"{ind}{t} {v} = sc.next{jt}();", "javascript": f"{ind}let {v} = Number(lines[pos++]);"}[lang]  # fmt: skip

    code = re.sub(r"(?m)^( *)(int|double|word) (\w+) = READ\(\);", readi, code)

    def reread(m):
        ind, t, v = m.group(1), m.group(2), m.group(3)
        return {"c": f'{ind}scanf("{ {"I": "%d", "D": "%lf", "W": "%99s"}[t]}", {"" if t == "W" else "&"}{v});', "cpp": f"{ind}cin >> {v};",
                "java": f"{ind}{v} = sc.{ {'I': 'nextInt', 'D': 'nextDouble', 'W': 'next'}[t]}();",
                "javascript": f"{ind}{v} = {'lines[pos++]' if t == 'W' else 'Number(lines[pos++])'};"}[lang]  # fmt: skip

    code = re.sub(r"(?m)^( *)READ([IDW])\((\w+)\);", reread, code)

    def tok(m):
        ind, v = m.group(1), m.group(2)
        return {"c": f'{ind}int {v};\n{ind}scanf("%d", &{v});', "cpp": f"{ind}int {v};\n{ind}cin >> {v};", "java": f"{ind}int {v} = sc.nextInt();",
                "javascript": f"{ind}const {v} = Number(tok[ti++]);"}[lang]  # fmt: skip

    code = re.sub(r"(?m)^( *)int (\w+) = TOK\(\);", tok, code)
    code = re.sub(r"(?m)^( *)READTO\((.+)\);", lambda m: {"c": f'{m.group(1)}scanf("%d", &{m.group(2)});', "cpp": f"{m.group(1)}cin >> {m.group(2)};",
                                                            "java": f"{m.group(1)}{m.group(2)} = sc.nextInt();",
                                                            "javascript": f"{m.group(1)}{m.group(2)} = Number(tok[ti++]);"}[lang], code)  # fmt: skip
    code = re.sub(r"(?m)^( *)GRID\((\w+), (\w+), (\w+)\);", lambda m: m.group(1) + {
        "c": f"int {m.group(2)}[20][20];", "cpp": f"vector<vector<int>> {m.group(2)}({m.group(3)}, vector<int>({m.group(4)}));",
        "java": f"int[][] {m.group(2)} = new int[{m.group(3)}][{m.group(4)}];",
        "javascript": f"const {m.group(2)} = Array.from({{ length: {m.group(3)} }}, () => new Array({m.group(4)}).fill(0));"}[lang], code)  # fmt: skip

    def arr2(m):
        ind, v, r, c, init = m.groups()
        if lang in ("c", "cpp"):
            return f"{ind}int {v}[{r}][{c}] = {init};"
        if lang == "java":
            return f"{ind}int[][] {v} = {init};"
        return f"{ind}const {v} = {init.replace('{', '[').replace('}', ']')};"

    code = re.sub(r"(?m)^( *)ARR2 (\w+)\[(\d+)\]\[(\d+)\] = (\{.*\});", arr2, code)
    for a, b, inner in _calls(code, "IDIV"):
        x, y = _args(inner)
        rep = f"Math.trunc({x} / {y})" if lang == "javascript" else f"{x} / {y}"
        code = code[:a] + rep + code[b:]
    for a, b, inner in _calls(code, "STREQ"):
        x, y = _args(inner)
        rep = {"c": f"strcmp({x}, {y}) == 0", "cpp": f"{x} == {y}", "java": f"{x}.equals({y})", "javascript": f"{x} === {y}"}[lang]
        code = code[:a] + rep + code[b:]
    if lang == "javascript":
        code = re.sub(r"(?<=\s)(==|!=)(?=\s)", lambda m: m.group(1) + "=", code)
        code = code.replace("(double) ", "")
        code = re.sub(r"\b(int|double|bool|long long|long)\s+(?=[A-Za-z_]\w*\s*(=|;|,))", "let ", code)
    if lang == "java":
        code = re.sub(r"\bbool\b", "boolean", code)
    return code


TOK_HEAD = 'const tok = require("fs").readFileSync(0, "utf8").split(/\\s+/).filter((x) => x !== "");\nlet ti = 0;'


def prog(spec, body, top="", c_top=None, cpp_top=None, java_top=None, js_top=None, after="", mut=()):
    """The four whole programs (C, C++, Java, JavaScript) that read spec (see reads) and run the same body."""
    out = []
    for lang, wrap, t in (("c", C, c_top), ("cpp", CPP, cpp_top), ("java", JAVA, java_top), ("javascript", JS, js_top)):
        head = reads(lang, spec, mut=mut) + "\n" if spec or "READ" in body or "TOK()" in body else ""
        if lang == "javascript" and ("TOK()" in body or "READTO(" in body):
            head = TOK_HEAD + "\n"
        b = tpl(body, lang)
        if lang == "javascript" and "pos++" in b:
            head += f"let pos = {len(spec.split())};\n"
        b = head + b
        tt = tpl(t if t is not None else top, lang)
        if lang == "javascript":
            out.append(JS((tt + "\n\n" if tt.strip() else "") + b))
        elif lang == "java":
            out.append(JAVA(b, top=tt, after=after))
        else:
            out.append(wrap(b, top=tt))
    return tuple(out)


def P4(spec, body, **kw):
    """X() for a problem whose four programs read spec and run the same body (see prog)."""
    pk = {k: kw.pop(k) for k in ("top", "c_top", "cpp_top", "java_top", "js_top", "after", "mut") if k in kw}
    st = kw.get("start")
    if isinstance(st, str):  # a buggy body: the starter is the same program with it
        kw["start"] = dict(zip(LANGS, prog(spec, st, **pk)))
    return X(*prog(spec, body, **pk), **kw)


def ex4(body, top=""):
    """{lang: program} for an example or checkpoint written once (see tpl)."""
    return dict(zip(LANGS, prog("", body, top=top)))


def P4L(spec, body, start=None, **kw):
    """P4 with a body (and starter body) that differ by language: body(lang) gives that language's body."""
    pk = {k: kw.pop(k) for k in ("top", "c_top", "cpp_top", "java_top", "js_top", "after", "mut") if k in kw}

    def one(fn, lang):
        return prog(spec, fn(lang), **pk)[LANGS.index(lang)]

    if callable(start):
        start = {lang: one(start, lang) for lang in LANGS}
    return X(*[one(body, lang) for lang in LANGS], start=start, **kw)


def sw(lang, var, cases, default=None, text=False, ind=""):
    """A switch on var with cases [(values, body)], or for text in C and C++ (no switch on text there) the same as
    if / else if with STREQ. Bodies are written once (see tpl), without the break."""

    def block(b, n):
        return "\n".join(ind + " " * n + x for x in b.strip("\n").split("\n"))

    if text and lang in ("c", "cpp"):
        out = []
        for j, (vals, b) in enumerate(cases):
            cond = " || ".join(f"STREQ({var}, {v})" for v in vals)
            out.append(("if" if j == 0 else "} else if") + f" ({cond}) {{\n" + block(b, 4))
        if default:
            out.append("} else {\n" + block(default, 4))
        return ind + ("\n" + ind).join(out) + "\n" + ind + "}"
    out = [f"switch ({var}) {{"]
    for vals, b in cases:
        out += [f"    case {v}:" for v in vals]
        out.append(block(b, 8) + "\n" + ind + "        break;")
    if default:
        out.append("    default:\n" + block(default, 8))
    return ind + ("\n" + ind).join(out) + "\n" + ind + "}"


def whole(lang, top, body):
    """One whole program: top (functions, classes) above main and body inside it."""
    top, body = top.strip("\n"), body.strip("\n")
    if lang == "c":
        return C(body, top=top)
    if lang == "cpp":
        return CPP(body, top=top)
    if lang == "java":
        return JAVA(body, top=top)
    return JS(top + "\n\n" + body if top else body)


def F(code, start=None, **kw):
    """X() from {lang: (top, body)}; start the same (or {lang: whole program text})."""
    if start is not None:
        kw["start"] = {lang: (whole(lang, *start[lang]) if isinstance(start[lang], tuple) else start[lang]) for lang in LANGS}
    return X(*[whole(lang, *code[lang]) for lang in LANGS], **kw)


def line_of(code, text):
    """'Line N' of the first line of code that contains text."""
    for k, line in enumerate(code.split("\n")):
        if text in line:
            return f"Line {k + 1}"
    raise ValueError(f"{text!r} is not in the code")
