from kit import JS_LINES, LANGS, X, bug, line_of, predict, whole


def W(c, cpp, java, js, **kw):
    """X() where each language is a main body or (top, body); start the same shape."""
    def mk(lang, v):
        return whole(lang, *v) if isinstance(v, tuple) else whole(lang, "", v)

    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: mk(lang, v) for lang, v in zip(LANGS, st)}
    return X(*[mk(lang, v) for lang, v in zip(LANGS, (c, cpp, java, js))], **kw)


FS = 'const fs = require("fs");\n'
STRIP = 'line[strcspn(line, "\\n")] = \'\\0\';'


def c_lines(name, body, var="f"):
    """C: open name and run body for each line (without its new line)."""
    inner = "\n".join("    " + x if x else x for x in body.split("\n"))
    return f'FILE *{var} = fopen("{name}", "r");\nchar line[200];\nwhile (fgets(line, sizeof line, {var}) != NULL) {{\n    {STRIP}\n{inner}\n}}\nfclose({var});\n'


def cpp_lines(name, body, var="in"):
    inner = "\n".join("    " + x if x else x for x in body.split("\n"))
    return f'ifstream {var}("{name}");\nstring line;\nwhile (getline({var}, line)) {{\n{inner}\n}}\n{var}.close();\n'


def java_lines(name, body, var="in"):
    inner = "\n".join("        " + x if x else x for x in body.split("\n"))
    return f'try (BufferedReader {var} = new BufferedReader(new FileReader("{name}"))) {{\n    String line;\n    while ((line = {var}.readLine()) != null) {{\n{inner}\n    }}\n}}\n'


def js_lines(name, var="text"):
    return FS + f'const {var} = fs.readFileSync("{name}", "utf8");\nconst lines = {var}.trim().split("\\n");\n'


N = {
    "c": "fopen gives a FILE * (or NULL when it cannot open the file), fgets reads one line and keeps its new line, and fclose closes the file.",
    "cpp": "ifstream reads a file and ofstream writes one; getline drops the new line. A stream closes by itself at the end of its block, or with close().",
    "java": "try (...) { } closes the file by itself at the end of the block. readLine drops the new line and gives null at the end of the file.",
    "javascript": "Node's fs module reads a whole file with readFileSync and writes one with writeFileSync; the text keeps its new lines.",
}

LEARN = {
    "c": [
        "FILE *f = fopen(\"poem.txt\", \"r\"); opens a file for reading. fopen gives NULL if the file cannot be opened, so check it.",
        "fgets(line, sizeof line, f) reads one line and gives NULL at the end of the file. Loop with while (fgets(...) != NULL).",
        "Each line keeps its \"\\n\" at the end. line[strcspn(line, \"\\n\")] = '\\0'; removes it.",
        "fopen(name, \"w\") writes a new file (replacing an old one), and \"a\" adds to the end. fprintf(f, ...) writes like printf.",
        "Always fclose(f) when you are done, so everything written really reaches the file.",
    ],
    "cpp": [
        "ifstream in(\"poem.txt\"); opens a file for reading (#include <fstream>). if (!in) is true when it could not be opened.",
        "while (getline(in, line)) reads one line at a time, without the \"\\n\" at the end. in >> word reads one word.",
        "ofstream out(\"todo.txt\"); writes a new file (replacing an old one); ofstream out(name, ios::app) adds to the end.",
        "Write with out << text << \"\\n\"; just like cout.",
        "A stream closes by itself at the end of its block. Call out.close() before reading back a file you just wrote in the same block.",
    ],
    "java": [
        "new BufferedReader(new FileReader(\"poem.txt\")) opens a file for reading; readLine() gives one line, or null at the end.",
        "try (BufferedReader in = ...) { ... } closes the file by itself at the end of the block, even after an error.",
        "readLine() drops the new line. A file that does not exist throws FileNotFoundException.",
        "new PrintWriter(new FileWriter(\"todo.txt\")) writes a new file (replacing an old one); new FileWriter(name, true) adds to the end.",
        "Methods that use files can throw IOException, so main says throws IOException.",
    ],
    "javascript": [
        "const fs = require(\"fs\"); loads Node's file module. fs.readFileSync(\"poem.txt\", \"utf8\") gives the whole text.",
        "text.trim().split(\"\\n\") gives a list of lines; the trim stops an empty line at the end.",
        "fs.writeFileSync(name, text) writes a new file (replacing an old one), and fs.appendFileSync(name, text) adds to the end.",
        "Neither adds a new line by itself: write \"\\n\" yourself.",
        "Reading a file that does not exist throws an error whose code is \"ENOENT\". fs.existsSync(name) checks first.",
    ],
}

EXAMPLE = {
    "c": whole("c", "", 'FILE *f = fopen("notes.txt", "w");\nfprintf(f, "first line\\n");\nfprintf(f, "second line\\n");\nfclose(f);\n' + c_lines("notes.txt", "for (int i = 0; line[i] != '\\0'; i++) {\n    line[i] = toupper(line[i]);\n}\nprintf(\"%s\\n\", line);").replace('FILE *f = fopen("notes.txt", "r");', 'f = fopen("notes.txt", "r");')),
    "cpp": whole("cpp", "", 'ofstream out("notes.txt");\nout << "first line" << "\\n";\nout << "second line" << "\\n";\nout.close();\n' + cpp_lines("notes.txt", "for (char& ch : line) {\n    ch = toupper(ch);\n}\ncout << line << endl;")),
    "java": whole("java", "", 'try (PrintWriter out = new PrintWriter(new FileWriter("notes.txt"))) {\n    out.println("first line");\n    out.println("second line");\n}\n' + java_lines("notes.txt", "System.out.println(line.toUpperCase());")),
    "javascript": whole("javascript", "", FS + 'fs.writeFileSync("notes.txt", "first line\\n");\nfs.appendFileSync("notes.txt", "second line\\n");\nconst lines = fs.readFileSync("notes.txt", "utf8").trim().split("\\n");\nfor (const line of lines) {\n    console.log(line.toUpperCase());\n}'),
}

_P1 = {"c": whole("c", "", 'FILE *f = fopen("a.txt", "w");\nfprintf(f, "hi");\nfprintf(f, "there");\nfclose(f);\nf = fopen("a.txt", "r");\nchar line[100];\nfgets(line, sizeof line, f);\nfclose(f);\nprintf("%s\\n", line);'),
       "cpp": whole("cpp", "", 'ofstream out("a.txt");\nout << "hi";\nout << "there";\nout.close();\nifstream in("a.txt");\nstring line;\ngetline(in, line);\ncout << line << endl;'),
       "java": whole("java", "", 'try (PrintWriter out = new PrintWriter(new FileWriter("a.txt"))) {\n    out.print("hi");\n    out.print("there");\n}\ntry (BufferedReader in = new BufferedReader(new FileReader("a.txt"))) {\n    System.out.println(in.readLine());\n}'),
       "javascript": whole("javascript", "", FS + 'fs.writeFileSync("a.txt", "hi");\nfs.appendFileSync("a.txt", "there");\nconsole.log(fs.readFileSync("a.txt", "utf8"));')}
_P2 = {"c": whole("c", "", 'FILE *f = fopen("b.txt", "w");\nfprintf(f, "one\\ntwo\\nthree\\n");\nfclose(f);\n' + c_lines("b.txt", "n++;").replace("FILE *f = fopen(\"b.txt\", \"r\");", "int n = 0;\nf = fopen(\"b.txt\", \"r\");") + 'printf("%d\\n", n);'),
       "cpp": whole("cpp", "", 'ofstream out("b.txt");\nout << "one\\ntwo\\nthree\\n";\nout.close();\nint n = 0;\n' + cpp_lines("b.txt", "n++;") + "cout << n << endl;"),
       "java": whole("java", "", 'try (PrintWriter out = new PrintWriter(new FileWriter("b.txt"))) {\n    out.print("one\\ntwo\\nthree\\n");\n}\nint n = 0;\n' + java_lines("b.txt", "n++;") + "System.out.println(n);"),
       "javascript": whole("javascript", "", FS + 'fs.writeFileSync("b.txt", "one\\ntwo\\nthree\\n");\nconsole.log(fs.readFileSync("b.txt", "utf8").trim().split("\\n").length);')}
_P3 = {"c": whole("c", "", 'FILE *f = fopen("c.txt", "w");\nfprintf(f, "x\\n");\nfclose(f);\nf = fopen("c.txt", "a");\nfprintf(f, "y\\n");\nfclose(f);\n' + c_lines("c.txt", 'printf("%s ", line);').replace("FILE *f = fopen(\"c.txt\", \"r\");", "f = fopen(\"c.txt\", \"r\");") + 'printf("\\n");'),
       "cpp": whole("cpp", "", 'ofstream out("c.txt");\nout << "x\\n";\nout.close();\nofstream more("c.txt", ios::app);\nmore << "y\\n";\nmore.close();\n' + cpp_lines("c.txt", 'cout << line << " ";') + "cout << endl;"),
       "java": whole("java", "", 'try (PrintWriter out = new PrintWriter(new FileWriter("c.txt"))) {\n    out.println("x");\n}\ntry (PrintWriter out = new PrintWriter(new FileWriter("c.txt", true))) {\n    out.println("y");\n}\n' + java_lines("c.txt", 'System.out.print(line + " ");') + "System.out.println();"),
       "javascript": whole("javascript", "", FS + 'fs.writeFileSync("c.txt", "x\\n");\nfs.appendFileSync("c.txt", "y\\n");\nconsole.log(fs.readFileSync("c.txt", "utf8").trim().split("\\n").join(" "));')}
_B1 = {"c": whole("c", "", 'FILE *f = fopen("log.txt", "w");\nfprintf(f, "new entry\\n");\nfclose(f);'),
       "cpp": whole("cpp", "", 'ofstream out("log.txt");\nout << "new entry\\n";'),
       "java": whole("java", "", 'try (PrintWriter out = new PrintWriter(new FileWriter("log.txt"))) {\n    out.println("new entry");\n}'),
       "javascript": whole("javascript", "", FS + 'fs.writeFileSync("log.txt", "new entry\\n");')}
_B1_OPTS = {"c": ['"w" replaces the file; use "a" to add', "fprintf needs no file", "fclose deletes the file", "Nothing is wrong"],
            "cpp": ["ofstream replaces the file; open it with ios::app to add", "<< cannot write to a file", "The file must be closed first", "Nothing is wrong"],
            "java": ["new FileWriter(name) replaces the file; new FileWriter(name, true) adds", "println cannot write to a file", "try cannot be used for writing", "Nothing is wrong"],
            "javascript": ["writeFileSync replaces the file; use appendFileSync to add", "writeFileSync needs three arguments", "fs cannot write files", "Nothing is wrong"]}
_B2 = {"c": whole("c", "", 'FILE *f = fopen("d.txt", "r");\nchar line[200];\nwhile (fgets(line, sizeof line, f) != NULL) {\n    printf("%s\\n", line);\n}\nfclose(f);'),
       "cpp": whole("cpp", "", 'ifstream in("d.txt");\nstring line;\nwhile (!in.eof()) {\n    getline(in, line);\n    cout << line << endl;\n}'),
       "java": whole("java", "", 'try (BufferedReader in = new BufferedReader(new FileReader("d.txt"))) {\n    while (in.readLine() != null) {\n        System.out.println(in.readLine());\n    }\n}'),
       "javascript": whole("javascript", "", FS + 'const text = fs.readFileSync("d.txt", "utf8");\nfor (const line of text.split("\\n")) {\n    console.log(line);\n}')}
_B2_Q = {"c": "The lines print with blank lines between them. Which line should change?", "cpp": "This prints an extra empty line at the end. Which line should change?",
         "java": "This should print every line, but it prints only every second one (and maybe null). Which line should change?", "javascript": "This prints an extra empty line at the end. Which line should change?"}
_B2_MARK = {"c": ("fopen", "while", 'printf'), "cpp": ("ifstream", "while", "cout"), "java": ("try (", "while", "System.out"), "javascript": ("readFileSync", "split", "console.log")}
_B2_ANS = {"c": 2, "cpp": 1, "java": 1, "javascript": 1}
_B2_WHY = {"c": "fgets keeps the line's own new line, so printf(\"%s\\n\") adds a second one. Print with \"%s\" or strip the new line first.",
           "cpp": "eof() only becomes true after a read has failed, so the loop runs once more. Write while (getline(in, line)).",
           "java": "Each readLine() call reads a new line, so the while test throws one away. Write while ((line = in.readLine()) != null) and print line.",
           "javascript": "The text ends with a new line, so split gives an empty last item. Split text.trim() instead."}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["hithere", "hi\nthere", "hi there", "there"], 0, "Nothing adds a new line or a space between the two writes."),
        predict("What does this print?", _P2[lang], ["1", "3", "4", "13"], 1, "The text has three lines."),
        predict("What does this print?", _P3[lang], ["x y", "y", "x", "An error"], 0, "The second open adds to the end, so the file keeps x and gets y too."),
        bug("This should keep the old lines and add a new one. What is wrong?", _B1[lang], _B1_OPTS[lang], 0, "Opening for writing empties the file first."),
        bug(_B2_Q[lang], _B2[lang], [line_of(_B2[lang], m) for m in _B2_MARK[lang]] + ["No line"], _B2_ANS[lang], _B2_WHY[lang]),
    ]
    for lang in LANGS
}

POEM_NUM = {
    "c": "int n = 1;\n" + c_lines("poem.txt", 'printf("%d %s\\n", n, line);\nn++;'),
    "cpp": "int n = 1;\n" + cpp_lines("poem.txt", 'cout << n << " " << line << endl;\nn++;'),
    "java": "int n = 1;\n" + java_lines("poem.txt", 'System.out.println(n + " " + line);\nn++;'),
    "javascript": js_lines("poem.txt") + 'let n = 1;\nfor (const line of lines) {\n    console.log(n + " " + line);\n    n++;\n}',
}

PROBLEMS = [
    # 1 read a file
    W(*[POEM_NUM[lang] for lang in LANGS],
      hints={"c": ["fopen(\"poem.txt\", \"r\") opens the file for reading.", "The strcspn line removes the new line at the end."], "cpp": ["ifstream in(\"poem.txt\") opens the file.", "getline reads one line without its new line."],
             "java": ["try (BufferedReader in = ...) opens the file and closes it at the end.", "readLine gives null at the end of the file."], "javascript": ["readFileSync gives the whole text.", "trim().split(\"\\n\") gives the lines."]},
      mistake={"c": "Leaving out the strcspn line, which adds blank lines between them.", "cpp": "Reading with in >> line, which reads one word at a time.",
               "java": "Calling readLine twice in each turn, which skips lines.", "javascript": "Splitting without trim, which adds an empty line at the end."},
      notes=N),
    # 2 write then read
    W('FILE *f = fopen("todo.txt", "w");\nfprintf(f, "buy milk\\n");\nfprintf(f, "call Ravi\\n");\nfprintf(f, "study C\\n");\nfclose(f);\n' + c_lines("todo.txt", 'printf("%s\\n", line);').replace('FILE *f = fopen("todo.txt", "r");', 'f = fopen("todo.txt", "r");'),
      'ofstream out("todo.txt");\nout << "buy milk\\n";\nout << "call Ravi\\n";\nout << "study C++\\n";\nout.close();\n' + cpp_lines("todo.txt", "cout << line << endl;"),
      'try (PrintWriter out = new PrintWriter(new FileWriter("todo.txt"))) {\n    out.println("buy milk");\n    out.println("call Ravi");\n    out.println("study Java");\n}\n' + java_lines("todo.txt", "System.out.println(line);"),
      FS + 'fs.writeFileSync("todo.txt", "buy milk\\n");\nfs.appendFileSync("todo.txt", "call Ravi\\n");\nfs.appendFileSync("todo.txt", "study JavaScript\\n");\nprocess.stdout.write(fs.readFileSync("todo.txt", "utf8"));',
      own=True, text="Type this program. It writes three lines to a file and then reads them back and prints them.",
      hints={"c": ["\"w\" opens a file for writing.", "Close it before opening it again to read."], "cpp": ["ofstream writes a file.", "Close it before reading it back."],
             "java": ["PrintWriter's println writes a line with its new line.", "The try block closes the file before it is read."], "javascript": ["writeFileSync starts the file; appendFileSync adds to it.", "process.stdout.write prints the text without adding another new line."]},
      mistake={"c": "Forgetting \\n, which puts all the tasks on one line.", "cpp": "Reading before out.close(), when the text may not be in the file yet.",
               "java": "Using print instead of println, which puts all the tasks on one line.", "javascript": "Forgetting \\n, which puts all the tasks on one line."},
      notes=N),
    # 3 fix the blank lines / line reading
    W(c_lines("poem.txt", 'printf("%s\\n", line);'), cpp_lines("poem.txt", "cout << line << endl;"),
      'Scanner in = new Scanner(new File("poem.txt"));\nwhile (in.hasNextLine()) {\n    System.out.println(in.nextLine());\n}\nin.close();',
      js_lines("poem.txt") + "for (const line of lines) {\n    console.log(line);\n}",
      start=('FILE *f = fopen("poem.txt", "r");\nchar line[200];\nwhile (fgets(line, sizeof line, f) != NULL) {\n    printf("%s\\n", line);\n}\nfclose(f);',
             'ifstream in("poem.txt");\nstring line;\nwhile (!in.eof()) {\n    getline(in, line);\n    cout << line << endl;\n}',
             'Scanner in = new Scanner(new File("poem.txt"));\nwhile (in.hasNext()) {\n    System.out.println(in.next());\n}\nin.close();',
             FS + 'const text = fs.readFileSync("poem.txt", "utf8");\nfor (const line of text.split("\\n")) {\n    console.log(line);\n}'),
      title={"c": "Fix the blank lines", "cpp": "Fix the extra line", "java": "Fix the line reading", "javascript": "Fix the extra line"},
      text={"c": "This program should print each line of `poem.txt` with no blank lines between them. Fix it.",
            "cpp": "This program should print each line of `poem.txt`. It prints an extra blank line at the end. Fix it.",
            "java": "This program should print each line of `poem.txt`. It prints one word per line. Fix it.",
            "javascript": "This program should print each line of `poem.txt`. It prints an extra blank line at the end. Fix it."},
      hints={"c": ["fgets keeps the new line at the end of each line.", "Remove it, or print with \"%s\" only."], "cpp": ["eof() is only true after a read has failed.", "Loop with while (getline(in, line))."],
             "java": ["next() reads one word.", "hasNextLine() and nextLine() read whole lines."], "javascript": ["The text ends with a new line.", "Split text.trim() so there is no empty last line."]},
      mistake={"c": "Printing with \"%s \", which puts a space at the start of each next line.", "cpp": "Skipping empty lines, which would also drop real empty lines in the middle.",
               "java": "Joining the words with spaces, which loses where each line ended.", "javascript": "Skipping every empty line, which would also drop real empty lines in the middle."},
      notes={"c": N["c"], "cpp": "while (getline(in, line)) stops exactly when there is nothing left to read.", "java": "A Scanner can read a file too: new Scanner(new File(name)).", "javascript": N["javascript"]}),
    # 4 fix the mode
    W('FILE *f = fopen("marks.txt", "a");\nfprintf(f, "Kiran 70\\n");\nfclose(f);\nint n = 0;\n' + c_lines("marks.txt", "n++;").replace('FILE *f = fopen("marks.txt", "r");', 'f = fopen("marks.txt", "r");') + 'printf("%d\\n", n);',
      'ofstream out("marks.txt", ios::app);\nout << "Kiran 70\\n";\nout.close();\nint n = 0;\n' + cpp_lines("marks.txt", "n++;") + "cout << n << endl;",
      'try (PrintWriter out = new PrintWriter(new FileWriter("marks.txt", true))) {\n    out.println("Kiran 70");\n}\nint n = 0;\n' + java_lines("marks.txt", "n++;") + "System.out.println(n);",
      FS + 'fs.appendFileSync("marks.txt", "Kiran 70\\n");\nconsole.log(fs.readFileSync("marks.txt", "utf8").trim().split("\\n").length);',
      start={}, hints={"c": ["\"w\" empties the file first.", "\"a\" adds to the end."], "cpp": ["ofstream on its own empties the file first.", "ios::app adds to the end."],
                       "java": ["new FileWriter(name) empties the file first.", "new FileWriter(name, true) adds to the end."], "javascript": ["writeFileSync replaces the whole file.", "appendFileSync adds to the end."]},
      mistake={"c": "Using \"r\", which cannot write.", "cpp": "Using ifstream, which cannot write.", "java": "Using FileReader, which cannot write.", "javascript": "Reading the file, adding the line and writing it back, which works but is the long way."},
      notes=N),
    # 5 fix the missing file
    W('FILE *f = fopen("notes.txt", "r");\nif (f == NULL) {\n    printf("No notes yet\\n");\n} else {\n    char line[200];\n    fgets(line, sizeof line, f);\n    ' + STRIP + '\n    printf("%s\\n", line);\n    fclose(f);\n}',
      'ifstream in("notes.txt");\nif (!in) {\n    cout << "No notes yet" << endl;\n} else {\n    string line;\n    getline(in, line);\n    cout << line << endl;\n}',
      'try (BufferedReader in = new BufferedReader(new FileReader("notes.txt"))) {\n    System.out.println(in.readLine());\n} catch (FileNotFoundException e) {\n    System.out.println("No notes yet");\n}',
      FS + 'try {\n    const text = fs.readFileSync("notes.txt", "utf8");\n    console.log(text.split("\\n")[0]);\n} catch (e) {\n    console.log("No notes yet");\n}',
      start=('FILE *f = fopen("notes.txt", "r");\nchar line[200];\nfgets(line, sizeof line, f);\n' + STRIP + '\nprintf("%s\\n", line);\nfclose(f);',
             'ifstream in("notes.txt");\nstring line;\ngetline(in, line);\ncout << line << endl;',
             'try (BufferedReader in = new BufferedReader(new FileReader("notes.txt"))) {\n    System.out.println(in.readLine());\n}',
             FS + 'const text = fs.readFileSync("notes.txt", "utf8");\nconsole.log(text.split("\\n")[0]);'),
      text={"cpp": "This program should print the first line of `notes.txt`, or `No notes yet` if the file does not exist. It prints an empty line instead. Fix it."},
      hints={"c": ["fopen gives NULL when the file does not exist.", "Check f == NULL before reading."], "cpp": ["A stream that could not open the file is false.", "Check if (!in) before reading."],
             "java": ["Opening a missing file throws FileNotFoundException.", "Add catch (FileNotFoundException e) to the try."], "javascript": ["Reading a missing file throws an error.", "Wrap it in try and catch."]},
      mistake={"c": "Creating the file with \"w\" first, which hides the problem and prints an empty line.", "*": "Creating the file first, which hides the problem and prints an empty line."},
      notes={"c": N["c"] + " Reading from NULL crashes the program.", "cpp": "Reading from a stream that did not open does not crash; it just reads nothing.", "java": N["java"], "javascript": N["javascript"]}),
    # 6 count lines and words
    W('int lines = 0, words = 0;\n' + c_lines("poem.txt", "lines++;\nfor (char *p = strtok(line, \" \"); p != NULL; p = strtok(NULL, \" \")) {\n    words++;\n}") + 'printf("%d\\n%d\\n", lines, words);',
      'int lines = 0, words = 0;\n' + cpp_lines("poem.txt", "lines++;\nistringstream parts(line);\nstring w;\nwhile (parts >> w) {\n    words++;\n}") + 'cout << lines << endl;\ncout << words << endl;',
      'int lines = 0, words = 0;\n' + java_lines("poem.txt", 'lines++;\nwords += line.trim().split(" ").length;') + 'System.out.println(lines);\nSystem.out.println(words);',
      js_lines("poem.txt") + 'let words = 0;\nfor (const line of lines) {\n    words += line.trim().split(" ").length;\n}\nconsole.log(lines.length);\nconsole.log(words);',
      start=('int lines = 0;\n' + c_lines("poem.txt", "lines++;") + 'printf("%d\\n", lines);', 'int lines = 0;\n' + cpp_lines("poem.txt", "lines++;") + "cout << lines << endl;",
             'int lines = 0;\n' + java_lines("poem.txt", "lines++;") + "System.out.println(lines);", js_lines("poem.txt") + "console.log(lines.length);"),
      hints={"c": ["strtok breaks a line into words.", "Add 1 for every word on every line."], "cpp": ["An istringstream reads the words of one line with >>.", "Add up the words of every line."],
             "java": ["split(\" \") breaks a line into words.", "Add up the word counts of every line."], "javascript": ["split(\" \") breaks a line into words.", "Add up the word counts of every line."]},
      mistake="Counting spaces, which is one less than the words on each line.", notes=N),
    # 7 write the squares
    W('FILE *f = fopen("squares.txt", "w");\nfor (int i = 1; i <= 5; i++) {\n    fprintf(f, "%d\\n", i * i);\n}\nfclose(f);\n' + c_lines("squares.txt", 'printf("%s\\n", line);').replace('FILE *f = fopen("squares.txt", "r");', 'f = fopen("squares.txt", "r");'),
      'ofstream out("squares.txt");\nfor (int i = 1; i <= 5; i++) {\n    out << i * i << "\\n";\n}\nout.close();\n' + cpp_lines("squares.txt", "cout << line << endl;"),
      'try (PrintWriter out = new PrintWriter(new FileWriter("squares.txt"))) {\n    for (int i = 1; i <= 5; i++) {\n        out.println(i * i);\n    }\n}\n' + java_lines("squares.txt", "System.out.println(line);"),
      FS + 'let text = "";\nfor (let i = 1; i <= 5; i++) {\n    text += i * i + "\\n";\n}\nfs.writeFileSync("squares.txt", text);\nconsole.log(fs.readFileSync("squares.txt", "utf8").trim());',
      start=('for (int i = 1; i <= 5; i++) {\n    printf("%d\\n", i * i);\n}\nprintf("done\\n");', 'for (int i = 1; i <= 5; i++) {\n    cout << i * i << endl;\n}\ncout << "done" << endl;',
             'for (int i = 1; i <= 5; i++) {\n    System.out.println(i * i);\n}\nSystem.out.println("done");', 'for (let i = 1; i <= 5; i++) {\n    console.log(i * i);\n}\nconsole.log("done");'),
      hints={"c": ["fprintf(f, \"%d\\n\", ...) writes a number and a new line.", "Close the file, then open it again to read."], "cpp": ["out << i * i << \"\\n\" writes a number and a new line.", "Close the file before reading it back."],
             "java": ["out.println(i * i) writes a number and a new line.", "The try block closes the file before it is read."], "javascript": ["Build the text first, adding \"\\n\" after each number.", "writeFileSync needs text; a number is turned into text by + \"\\n\"."]},
      mistake={"c": "Forgetting the \\n, which puts all the numbers together.", "*": "Forgetting the new line, which puts all the numbers together."}, notes=N),
    # 8 total of numbers
    W('int total = 0, best = 0, first = 1;\n' + c_lines("numbers.txt", "int x = atoi(line);\ntotal += x;\nif (first || x > best) {\n    best = x;\n    first = 0;\n}") + 'printf("%d\\n%d\\n", total, best);',
      'vector<int> nums;\nint x;\nifstream in("numbers.txt");\nwhile (in >> x) {\n    nums.push_back(x);\n}\ncout << accumulate(nums.begin(), nums.end(), 0) << endl;\ncout << *max_element(nums.begin(), nums.end()) << endl;',
      'ArrayList<Integer> nums = new ArrayList<>();\n' + java_lines("numbers.txt", "nums.add(Integer.parseInt(line.trim()));") + 'int total = 0;\nfor (int x : nums) {\n    total += x;\n}\nSystem.out.println(total);\nSystem.out.println(Collections.max(nums));',
      js_lines("numbers.txt") + 'const nums = lines.map(Number);\nconsole.log(nums.reduce((a, b) => a + b, 0));\nconsole.log(Math.max(...nums));',
      hints={"c": ["atoi turns a line into a number; it stops at the new line.", "Start best at the first number."], "cpp": ["in >> x reads the numbers one by one, skipping the new lines.", "accumulate adds them; max_element finds the biggest."],
             "java": ["Integer.parseInt turns each line into a number.", "Collections.max finds the biggest."], "javascript": ["map(Number) turns the lines into numbers.", "Math.max(...nums) finds the biggest."]},
      mistake={"*": "Adding the lines as text, which joins them.", "c": "Starting best at 0, which is wrong if every number is negative."}, notes=N),
    # 9 top student
    W('char bestName[50] = "";\nint best = -1;\n' + c_lines("marks.txt", 'char name[50];\nint m;\nsscanf(line, "%49s %d", name, &m);\nif (m > best) {\n    best = m;\n    strcpy(bestName, name);\n}') + 'printf("%s %d\\n", bestName, best);',
      'string bestName, name;\nint best = -1, m;\nifstream in("marks.txt");\nwhile (in >> name >> m) {\n    if (m > best) {\n        best = m;\n        bestName = name;\n    }\n}\ncout << bestName << " " << best << endl;',
      'String bestName = "";\nint best = -1;\n' + java_lines("marks.txt", 'String[] parts = line.split(" ");\nint m = Integer.parseInt(parts[1]);\nif (m > best) {\n    best = m;\n    bestName = parts[0];\n}') + 'System.out.println(bestName + " " + best);',
      js_lines("marks.txt") + 'let bestName = "";\nlet best = -1;\nfor (const line of lines) {\n    const [name, m] = line.split(" ");\n    if (Number(m) > best) {\n        best = Number(m);\n        bestName = name;\n    }\n}\nconsole.log(bestName + " " + best);',
      hints={"c": ["sscanf reads a name and a number out of the line.", "Keep the best so far."], "cpp": ["in >> name >> m reads one line's two values.", "Keep the best so far."],
             "*": ["Split each line into a name and marks.", "Keep the best so far."]},
      mistake={"*": "Comparing the marks as text, where \"9\" is bigger than \"10\".", "c": "Copying the name with =, which does not copy text in C."}, notes=N),
    # 10 copy in capitals
    W('FILE *src = fopen("poem.txt", "r");\nFILE *dst = fopen("loud.txt", "w");\nint ch;\nwhile ((ch = fgetc(src)) != EOF) {\n    fputc(toupper(ch), dst);\n}\nfclose(src);\nfclose(dst);\n' + c_lines("loud.txt", 'printf("%s\\n", line);'),
      'ifstream src("poem.txt");\nofstream dst("loud.txt");\nchar ch;\nwhile (src.get(ch)) {\n    dst << (char) toupper(ch);\n}\nsrc.close();\ndst.close();\n' + cpp_lines("loud.txt", "cout << line << endl;"),
      'try (BufferedReader src = new BufferedReader(new FileReader("poem.txt")); PrintWriter dst = new PrintWriter(new FileWriter("loud.txt"))) {\n    String line;\n    while ((line = src.readLine()) != null) {\n        dst.println(line.toUpperCase());\n    }\n}\n' + java_lines("loud.txt", "System.out.println(line);"),
      FS + 'const text = fs.readFileSync("poem.txt", "utf8");\nfs.writeFileSync("loud.txt", text.toUpperCase());\nconsole.log(fs.readFileSync("loud.txt", "utf8").trim());',
      hints={"c": ["fgetc reads one character; EOF means the end.", "toupper changes a small letter to a capital."], "cpp": ["src.get(ch) reads one character at a time.", "toupper changes a small letter to a capital."],
             "java": ["One try can open both files.", "toUpperCase gives the line in capitals."], "javascript": ["Read the whole text, change it, then write it.", "toUpperCase gives the text in capitals."]},
      mistake={"*": "Writing to poem.txt itself while still reading it.", "c": "Storing fgetc's result in a char, which cannot always tell EOF from a real character."},
      notes={"c": N["c"] + " fgetc reads one character and gives EOF at the end.", "cpp": N["cpp"], "java": "One try (...; ...) can open two files, and closes both.", "javascript": N["javascript"]}),
    # 11 save input lines
    W('int n;\nscanf("%d ", &n);\nFILE *f = fopen("saved.txt", "w");\nfor (int i = 0; i < n; i++) {\n    char text[200];\n    fgets(text, sizeof text, stdin);\n    text[strcspn(text, "\\n")] = \'\\0\';\n    fprintf(f, "%s\\n", text);\n}\nfclose(f);\n'
      + c_lines("saved.txt", 'printf("%s %d\\n", line, (int) strlen(line));').replace('FILE *f = fopen("saved.txt", "r");', 'f = fopen("saved.txt", "r");'),
      'int n;\ncin >> n;\nstring text;\ngetline(cin, text);\nofstream out("saved.txt");\nfor (int i = 0; i < n; i++) {\n    getline(cin, text);\n    out << text << "\\n";\n}\nout.close();\n' + cpp_lines("saved.txt", 'cout << line << " " << line.size() << endl;'),
      'Scanner sc = new Scanner(System.in);\nint n = Integer.parseInt(sc.nextLine().trim());\ntry (PrintWriter out = new PrintWriter(new FileWriter("saved.txt"))) {\n    for (int i = 0; i < n; i++) {\n        out.println(sc.nextLine());\n    }\n}\n' + java_lines("saved.txt", 'System.out.println(line + " " + line.length());'),
      JS_LINES + '\n' + FS + 'const n = Number(lines[0]);\nlet text = "";\nfor (let i = 1; i <= n; i++) {\n    text += lines[i] + "\\n";\n}\nfs.writeFileSync("saved.txt", text);\nfor (const line of fs.readFileSync("saved.txt", "utf8").trim().split("\\n")) {\n    console.log(line + " " + line.length);\n}',
      hints={"c": ["fgets reads a whole input line; the space in \"%d \" skips the end of the first line.", "Write each line with \"\\n\" after it."], "cpp": ["After cin >> n, one getline reads the rest of that line.", "Write each line with \"\\n\" after it."],
             "java": ["Read every input line with nextLine.", "println writes each line with its new line."], "javascript": ["The input lines are in lines; the file lines come from readFileSync.", "Add \"\\n\" after each line you write."]},
      mistake={"c": "Measuring the line before the new line is removed, which counts it too.", "*": "Measuring the line with its new line, which counts one too many."}, notes=N),
    # 12 filter to a new file
    W('FILE *out = fopen("evens.txt", "w");\nint count = 0;\n' + c_lines("numbers.txt", "int x = atoi(line);\nif (x > 0 && x % 2 == 0) {\n    fprintf(out, \"%d\\n\", x);\n    count++;\n}") + 'fclose(out);\nprintf("%d\\n", count);\nint first = 1;\n'
      + "{\n" + "\n".join("    " + x if x else x for x in c_lines("evens.txt", 'printf(first ? "%s" : " %s", line);\nfirst = 0;', var="g").rstrip("\n").split("\n")) + '\n}\nprintf("\\n");',
      'ifstream in("numbers.txt");\nofstream out("evens.txt");\nint x, count = 0;\nwhile (in >> x) {\n    if (x > 0 && x % 2 == 0) {\n        out << x << "\\n";\n        count++;\n    }\n}\nout.close();\ncout << count << endl;\nifstream back("evens.txt");\nstring w, joined;\nwhile (back >> w) {\n    joined += (joined == "" ? "" : " ") + w;\n}\ncout << joined << endl;',
      'int count = 0;\ntry (PrintWriter out = new PrintWriter(new FileWriter("evens.txt"))) {\n' + "\n".join("    " + x if x else x for x in java_lines("numbers.txt", "int x = Integer.parseInt(line.trim());\nif (x > 0 && x % 2 == 0) {\n    out.println(x);\n    count++;\n}").split("\n")) + '}\nSystem.out.println(count);\nArrayList<String> back = new ArrayList<>();\n'
      + java_lines("evens.txt", "back.add(line);", var="again") + 'System.out.println(String.join(" ", back));',
      js_lines("numbers.txt") + 'const evens = lines.map(Number).filter((x) => x > 0 && x % 2 === 0);\nfs.writeFileSync("evens.txt", evens.map((x) => x + "\\n").join(""));\nconsole.log(evens.length);\nconsole.log(fs.readFileSync("evens.txt", "utf8").trim().split("\\n").join(" "));',
      hints={"*": ["Keep only the numbers that are above 0 and even.", "Read evens.txt back and join its lines with spaces."]},
      mistake="Counting -4 as a positive even number.", notes=N),
]

# Fix the mode: the starter opens the file for writing instead of adding
_MODE = {"c": ('fopen("marks.txt", "a")', 'fopen("marks.txt", "w")'), "cpp": ('ofstream out("marks.txt", ios::app);', 'ofstream out("marks.txt");'),
         "java": ('new FileWriter("marks.txt", true)', 'new FileWriter("marks.txt")'), "javascript": ('fs.appendFileSync("marks.txt"', 'fs.writeFileSync("marks.txt"')}
PROBLEMS[3]["start"] = {lang: PROBLEMS[3]["code"][lang].replace(*_MODE[lang]) for lang in LANGS}
