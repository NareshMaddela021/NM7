from kit import P, bug, predict

NAME = "Data types"
LEARN = [
    "Every value has a type. The main ones: int (whole numbers like 7), float (numbers with a point like 2.5), str (text in quotes) and bool (True or False).",
    "type(x) tells you the type of x: type(7) is <class 'int'>.",
    "\"7\" in quotes is text, not a number: \"7\" + \"1\" gives \"71\", but 7 + 1 gives 8.",
    "Dividing with / always gives a float: 6 / 2 is 3.0.",
    "None means 'no value yet'.",
]
EXAMPLE = """
print(type(10))
print(type(3.5))
print(type("hi"))
print(type(True))
print("7" + "1", 7 + 1)
"""
CHECKPOINT = [
    predict("What does this print?", 'print("5" + "5")', ["10", "55", "5 5", "An error"], 1, "Both are text, so + joins them: 55."),
    predict("What does this print?", "print(8 / 2)", ["4", "4.0", "8/2", "0.25"], 1, "/ always gives a float, so 8 / 2 is 4.0."),
    predict("What does this print?", "print(type(False))", ["<class 'str'>", "<class 'bool'>", "<class 'int'>", "False"], 1, "True and False are bool values."),
    bug("Why does this fail?", 'age = 20\nprint("Age: " + age)', ["age must be in quotes when made", "You cannot add text and a number with +", "print takes only text", "Age needs a capital"], 1, "+ cannot join a str and an int. Use a comma, or str(age)."),
    bug("This should print True. Which line has the bug?", "done = true\nprint(done)", ["Line 1", "Line 2", "Both", "No bug"], 0, "The bool values are True and False with a capital letter."),
]

PROBLEMS = [
    P("type", "Four types", "Type this program. It prints the type of four values.",
      'print(type(42))\nprint(type(9.75))\nprint(type("Nm7"))\nprint(type(True))',
      hints=["Each line uses type() inside print().", "Notice that True has a capital T."],
      mistake="Writing true in small letters. Python only knows True and False."),
    P("type", "Text or number", "Type this program. It shows that the same digits behave differently as text and as numbers.",
      'print("12" + "3")\nprint(12 + 3)',
      hints=["The first line joins two pieces of text.", "The second line adds two numbers."],
      mistake="Expecting both lines to print 15. Quoted digits are text."),
    P("type", "A float result", "Type this program. Division with / always gives a number with a point.",
      "print(10 / 4)\nprint(9 / 3)",
      hints=["10 / 4 is 2.5.", "9 / 3 is 3.0, not 3."],
      mistake="Expecting 3 instead of 3.0. The / operator always gives a float."),
    P("fix", "Fix the bool", "This program should print `True`, but it gives an error. Fix it.",
      "is_open = True\nprint(is_open)",
      starter="is_open = true\nprint(is_open)",
      hints=["The error says a name is not defined.", "Bool values start with a capital letter."],
      mistake='Putting "True" in quotes. That makes it text, not a bool value.'),
    P("fix", "Fix the join", "This program should print `Score: 90`, but it gives an error. Fix the second line.",
      'score = 90\nprint("Score:", score)',
      starter='score = 90\nprint("Score: " + score)',
      hints=["+ can join text with text only.", 'Use a comma instead: print("Score:", score).'],
      mistake='Using + with str(score) but forgetting the space, which prints Score:90.'),
    P("change", "Make it a float", "This program prints `7`. Change the value so that it prints `7.0`.",
      "n = 7.0\nprint(n)",
      starter="n = 7\nprint(n)",
      hints=["A float has a decimal point.", "Write the number with .0 at the end."],
      mistake='Writing n = "7.0". That prints the same, but it is text, not a float.'),
    P("write", "What type is it", "Store `3.14` in a variable `pi` and print its type. The output must be `<class 'float'>`.",
      "pi = 3.14\nprint(type(pi))",
      hints=["Make the variable first.", "Put type(pi) inside print()."],
      mistake="Printing type without brackets around pi: type pi is not valid Python."),
    P("write", "Count the digits", "Store the number `2026` in a variable. Turn it into text with `str()` and print how many characters it has, using `len()`. The output is `4`.",
      "year = 2026\nprint(len(str(year)))",
      hints=["len() works on text, not on numbers.", "str(year) gives \"2026\"; len of that is 4."],
      mistake="Calling len(year) on the number. len() does not work on an int."),
    P("change", "Join as text", "This program adds two numbers and prints `13`. Change it so the values are text and the program prints `103` (the digits joined).",
      'a = "10"\nb = "3"\nprint(a + b)',
      starter="a = 10\nb = 3\nprint(a + b)",
      hints=["Text values go inside quotes.", "With text, + joins instead of adding."],
      mistake='Printing "103" directly. The task is to change a and b into text.'),
    P("write", "Empty or not", "Make a variable `note` that holds `None`. Print `note`, and on the next line print whether it is None using `note is None`. Output:\n\n```\nNone\nTrue\n```",
      "note = None\nprint(note)\nprint(note is None)",
      hints=["None has a capital N and no quotes.", "note is None gives True or False."],
      mistake='Writing note = "None". Then it is text, and note is None is False.'),
    P("write", "Types in a line", "Print the type names of `5`, `5.0` and `\"5\"` on one line, separated by spaces, using `type(x).__name__`. The output is `int float str`.",
      'print(type(5).__name__, type(5.0).__name__, type("5").__name__)',
      hints=["type(5).__name__ gives the short name int.", "Pass all three to one print() with commas."],
      mistake="Printing type(5) on its own, which shows <class 'int'> instead of int."),
    P("write", "Whole and part", "Store `17.75` in `price`. Print the whole-number part using `int(price)` and, on the next line, the type of that result. Output:\n\n```\n17\n<class 'int'>\n```",
      "price = 17.75\nwhole = int(price)\nprint(whole)\nprint(type(whole))",
      hints=["int() cuts off everything after the point.", "Store the result in a variable so you can print it and its type."],
      mistake="Expecting int(17.75) to round up to 18. int() always cuts the decimal part off."),
]
