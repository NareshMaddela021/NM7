from kit import CPP, JAVA, JS, LANGS, P4, C, X, bug, ex4, predict, prog

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def S(body):
    """Starter programs that read nothing."""
    return dict(zip(LANGS, prog("", body)))


NOLINE = {
    "c": 'printf("*") prints without going to a new line; printf("\\n") then ends the row.',
    "cpp": 'cout << "*" prints without going to a new line; cout << endl then ends the row.',
    "java": 'System.out.print("*") prints without going to a new line; System.out.println() then ends the row.',
    "javascript": 'process.stdout.write("*") prints without going to a new line; console.log() then ends the row.',
}
LEARN = {
    lang: [
        "A nested loop is a loop inside another loop. The inner loop runs fully for every turn of the outer loop.",
        "For rows and columns, the outer loop usually counts rows and the inner loop counts columns.",
        NOLINE[lang],
        "Give the two loops different variable names, like r and c, or the inner loop changes the outer one's counter.",
        "If the outer loop runs 3 times and the inner 4 times, the inner body runs 12 times.",
    ]
    for lang in LANGS
}

EXAMPLE = ex4(r'''for (int row = 1; row < 4; row++) {
    for (int col = 1; col < 4; col++) {
        sawf("%d ", row * col);
    }
    say("");
}''')

_P1 = ex4(r'''for (int i = 0; i < 2; i++) {
    for (int j = 0; j < 3; j++) {
        sayf("%d %d", i, j);
    }
}''')
_P2 = ex4(r'''for (int i = 1; i < 4; i++) {
    for (int j = 0; j < i; j++) {
        saw("*");
    }
    say("");
}''')
_P3 = ex4(r'''int count = 0;
for (int a = 0; a < 4; a++) {
    for (int b = 0; b < 5; b++) {
        count++;
    }
}
sayn(count);''')
_B1 = ex4(r'''for (int r = 0; r < 3; r++) {
    for (int c = 0; c < 3; c++) {
        saw("#");
        say("");
    }
}''')
_B2 = ex4(r'''for (int r = 0; r < 2; r++) {
    for (int c = 1; c < 4; c++) {
        sawf("%d ", r);
    }
    say("");
}''')


CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["0 0\n0 1\n0 2\n1 0\n1 1\n1 2", "0 0\n1 1", "0 0\n1 0\n0 1\n1 1\n0 2\n1 2", "0 1 2\n0 1 2"], 0,
                "For each i, the inner loop runs j through 0, 1, 2."),
        predict("What does this print?", _P2[lang], ["*\n**\n***", "***\n**\n*", "***", "*\n*\n*"], 0, "Row i prints i stars, then ends the line."),
        predict("What does this print?", _P3[lang], ["9", "20", "5", "4"], 1, "The inner line runs 4 x 5 = 20 times."),
        bug("This should print a 3 by 3 square of #. What is wrong?", _B1[lang],
            ["The new line is inside the inner loop, so every # is on its own line", "The loops should count to 4", "There must be a space after #", "Nothing is wrong"], 0,
            "End the row once, after the inner loop's closing brace."),
        bug("This should print 1 to 3 on each of 2 rows. Which line has the bug?", _B2[lang], lines(lang, 1, 2, 3) + ["No bug"], 2,
            "It prints the row number r; it should print the column c."),
    ]
    for lang in LANGS
}

ROW_SEP = "Print a space before every number but the first in the row: if (j > 1) print the space."

PROBLEMS = [
    P4("", r'''for (int row = 0; row < 4; row++) {
    for (int col = 0; col < 4; col++) {
        saw("*");
    }
    say("");
}''', hints=["The inner print does not end the line, so the stars stay on one line.", "The empty line end comes after the inner loop's closing brace."],
       mistake="Ending the line inside the inner loop, which puts every star on its own line."),
    P4("", r'''STR letters = "AB";
FOREACH(letter, letters) {
    for (int number = 1; number < 4; number++) {
        sayf("%c%d", letter, number);
    }
}''', hints=["The outer loop goes over the letters.", "The inner loop counts 1 to 3; both are printed together on one line."],
       mistake="Swapping the two loops, which prints A1 B1 A2 ... instead."),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 0; j < i; j++) {
        saw("*");
    }
    say("");
}''', text="Type this program. It reads a height and prints a triangle of stars, using a loop inside a loop.",
       hints=["Row i has i stars.", "The outer loop goes from 1 up to n."], mistake="Starting i at 0, which starts with a row of 0 stars."),
    P4("", r'''for (int r = 0; r < 3; r++) {
    for (int c = 0; c < 5; c++) {
        saw("#");
    }
    say("");
}''', start=r'''for (int r = 0; r < 3; r++) {
    for (int c = 0; c < 5; c++) {
        say("#");
    }
    say("");
}''', hints={"*": ["One of the prints ends the line every time.", "Print the # without a new line; the line ends once per row."]},
       mistake="Removing the line end after the inner loop, which puts everything on one line."),
    P4("", r'''for (int r = 1; r < 4; r++) {
    for (int c = 1; c < 4; c++) {
        if (c > 1) {
            saw(" ");
        }
        sawf("%d", r * c);
    }
    say("");
}''', start=r'''for (int r = 1; r < 4; r++) {
    for (int c = 1; c < 4; c++) {
        if (c > 1) {
            saw(" ");
        }
        sawf("%d", r * c);
        say("");
    }
}''', hints=["The row should end once, after all its cells.", "Move the line end out of the inner loop."], mistake="Moving the line end out of both loops, so everything is on one line."),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 1; j <= i; j++) {
        if (j > 1) {
            saw(" ");
        }
        sawf("%d", j);
    }
    say("");
}''', start=r'''for (int i = 1; i <= n; i++) {
    for (int j = 1; j <= n; j++) {
        if (j > 1) {
            saw(" ");
        }
        sawf("%d", j);
    }
    say("");
}''', hints=["The inner loop should depend on the row number.", "Let the inner loop go while j <= i."], mistake="Starting j at 0, which adds a 0 to every row."),
    P4("", r'''int count = 0;
for (int a = 1; a < 5; a++) {
    for (int b = 1; b < 5; b++) {
        if (a + b == 5) {
            count++;
        }
    }
}
sayn(count);''', start=r'''int count = 0;
for (int a = 1; a < 5; a++) {
    count = 0;
    for (int b = 1; b < 5; b++) {
        if (a + b == 5) {
            count++;
        }
    }
}
sayn(count);''', hints=["The counter is reset on every outer turn.", "Set count to 0 once, before both loops."]),
    P4("i:n", r'''for (int i = n; i >= 1; i--) {
    for (int j = 0; j < i; j++) {
        saw("*");
    }
    say("");
}''', start=r'''for (int i = 1; i <= n; i++) {
    for (int j = 0; j < i; j++) {
        saw("*");
    }
    say("");
}''', hints=["Count down instead of up in the outer loop.", "Start i at n and keep going while i >= 1, with i--."], mistake="Writing i > 1, which stops before the row of 1 star."),
    P4("i:n", r'''for (int r = 0; r < n; r++) {
    for (int c = 0; c < n; c++) {
        if (r == 0 || r == n - 1 || c == 0 || c == n - 1) {
            saw("#");
        } else {
            saw(" ");
        }
    }
    say("");
}''', start=r'''for (int r = 0; r < n; r++) {
    for (int c = 0; c < n; c++) {
        saw("#");
    }
    say("");
}''', hints=["A cell is on the border if it is in the first or last row or column.", "Use if with || to choose between # and a space."]),
    P4("i:n", r'''for (int r = 1; r <= n; r++) {
    for (int c = 1; c <= n; c++) {
        if (c > 1) {
            saw(" ");
        }
        sawf("%d", r * c);
    }
    say("");
}''', start=S(r'''for (int r = 1; r < 4; r++) {
    for (int c = 1; c < 4; c++) {
        if (c > 1) {
            saw(" ");
        }
        sawf("%d", r * c);
    }
    say("");
}'''), hints=["Read n first.", "Let both loops go while the counter is <= n."], mistake="Changing only one of the two loops, which makes a rectangle."),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 0; j < n - i; j++) {
        saw(" ");
    }
    for (int j = 0; j < i; j++) {
        saw("*");
    }
    say("");
}''', hints=["Each row is some spaces then some stars: two inner loops one after the other.", "Spaces: n - i. Stars: i."], mistake="Printing the spaces after the stars, which aligns the triangle to the left."),
    P4("i:n", r'''for (int r = 0; r < n; r++) {
    for (int c = 1; c <= n; c++) {
        sawf("%d", c);
    }
    say("");
}''', hints=["The inner loop prints 1 to n without new lines.", "End the line after the inner loop."]),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 0; j < i; j++) {
        sawf("%d", i);
    }
    say("");
}''', hints=["Row i prints the number i, i times.", "An inner loop that runs i times prints it without new lines."], mistake="Printing i * i, which multiplies the numbers instead of repeating them."),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 0; j < n - i; j++) {
        saw(" ");
    }
    for (int j = 0; j < 2 * i - 1; j++) {
        saw("*");
    }
    say("");
}''', hints=["Row 1 has 1 star, row 2 has 3, row 3 has 5.", "Print n - i spaces before the stars."]),
    P4("i:n", r'''for (int r = 0; r < n; r++) {
    for (int c = 0; c < n; c++) {
        if ((r + c) % 2 == 0) {
            saw("#");
        } else {
            saw(".");
        }
    }
    say("");
}'''),
    P4("i:n", r'''int k = 1;
for (int i = 1; i <= n; i++) {
    for (int j = 0; j < i; j++) {
        if (j > 0) {
            saw(" ");
        }
        sawf("%d", k);
        k++;
    }
    say("");
}''', hints=["Keep one counter k outside both loops.", "Row i has i numbers; add 1 to k after each one."]),
    P4("i:s", r'''for (int a = 1; a < 10; a++) {
    for (int b = a; b < 10; b++) {
        if (a + b == s) {
            sayf("%d %d", a, b);
        }
    }
}'''),
    P4("c:ch i:n", r'''for (int r = 0; r < n; r++) {
    for (int c = 0; c < n; c++) {
        if (c > 0) {
            saw(" ");
        }
        sawf("%c", ch);
    }
    say("");
}''', hints=["An inner loop prints the letter n times.", "Print a space before every letter but the first in the row."], mistake="Leaving out the spaces between the letters."),
    P4("i:n", r'''int count = 0;
for (int i = 0; i < n; i++) {
    word line = READ();
    FOREACH(ch, line) {
        if (ch == 'a') {
            count++;
        }
    }
}
sayn(count);'''),
    P4("i:n", r'''for (int w = 1; w <= n; w += 2) {
    for (int j = 0; j < (n - w) / 2; j++) {
        saw(" ");
    }
    for (int j = 0; j < w; j++) {
        saw("*");
    }
    say("");
}
for (int w = n - 2; w >= 1; w -= 2) {
    for (int j = 0; j < (n - w) / 2; j++) {
        saw(" ");
    }
    for (int j = 0; j < w; j++) {
        saw("*");
    }
    say("");
}''', hints=["Widths go 1, 3, ..., n in one loop, then n - 2 back down to 1 in a second loop.", "Each row needs (n - w) / 2 spaces in front."],
       notes={"javascript": "(n - w) / 2 is a whole number here because n and w are both odd."}),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 0; j < n - i; j++) {
        saw(" ");
    }
    for (int j = 1; j <= i; j++) {
        sawf("%d", j);
    }
    for (int j = i - 1; j >= 1; j--) {
        sawf("%d", j);
    }
    say("");
}''', hints=["Print the rising part with one inner loop and the falling part with another.", "The falling part starts at i - 1."]),
    P4("i:n", r'''for (int r = 1; r <= n; r++) {
    for (int c = 1; c <= n; c++) {
        sawf("%4d", r * c);
    }
    say("");
}''', text={"c": "Read n and print the n by n multiplication table with each number right-aligned in a width of 4 (`printf(\"%4d\", x)`). Print each row as one line.",
            "cpp": "Read n and print the n by n multiplication table with each number right-aligned in a width of 4 (`cout << setw(4) << x`). Print each row as one line.",
            "java": "Read n and print the n by n multiplication table with each number right-aligned in a width of 4 (`String.format(\"%4d\", x)`). Print each row as one line.",
            "javascript": "Read n and print the n by n multiplication table with each number right-aligned in a width of 4 (`String(x).padStart(4)`). Print each row as one line."},
       hints={"c": ["%4d pads the number with spaces on the left to width 4.", "Print the cells of a row, then end the line."],
              "cpp": ["setw(4) pads the next number with spaces on the left to width 4 (from <iomanip>).", "Print the cells of a row, then end the line."],
              "java": ["String.format(\"%4d\", x) pads the number with spaces on the left to width 4.", "Print the cells of a row, then end the line."],
              "javascript": ["String(x).padStart(4) pads the number with spaces on the left to width 4.", "Print the cells of a row, then end the line."]},
       mistake={"c": "Writing %-4d, which pads on the right; the columns no longer line up.", "cpp": "Putting setw(4) only before the first number; it applies to the next value only.",
                "java": "Writing %-4d, which pads on the right; the columns no longer line up.", "javascript": "Using padEnd, which pads on the right; the columns no longer line up."}),
    P4("i:n", r'''bool firstOne = true;
for (int x = 2; x <= n; x++) {
    bool isPrime = true;
    for (int d = 2; d < x; d++) {
        if (x % d == 0) {
            isPrime = false;
            break;
        }
    }
    if (isPrime) {
        if (!firstOne) {
            saw(" ");
        }
        sawf("%d", x);
        firstOne = false;
    }
}
say("");''', hints=["For each x, try every d from 2 to x - 1.", "Use a flag isPrime that starts true for each x, inside the outer loop."],
       mistake="Setting isPrime = true only once, before the outer loop."),
    P4("i:n", r'''for (int i = 1; i <= n; i++) {
    for (int j = 1; j <= i; j++) {
        if (j > 1) {
            saw(" ");
        }
        sawf("%d", i * j);
    }
    say("");
}'''),
    X(C(r'''int r, c;
scanf("%d %d", &r, &c);
char grid[50][51];
for (int i = 0; i < r; i++) {
    scanf("%50s", grid[i]);
}
char t;
scanf(" %c", &t);
int found = 0;
for (int i = 0; i < r; i++) {
    for (int j = 0; j < c; j++) {
        if (grid[i][j] == t) {
            printf("%d %d\n", i, j);
            found = 1;
            break;
        }
    }
    if (found) {
        break;
    }
}
if (!found) {
    printf("not found\n");
}'''), CPP(r'''int r, c;
cin >> r >> c;
vector<string> grid(r);
for (int i = 0; i < r; i++) {
    cin >> grid[i];
}
char t;
cin >> t;
bool found = false;
for (int i = 0; i < r; i++) {
    for (int j = 0; j < c; j++) {
        if (grid[i][j] == t) {
            cout << i << " " << j << endl;
            found = true;
            break;
        }
    }
    if (found) {
        break;
    }
}
if (!found) {
    cout << "not found" << endl;
}'''), JAVA(r'''Scanner sc = new Scanner(System.in);
int r = sc.nextInt();
int c = sc.nextInt();
String[] grid = new String[r];
for (int i = 0; i < r; i++) {
    grid[i] = sc.next();
}
char t = sc.next().charAt(0);
boolean found = false;
for (int i = 0; i < r; i++) {
    for (int j = 0; j < c; j++) {
        if (grid[i].charAt(j) == t) {
            System.out.println(i + " " + j);
            found = true;
            break;
        }
    }
    if (found) {
        break;
    }
}
if (!found) {
    System.out.println("not found");
}'''), JS(r'''const lines = require("fs").readFileSync(0, "utf8").split("\n");
const [r, c] = lines[0].split(" ").map(Number);
const grid = [];
for (let i = 0; i < r; i++) {
    grid.push(lines[1 + i]);
}
const t = lines[1 + r][0];
let found = false;
for (let i = 0; i < r; i++) {
    for (let j = 0; j < c; j++) {
        if (grid[i][j] === t) {
            console.log(i + " " + j);
            found = true;
            break;
        }
    }
    if (found) {
        break;
    }
}
if (!found) {
    console.log("not found");
}'''), notes={"c": "The grid is an array of texts: grid[i][j] is the letter in row i, column j.",
              "javascript": "lines[0].split(\" \").map(Number) turns the first line into two numbers."}),
]

