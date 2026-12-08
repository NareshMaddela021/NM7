from kit import P, bug, predict

NAME = "Mini projects"
LEARN = [
    "A mini project joins many small skills: input, loops, conditions, lists, dictionaries and functions.",
    "Plan first: what comes in, what must come out, and what steps turn one into the other.",
    "Split the work into small functions, each doing one job, and test each part as you go.",
    "Read the exact output format carefully. The checker compares your text line by line.",
    "When stuck, print the values in the middle of the program to see where it goes wrong.",
]
EXAMPLE = """
def menu_total(orders, prices):
    total = 0
    for item in orders:
        total += prices[item]
    return total

prices = {"tea": 10, "samosa": 15}
print(menu_total(["tea", "samosa", "tea"], prices))
"""
CHECKPOINT = [
    predict("What does this print?", "scores = {\"Asha\": 0}\nfor name in [\"Asha\", \"Ravi\", \"Asha\"]:\n    scores[name] = scores.get(name, 0) + 1\nprint(scores)", ["{'Asha': 2, 'Ravi': 1}", "{'Asha': 1, 'Ravi': 1}", "{'Asha': 3}", "An error"], 0, "get gives 0 for Ravi the first time; Asha goes 0, 1, 2."),
    predict("What does this print?", "def grade(m):\n    return \"P\" if m >= 40 else \"F\"\n\nprint(\"\".join(grade(m) for m in [50, 20, 40]))", ["PFP", "PFF", "FPP", "PPP"], 0, "40 counts as a pass because the check is >= 40."),
    predict("What does this print?", "items = []\nfor cmd in [\"add a\", \"add b\", \"undo\", \"add c\"]:\n    if cmd == \"undo\":\n        items.pop()\n    else:\n        items.append(cmd.split()[1])\nprint(items)", ["['a', 'c']", "['a', 'b', 'c']", "['b', 'c']", "['c']"], 0, "undo removes b, then c is added."),
    bug("This menu loop never ends when the user types quit. What is wrong?", "choice = \"\"\nwhile choice != \"quit\":\n    choice = input().strip\n    print(choice)", ["strip is missing its brackets, so choice is never the text", "while needs a colon", "print must come first", "Nothing is wrong"], 0, "input().strip without () is the method, not the cleaned text."),
    bug("The bill should be 45 for 3 items at 15. Which line has the bug?", "price = 15\nqty = 3\nbill = price + qty\nprint(bill)", ["Line 1", "Line 2", "Line 3", "Line 4"], 2, "The bill is price times quantity, not plus."),
]

PROBLEMS = [
    P("type", "Number guessing judge", "Type this program. The secret number is the first line; each next line is a guess until the right one. It prints `Too low`, `Too high` or `Correct in <n> guesses`.",
      'secret = int(input())\ntries = 0\nwhile True:\n    guess = int(input())\n    tries += 1\n    if guess < secret:\n        print("Too low")\n    elif guess > secret:\n        print("Too high")\n    else:\n        print("Correct in", tries, "guesses")\n        break',
      tests=["42\n50\n25\n42\n", "7\n7\n", "10\n1\n2\n20\n10\n"],
      hints=["Count each guess before checking it.", "break ends the game on the right guess."],
      mistake="Counting tries after the break, so the last guess is not counted."),
    P("fix", "Fix the bill", "This canteen bill program should read lines `<item> <qty>` until `done` and print each line total and the grand total using the price list. It has two bugs. Fix them.",
      'prices = {"tea": 10, "coffee": 20, "samosa": 15}\ntotal = 0\nwhile True:\n    line = input()\n    if line == "done":\n        break\n    item, qty = line.split()\n    cost = prices[item] * int(qty)\n    print(item, cost)\n    total += cost\nprint("Total", total)',
      starter='prices = {"tea": 10, "coffee": 20, "samosa": 15}\nwhile True:\n    total = 0\n    line = input()\n    if line == "done":\n        break\n    item, qty = line.split()\n    cost = prices[item] * qty\n    print(item, cost)\n    total += cost\nprint("Total", total)',
      tests=["tea 2\nsamosa 3\ndone\n", "coffee 1\ndone\n"],
      hints=["Where is total set to 0? It should happen only once.", "qty is text; turn it into a number before multiplying."],
      mistake="Fixing only one bug and not testing again."),
    P("change", "Grade report with average", "This program prints each student's grade. Change it to also print the class average rounded to 1 decimal on the last line, as `Average <x>`.",
      'def grade(m):\n    if m >= 80:\n        return "A"\n    if m >= 60:\n        return "B"\n    if m >= 40:\n        return "C"\n    return "F"\n\nn = int(input())\ntotal = 0\nfor i in range(n):\n    name, m = input().split()\n    m = int(m)\n    total += m\n    print(name, grade(m))\nprint("Average", round(total / n, 1))',
      starter='def grade(m):\n    if m >= 80:\n        return "A"\n    if m >= 60:\n        return "B"\n    if m >= 40:\n        return "C"\n    return "F"\n\nn = int(input())\nfor i in range(n):\n    name, m = input().split()\n    print(name, grade(int(m)))',
      tests=["3\nAsha 85\nRavi 62\nMeera 39\n", "1\nKiran 40\n"],
      hints=["Keep a running total of the marks.", "Divide by n after the loop."],
      mistake="Printing the average inside the loop."),
    P("write", "To-do list", "Manage a to-do list with commands until `quit`: `add <task words>` adds a task, `done <number>` removes task number n (starting at 1, ignore bad numbers), `list` prints the tasks as `<n>. <task>` or `No tasks`.",
      'tasks = []\nwhile True:\n    line = input()\n    if line == "quit":\n        break\n    cmd, _, rest = line.partition(" ")\n    if cmd == "add":\n        tasks.append(rest)\n    elif cmd == "done":\n        n = int(rest)\n        if 1 <= n <= len(tasks):\n            tasks.pop(n - 1)\n    elif cmd == "list":\n        if not tasks:\n            print("No tasks")\n        for i, t in enumerate(tasks, start=1):\n            print(str(i) + ". " + t)',
      tests=["add buy milk\nadd study maths\nlist\ndone 1\nlist\nquit\n", "list\nquit\n", "add a\ndone 5\nlist\nquit\n"],
      hints=["partition(\" \") splits off the first word and keeps the rest together.", "Task numbers start at 1 but list positions start at 0."],
      mistake="Using split(), which breaks a task like buy milk into separate words."),
    P("write", "Marks analyser", "Read n and n lines of `<name> <marks>`. Print: the topper as `Top: <name> <marks>`, the average as `Average: <x>` (1 decimal), how many passed (40 or more) as `Passed: <k>`, and the names below average in input order as `Below average: <names>` (or `Below average: none`).",
      'n = int(input())\nrows = []\nfor i in range(n):\n    name, m = input().split()\n    rows.append((name, int(m)))\ntop = max(rows, key=lambda r: r[1])\navg = sum(m for _, m in rows) / n\npassed = sum(1 for _, m in rows if m >= 40)\nbelow = [name for name, m in rows if m < avg]\nprint("Top:", top[0], top[1])\nprint("Average:", round(avg, 1))\nprint("Passed:", passed)\nprint("Below average:", " ".join(below) if below else "none")',
      tests=["4\nAsha 90\nRavi 35\nMeera 72\nKiran 50\n", "2\nX 50\nY 50\n"],
      hints=["Store the rows as tuples first.", "Work out the average before finding who is below it."],
      mistake="Finding the names below average while still adding up the total."),
    P("write", "Simple ATM", "Start with a balance read on the first line and a 4-digit PIN on the second. Then read commands until `exit`: `pin <p>` unlocks if correct (else prints `Wrong PIN`), `balance`, `deposit <n>` and `withdraw <n>` work only when unlocked (else print `Locked`). withdraw prints `Insufficient funds` if too much. balance prints `Balance <n>`. After 3 wrong PINs print `Card blocked` and stop.",
      'balance = int(input())\npin = input()\nunlocked = False\nwrong = 0\nwhile True:\n    parts = input().split()\n    cmd = parts[0]\n    if cmd == "exit":\n        break\n    if cmd == "pin":\n        if parts[1] == pin:\n            unlocked = True\n        else:\n            wrong += 1\n            print("Wrong PIN")\n            if wrong == 3:\n                print("Card blocked")\n                break\n    elif not unlocked:\n        print("Locked")\n    elif cmd == "balance":\n        print("Balance", balance)\n    elif cmd == "deposit":\n        balance += int(parts[1])\n    elif cmd == "withdraw":\n        n = int(parts[1])\n        if n > balance:\n            print("Insufficient funds")\n        else:\n            balance -= n',
      tests=["1000\n1234\nbalance\npin 1111\npin 1234\nwithdraw 300\ndeposit 50\nbalance\nwithdraw 5000\nexit\n", "500\n4321\npin 1\npin 2\npin 3\nbalance\n"],
      hints=["Keep two flags: unlocked and a count of wrong PINs.", "Check the lock before any money command."],
      mistake="Comparing the PIN as a number, which loses leading zeros like 0420."),
    P("write", "Word statistics", "Read lines of text until a line `END`. Print the number of lines, words and characters (not counting new lines), then the 3 most common words (ignore case; ties in alphabetical order) as `<word> <count>`.",
      'lines = []\nwhile True:\n    line = input()\n    if line == "END":\n        break\n    lines.append(line)\ncounts = {}\nfor line in lines:\n    for w in line.lower().split():\n        counts[w] = counts.get(w, 0) + 1\nprint(len(lines))\nprint(sum(counts.values()))\nprint(sum(len(line) for line in lines))\nfor w in sorted(counts, key=lambda w: (-counts[w], w))[:3]:\n    print(w, counts[w])',
      tests=["the cat sat\non the mat\nThe end\nEND\n", "a b a\nEND\n"],
      hints=["Lower each line before counting words.", "Sort by (-count, word) and take the first three."],
      mistake="Counting The and the as different words."),
    P("write", "Tic-tac-toe judge", "Read 3 lines of 3 characters each (`X`, `O` or `.`). Print `X wins`, `O wins`, `Draw` (board full, no winner) or `Playing` (empty cells left, no winner).",
      'board = [input() for _ in range(3)]\nlines = []\nfor i in range(3):\n    lines.append(board[i])\n    lines.append(board[0][i] + board[1][i] + board[2][i])\nlines.append(board[0][0] + board[1][1] + board[2][2])\nlines.append(board[0][2] + board[1][1] + board[2][0])\nif "XXX" in lines:\n    print("X wins")\nelif "OOO" in lines:\n    print("O wins")\nelif any("." in row for row in board):\n    print("Playing")\nelse:\n    print("Draw")',
      tests=["XOX\nOXO\nOOX\n", "OOO\nX.X\nX..\n", "XOX\nXOO\nOXX\n", "X..\n.O.\n...\n"],
      hints=["Make a list of all 8 lines: 3 rows, 3 columns and 2 diagonals.", "A player wins if any line is three of their mark."],
      mistake="Forgetting the diagonals."),
    P("write", "Train ticket booking", "A train has seats numbered 1 to n (first line). Read commands until `end`: `book <name>` gives the lowest free seat and prints `<name> seat <s>` (or `<name> waiting` when full, joining a waiting list), `cancel <name>` frees their seat and gives it to the first person waiting (print `<waiting name> seat <s>`), `show` prints the booked seats in seat order as `<s>:<name>` joined by spaces (or `empty`).",
      'n = int(input())\nseats = {}\nwaiting = []\nwhile True:\n    parts = input().split()\n    if parts[0] == "end":\n        break\n    if parts[0] == "book":\n        name = parts[1]\n        free = [s for s in range(1, n + 1) if s not in seats]\n        if free:\n            seats[free[0]] = name\n            print(name, "seat", free[0])\n        else:\n            waiting.append(name)\n            print(name, "waiting")\n    elif parts[0] == "cancel":\n        name = parts[1]\n        if name in waiting:\n            waiting.remove(name)\n        for s in list(seats):\n            if seats[s] == name:\n                del seats[s]\n                if waiting:\n                    nxt = waiting.pop(0)\n                    seats[s] = nxt\n                    print(nxt, "seat", s)\n    else:\n        if seats:\n            print(" ".join(str(s) + ":" + seats[s] for s in sorted(seats)))\n        else:\n            print("empty")',
      tests=["2\nbook Asha\nbook Ravi\nbook Meera\nshow\ncancel Asha\nshow\nend\n", "3\nshow\nbook X\ncancel X\nshow\nend\n"],
      hints=["A dictionary from seat number to name keeps the bookings.", "A list keeps the waiting order; pop(0) takes the first."],
      mistake="Giving a freed seat to the last person waiting instead of the first."),
    P("write", "Student records with classes", "Write a class `Student(name)` that keeps a dictionary of subject marks, with `add(subject, marks)`, `average()` and `best_subject()`. Read commands until `end`: `add <name> <subject> <marks>` (creates the student if new), `report <name>` prints `<name> avg <x> best <subject>` (average to 1 decimal; best is the highest marks, first added on ties) or `<name> not found`.",
      'class Student:\n    def __init__(self, name):\n        self.name = name\n        self.marks = {}\n\n    def add(self, subject, m):\n        self.marks[subject] = m\n\n    def average(self):\n        return sum(self.marks.values()) / len(self.marks)\n\n    def best_subject(self):\n        best = None\n        for s, m in self.marks.items():\n            if best is None or m > self.marks[best]:\n                best = s\n        return best\n\nstudents = {}\nwhile True:\n    parts = input().split()\n    if parts[0] == "end":\n        break\n    if parts[0] == "add":\n        name, subject, m = parts[1], parts[2], int(parts[3])\n        if name not in students:\n            students[name] = Student(name)\n        students[name].add(subject, m)\n    else:\n        name = parts[1]\n        if name in students:\n            s = students[name]\n            print(name, "avg", round(s.average(), 1), "best", s.best_subject())\n        else:\n            print(name, "not found")',
      tests=["add Asha maths 90\nadd Asha science 75\nadd Ravi maths 60\nreport Asha\nreport Ravi\nreport Meera\nend\n", "add X art 50\nadd X music 50\nreport X\nend\n"],
      hints=["Keep the Student objects in a dictionary by name.", "Create a student only the first time their name appears."],
      mistake="Making a new Student for every add line, which forgets earlier marks."),
]
