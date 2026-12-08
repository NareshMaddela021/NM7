from kit import JS_LINES, LANGS, X, bug, line_of, predict, whole

SC = "Scanner sc = new Scanner(System.in);\n"


def mk(lang, v):
    """A main body, (top, body), or for Java ("", body, classes) with the classes after Main."""
    if isinstance(v, tuple) and len(v) == 3:
        from kit import JAVA

        return JAVA(v[1].strip("\n"), top=v[0].strip("\n"), after=v[2].strip("\n") + "\n")
    return whole(lang, *v) if isinstance(v, tuple) else whole(lang, "", v)


def W(c, cpp, java, js, **kw):
    st = kw.get("start")
    if isinstance(st, tuple):
        kw["start"] = {lang: mk(lang, v) for lang, v in zip(LANGS, st)}
    return X(*[mk(lang, v) for lang, v in zip(LANGS, (c, cpp, java, js))], **kw)


def swap_in(v, old, new):
    """The same program shape with one piece of text replaced (it must be there)."""
    if isinstance(v, tuple):
        out = tuple(p.replace(old, new) if old in p else p for p in v)
        assert out != v, old
        return out
    assert old in v, old
    return v.replace(old, new)


def swaps(v, pairs):
    for old, new in pairs:
        v = swap_in(v, old, new)
    return v


JSL = JS_LINES + "\nlet pos = 0;\n"

LEARN = {
    "c": [
        "A mini project joins many small skills: input, loops, conditions, arrays, structs and functions.",
        "Plan first: what comes in, what must come out, and what steps turn one into the other.",
        "Split the work into small functions, each doing one job, and test each part as you go. C has no dictionary, so two arrays side by side (names and values) and a find function do that job.",
        "Read the exact output format carefully. The checker compares your text line by line, so spaces and new lines matter.",
        "When stuck, printf the values in the middle of the program to see where it goes wrong.",
    ],
    "cpp": [
        "A mini project joins many small skills: input, loops, conditions, vectors, maps and functions.",
        "Plan first: what comes in, what must come out, and what steps turn one into the other.",
        "Split the work into small functions, each doing one job, and test each part as you go.",
        "Read the exact output format carefully. The checker compares your text line by line, so spaces and new lines matter.",
        "When stuck, send the values to cout in the middle of the program to see where it goes wrong.",
    ],
    "java": [
        "A mini project joins many small skills: input, loops, conditions, lists, maps and methods.",
        "Plan first: what comes in, what must come out, and what steps turn one into the other.",
        "Split the work into small static methods, each doing one job, and test each part as you go.",
        "Read the exact output format carefully. The checker compares your text line by line, so spaces and new lines matter.",
        "When stuck, use System.out.println on the values in the middle of the program to see where it goes wrong.",
    ],
    "javascript": [
        "A mini project joins many small skills: input, loops, conditions, arrays, Maps and functions.",
        "Plan first: what comes in, what must come out, and what steps turn one into the other.",
        "Split the work into small functions, each doing one job, and test each part as you go.",
        "Read the exact output format carefully. The checker compares your text line by line, so spaces and new lines matter.",
        "When stuck, console.log the values in the middle of the program to see where it goes wrong.",
    ],
}

MENU = {
    "c": (r'''const char *names[] = {"tea", "samosa"};
int prices[] = {10, 15};

int priceOf(const char *item) {
    for (int i = 0; i < 2; i++) {
        if (strcmp(names[i], item) == 0) {
            return prices[i];
        }
    }
    return 0;
}

int menuTotal(const char *orders[], int n) {
    int total = 0;
    for (int i = 0; i < n; i++) {
        total += priceOf(orders[i]);
    }
    return total;
}''', r'''const char *orders[] = {"tea", "samosa", "tea"};
printf("%d\n", menuTotal(orders, 3));'''),
    "cpp": (r'''int menuTotal(vector<string> orders, map<string, int> prices) {
    int total = 0;
    for (string item : orders) {
        total += prices[item];
    }
    return total;
}''', r'''map<string, int> prices = {{"tea", 10}, {"samosa", 15}};
cout << menuTotal({"tea", "samosa", "tea"}, prices) << endl;'''),
    "java": (r'''static int menuTotal(String[] orders, Map<String, Integer> prices) {
    int total = 0;
    for (String item : orders) {
        total += prices.get(item);
    }
    return total;
}''', r'''Map<String, Integer> prices = new HashMap<>();
prices.put("tea", 10);
prices.put("samosa", 15);
System.out.println(menuTotal(new String[] {"tea", "samosa", "tea"}, prices));'''),
    "javascript": (r'''function menuTotal(orders, prices) {
    let total = 0;
    for (const item of orders) {
        total += prices.get(item);
    }
    return total;
}''', r'''const prices = new Map([["tea", 10], ["samosa", 15]]);
console.log(menuTotal(["tea", "samosa", "tea"], prices));'''),
}
EXAMPLE = {lang: mk(lang, MENU[lang]) for lang in LANGS}

_C1 = {
    "c": mk("c", r'''const char *names[] = {"Asha", "Ravi", "Asha"};
int asha = 0, ravi = 0;
for (int i = 0; i < 3; i++) {
    if (strcmp(names[i], "Asha") == 0) {
        asha++;
    } else {
        ravi++;
    }
}
printf("Asha %d Ravi %d\n", asha, ravi);'''),
    "cpp": mk("cpp", r'''map<string, int> scores;
for (string name : {"Asha", "Ravi", "Asha"}) {
    scores[name]++;
}
cout << "Asha " << scores["Asha"] << " Ravi " << scores["Ravi"] << endl;'''),
    "java": mk("java", r'''Map<String, Integer> scores = new HashMap<>();
for (String name : new String[] {"Asha", "Ravi", "Asha"}) {
    scores.put(name, scores.getOrDefault(name, 0) + 1);
}
System.out.println("Asha " + scores.get("Asha") + " Ravi " + scores.get("Ravi"));'''),
    "javascript": mk("javascript", r'''const scores = new Map();
for (const name of ["Asha", "Ravi", "Asha"]) {
    scores.set(name, (scores.get(name) || 0) + 1);
}
console.log("Asha " + scores.get("Asha") + " Ravi " + scores.get("Ravi"));'''),
}
_C2 = {
    "c": mk("c", (r'''char grade(int m) {
    return m >= 40 ? 'P' : 'F';
}''', r'''int marks[] = {50, 20, 40};
for (int i = 0; i < 3; i++) {
    printf("%c", grade(marks[i]));
}
printf("\n");''')),
    "cpp": mk("cpp", (r'''string grade(int m) {
    return m >= 40 ? "P" : "F";
}''', r'''string out = "";
for (int m : {50, 20, 40}) {
    out += grade(m);
}
cout << out << endl;''')),
    "java": mk("java", (r'''static String grade(int m) {
    return m >= 40 ? "P" : "F";
}''', r'''String out = "";
for (int m : new int[] {50, 20, 40}) {
    out += grade(m);
}
System.out.println(out);''')),
    "javascript": mk("javascript", r'''const grade = (m) => (m >= 40 ? "P" : "F");
console.log([50, 20, 40].map(grade).join(""));'''),
}
_C3 = {
    "c": mk("c", r'''const char *cmds[] = {"add a", "add b", "undo", "add c"};
char items[4];
int n = 0;
for (int i = 0; i < 4; i++) {
    if (strcmp(cmds[i], "undo") == 0) {
        n--;
    } else {
        items[n] = cmds[i][4];
        n++;
    }
}
for (int i = 0; i < n; i++) {
    printf(i > 0 ? " %c" : "%c", items[i]);
}
printf("\n");'''),
    "cpp": mk("cpp", r'''vector<string> items;
for (string cmd : {"add a", "add b", "undo", "add c"}) {
    if (cmd == "undo") {
        items.pop_back();
    } else {
        items.push_back(cmd.substr(4));
    }
}
for (int i = 0; i < (int) items.size(); i++) {
    cout << (i > 0 ? " " : "") << items[i];
}
cout << endl;'''),
    "java": mk("java", r'''ArrayList<String> items = new ArrayList<>();
for (String cmd : new String[] {"add a", "add b", "undo", "add c"}) {
    if (cmd.equals("undo")) {
        items.remove(items.size() - 1);
    } else {
        items.add(cmd.substring(4));
    }
}
System.out.println(String.join(" ", items));'''),
    "javascript": mk("javascript", r'''const items = [];
for (const cmd of ["add a", "add b", "undo", "add c"]) {
    if (cmd === "undo") {
        items.pop();
    } else {
        items.push(cmd.slice(4));
    }
}
console.log(items.join(" "));'''),
}
_B1 = {
    "c": mk("c", r'''char choice[20];
scanf("%19s", choice);
while (strcmp(choice, "quit") != 0) {
    printf("%s\n", choice);
}'''),
    "cpp": mk("cpp", r'''string choice;
cin >> choice;
while (choice != "quit") {
    cout << choice << endl;
}'''),
    "java": mk("java", SC + r'''String choice = sc.nextLine();
while (!choice.equals("quit")) {
    System.out.println(choice);
}'''),
    "javascript": mk("javascript", JS_LINES + r'''
const choice = lines[0];
while (choice !== "quit") {
    console.log(choice);
}'''),
}
_B1_READ = {"c": "scanf", "cpp": "cin", "java": "nextLine", "javascript": "lines[0]"}
_B1_CMP = {"c": "strcmp cannot compare text", "cpp": "!= cannot compare strings", "java": "equals cannot compare strings", "javascript": "!== cannot compare strings"}
_B1_OUT = {"c": "printf", "cpp": "cout", "java": "println", "javascript": "console.log"}
_B2 = {
    "c": mk("c", 'int price = 15;\nint qty = 3;\nint bill = price + qty;\nprintf("%d\\n", bill);'),
    "cpp": mk("cpp", "int price = 15;\nint qty = 3;\nint bill = price + qty;\ncout << bill << endl;"),
    "java": mk("java", "int price = 15;\nint qty = 3;\nint bill = price + qty;\nSystem.out.println(bill);"),
    "javascript": mk("javascript", "const price = 15;\nconst qty = 3;\nconst bill = price + qty;\nconsole.log(bill);"),
}
_B2_MARK = {"c": "printf", "cpp": "cout", "java": "println", "javascript": "console.log"}

CHECKPOINT = {
    lang: [
        predict("What does this print?", _C1[lang], ["Asha 2 Ravi 1", "Asha 1 Ravi 1", "Asha 3 Ravi 0", "An error"], 0,
                {"c": "Each name adds 1 to its own counter; Asha comes twice."}.get(lang, "Each name adds 1 to its own count; Asha comes twice.")),
        predict("What does this print?", _C2[lang], ["PFP", "PFF", "FPP", "PPP"], 0, "40 counts as a pass because the check is 40 or more."),
        predict("What does this print?", _C3[lang], ["a c", "a b c", "b c", "c"], 0, "undo takes away the last item added, which is b."),
        bug("This menu should repeat until the user types quit, but it never ends. What is wrong?", _B1[lang],
            [f"The input is read once, before the loop, so choice never changes inside it", _B1_CMP[lang], f"{_B1_OUT[lang]} must come first", "Nothing is wrong"], 0,
            "Each turn of the loop must read a new choice; here the same one is printed forever."),
        bug("The bill should be 45 for 3 items at 15. Which line has the bug?", _B2[lang],
            [line_of(_B2[lang], m) for m in ("price = 15", "qty = 3", "price + qty", _B2_MARK[lang])], 2, "The bill needs price times qty, not price plus qty."),
    ]
    for lang in LANGS
}

# 1 number guessing judge
GUESS = {
    "c": r'''int secret, guess, tries = 0;
scanf("%d", &secret);
while (1) {
    scanf("%d", &guess);
    tries++;
    if (guess < secret) {
        printf("Too low\n");
    } else if (guess > secret) {
        printf("Too high\n");
    } else {
        printf("Correct in %d guesses\n", tries);
        break;
    }
}''',
    "cpp": r'''int secret, guess, tries = 0;
cin >> secret;
while (true) {
    cin >> guess;
    tries++;
    if (guess < secret) {
        cout << "Too low" << endl;
    } else if (guess > secret) {
        cout << "Too high" << endl;
    } else {
        cout << "Correct in " << tries << " guesses" << endl;
        break;
    }
}''',
    "java": SC + r'''int secret = sc.nextInt();
int tries = 0;
while (true) {
    int guess = sc.nextInt();
    tries++;
    if (guess < secret) {
        System.out.println("Too low");
    } else if (guess > secret) {
        System.out.println("Too high");
    } else {
        System.out.println("Correct in " + tries + " guesses");
        break;
    }
}''',
    "javascript": JS_LINES + r'''
const secret = Number(lines[0]);
let tries = 0;
while (true) {
    const guess = Number(lines[tries + 1]);
    tries++;
    if (guess < secret) {
        console.log("Too low");
    } else if (guess > secret) {
        console.log("Too high");
    } else {
        console.log("Correct in " + tries + " guesses");
        break;
    }
}''',
}

# 2 canteen bill (two bugs)
BILL = {
    "c": (r'''const char *names[] = {"tea", "coffee", "samosa"};
int prices[] = {10, 20, 15};

int priceOf(const char *item) {
    for (int i = 0; i < 3; i++) {
        if (strcmp(names[i], item) == 0) {
            return prices[i];
        }
    }
    return 0;
}''', r'''char item[50], qty[10];
int total = 0;
while (scanf("%49s", item) == 1 && strcmp(item, "done") != 0) {
    scanf("%9s", qty);
    int cost = priceOf(item) * atoi(qty);
    printf("%s %d\n", item, cost);
    total += cost;
}
printf("Total %d\n", total);'''),
    "cpp": r'''map<string, int> prices = {{"tea", 10}, {"coffee", 20}, {"samosa", 15}};
string item, qty;
int total = 0;
while (cin >> item && item != "done") {
    cin >> qty;
    int cost = prices[item] * stoi(qty);
    cout << item << " " << cost << endl;
    total += cost;
}
cout << "Total " << total << endl;''',
    "java": SC + r'''Map<String, Integer> prices = Map.of("tea", 10, "coffee", 20, "samosa", 15);
int total = 0;
while (true) {
    String line = sc.nextLine();
    if (line.equals("done")) {
        break;
    }
    String[] parts = line.split(" ");
    int cost = prices.get(parts[0]) * Integer.parseInt(parts[1]);
    System.out.println(parts[0] + " " + cost);
    total += cost;
}
System.out.println("Total " + total);''',
    "javascript": JSL + r'''const prices = { tea: 10, coffee: 20, samosa: 15 };
let total = 0;
while (lines[pos] !== "done") {
    const [item, qty] = lines[pos++].split(" ");
    const cost = prices[item] * Number(qty);
    console.log(item + " " + cost);
    total += cost;
}
console.log("Total " + total);''',
}
_RESET = {"c": ('    scanf("%9s", qty);', '    total = 0;\n    scanf("%9s", qty);'), "cpp": ("    cin >> qty;", "    total = 0;\n    cin >> qty;"),
          "java": ("    String line = sc.nextLine();", "    total = 0;\n    String line = sc.nextLine();"),
          "javascript": ("    const [item, qty]", "    total = 0;\n    const [item, qty]")}
_BUG2 = {"c": ("atoi(qty)", "qty"), "cpp": ("stoi(qty)", "qty"), "java": ("Integer.parseInt(parts[1])", "parts[1]"), "javascript": ("prices[item] * Number(qty)", "prices.item * Number(qty)")}
BILL_START = tuple(swaps(BILL[lang], [_RESET[lang], _BUG2[lang]]) for lang in LANGS)

# 3 grade report with average
GRADE_C = r'''char grade(int m) {
    if (m >= 80) {
        return 'A';
    }
    if (m >= 60) {
        return 'B';
    }
    if (m >= 40) {
        return 'C';
    }
    return 'F';
}'''
GRADE_CPP = GRADE_C.replace("char grade", "string grade").replace("'", '"')
GRADE_JAVA = "static " + GRADE_C.replace("char grade", "String grade").replace("'", '"')
GRADE_JS = GRADE_C.replace("char grade(int m)", "function grade(m)").replace("'", '"')
GRADES = {
    "c": (GRADE_C, r'''int n;
scanf("%d", &n);
int total = 0;
for (int i = 0; i < n; i++) {
    char name[50];
    int m;
    scanf("%49s %d", name, &m);
    total += m;
    printf("%s %c\n", name, grade(m));
}
printf("Average %.1f\n", (double) total / n);'''),
    "cpp": (GRADE_CPP, r'''int n;
cin >> n;
int total = 0;
for (int i = 0; i < n; i++) {
    string name;
    int m;
    cin >> name >> m;
    total += m;
    cout << name << " " << grade(m) << endl;
}
cout << fixed << setprecision(1) << "Average " << (double) total / n << endl;'''),
    "java": (GRADE_JAVA, SC + r'''int n = sc.nextInt();
int total = 0;
for (int i = 0; i < n; i++) {
    String name = sc.next();
    int m = sc.nextInt();
    total += m;
    System.out.println(name + " " + grade(m));
}
System.out.println("Average " + String.format("%.1f", (double) total / n));'''),
    "javascript": (GRADE_JS, JS_LINES + r'''
const n = Number(lines[0]);
let total = 0;
for (let i = 1; i <= n; i++) {
    const [name, m] = lines[i].split(" ");
    total += Number(m);
    console.log(name + " " + grade(Number(m)));
}
console.log("Average " + (total / n).toFixed(1));'''),
}
_NO_AVG = {
    "c": [("int total = 0;\n", ""), ("    total += m;\n", ""), ('\nprintf("Average %.1f\\n", (double) total / n);', "")],
    "cpp": [("int total = 0;\n", ""), ("    total += m;\n", ""), ('\ncout << fixed << setprecision(1) << "Average " << (double) total / n << endl;', "")],
    "java": [("int total = 0;\n", ""), ("    total += m;\n", ""), ('\nSystem.out.println("Average " + String.format("%.1f", (double) total / n));', "")],
    "javascript": [("let total = 0;\n", ""), ("    total += Number(m);\n", ""), ('\nconsole.log("Average " + (total / n).toFixed(1));', "")],
}
GRADES_START = tuple(swaps(GRADES[lang], _NO_AVG[lang]) for lang in LANGS)

# 4 to-do list
TODO = {
    "c": (r'''char tasks[100][200];
int n = 0;

void removeTask(int k) {
    for (int i = k; i < n - 1; i++) {
        strcpy(tasks[i], tasks[i + 1]);
    }
    n--;
}''', r'''char line[220];
while (fgets(line, sizeof line, stdin) != NULL) {
    line[strcspn(line, "\n")] = '\0';
    if (strcmp(line, "quit") == 0) {
        break;
    }
    if (strncmp(line, "add ", 4) == 0) {
        strcpy(tasks[n], line + 4);
        n++;
    } else if (strncmp(line, "done ", 5) == 0) {
        int k = atoi(line + 5);
        if (k >= 1 && k <= n) {
            removeTask(k - 1);
        }
    } else if (strcmp(line, "list") == 0) {
        if (n == 0) {
            printf("No tasks\n");
        }
        for (int i = 0; i < n; i++) {
            printf("%d. %s\n", i + 1, tasks[i]);
        }
    }
}'''),
    "cpp": r'''vector<string> tasks;
string line;
while (getline(cin, line) && line != "quit") {
    int space = line.find(' ');
    string cmd = line.substr(0, space);
    string rest = space == -1 ? "" : line.substr(space + 1);
    if (cmd == "add") {
        tasks.push_back(rest);
    } else if (cmd == "done") {
        int k = stoi(rest);
        if (k >= 1 && k <= (int) tasks.size()) {
            tasks.erase(tasks.begin() + k - 1);
        }
    } else if (cmd == "list") {
        if (tasks.empty()) {
            cout << "No tasks" << endl;
        }
        for (int i = 0; i < (int) tasks.size(); i++) {
            cout << i + 1 << ". " << tasks[i] << endl;
        }
    }
}''',
    "java": SC + r'''ArrayList<String> tasks = new ArrayList<>();
while (true) {
    String line = sc.nextLine();
    if (line.equals("quit")) {
        break;
    }
    int space = line.indexOf(' ');
    String cmd = space == -1 ? line : line.substring(0, space);
    String rest = space == -1 ? "" : line.substring(space + 1);
    if (cmd.equals("add")) {
        tasks.add(rest);
    } else if (cmd.equals("done")) {
        int k = Integer.parseInt(rest);
        if (k >= 1 && k <= tasks.size()) {
            tasks.remove(k - 1);
        }
    } else if (cmd.equals("list")) {
        if (tasks.isEmpty()) {
            System.out.println("No tasks");
        }
        for (int i = 0; i < tasks.size(); i++) {
            System.out.println((i + 1) + ". " + tasks.get(i));
        }
    }
}''',
    "javascript": JSL + r'''const tasks = [];
while (lines[pos] !== "quit") {
    const line = lines[pos++];
    const space = line.indexOf(" ");
    const cmd = space === -1 ? line : line.slice(0, space);
    const rest = space === -1 ? "" : line.slice(space + 1);
    if (cmd === "add") {
        tasks.push(rest);
    } else if (cmd === "done") {
        const k = Number(rest);
        if (k >= 1 && k <= tasks.length) {
            tasks.splice(k - 1, 1);
        }
    } else if (cmd === "list") {
        if (tasks.length === 0) {
            console.log("No tasks");
        }
        tasks.forEach((t, i) => console.log(i + 1 + ". " + t));
    }
}''',
}

# 5 marks analyser
MARKS = {
    "c": r'''int n;
scanf("%d", &n);
char names[100][50];
int marks[100];
int total = 0, top = 0, passed = 0;
for (int i = 0; i < n; i++) {
    scanf("%49s %d", names[i], &marks[i]);
    total += marks[i];
    if (marks[i] > marks[top]) {
        top = i;
    }
    if (marks[i] >= 40) {
        passed++;
    }
}
double avg = (double) total / n;
printf("Top: %s %d\n", names[top], marks[top]);
printf("Average: %.1f\n", avg);
printf("Passed: %d\n", passed);
printf("Below average:");
int any = 0;
for (int i = 0; i < n; i++) {
    if (marks[i] < avg) {
        printf(" %s", names[i]);
        any = 1;
    }
}
printf(any ? "\n" : " none\n");''',
    "cpp": r'''int n;
cin >> n;
vector<string> names(n);
vector<int> marks(n);
int total = 0, top = 0, passed = 0;
for (int i = 0; i < n; i++) {
    cin >> names[i] >> marks[i];
    total += marks[i];
    if (marks[i] > marks[top]) {
        top = i;
    }
    if (marks[i] >= 40) {
        passed++;
    }
}
double avg = (double) total / n;
string below = "";
for (int i = 0; i < n; i++) {
    if (marks[i] < avg) {
        below += (below == "" ? "" : " ") + names[i];
    }
}
cout << "Top: " << names[top] << " " << marks[top] << endl;
cout << fixed << setprecision(1) << "Average: " << avg << endl;
cout << "Passed: " << passed << endl;
cout << "Below average: " << (below == "" ? "none" : below) << endl;''',
    "java": SC + r'''int n = sc.nextInt();
String[] names = new String[n];
int[] marks = new int[n];
int total = 0, top = 0, passed = 0;
for (int i = 0; i < n; i++) {
    names[i] = sc.next();
    marks[i] = sc.nextInt();
    total += marks[i];
    if (marks[i] > marks[top]) {
        top = i;
    }
    if (marks[i] >= 40) {
        passed++;
    }
}
double avg = (double) total / n;
ArrayList<String> below = new ArrayList<>();
for (int i = 0; i < n; i++) {
    if (marks[i] < avg) {
        below.add(names[i]);
    }
}
System.out.println("Top: " + names[top] + " " + marks[top]);
System.out.println("Average: " + String.format("%.1f", avg));
System.out.println("Passed: " + passed);
System.out.println("Below average: " + (below.isEmpty() ? "none" : String.join(" ", below)));''',
    "javascript": JS_LINES + r'''
const n = Number(lines[0]);
const rows = [];
for (let i = 1; i <= n; i++) {
    const [name, m] = lines[i].split(" ");
    rows.push({ name, marks: Number(m) });
}
let top = rows[0];
for (const r of rows) {
    if (r.marks > top.marks) {
        top = r;
    }
}
const avg = rows.reduce((sum, r) => sum + r.marks, 0) / n;
const passed = rows.filter((r) => r.marks >= 40).length;
const below = rows.filter((r) => r.marks < avg).map((r) => r.name);
console.log("Top: " + top.name + " " + top.marks);
console.log("Average: " + avg.toFixed(1));
console.log("Passed: " + passed);
console.log("Below average: " + (below.length > 0 ? below.join(" ") : "none"));''',
}

# 6 simple ATM
ATM = {
    "c": r'''char line[100], pin[20];
int balance;
fgets(line, sizeof line, stdin);
balance = atoi(line);
fgets(line, sizeof line, stdin);
sscanf(line, "%19s", pin);
bool unlocked = false;
int wrong = 0;
while (fgets(line, sizeof line, stdin) != NULL) {
    char cmd[20], arg[20] = "";
    sscanf(line, "%19s %19s", cmd, arg);
    if (strcmp(cmd, "exit") == 0) {
        break;
    }
    if (strcmp(cmd, "pin") == 0) {
        if (strcmp(arg, pin) == 0) {
            unlocked = true;
        } else {
            wrong++;
            printf("Wrong PIN\n");
            if (wrong == 3) {
                printf("Card blocked\n");
                break;
            }
        }
    } else if (!unlocked) {
        printf("Locked\n");
    } else if (strcmp(cmd, "balance") == 0) {
        printf("Balance %d\n", balance);
    } else if (strcmp(cmd, "deposit") == 0) {
        balance += atoi(arg);
    } else if (strcmp(cmd, "withdraw") == 0) {
        int n = atoi(arg);
        if (n > balance) {
            printf("Insufficient funds\n");
        } else {
            balance -= n;
        }
    }
}''',
    "cpp": r'''string line, pin;
getline(cin, line);
int balance = stoi(line);
getline(cin, pin);
bool unlocked = false;
int wrong = 0;
while (getline(cin, line)) {
    stringstream ss(line);
    string cmd, arg;
    ss >> cmd >> arg;
    if (cmd == "exit") {
        break;
    }
    if (cmd == "pin") {
        if (arg == pin) {
            unlocked = true;
        } else {
            wrong++;
            cout << "Wrong PIN" << endl;
            if (wrong == 3) {
                cout << "Card blocked" << endl;
                break;
            }
        }
    } else if (!unlocked) {
        cout << "Locked" << endl;
    } else if (cmd == "balance") {
        cout << "Balance " << balance << endl;
    } else if (cmd == "deposit") {
        balance += stoi(arg);
    } else if (cmd == "withdraw") {
        int n = stoi(arg);
        if (n > balance) {
            cout << "Insufficient funds" << endl;
        } else {
            balance -= n;
        }
    }
}''',
    "java": SC + r'''int balance = Integer.parseInt(sc.nextLine().trim());
String pin = sc.nextLine().trim();
boolean unlocked = false;
int wrong = 0;
while (sc.hasNextLine()) {
    String[] parts = sc.nextLine().split(" ");
    String cmd = parts[0];
    if (cmd.equals("exit")) {
        break;
    }
    if (cmd.equals("pin")) {
        if (parts[1].equals(pin)) {
            unlocked = true;
        } else {
            wrong++;
            System.out.println("Wrong PIN");
            if (wrong == 3) {
                System.out.println("Card blocked");
                break;
            }
        }
    } else if (!unlocked) {
        System.out.println("Locked");
    } else if (cmd.equals("balance")) {
        System.out.println("Balance " + balance);
    } else if (cmd.equals("deposit")) {
        balance += Integer.parseInt(parts[1]);
    } else if (cmd.equals("withdraw")) {
        int n = Integer.parseInt(parts[1]);
        if (n > balance) {
            System.out.println("Insufficient funds");
        } else {
            balance -= n;
        }
    }
}''',
    "javascript": JS_LINES + r'''
let balance = Number(lines[0]);
const pin = lines[1].trim();
let unlocked = false;
let wrong = 0;
for (let i = 2; i < lines.length && lines[i] !== ""; i++) {
    const [cmd, arg] = lines[i].split(" ");
    if (cmd === "exit") {
        break;
    }
    if (cmd === "pin") {
        if (arg === pin) {
            unlocked = true;
        } else {
            wrong++;
            console.log("Wrong PIN");
            if (wrong === 3) {
                console.log("Card blocked");
                break;
            }
        }
    } else if (!unlocked) {
        console.log("Locked");
    } else if (cmd === "balance") {
        console.log("Balance " + balance);
    } else if (cmd === "deposit") {
        balance += Number(arg);
    } else if (cmd === "withdraw") {
        const n = Number(arg);
        if (n > balance) {
            console.log("Insufficient funds");
        } else {
            balance -= n;
        }
    }
}''',
}

# 7 word statistics
WORDS = {
    "c": (r'''char words[1000][50];
int counts[1000];
int nw = 0;

int find(const char *w) {
    for (int i = 0; i < nw; i++) {
        if (strcmp(words[i], w) == 0) {
            return i;
        }
    }
    return -1;
}

void swapAt(int a, int b) {
    if (a == b) {
        return;
    }
    char word[50];
    strcpy(word, words[a]);
    strcpy(words[a], words[b]);
    strcpy(words[b], word);
    int c = counts[a];
    counts[a] = counts[b];
    counts[b] = c;
}''', r'''char line[1000];
int lines = 0, total = 0, chars = 0;
while (fgets(line, sizeof line, stdin) != NULL) {
    line[strcspn(line, "\n")] = '\0';
    if (strcmp(line, "END") == 0) {
        break;
    }
    lines++;
    chars += strlen(line);
    for (int i = 0; line[i] != '\0'; i++) {
        line[i] = tolower(line[i]);
    }
    char *w = strtok(line, " ");
    while (w != NULL) {
        total++;
        int k = find(w);
        if (k == -1) {
            strcpy(words[nw], w);
            counts[nw] = 0;
            k = nw;
            nw++;
        }
        counts[k]++;
        w = strtok(NULL, " ");
    }
}
printf("%d\n%d\n%d\n", lines, total, chars);
for (int r = 0; r < 3 && r < nw; r++) {
    int best = r;
    for (int i = r + 1; i < nw; i++) {
        if (counts[i] > counts[best] || (counts[i] == counts[best] && strcmp(words[i], words[best]) < 0)) {
            best = i;
        }
    }
    swapAt(r, best);
    printf("%s %d\n", words[r], counts[r]);
}'''),
    "cpp": r'''map<string, int> counts;
string line;
int lines = 0, total = 0, chars = 0;
while (getline(cin, line) && line != "END") {
    lines++;
    chars += line.size();
    for (char& ch : line) {
        ch = tolower(ch);
    }
    stringstream ss(line);
    string w;
    while (ss >> w) {
        counts[w]++;
        total++;
    }
}
vector<pair<string, int>> order(counts.begin(), counts.end());
stable_sort(order.begin(), order.end(), [](pair<string, int> a, pair<string, int> b) {
    return a.second > b.second;
});
cout << lines << endl << total << endl << chars << endl;
for (int i = 0; i < 3 && i < (int) order.size(); i++) {
    cout << order[i].first << " " << order[i].second << endl;
}''',
    "java": SC + r'''Map<String, Integer> counts = new HashMap<>();
int lines = 0, total = 0, chars = 0;
while (true) {
    String line = sc.nextLine();
    if (line.equals("END")) {
        break;
    }
    lines++;
    chars += line.length();
    for (String w : line.toLowerCase().split(" ")) {
        if (!w.isEmpty()) {
            counts.put(w, counts.getOrDefault(w, 0) + 1);
            total++;
        }
    }
}
ArrayList<String> order = new ArrayList<>(counts.keySet());
order.sort((a, b) -> {
    int d = counts.get(b) - counts.get(a);
    return d != 0 ? d : a.compareTo(b);
});
System.out.println(lines);
System.out.println(total);
System.out.println(chars);
for (int i = 0; i < 3 && i < order.size(); i++) {
    System.out.println(order.get(i) + " " + counts.get(order.get(i)));
}''',
    "javascript": JSL + r'''const counts = new Map();
let total = 0;
let chars = 0;
while (lines[pos] !== "END") {
    const line = lines[pos++];
    chars += line.length;
    for (const w of line.toLowerCase().split(" ").filter((x) => x !== "")) {
        counts.set(w, (counts.get(w) || 0) + 1);
        total++;
    }
}
const order = [...counts.keys()].sort((a, b) => counts.get(b) - counts.get(a) || (a < b ? -1 : 1));
console.log(pos);
console.log(total);
console.log(chars);
for (const w of order.slice(0, 3)) {
    console.log(w + " " + counts.get(w));
}''',
}

# 8 tic-tac-toe judge
TTT = {
    "c": (r'''char lines[8][4];

bool has(const char *three) {
    for (int i = 0; i < 8; i++) {
        if (strcmp(lines[i], three) == 0) {
            return true;
        }
    }
    return false;
}''', r'''char b[3][4];
for (int i = 0; i < 3; i++) {
    scanf("%3s", b[i]);
}
for (int i = 0; i < 3; i++) {
    strcpy(lines[2 * i], b[i]);
    char col[4] = {b[0][i], b[1][i], b[2][i], '\0'};
    strcpy(lines[2 * i + 1], col);
}
char d1[4] = {b[0][0], b[1][1], b[2][2], '\0'};
char d2[4] = {b[0][2], b[1][1], b[2][0], '\0'};
strcpy(lines[6], d1);
strcpy(lines[7], d2);
if (has("XXX")) {
    printf("X wins\n");
} else if (has("OOO")) {
    printf("O wins\n");
} else if (strchr(b[0], '.') || strchr(b[1], '.') || strchr(b[2], '.')) {
    printf("Playing\n");
} else {
    printf("Draw\n");
}'''),
    "cpp": r'''vector<string> b(3);
for (int i = 0; i < 3; i++) {
    cin >> b[i];
}
vector<string> lines;
for (int i = 0; i < 3; i++) {
    lines.push_back(b[i]);
    lines.push_back(string() + b[0][i] + b[1][i] + b[2][i]);
}
lines.push_back(string() + b[0][0] + b[1][1] + b[2][2]);
lines.push_back(string() + b[0][2] + b[1][1] + b[2][0]);
auto has = [&](string three) {
    return find(lines.begin(), lines.end(), three) != lines.end();
};
if (has("XXX")) {
    cout << "X wins" << endl;
} else if (has("OOO")) {
    cout << "O wins" << endl;
} else if ((b[0] + b[1] + b[2]).find('.') != string::npos) {
    cout << "Playing" << endl;
} else {
    cout << "Draw" << endl;
}''',
    "java": SC + r'''String[] b = {sc.next(), sc.next(), sc.next()};
ArrayList<String> lines = new ArrayList<>();
for (int i = 0; i < 3; i++) {
    lines.add(b[i]);
    lines.add("" + b[0].charAt(i) + b[1].charAt(i) + b[2].charAt(i));
}
lines.add("" + b[0].charAt(0) + b[1].charAt(1) + b[2].charAt(2));
lines.add("" + b[0].charAt(2) + b[1].charAt(1) + b[2].charAt(0));
if (lines.contains("XXX")) {
    System.out.println("X wins");
} else if (lines.contains("OOO")) {
    System.out.println("O wins");
} else if ((b[0] + b[1] + b[2]).contains(".")) {
    System.out.println("Playing");
} else {
    System.out.println("Draw");
}''',
    "javascript": JS_LINES + r'''
const b = lines.slice(0, 3).map((row) => row.trim());
const all = [];
for (let i = 0; i < 3; i++) {
    all.push(b[i]);
    all.push(b[0][i] + b[1][i] + b[2][i]);
}
all.push(b[0][0] + b[1][1] + b[2][2]);
all.push(b[0][2] + b[1][1] + b[2][0]);
if (all.includes("XXX")) {
    console.log("X wins");
} else if (all.includes("OOO")) {
    console.log("O wins");
} else if (b.some((row) => row.includes("."))) {
    console.log("Playing");
} else {
    console.log("Draw");
}''',
}

# 9 train ticket booking
TRAIN = {
    "c": (r'''char seats[101][50];
char waiting[100][50];
int nw = 0;

void removeWaiting(int k) {
    for (int i = k; i < nw - 1; i++) {
        strcpy(waiting[i], waiting[i + 1]);
    }
    nw--;
}''', r'''int n;
scanf("%d", &n);
for (int s = 1; s <= n; s++) {
    seats[s][0] = '\0';
}
char cmd[20], name[50];
while (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {
    if (strcmp(cmd, "show") == 0) {
        int any = 0;
        for (int s = 1; s <= n; s++) {
            if (seats[s][0] != '\0') {
                printf(any ? " %d:%s" : "%d:%s", s, seats[s]);
                any = 1;
            }
        }
        printf(any ? "\n" : "empty\n");
        continue;
    }
    scanf("%49s", name);
    if (strcmp(cmd, "book") == 0) {
        int s = 1;
        while (s <= n && seats[s][0] != '\0') {
            s++;
        }
        if (s <= n) {
            strcpy(seats[s], name);
            printf("%s seat %d\n", name, s);
        } else {
            strcpy(waiting[nw], name);
            nw++;
            printf("%s waiting\n", name);
        }
    } else {
        for (int i = 0; i < nw; i++) {
            if (strcmp(waiting[i], name) == 0) {
                removeWaiting(i);
                break;
            }
        }
        for (int s = 1; s <= n; s++) {
            if (strcmp(seats[s], name) == 0) {
                seats[s][0] = '\0';
                if (nw > 0) {
                    strcpy(seats[s], waiting[0]);
                    removeWaiting(0);
                    printf("%s seat %d\n", seats[s], s);
                }
            }
        }
    }
}'''),
    "cpp": r'''int n;
cin >> n;
map<int, string> seats;
vector<string> waiting;
string cmd, name;
while (cin >> cmd && cmd != "end") {
    if (cmd == "show") {
        string out = "";
        for (auto& p : seats) {
            out += (out == "" ? "" : " ") + to_string(p.first) + ":" + p.second;
        }
        cout << (out == "" ? "empty" : out) << endl;
        continue;
    }
    cin >> name;
    if (cmd == "book") {
        int s = 1;
        while (s <= n && seats.count(s) > 0) {
            s++;
        }
        if (s <= n) {
            seats[s] = name;
            cout << name << " seat " << s << endl;
        } else {
            waiting.push_back(name);
            cout << name << " waiting" << endl;
        }
    } else {
        auto w = find(waiting.begin(), waiting.end(), name);
        if (w != waiting.end()) {
            waiting.erase(w);
        }
        for (int s = 1; s <= n; s++) {
            if (seats.count(s) > 0 && seats[s] == name) {
                seats.erase(s);
                if (!waiting.empty()) {
                    seats[s] = waiting[0];
                    waiting.erase(waiting.begin());
                    cout << seats[s] << " seat " << s << endl;
                }
            }
        }
    }
}''',
    "java": SC + r'''int n = sc.nextInt();
TreeMap<Integer, String> seats = new TreeMap<>();
ArrayList<String> waiting = new ArrayList<>();
while (true) {
    String cmd = sc.next();
    if (cmd.equals("end")) {
        break;
    }
    if (cmd.equals("show")) {
        ArrayList<String> out = new ArrayList<>();
        for (int s : seats.keySet()) {
            out.add(s + ":" + seats.get(s));
        }
        System.out.println(out.isEmpty() ? "empty" : String.join(" ", out));
        continue;
    }
    String name = sc.next();
    if (cmd.equals("book")) {
        int s = 1;
        while (s <= n && seats.containsKey(s)) {
            s++;
        }
        if (s <= n) {
            seats.put(s, name);
            System.out.println(name + " seat " + s);
        } else {
            waiting.add(name);
            System.out.println(name + " waiting");
        }
    } else {
        waiting.remove(name);
        for (int s = 1; s <= n; s++) {
            if (name.equals(seats.get(s))) {
                seats.remove(s);
                if (!waiting.isEmpty()) {
                    String next = waiting.remove(0);
                    seats.put(s, next);
                    System.out.println(next + " seat " + s);
                }
            }
        }
    }
}''',
    "javascript": JS_LINES + r'''
const n = Number(lines[0]);
const seats = new Map();
const waiting = [];
for (let pos = 1; lines[pos] !== "end"; pos++) {
    const [cmd, name] = lines[pos].split(" ");
    if (cmd === "show") {
        const booked = [...seats.keys()].sort((a, b) => a - b).map((s) => s + ":" + seats.get(s));
        console.log(booked.length > 0 ? booked.join(" ") : "empty");
    } else if (cmd === "book") {
        let s = 1;
        while (s <= n && seats.has(s)) {
            s++;
        }
        if (s <= n) {
            seats.set(s, name);
            console.log(name + " seat " + s);
        } else {
            waiting.push(name);
            console.log(name + " waiting");
        }
    } else {
        if (waiting.includes(name)) {
            waiting.splice(waiting.indexOf(name), 1);
        }
        for (let s = 1; s <= n; s++) {
            if (seats.get(s) === name) {
                seats.delete(s);
                if (waiting.length > 0) {
                    const next = waiting.shift();
                    seats.set(s, next);
                    console.log(next + " seat " + s);
                }
            }
        }
    }
}''',
}

# 10 student records with classes
RECORDS = {
    "c": (r'''struct Student {
    char name[50];
    char subjects[20][50];
    int marks[20];
    int n;
};

struct Student students[100];
int count = 0;

struct Student *findStudent(const char *name) {
    for (int i = 0; i < count; i++) {
        if (strcmp(students[i].name, name) == 0) {
            return &students[i];
        }
    }
    return NULL;
}

void add(struct Student *s, const char *subject, int m) {
    for (int i = 0; i < s->n; i++) {
        if (strcmp(s->subjects[i], subject) == 0) {
            s->marks[i] = m;
            return;
        }
    }
    strcpy(s->subjects[s->n], subject);
    s->marks[s->n] = m;
    s->n++;
}

double average(struct Student *s) {
    int total = 0;
    for (int i = 0; i < s->n; i++) {
        total += s->marks[i];
    }
    return (double) total / s->n;
}

const char *bestSubject(struct Student *s) {
    int best = 0;
    for (int i = 1; i < s->n; i++) {
        if (s->marks[i] > s->marks[best]) {
            best = i;
        }
    }
    return s->subjects[best];
}''', r'''char cmd[20], name[50], subject[50];
int m;
while (scanf("%19s", cmd) == 1 && strcmp(cmd, "end") != 0) {
    scanf("%49s", name);
    struct Student *s = findStudent(name);
    if (strcmp(cmd, "add") == 0) {
        scanf("%49s %d", subject, &m);
        if (s == NULL) {
            s = &students[count];
            count++;
            strcpy(s->name, name);
            s->n = 0;
        }
        add(s, subject, m);
    } else if (s == NULL) {
        printf("%s not found\n", name);
    } else {
        printf("%s avg %.1f best %s\n", name, average(s), bestSubject(s));
    }
}'''),
    "cpp": (r'''class Student {
public:
    string name;
    vector<pair<string, int>> marks;

    Student(string name = "") {
        this->name = name;
    }

    void add(string subject, int m) {
        for (auto& p : marks) {
            if (p.first == subject) {
                p.second = m;
                return;
            }
        }
        marks.push_back({subject, m});
    }

    double average() {
        int total = 0;
        for (auto& p : marks) {
            total += p.second;
        }
        return (double) total / marks.size();
    }

    string bestSubject() {
        int best = 0;
        for (int i = 1; i < (int) marks.size(); i++) {
            if (marks[i].second > marks[best].second) {
                best = i;
            }
        }
        return marks[best].first;
    }
};''', r'''map<string, Student> students;
string cmd, name, subject;
int m;
cout << fixed << setprecision(1);
while (cin >> cmd && cmd != "end") {
    cin >> name;
    if (cmd == "add") {
        cin >> subject >> m;
        if (students.count(name) == 0) {
            students[name] = Student(name);
        }
        students[name].add(subject, m);
    } else if (students.count(name) == 0) {
        cout << name << " not found" << endl;
    } else {
        Student& s = students[name];
        cout << name << " avg " << s.average() << " best " << s.bestSubject() << endl;
    }
}'''),
    "java": ("", SC + r'''Map<String, Student> students = new HashMap<>();
while (true) {
    String cmd = sc.next();
    if (cmd.equals("end")) {
        break;
    }
    String name = sc.next();
    if (cmd.equals("add")) {
        String subject = sc.next();
        int m = sc.nextInt();
        if (!students.containsKey(name)) {
            students.put(name, new Student(name));
        }
        students.get(name).add(subject, m);
    } else if (!students.containsKey(name)) {
        System.out.println(name + " not found");
    } else {
        Student s = students.get(name);
        System.out.println(name + " avg " + String.format("%.1f", s.average()) + " best " + s.bestSubject());
    }
}''', r'''class Student {
    String name;
    LinkedHashMap<String, Integer> marks = new LinkedHashMap<>();

    Student(String name) {
        this.name = name;
    }

    void add(String subject, int m) {
        marks.put(subject, m);
    }

    double average() {
        int total = 0;
        for (int m : marks.values()) {
            total += m;
        }
        return (double) total / marks.size();
    }

    String bestSubject() {
        String best = null;
        for (String s : marks.keySet()) {
            if (best == null || marks.get(s) > marks.get(best)) {
                best = s;
            }
        }
        return best;
    }
}'''),
    "javascript": (r'''class Student {
    constructor(name) {
        this.name = name;
        this.marks = new Map();
    }

    add(subject, m) {
        this.marks.set(subject, m);
    }

    average() {
        let total = 0;
        for (const m of this.marks.values()) {
            total += m;
        }
        return total / this.marks.size;
    }

    bestSubject() {
        let best = null;
        for (const [s, m] of this.marks) {
            if (best === null || m > this.marks.get(best)) {
                best = s;
            }
        }
        return best;
    }
}''', JSL + r'''const students = new Map();
while (lines[pos] !== "end") {
    const parts = lines[pos++].split(" ");
    const name = parts[1];
    if (parts[0] === "add") {
        if (!students.has(name)) {
            students.set(name, new Student(name));
        }
        students.get(name).add(parts[2], Number(parts[3]));
    } else if (!students.has(name)) {
        console.log(name + " not found");
    } else {
        const s = students.get(name);
        console.log(name + " avg " + s.average().toFixed(1) + " best " + s.bestSubject());
    }
}'''),
}

C_MAP = "C has no dictionary: the item names and their prices sit in two arrays at the same positions, and priceOf finds a name."
STRUCT_NOTE = {
    "c": "C has no classes: a struct holds one student's subjects and marks in two arrays, and plain functions take a pointer to it.",
    "cpp": "The marks are a vector of pairs, not a map, so the subjects keep the order they were added (a map would sort them).",
    "java": "LinkedHashMap keeps the subjects in the order they were added, so the first one wins a tie. Student sits after Main in the same file.",
    "javascript": "A Map keeps the subjects in the order they were added, so the first one wins a tie.",
}

PROBLEMS = [
    # 1 number guessing judge
    W(*[GUESS[lang] for lang in LANGS],
      notes={"javascript": "The guesses are lines[1], lines[2], ... so tries + 1 is the line of the next guess."}),
    # 2 canteen bill
    W(*[BILL[lang] for lang in LANGS], start=BILL_START,
      hints={"c": ["Where is total set to 0? It should happen only once, before the loop.", "qty is read as text; atoi turns it into a number before multiplying."],
             "cpp": ["Where is total set to 0? It should happen only once, before the loop.", "qty is read as text; stoi turns it into a number before multiplying."],
             "java": ["Where is total set to 0? It should happen only once, before the loop.", "parts[1] is text; Integer.parseInt turns it into a number before multiplying."],
             "javascript": ["Where is total set to 0? It should happen only once, before the loop.", "prices.item looks for a key named item; prices[item] uses the value of the variable item."]},
      notes={"c": C_MAP, "cpp": "map gives the price of an item with prices[item].", "java": "Map.of makes a small map that cannot be changed later.",
             "javascript": "A plain object works as a price list here; prices[item] looks up the key held in item."}),
    # 3 grade report with average
    W(*[GRADES[lang] for lang in LANGS], start=GRADES_START,
      notes={"c": "(double) total / n divides as decimals; total / n alone would drop the part after the point.", "cpp": "(double) total / n divides as decimals; total / n alone would drop the part after the point.",
             "java": "(double) total / n divides as decimals; total / n alone would drop the part after the point.", "javascript": "/ always divides as decimals in JavaScript; toFixed(1) keeps one decimal."}),
    # 4 to-do list
    W(*[TODO[lang] for lang in LANGS],
      hints={"c": ["fgets reads the whole line; line + 4 is the text after add and a space.", "Task numbers start at 1 but array positions start at 0."],
             "cpp": ["find(' ') gives the first space; substr splits off the first word and keeps the rest together.", "Task numbers start at 1 but vector positions start at 0."],
             "java": ["indexOf(' ') gives the first space; substring splits off the first word and keeps the rest together.", "Task numbers start at 1 but list positions start at 0."],
             "javascript": ["indexOf(\" \") gives the first space; slice splits off the first word and keeps the rest together.", "Task numbers start at 1 but array positions start at 0."]},
      mistake={"c": "Reading words with scanf(\"%s\"), which breaks a task like buy milk into separate words.", "cpp": "Reading with cin >> word, which breaks a task like buy milk into separate words.",
               "java": "Reading with sc.next(), which breaks a task like buy milk into separate words.", "javascript": "Splitting the whole line on spaces, which breaks a task like buy milk into separate words."},
      notes={"c": "Removing a task moves every later task one place up; the array itself never shrinks.", "cpp": "erase(tasks.begin() + k - 1) removes the item at position k - 1.",
             "java": "tasks.remove(k - 1) with an int removes by position.", "javascript": "splice(k - 1, 1) removes one item at position k - 1."}),
    # 5 marks analyser
    W(*[MARKS[lang] for lang in LANGS],
      hints={"c": ["Keep the names and marks in two arrays at the same positions.", "Work out the average before finding who is below it."],
             "cpp": ["Keep the names and marks in two vectors at the same positions.", "Work out the average before finding who is below it."],
             "java": ["Keep the names and marks in two arrays at the same positions.", "Work out the average before finding who is below it."],
             "javascript": ["Store each row as an object { name, marks } first.", "Work out the average before finding who is below it."]},
      notes={"c": "C has no tuples: the names and marks sit in two arrays side by side.", "cpp": "Two vectors side by side do the job of a list of (name, marks) pairs.",
             "java": "Java has no tuples: the names and marks sit in two arrays side by side.", "javascript": "Each row is a small object; { name, marks: Number(m) } sets both fields."}),
    # 6 simple ATM
    W(*[ATM[lang] for lang in LANGS],
      hints={"c": ["Keep two flags: unlocked and a count of wrong PINs.", "Read each command as a whole line with fgets, then take the words out with sscanf."],
             "*": ["Keep two flags: unlocked and a count of wrong PINs.", "Check the lock before any money command."]},
      notes={"c": "Reading a whole line at a time means a locked deposit 50 does not leave 50 behind to be read as the next command.",
             "cpp": "getline reads one command line; a stringstream then takes the words out of it.",
             "java": "The PIN stays a String, so a PIN like 0420 keeps its leading zero.", "javascript": "The PIN stays text, so a PIN like 0420 keeps its leading zero."}),
    # 7 word statistics
    W(*[WORDS[lang] for lang in LANGS],
      hints={"c": ["Lower each line before counting words; strtok splits it at the spaces.", "For each of the top 3 places, find the best word left (more counts first, then alphabetical)."],
             "cpp": ["Lower each line before counting words.", "A map is already alphabetical; stable_sort by count keeps that order for ties."],
             "java": ["Lower each line before counting words.", "Sort by count (biggest first), then by the word itself, and take the first three."],
             "javascript": ["Lower each line before counting words.", "Sort by count (biggest first), then by the word itself, and take the first three."]},
      notes={"c": "C has no dictionary: the words and their counts sit in two arrays, and find looks a word up.",
             "cpp": "stable_sort keeps equal items in their old order, which here is alphabetical because a map is sorted.",
             "java": "The sort compares two words: by count first, and by compareTo when the counts are equal.",
             "javascript": "|| in the sort uses the alphabetical order only when the counts are equal (their difference is 0)."}),
    # 8 tic-tac-toe judge
    W(*[TTT[lang] for lang in LANGS],
      notes={"c": "Each line of three is a small string of 4 chars: the three marks and '\\0' at the end.", "cpp": "string() + b[0][i] + ... joins single chars into a string.",
             "java": "\"\" + b[0].charAt(i) + ... joins single chars into a String; without the \"\" the chars would be added as numbers.", "javascript": "b[0][i] gives one character of a string, and + joins them."}),
    # 9 train ticket booking
    W(*[TRAIN[lang] for lang in LANGS],
      hints={"c": ["An array of names by seat number keeps the bookings; an empty name means a free seat.", "Another array keeps the waiting order; take the first and move the rest up."],
             "cpp": ["A map from seat number to name keeps the bookings in seat order.", "A vector keeps the waiting order; take waiting[0] and erase it."],
             "java": ["A TreeMap from seat number to name keeps the bookings in seat order.", "A list keeps the waiting order; remove(0) takes the first."],
             "javascript": ["A Map from seat number to name keeps the bookings.", "An array keeps the waiting order; shift() takes the first."]},
      notes={"c": "C has no dictionary: seats[s] holds the name on seat s, and an empty string means the seat is free.", "cpp": "A map keeps its keys sorted, so the seats come out in order.",
             "java": "TreeMap keeps its keys sorted, so the seats come out in order. waiting.remove(name) removes by value because name is a String.",
             "javascript": "A Map keeps the order keys were added, so show sorts the seat numbers first."}),
    # 10 student records with classes
    W(*[RECORDS[lang] for lang in LANGS], title={"c": "Student records with structs"},
      text={"c": "Write a struct `Student` that keeps a name and the subjects and marks added so far, with functions `add(&s, subject, marks)`, `average(&s)` and `bestSubject(&s)`. Read commands until `end`: `add <name> <subject> <marks>` (creates the student if new), `report <name>` prints `<name> avg <x> best <subject>` (average to 1 decimal; best is the highest marks, first added on ties) or `<name> not found`.",
            "*": "Write a class `Student(name)` that keeps the marks for each subject, with `add(subject, marks)`, `average()` and `bestSubject()`. Read commands until `end`: `add <name> <subject> <marks>` (creates the student if new), `report <name>` prints `<name> avg <x> best <subject>` (average to 1 decimal; best is the highest marks, first added on ties) or `<name> not found`."},
      hints={"c": ["Keep the Student structs in an array, and findStudent gives a pointer to one by name (or NULL).", "Create a student only the first time their name appears."],
             "*": ["Keep the Student objects in a map by name.", "Create a student only the first time their name appears."]},
      mistake={"c": "Setting up a new struct for every add line, which forgets earlier marks.", "*": "Making a new Student for every add line, which forgets earlier marks."},
      notes=STRUCT_NOTE),
]
