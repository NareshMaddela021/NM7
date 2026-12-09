import re

from kit import LANGS, P4, bug, ex4, predict, prog

OFF = {"c": 3, "cpp": 4, "java": 2, "javascript": 0}


def lines(lang, *ns):
    return [f"Line {n + OFF[lang]}" for n in ns]


def S(body):
    return dict(zip(LANGS, prog("", body)))


def grid_in(name="grid", r="r", c="c", sizes=True):
    """Reads r and c (when sizes) and then the r rows of c numbers into name."""
    head = f"int {r} = TOK();\nint {c} = TOK();\n" if sizes else ""
    return head + f'''GRID({name}, {r}, {c});
for (int i = 0; i < {r}; i++) {{
    for (int j = 0; j < {c}; j++) {{
        READTO({name}[i][j]);
    }}
}}
'''


def row_out(expr, n, var="j", ind=""):
    """Prints expr for var = 0 .. n - 1 on one line, with spaces between."""
    body = f'''for (int {var} = 0; {var} < {n}; {var}++) {{
    if ({var} > 0) {{
        saw(" ");
    }}
    sawf("%d", {expr});
}}
say("");'''
    return "\n".join(ind + x for x in body.split("\n"))


def brackets(expr, n, ind=""):
    """Prints expr for j = 0 .. n - 1 as [a, b, c]."""
    body = f'''saw("[");
for (int j = 0; j < {n}; j++) {{
    if (j > 0) {{
        saw(", ");
    }}
    sawf("%d", {expr});
}}
say("]");'''
    return "\n".join(ind + x for x in body.split("\n"))


GRIDS = {
    "c": "int grid[2][3] = {{1, 2, 3}, {4, 5, 6}}; makes a table of 2 rows and 3 columns. The sizes are fixed when it is made.",
    "cpp": "vector<vector<int>> grid(r, vector<int>(c)); makes a table of r rows and c columns, all 0 (a fixed one can also be int grid[2][3]).",
    "java": "int[][] grid = new int[r][c]; makes a table of r rows and c columns, all 0. int[][] grid = {{1, 2}, {3, 4}}; fills it at once.",
    "javascript": "A table is an array of arrays: [[1, 2, 3], [4, 5, 6]]. Make an empty one with Array.from({ length: r }, () => new Array(c).fill(0)).",
}
SIZE = {
    "c": "C does not remember the sizes, so keep the numbers of rows and columns in variables r and c.",
    "cpp": "grid.size() is the number of rows and grid[0].size() the number of columns.",
    "java": "grid.length is the number of rows and grid[0].length the number of columns.",
    "javascript": "grid.length is the number of rows and grid[0].length the number of columns. new Array(3).fill(row) would put the same row in three times.",
}
LEARN = {
    lang: [
        "A 2D array is a table of rows and columns: an array whose items are arrays.",
        "grid[r][c] is the item in row r, column c. Both start at 0, and the row comes first.",
        GRIDS[lang],
        SIZE[lang],
        "Use two loops to visit every cell: the outer one over the rows, the inner one over the columns.",
    ]
    for lang in LANGS
}

EXAMPLE = ex4("ARR2 grid[2][3] = {{1, 2, 3}, {4, 5, 6}};\nsayn(grid[1][2]);\nfor (int i = 0; i < 2; i++) {\n" + row_out("grid[i][j]", 3, ind="    ") + "\n}")

_P1 = ex4("ARR2 g[2][2] = {{1, 2}, {3, 4}};\nsayn(g[1][0]);")
_P2 = ex4("ARR2 g[2][3] = {{1, 2, 3}, {4, 5, 6}};\nsayn(g[0][2] + g[1][0]);")
_P3 = ex4("ARR2 g[2][2] = {{1, 2}, {3, 4}};\nint total = 0;\nfor (int i = 0; i < 2; i++) {\n    for (int j = 0; j < 2; j++) {\n        total += g[i][j];\n    }\n}\nsayn(total);")
_B1 = ex4("ARR2 g[2][3] = {{1, 2, 3}, {4, 5, 6}};\nint total = 0;\nfor (int i = 0; i < 2; i++) {\n    for (int j = 0; j < 2; j++) {\n        total += g[i][j];\n    }\n}\nsayn(total);")
_B2 = ex4("ARR2 g[3][2] = {{1, 2}, {3, 4}, {5, 6}};\nsayn(g[3][1]);")

CHECKPOINT = {
    lang: [
        predict("What does this print?", _P1[lang], ["1", "2", "3", "4"], 2, "Row 1 is {3, 4}, and its column 0 is 3."),
        predict("What does this print?", _P2[lang], ["7", "5", "4", "3"], 0, "g[0][2] is 3 and g[1][0] is 4."),
        predict("What does this print?", _P3[lang], ["3", "7", "10", "4"], 2, "The two loops visit every cell: 1 + 2 + 3 + 4 = 10."),
        bug("This should add up every cell. Why is the answer too small?", _B1[lang],
            ["The inner loop stops after 2 columns, but there are 3", "The outer loop should count to 3", "total should start at 1", "Nothing is wrong"], 0,
            "The grid has 3 columns, so the inner loop must go while j < 3."),
        bug("This should print the last number of the last row. Which line has the bug?", _B2[lang], lines(lang, 1, 2) + ["No bug", "Both lines"], 1,
            "There are 3 rows at positions 0, 1 and 2; row 3 does not exist."),
    ]
    for lang in LANGS
}

ROWS2 = "ARR2 grid[2][3] = {{1, 2, 3}, {4, 5, 6}};\n"
SUM_ALL = '''int total = 0;
for (int i = 0; i < r; i++) {
    for (int j = 0; j < c; j++) {
        total += grid[i][j];
    }
}
sayn(total);'''
PRINT_SHAPE = {"c": "C cannot print a whole row, so a loop prints it in the same [1, 2, 3] form.", "cpp": "cout cannot print a whole row, so a loop prints it in the same [1, 2, 3] form.",
               "java": "Printing an array shows something like [I@1b6d3586, so a loop prints it in the [1, 2, 3] form.",
               "javascript": "console.log of an array adds spaces, so a loop prints it in the same [1, 2, 3] form."}

PROBLEMS = [
    P4("", ROWS2 + "for (int i = 0; i < 2; i++) {\n" + brackets("grid[i][j]", 3, "    ") + "\n}",
       hints=["A 2D array is an array whose items are arrays.", "The outer loop gives one row at a time; the inner loop prints its numbers."],
       mistake="Missing a comma between the two rows.", notes=PRINT_SHAPE),
    P4("", "ARR2 grid[3][3] = {{1, 2, 3}, {4, 5, 6}, {7, 8, 9}};\nsayn(grid[0][0]);\nsayn(grid[1][2]);\nsayn(grid[2][1]);"),
    P4("", grid_in() + SUM_ALL, hints=["The first two numbers are the numbers of rows and columns.", "Then read each row's numbers into the grid with two loops."],
       mistake="Reading the sizes in the wrong order: rows come first.",
       notes={"javascript": "The program splits all the input into numbers and takes them one by one with tok[ti++], so it does not matter which line they are on."}),
    P4("", "ARR2 grid[3][2] = {{1, 2}, {3, 4}, {5, 6}};\nsayn(grid[2][1]);", text={"c": "This program should print the bottom-right cell of the grid. It prints the wrong number. Fix it.", "cpp": "This program should print the bottom-right cell of the grid. It prints the wrong number. Fix it.",
                          "javascript": "This program should print the bottom-right cell of the grid. It prints undefined. Fix it."},
       hints=["There are 3 rows and 2 columns.", "The row comes first: grid[row][col]."], mistake="Using grid[3][2], the sizes, which are one past the end.",
       notes={"c": "C does not check positions: grid[1][2] reads past the end of row 1, into the next row.", "cpp": "C++ does not check positions: grid[1][2] reads past the end of row 1, into the next row."}),
    P4("", "ARR2 grid[3][3] = {{0, 0, 0}, {0, 0, 0}, {0, 0, 0}};\ngrid[1][1] = 1;\nfor (int i = 0; i < 3; i++) {\n" + brackets("grid[i][j]", 3, "    ") + "\n}", notes=PRINT_SHAPE),
    P4("", "ARR2 grid[3][3] = {{1, 2, 3}, {4, 5, 6}, {7, 8, 9}};\nint total = 0;\nfor (int i = 0; i < 3; i++) {\n    total += grid[i][0];\n}\nsayn(total);",
       start="ARR2 grid[3][3] = {{1, 2, 3}, {4, 5, 6}, {7, 8, 9}};\nint total = 0;\nfor (int j = 0; j < 3; j++) {\n    total += grid[0][j];\n}\nsayn(total);",
       hints=["grid[0][j] goes along row 0, not down a column.", "Take position 0 of every row: grid[i][0]."]),
    P4("", ROWS2 + "for (int i = 0; i < 2; i++) {\n" + row_out("grid[i][j]", 3, ind="    ") + "\n}"),
    P4("", grid_in() + "for (int i = 0; i < r; i++) {\n    int total = 0;\n    for (int j = 0; j < c; j++) {\n        total += grid[i][j];\n    }\n    sayn(total);\n}",
       start=grid_in() + SUM_ALL, hints=["Set a row total to 0 at the start of each row and print it at the end of the row.", "The print goes inside the outer loop, after the inner one."],
       mistake="Keeping one running total, which prints growing totals."),
    P4("", grid_in() + "int best = grid[0][0];\nfor (int i = 0; i < r; i++) {\n    for (int j = 0; j < c; j++) {\n        if (grid[i][j] > best) {\n            best = grid[i][j];\n        }\n    }\n}\nsayn(best);",
       start=grid_in() + "int best = grid[0][0];\nfor (int i = 0; i < r; i++) {\n    for (int j = 0; j < c; j++) {\n        if (grid[i][j] < best) {\n            best = grid[i][j];\n        }\n    }\n}\nsayn(best);"),
    P4("", grid_in() + "for (int i = 0; i < r; i++) {\n    for (int j = 0; j < c; j++) {\n        grid[i][j] *= 2;\n    }\n}\nfor (int i = 0; i < r; i++) {\n" + row_out("grid[i][j]", "c", ind="    ") + "\n}",
       start=grid_in() + "for (int i = 0; i < r; i++) {\n" + row_out("grid[i][j]", "c", ind="    ") + "\n}",
       hints=["Loop over every position to change the cells.", "grid[i][j] *= 2 doubles one cell."], mistake="Printing the doubled number without storing it, then printing the grid again unchanged."),
    P4("", grid_in() + "for (int j = 0; j < c; j++) {\n    int total = 0;\n    for (int i = 0; i < r; i++) {\n        total += grid[i][j];\n    }\n    if (j > 0) {\n        saw(\" \");\n    }\n    sawf(\"%d\", total);\n}\nsay(\"\");"),
    P4("", "int n = TOK();\n" + grid_in(r="n", c="n", sizes=False) + "int total = 0;\nfor (int i = 0; i < n; i++) {\n    total += grid[i][i];\n}\nsayn(total);"),
    P4("", "int n = TOK();\n" + grid_in(r="n", c="n", sizes=False) + "int total = 0;\nfor (int i = 0; i < n; i++) {\n    total += grid[i][n - 1 - i];\n}\nsayn(total);"),
    P4("", grid_in() + "for (int j = 0; j < c; j++) {\n" + row_out("grid[i][j]", "r", var="i", ind="    ") + "\n}",
       hints=["The new row j is column j of the old grid.", "Loop over columns outside and rows inside."]),
    P4("", grid_in() + "int t = TOK();\nint count = 0;\nfor (int i = 0; i < r; i++) {\n    for (int j = 0; j < c; j++) {\n        if (grid[i][j] == t) {\n            count++;\n        }\n    }\n}\nsayn(count);",
       hints=["Visit every cell with two loops.", "Add 1 when the cell equals t."], mistake="Counting rows that contain t instead of cells."),
    P4("", grid_in() + "int t = TOK();\nint fr = -1;\nint fc = -1;\nfor (int i = 0; i < r; i++) {\n    for (int j = 0; j < c; j++) {\n        if (grid[i][j] == t && fr == -1) {\n            fr = i;\n            fc = j;\n        }\n    }\n}\nif (fr == -1) {\n    say(\"not found\");\n} else {\n    sayf(\"%d %d\", fr, fc);\n}",
       hints=["Loop over positions, not values.", "Remember only the first match: fr stays -1 until one is found."]),
    P4("i:n", "for (int i = 0; i < n; i++) {\n    for (int j = 0; j < n; j++) {\n        if (j > 0) {\n            saw(\" \");\n        }\n        if (i == j) {\n            saw(\"1\");\n        } else {\n            saw(\"0\");\n        }\n    }\n    say(\"\");\n}",
       hints=["A cell is on the diagonal when i == j.", "Print a space before every cell but the first in the row."]),
    P4("", grid_in("a") + grid_in("b", sizes=False) + "for (int i = 0; i < r; i++) {\n" + row_out("a[i][j] + b[i][j]", "c", ind="    ") + "\n}",
       hints=["Read the two grids one after the other.", "Add a[i][j] and b[i][j] for each position."], mistake="Reading the sizes again before the second grid; they are given once."),
    P4("", grid_in() + "int best = 0;\nint bestTotal = 0;\nfor (int i = 0; i < r; i++) {\n    int total = 0;\n    for (int j = 0; j < c; j++) {\n        total += grid[i][j];\n    }\n    if (i == 0 || total > bestTotal) {\n        best = i;\n        bestTotal = total;\n    }\n}\nsayn(best);",
       hints=["Work out each row's total and compare it with the best so far.", "Use > so ties keep the earlier row."]),
    P4("", grid_in() + "int total = 0;\nfor (int i = 0; i < r; i++) {\n    for (int j = 0; j < c; j++) {\n        if (i == 0 || i == r - 1 || j == 0 || j == c - 1) {\n            total += grid[i][j];\n        }\n    }\n}\nsayn(total);"),
    P4("", "int n = TOK();\n" + grid_in(r="n", c="n", sizes=False) + "for (int j = 0; j < n; j++) {\n    for (int i = n - 1; i >= 0; i--) {\n        if (i < n - 1) {\n            saw(\" \");\n        }\n        sawf(\"%d\", grid[i][j]);\n    }\n    say(\"\");\n}",
       hints=["The new row j is column j read from bottom to top.", "The inner loop counts i down from n - 1 to 0."]),
    P4("", "int n = TOK();\n" + grid_in("a", "n", "n", sizes=False) + grid_in("b", "n", "n", sizes=False) + "for (int i = 0; i < n; i++) {\n    for (int j = 0; j < n; j++) {\n        int total = 0;\n        for (int k = 0; k < n; k++) {\n            total += a[i][k] * b[k][j];\n        }\n        if (j > 0) {\n            saw(\" \");\n        }\n        sawf(\"%d\", total);\n    }\n    say(\"\");\n}",
       hints=["You need three loops: i, j and k.", "Set total to 0 for every cell."]),
    P4("", grid_in() + '''bool firstOne = true;
int top = 0;
int bottom = r - 1;
int left = 0;
int right = c - 1;
while (top <= bottom && left <= right) {
    for (int j = left; j <= right; j++) {
        if (!firstOne) {
            saw(" ");
        }
        sawf("%d", grid[top][j]);
        firstOne = false;
    }
    for (int i = top + 1; i <= bottom; i++) {
        saw(" ");
        sawf("%d", grid[i][right]);
    }
    if (top < bottom) {
        for (int j = right - 1; j >= left; j--) {
            saw(" ");
            sawf("%d", grid[bottom][j]);
        }
    }
    if (left < right) {
        for (int i = bottom - 1; i > top; i--) {
            saw(" ");
            sawf("%d", grid[i][left]);
        }
    }
    top++;
    bottom--;
    left++;
    right--;
}
say("");'''),
    P4("", grid_in() + '''for (int i = 0; i < r; i++) {
    for (int j = 0; j < c; j++) {
        int n = 0;
        for (int di = -1; di <= 1; di++) {
            for (int dj = -1; dj <= 1; dj++) {
                if ((di != 0 || dj != 0) && i + di >= 0 && i + di < r && j + dj >= 0 && j + dj < c) {
                    n += grid[i + di][j + dj];
                }
            }
        }
        if (grid[i][j] == 1 && (n == 2 || n == 3)) {
            saw("1");
        } else if (grid[i][j] == 0 && n == 3) {
            saw("1");
        } else {
            saw("0");
        }
    }
    say("");
}''', hints=["Count neighbours with two small loops over -1, 0 and 1.", "Skip the cell itself and anything outside the grid."],
       mistake="Changing the grid while counting, which mixes old and new values."),
    P4("", grid_in() + '''int answer = 0;
bool found = false;
for (int i = 0; i < r; i++) {
    for (int j = 0; j < c; j++) {
        int x = grid[i][j];
        bool rowMin = true;
        for (int k = 0; k < c; k++) {
            if (grid[i][k] < x) {
                rowMin = false;
            }
        }
        bool colMax = true;
        for (int k = 0; k < r; k++) {
            if (grid[k][j] > x) {
                colMax = false;
            }
        }
        if (rowMin && colMax) {
            answer = x;
            found = true;
        }
    }
}
if (found) {
    sayn(answer);
} else {
    say("none");
}''', hints=["For each cell, check its row with one loop and its column with another.", "It is the answer when nothing in its row is smaller and nothing in its column is bigger."]),
]

# Fix the index: row 1, column 2 does not exist
PROBLEMS[3]["start"] = S("ARR2 grid[3][2] = {{1, 2}, {3, 4}, {5, 6}};\nsayn(grid[1][2]);")

# Fix the shared rows: Java and JavaScript put one row in three times; C and C++ copy rows, so their bug is a Python-style index
_shared = S("ARR2 grid[3][3] = {{0, 0, 0}, {0, 0, 0}, {0, 0, 0}};\ngrid[1, 1] = 1;\nfor (int i = 0; i < 3; i++) {\n" + brackets("grid[i][j]", 3, "    ") + "\n}")
_shared["java"] = PROBLEMS[4]["code"]["java"].replace("int[][] grid = {{0, 0, 0}, {0, 0, 0}, {0, 0, 0}};", "int[] row = {0, 0, 0};\n        int[][] grid = {row, row, row};")
_shared["javascript"] = PROBLEMS[4]["code"]["javascript"].replace("const grid = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];", "const grid = new Array(3).fill([0, 0, 0]);")
PROBLEMS[4]["start"] = _shared
PROBLEMS[4]["title"] = {"c": "Fix the cell", "cpp": "Fix the cell"}
PROBLEMS[4]["text"] = {"c": "This program should make a 3 by 3 grid of zeros, set the centre to 1 and print each row. It does not compile. Fix it.",
                       "cpp": "This program should make a 3 by 3 grid of zeros, set the centre to 1 and print each row. It does not compile. Fix it."}
PROBLEMS[4]["hints"] = {"c": ["A cell is written grid[row][col], with two pairs of square brackets.", "grid[1, 1] is not a cell."], "cpp": ["A cell is written grid[row][col], with two pairs of square brackets.", "grid[1, 1] is not a cell."],
                        "java": ["All three rows are the same array, row.", "Give each row its own array: {{0, 0, 0}, {0, 0, 0}, {0, 0, 0}}."],
                        "javascript": ["fill puts the same inner array in three times.", "Give each row its own array: [[0, 0, 0], [0, 0, 0], [0, 0, 0]]."]}
PROBLEMS[4]["mistake"] = {"c": "Writing grid(1)(1), which is not how cells are written either.", "cpp": "Writing grid(1)(1), which is not how cells are written either.",
                          "java": "Thinking {row, row, row} makes three copies of row.", "javascript": "Thinking fill makes a new copy of the inner array for each row."}
PROBLEMS[4]["notes"] = {**PRINT_SHAPE, "c": "C copies the numbers into each row, so rows cannot be shared; the bug here is in the cell index instead. " + PRINT_SHAPE["c"],
                        "cpp": "C++ copies the numbers into each row, so rows cannot be shared; the bug here is in the cell index instead. " + PRINT_SHAPE["cpp"]}

# Fix the print: printing a whole row
_print = {}
_WHOLE = {"c": 'printf("%d\\n", grid[i]);', "cpp": "cout << grid[i] << endl;", "java": "System.out.println(grid[i]);", "javascript": "console.log(grid[i]);"}
for _lang in LANGS:
    _print[_lang] = re.sub(r"(?m)^( *)for \((?:int|let) j = 0;[\s\S]*?\n\1(?:printf\(\"\\n\"\)|cout << \"\" << endl|System\.out\.println\(\"\"\)|console\.log\(\"\"\));",
                           lambda m, lang=_lang: m.group(1) + _WHOLE[lang], PROBLEMS[6]["code"][_lang], count=1)
for _lang in LANGS:
    assert _print[_lang] != PROBLEMS[6]["code"][_lang], _lang
PROBLEMS[6]["start"] = _print
PROBLEMS[6]["hints"] = {"*": ["Printing a whole row does not print its numbers one by one.", "Print the numbers of the row with an inner loop, with a space between them."]}
PROBLEMS[6]["mistake"] = "Printing a space after every number, which is fine here, but the brackets or the strange text come from printing the row itself."
PROBLEMS[6]["notes"] = {"c": "grid[i] is the place in memory where row i starts, so printing it gives a large number.", "cpp": "cout << grid[i] prints the place in memory where row i starts.",
                        "java": "Printing an array gives its type and a code like [I@1b6d3586, not its numbers.", "javascript": "console.log of an array shows it with brackets."}
