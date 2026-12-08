from kit import P, bug, predict

NAME = "Tuples and simple structures"
LEARN = [
    "A tuple is like a list that cannot change: point = (3, 4). Read items with point[0].",
    "Unpacking puts the items into names at once: x, y = point. a, b = b, a swaps two values.",
    "Tuples are good for fixed groups such as a point, a date, or a name and marks pair.",
    "A list of tuples is a simple table: students = [(\"Asha\", 90), (\"Ravi\", 75)].",
    "Sort a list of tuples by one field with sorted(items, key=lambda t: t[1]).",
]
EXAMPLE = """
point = (3, 4)
x, y = point
print(x + y)
students = [("Asha", 90), ("Ravi", 75)]
for name, marks in students:
    print(name, marks)
"""
CHECKPOINT = [
    predict("What does this print?", "t = (5, 6, 7)\nprint(t[1])", ["5", "6", "7", "An error"], 1, "Positions start at 0, so t[1] is 6."),
    predict("What does this print?", "a, b = 1, 2\na, b = b, a\nprint(a, b)", ["1 2", "2 1", "2 2", "1 1"], 1, "a, b = b, a swaps the two values."),
    predict("What does this print?", "pairs = [(\"x\", 3), (\"y\", 1)]\nprint(sorted(pairs, key=lambda p: p[1])[0][0])", ["x", "y", "1", "3"], 1, "Sorted by the number, (\"y\", 1) comes first, and its first item is y."),
    bug("Which line causes an error?", "t = (1, 2, 3)\nt[0] = 9\nprint(t)", ["Line 1", "Line 2", "Line 3", "No line"], 1, "Tuples cannot be changed after they are made."),
    bug("This should unpack the point. What is wrong?", "point = (3, 4, 5)\nx, y = point", ["There are 3 values but only 2 names", "Tuples cannot be unpacked", "point needs square brackets", "Nothing is wrong"], 0, "Unpacking needs exactly one name for each item."),
]

PROBLEMS = [
    P("type", "A point", "Type this program. It stores a point as a tuple and unpacks it.",
      "point = (3, 4)\nx, y = point\nprint(point)\nprint(x, y)\nprint((x * x + y * y) ** 0.5)",
      hints=["Round brackets make a tuple.", "x, y = point puts 3 in x and 4 in y."],
      mistake="Unpacking into a single name, which keeps the whole tuple."),
    P("type", "Swap values", "Type this program. It reads two words and swaps them using tuple unpacking.",
      "a = input()\nb = input()\na, b = b, a\nprint(a, b)",
      tests=["left\nright\n", "1\n2\n"],
      hints=["The right side is worked out first.", "Then the values are put into a and b."],
      mistake="Writing a = b then b = a, which loses the first value."),
    P("fix", "Fix the change", "This program should replace the year in the date tuple with 2027 and print the new tuple. It crashes. Fix it by making a new tuple.",
      "date = (8, 12, 2026)\ndate = (date[0], date[1], 2027)\nprint(date)",
      starter="date = (8, 12, 2026)\ndate[2] = 2027\nprint(date)",
      hints=["Tuples cannot be changed in place.", "Build a new tuple from the old parts."],
      mistake="Turning it into a list and printing the list, which has square brackets."),
    P("fix", "Fix the unpacking", "This program should read three numbers on one line and print their total. It crashes. Fix it.",
      "a, b, c = map(int, input().split())\nprint(a + b + c)",
      starter="a, b = map(int, input().split())\nprint(a + b)",
      tests=["1 2 3\n", "10 20 30\n"],
      hints=["The line has three values.", "Use three names."],
      mistake="Using two names and ignoring the error message, which says too many values to unpack."),
    P("fix", "Fix the one-item tuple", "This program should make a tuple with one item and print how many items it has (1). Fix it.",
      "t = (5,)\nprint(len(t))",
      starter="t = (5)\nprint(len(t))",
      hints=["(5) is just the number 5 in brackets.", "A one-item tuple needs a comma: (5,)."],
      mistake="Writing [5], which is a list, not a tuple."),
    P("change", "Sort by marks", "This program prints the students in the order they were read. Change it to print them from the highest marks to the lowest.",
      "n = int(input())\nstudents = []\nfor i in range(n):\n    name, m = input().split()\n    students.append((name, int(m)))\nfor name, m in sorted(students, key=lambda s: s[1], reverse=True):\n    print(name, m)",
      starter="n = int(input())\nstudents = []\nfor i in range(n):\n    name, m = input().split()\n    students.append((name, int(m)))\nfor name, m in students:\n    print(name, m)",
      tests=["3\nAsha 80\nRavi 95\nMeera 70\n", "2\nX 1\nY 2\n"],
      hints=["sorted can sort by one field with key=lambda s: s[1].", "reverse=True puts the highest first."],
      mistake="Sorting by s[0], which sorts by name."),
    P("change", "Return a tuple", "This function prints the quotient and remainder. Change it to return them as a tuple, then unpack and print them as `q=<q> r=<r>`.",
      'def divide(a, b):\n    return a // b, a % b\n\nq, r = divide(int(input()), int(input()))\nprint("q=" + str(q) + " r=" + str(r))',
      starter="def divide(a, b):\n    print(a // b, a % b)\n\ndivide(int(input()), int(input()))",
      tests=["17\n5\n", "20\n4\n"],
      hints=["return a // b, a % b returns a tuple.", "Unpack it with q, r = ..."],
      mistake="Returning a list of strings, which needs more work to print."),
    P("write", "Distance between points", "Read two points, each as `x y` on its own line. Store each as a tuple and print the distance between them rounded to 2 decimals.",
      "p = tuple(map(int, input().split()))\nq = tuple(map(int, input().split()))\nd = ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5\nprint(round(d, 2))",
      tests=["0 0\n3 4\n", "1 1\n4 5\n", "2 3\n2 3\n"],
      hints=["tuple(map(int, ...)) makes a tuple of numbers.", "Use the distance formula with ** 0.5."],
      mistake="Forgetting the brackets around each difference before squaring."),
    P("write", "Oldest person", "Read n, then n lines of `<name> <age>`. Store them as a list of tuples and print the name of the oldest person (the first one if there is a tie).",
      "n = int(input())\npeople = []\nfor i in range(n):\n    name, age = input().split()\n    people.append((name, int(age)))\nbest = people[0]\nfor p in people:\n    if p[1] > best[1]:\n        best = p\nprint(best[0])",
      tests=["3\nAsha 20\nRavi 35\nMeera 30\n", "2\nX 5\nY 5\n"],
      hints=["Keep the best tuple so far.", "Compare the age field, p[1]."],
      mistake="Comparing the whole tuples, which compares names first."),
    P("write", "Count pairs", "Read a line of words. Make a list of (word, length) tuples and print each tuple on its own line.",
      "for w in input().split():\n    print((w, len(w)))",
      tests=["hi there\n", "a\n", "one two three\n"],
      hints=["(w, len(w)) is a tuple.", "print shows a tuple with round brackets and quotes."],
      mistake="Printing w and len(w) without brackets, which is a different output."),
    P("write", "Sort by two keys", "Read n, then n lines of `<name> <marks>`. Print the students sorted by marks from highest to lowest; students with equal marks in alphabetical order.",
      "n = int(input())\nrows = []\nfor i in range(n):\n    name, m = input().split()\n    rows.append((name, int(m)))\nfor name, m in sorted(rows, key=lambda t: (-t[1], t[0])):\n    print(name, m)",
      tests=["4\nRavi 80\nAsha 90\nMeera 80\nKiran 70\n", "2\nB 5\nA 5\n"],
      hints=["The key can be a tuple: (-marks, name).", "A minus sign on marks sorts them high to low."],
      mistake="Using reverse=True with (marks, name), which also reverses the names."),
    P("write", "Closest point", "Read n, then n points as `x y`. Print the point closest to (0, 0) as a tuple. If two are equally close, print the first.",
      "n = int(input())\nbest = None\nfor i in range(n):\n    p = tuple(map(int, input().split()))\n    if best is None or p[0] ** 2 + p[1] ** 2 < best[0] ** 2 + best[1] ** 2:\n        best = p\nprint(best)",
      tests=["3\n3 4\n1 1\n-2 0\n", "2\n1 0\n0 1\n"],
      hints=["Compare squared distances; no square root needed.", "Use < so the first point wins ties."],
      mistake="Comparing x + y, which is not the distance."),
]
