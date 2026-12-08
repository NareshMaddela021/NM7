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
# mistake are used where a language has none (the build refuses Python words like print( in them). own=True: this
# language prints something else than Python (its own expected output; the text must then be the language's own).

LANGS = ("c", "cpp", "java", "javascript")


def X(c, cpp, java, javascript, start=None, text=None, hints=None, mistake=None, notes=None, own=False):
    return {"code": {"c": c, "cpp": cpp, "java": java, "javascript": javascript}, "start": start, "text": text,
            "hints": hints, "mistake": mistake, "notes": notes, "own": own}  # fmt: skip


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
]
_CPP_INC = [
    ("string", r"\b(string|getline|to_string|stoi|stod|stol)\b"),
    ("vector", r"\bvector\b"),
    ("algorithm", r"\b(sort|reverse|max_element|min_element|count|find|swap|min|max|all_of|any_of|unique|count_if|fill)\s*[(<]"),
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
    ("stdexcept", r"\b(runtime_error|invalid_argument|out_of_range|logic_error)\b"),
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
    util = [n for n in _JAVA_UTIL if re.search(rf"\b{n}\b", full)]
    io = [n for n in _JAVA_IO if re.search(rf"\b{n}\b", full)]
    big = [n for n in ("BigInteger", "BigDecimal") if re.search(rf"\b{n}\b", full)]
    heads = [f"import java.util.{n};" for n in util] + [f"import java.io.{n};" for n in io] + [f"import java.math.{n};" for n in big]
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


def reads(lang, spec, first=True):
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
            else:
                out.append(f"char {name}[200];\nscanf(\" %199[^\\n]\", {name});")
        elif lang == "cpp":
            if t in "id":
                out.append(f"{'int' if t == 'i' else 'double'} {name};\ncin >> {name};")
            elif t == "w":
                out.append(f"string {name};\ncin >> {name};")
            else:
                out.append(f"string {name};\ngetline(cin >> ws, {name});")
        elif lang == "java":
            if t == "i":
                out.append(f"int {name} = sc.nextInt();")
            elif t == "d":
                out.append(f"double {name} = sc.nextDouble();")
            elif t == "w":
                out.append(f"String {name} = sc.next();")
            else:
                if prev not in (None, "l"):
                    out.append("sc.nextLine();")
                out.append(f"String {name} = sc.nextLine();")
        else:
            if t in "id":
                out.append(f"const {name} = Number(lines[{k}]);")
            else:
                out.append(f"const {name} = lines[{k}];")
        prev = t
    return "\n".join(out)
