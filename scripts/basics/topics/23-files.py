from kit import P, bug, predict

NAME = "Files (read and write)"
LEARN = [
    "open(name) opens a file. Use with open(name) as f: so the file closes by itself at the end of the block.",
    "f.read() gives the whole text, f.readlines() gives a list of lines, and for line in f: reads one line at a time.",
    "Each line keeps its \"\\n\" at the end. line.strip() removes it.",
    "open(name, \"w\") writes a new file (replacing an old one), and \"a\" adds to the end. f.write(text) does not add a new line by itself.",
    "Opening a file that does not exist for reading raises FileNotFoundError.",
]
EXAMPLE = """
with open("notes.txt", "w") as f:
    f.write("first line\\n")
    f.write("second line\\n")

with open("notes.txt") as f:
    for line in f:
        print(line.strip().upper())
"""
CHECKPOINT = [
    predict("What does this print?", 'with open("a.txt", "w") as f:\n    f.write("hi")\n    f.write("there")\nwith open("a.txt") as f:\n    print(f.read())', ["hithere", "hi\nthere", "hi there", "there"], 0, "write does not add a new line, so the two parts join."),
    predict("What does this print?", 'with open("b.txt", "w") as f:\n    f.write("one\\ntwo\\nthree\\n")\nwith open("b.txt") as f:\n    print(len(f.readlines()))', ["1", "3", "4", "13"], 1, "There are three lines."),
    predict("What does this print?", 'with open("c.txt", "w") as f:\n    f.write("x\\n")\nwith open("c.txt", "a") as f:\n    f.write("y\\n")\nwith open("c.txt") as f:\n    print(f.read().split())', ["['x', 'y']", "['y']", "['x']", "['x\\ny']"], 0, "\"a\" adds to the end instead of replacing the file."),
    bug("This should keep the old lines and add a new one. What is wrong?", 'with open("log.txt", "w") as f:\n    f.write("new entry\\n")', ["\"w\" replaces the file; use \"a\" to add", "write needs two arguments", "with cannot be used for writing", "Nothing is wrong"], 0, "Opening with \"w\" empties the file first."),
    bug("The lines print with blank lines between them. Which line should change?", 'with open("d.txt") as f:\n    for line in f:\n        print(line)', ["Line 1", "Line 2", "Line 3", "No line"], 2, "Each line already ends in a new line; print(line.strip()) or print(line, end=\"\") avoids the extra one."),
]

POEM = {"poem.txt": "Roses are red\nViolets are blue\nPython is fun\nAnd so are you\n"}
MARKS = {"marks.txt": "Asha 90\nRavi 75\nMeera 88\nKiran 62\n"}
NUMBERS = {"numbers.txt": "12\n7\n30\n-4\n15\n"}

PROBLEMS = [
    P("type", "Read a file", "Type this program. It reads the file `poem.txt` and prints it with line numbers.",
      'with open("poem.txt") as f:\n    n = 1\n    for line in f:\n        print(n, line.strip())\n        n += 1',
      files=POEM,
      hints=["with open(...) as f: opens the file for reading.", "line.strip() removes the new line at the end."],
      mistake="Printing line without strip, which adds blank lines between them."),
    P("type", "Write then read", "Type this program. It writes three lines to a file and then reads them back.",
      'with open("todo.txt", "w") as f:\n    f.write("buy milk\\n")\n    f.write("call Ravi\\n")\n    f.write("study Python\\n")\n\nwith open("todo.txt") as f:\n    print(f.read())',
      hints=["\"w\" opens a file for writing.", "Add \\n yourself at the end of each line."],
      mistake="Forgetting \\n, which puts all the tasks on one line."),
    P("fix", "Fix the blank lines", "This program should print each line of `poem.txt` with no blank lines between them. Fix it.",
      'with open("poem.txt") as f:\n    for line in f:\n        print(line.strip())',
      starter='with open("poem.txt") as f:\n    for line in f:\n        print(line)',
      files=POEM,
      hints=["Each line already ends with a new line.", "Remove it with strip()."],
      mistake="Using print(line, end=\" \"), which puts a space at the start of each next line."),
    P("fix", "Fix the mode", "This program should add `Kiran 70` to the end of `marks.txt` and then print the number of lines (5). It loses the old lines. Fix it.",
      'with open("marks.txt", "a") as f:\n    f.write("Kiran 70\\n")\nwith open("marks.txt") as f:\n    print(len(f.readlines()))',
      starter='with open("marks.txt", "w") as f:\n    f.write("Kiran 70\\n")\nwith open("marks.txt") as f:\n    print(len(f.readlines()))',
      files=MARKS,
      hints=["\"w\" empties the file first.", "\"a\" adds to the end."],
      mistake="Using \"r\", which cannot write."),
    P("fix", "Fix the missing file", "This program should print the first line of `notes.txt`, or `No notes yet` if the file does not exist. It crashes. Fix it.",
      'try:\n    with open("notes.txt") as f:\n        print(f.readline().strip())\nexcept FileNotFoundError:\n    print("No notes yet")',
      starter='with open("notes.txt") as f:\n    print(f.readline().strip())',
      hints=["Opening a missing file raises FileNotFoundError.", "Wrap it in try and except FileNotFoundError."],
      mistake="Creating the file with \"w\" first, which hides the problem and prints an empty line."),
    P("change", "Count lines and words", "This program prints the number of lines in `poem.txt`. Change it to also print the number of words on a second line.",
      'with open("poem.txt") as f:\n    lines = f.readlines()\nprint(len(lines))\nwords = 0\nfor line in lines:\n    words += len(line.split())\nprint(words)',
      starter='with open("poem.txt") as f:\n    lines = f.readlines()\nprint(len(lines))',
      files=POEM,
      hints=["split() breaks a line into words.", "Add up the word counts of every line."],
      mistake="Counting spaces, which is one less than the words on each line."),
    P("change", "Write the squares", "This program prints the squares of 1 to 5. Change it to write them to `squares.txt`, one per line, and then print the file's contents.",
      'with open("squares.txt", "w") as f:\n    for i in range(1, 6):\n        f.write(str(i * i) + "\\n")\nwith open("squares.txt") as f:\n    print(f.read().strip())',
      starter="for i in range(1, 6):\n    print(i * i)\nprint(\"done\")",
      hints=["write needs text, so use str().", "Add \"\\n\" after each number."],
      mistake="Writing the number without str(), which raises TypeError."),
    P("write", "Total of numbers", "The file `numbers.txt` has one whole number per line. Print their total and the largest number on two lines.",
      'with open("numbers.txt") as f:\n    nums = [int(line) for line in f]\nprint(sum(nums))\nprint(max(nums))',
      files=NUMBERS,
      hints=["int() ignores the new line at the end of each line.", "Collect the numbers in a list first."],
      mistake="Adding the lines as text, which joins them."),
    P("write", "Top student", "The file `marks.txt` has lines like `Asha 90`. Print the name of the student with the highest marks and their marks.",
      'best_name = ""\nbest = -1\nwith open("marks.txt") as f:\n    for line in f:\n        name, m = line.split()\n        if int(m) > best:\n            best = int(m)\n            best_name = name\nprint(best_name, best)',
      files=MARKS,
      hints=["Split each line into a name and marks.", "Keep the best so far."],
      mistake="Comparing the marks as text, where \"9\" is bigger than \"10\"."),
    P("write", "Copy in capitals", "Read `poem.txt` and write every line in capitals to `loud.txt`. Then print the contents of `loud.txt`.",
      'with open("poem.txt") as src:\n    text = src.read()\nwith open("loud.txt", "w") as dst:\n    dst.write(text.upper())\nwith open("loud.txt") as f:\n    print(f.read().strip())',
      files=POEM,
      hints=["Read the whole text, change it, then write it.", "Open the new file with \"w\"."],
      mistake="Writing to poem.txt itself while still reading it."),
    P("write", "Save input lines", "Read n and then n lines of text from the input. Write them to `saved.txt`, one per line, then read the file back and print each line with its length, as `<line> <length>`.",
      'n = int(input())\nwith open("saved.txt", "w") as f:\n    for i in range(n):\n        f.write(input() + "\\n")\nwith open("saved.txt") as f:\n    for line in f:\n        line = line.strip()\n        print(line, len(line))',
      tests=["2\nhello\nhi\n", "3\na\nbb\nccc\n"],
      hints=["Write each input line with \"\\n\" after it.", "Strip each line before measuring it."],
      mistake="Measuring the line before strip, which counts the new line too."),
    P("write", "Filter to a new file", "The file `numbers.txt` has one whole number per line. Write only the positive even numbers to `evens.txt`, one per line, then print how many were written and the contents of `evens.txt` joined by spaces.",
      'with open("numbers.txt") as f:\n    nums = [int(line) for line in f]\nevens = [n for n in nums if n > 0 and n % 2 == 0]\nwith open("evens.txt", "w") as f:\n    for n in evens:\n        f.write(str(n) + "\\n")\nprint(len(evens))\nwith open("evens.txt") as f:\n    print(" ".join(f.read().split()))',
      files=NUMBERS,
      hints=["Filter the list with a condition.", "split() on the file text gives the numbers back as words."],
      mistake="Counting -4 as a positive even number."),
]
