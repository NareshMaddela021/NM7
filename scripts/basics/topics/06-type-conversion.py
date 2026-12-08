from kit import P, bug, predict

NAME = "Type conversion"
LEARN = [
    "Turn a value into another type with int(), float(), str() and bool().",
    "int(\"42\") gives 42 and float(\"2.5\") gives 2.5. int(\"2.5\") fails: go through float first.",
    "int(7.9) cuts off the part after the point and gives 7; round(7.9) gives 8.",
    "str(25) gives the text \"25\", so you can join it with other text: \"Age \" + str(25).",
    "bool() of 0, an empty text \"\" or None is False; almost everything else is True.",
]
EXAMPLE = """
print(int("42") + 1)
print(float("2.5") * 2)
print("Age " + str(25))
print(int(7.9), round(7.9))
print(bool(0), bool("hi"))
"""
CHECKPOINT = [
    predict("What does this print?", "print(int(9.99))", ["10", "9", "9.99", "An error"], 1, "int() cuts off the decimal part; it does not round."),
    predict("What does this print?", 'print(str(4) + str(5))', ["9", "45", "4 5", "An error"], 1, "Both are now text, so + joins them."),
    predict("What does this print?", 'print(bool(""), bool("0"))', ["False False", "False True", "True True", "True False"], 1, "Empty text is False. \"0\" is not empty, so it is True."),
    bug("This should print 3. Why does it fail?", 'print(int("3.0"))', ["int() cannot read text with a point", "3.0 needs no quotes in print", "int needs two values", "Nothing is wrong"], 0, "Use int(float(\"3.0\")): float reads the point, then int makes it whole."),
    bug("This should print Total: 50. Which line has the bug?", 'total = 50\nprint("Total: " + total)', ["Line 1", "Line 2", "Both", "No bug"], 1, "Join text with text: \"Total: \" + str(total)."),
]

PROBLEMS = [
    P("type", "Text to number", "Type this program. It turns text into numbers before adding.",
      'a = "20"\nb = "22"\nprint(int(a) + int(b))',
      hints=["int() turns the text \"20\" into the number 20.", "The sum is 42."],
      mistake="Printing a + b without int(), which joins them as 2022."),
    P("type", "Number to text", "Type this program. It joins a number into a sentence with str().",
      'level = 3\nprint("You are on level " + str(level))',
      hints=["str(level) gives the text \"3\".", "Note the space before the closing quote."],
      mistake="Leaving out str(), which stops the program with a TypeError."),
    P("fix", "Fix the decimal text", "This program should read a price like `12.5` and print it as a whole number of rupees (cut off, not rounded), `12`. It crashes. Fix it.",
      "price = int(float(input()))\nprint(price)",
      starter="price = int(input())\nprint(price)",
      tests=["12.5\n", "99.99\n", "7.0\n", "100.1\n"],
      hints=["int() cannot read \"12.5\" directly.", "Read it with float() first, then int()."],
      mistake="Using round(), which gives 13 for 12.5. The task asks to cut off the decimal part."),
    P("fix", "Fix the join", "This program should print `I am 21 years old`. Fix the error.",
      'age = 21\nprint("I am " + str(age) + " years old")',
      starter='age = 21\nprint("I am " + age + " years old")',
      hints=["You cannot join text and a number with +.", "Turn age into text with str()."],
      mistake="Removing the spaces inside the quotes, which runs the words together."),
    P("change", "Round instead of cut", "This program reads a number with a point and prints `int()` of it. Change it to print the number rounded to the nearest whole number.",
      "x = float(input())\nprint(round(x))",
      starter="x = float(input())\nprint(int(x))",
      tests=["7.8\n", "2.2\n", "9.6\n", "4.0\n"],
      hints=["int() always cuts off the decimal part.", "round(x) goes to the nearest whole number."],
      mistake="Adding 1 to int(x), which is wrong for numbers like 2.2."),
    P("write", "Add as numbers and as text", "Read two whole numbers on two lines. Print their sum on the first line and the two joined as text on the second. For `12` and `34` print `46` and `1234`.",
      "a = input()\nb = input()\nprint(int(a) + int(b))\nprint(a + b)",
      tests=["12\n34\n", "5\n5\n", "100\n1\n"],
      hints=["Keep the text from input() for joining.", "Use int() only for the sum."],
      mistake="Converting both with int() first, which makes joining impossible."),
    P("write", "Truthy or not", "Read one line and print `True` if it is not empty and `False` if it is empty, using `bool()`.",
      "line = input()\nprint(bool(line))",
      tests=["hello\n", "\n", "0\n", " \n"],
      hints=["bool() of an empty text is False.", "A space is not empty."],
      mistake="Using bool(int(line)). That fails for words and for empty lines."),
    P("write", "Percentage", "Read marks scored and total marks (whole numbers). Print the percentage as a whole number (cut off), followed by `%`, with no space, for example `84%`.",
      'got = int(input())\ntotal = int(input())\nprint(str(int(got * 100 / total)) + "%")',
      tests=["42\n50\n", "1\n3\n", "100\n100\n", "0\n80\n"],
      hints=["The percentage is got * 100 / total.", "int() cuts it to a whole number; str() lets you join the %."],
      mistake="Using print(value, \"%\"), which puts a space before the %."),
    P("write", "Digits back to a number", "Read three digits on three lines, for example `4`, `0`, `7`. Join them as text and turn the result into a number. Print the number plus 1 (`408`).",
      "a = input()\nb = input()\nc = input()\nn = int(a + b + c)\nprint(n + 1)",
      tests=["4\n0\n7\n", "0\n0\n9\n", "9\n9\n9\n"],
      hints=["Join the three pieces of text first: a + b + c.", "Then int() turns \"407\" into 407."],
      mistake="Adding the digits as numbers, which gives 11 instead of 407."),
    P("write", "Average as text", "Read two whole numbers. Print `Average: <value>` where the value is their average as a float, joined with + and str() (not with a comma).",
      'a = int(input())\nb = int(input())\nprint("Average: " + str((a + b) / 2))',
      tests=["3\n4\n", "10\n10\n", "0\n5\n"],
      hints=["Work out (a + b) / 2 first.", "Then join with \"Average: \" + str(...)."],
      mistake="Writing str(a + b) / 2, which tries to divide text."),
    P("change", "Floats in the sum", "This program reads two whole numbers and prints their sum. Change it so it reads numbers that may have a point (like `1.5`) and prints their sum.",
      "a = float(input())\nb = float(input())\nprint(a + b)",
      starter="a = int(input())\nb = int(input())\nprint(a + b)",
      tests=["1.5\n2.25\n", "3\n4\n", "0.1\n0.4\n"],
      hints=["int() fails on text with a point.", "Use float() for both numbers."],
      mistake="Changing only one of the two conversions."),
    P("write", "Count the zeros", "Read a whole number and print how many digits `0` it has. Turn it into text with str() and use the `count` method.",
      'n = int(input())\nprint(str(n).count("0"))',
      tests=["1005\n", "777\n", "0\n", "1000000\n"],
      hints=["str(n) gives the digits as text.", "text.count(\"0\") counts the zeros."],
      mistake="Calling n.count(\"0\") on the number; numbers have no count method."),
]
