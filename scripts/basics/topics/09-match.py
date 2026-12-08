from kit import P, bug, predict

NAME = "Switch / match"
LEARN = [
    "match picks one block from many by the value of a variable. Other languages call it switch.",
    "Write match value: and then a case for each value: case 1: or case \"tea\":.",
    "case _: is the default. It runs when no other case matched, like else.",
    "One case can match several values with |: case \"sat\" | \"sun\":.",
    "Only the first matching case runs. In Python there is no fall-through and no break needed.",
]
EXAMPLE = """
day = 3
match day:
    case 1:
        print("Monday")
    case 2:
        print("Tuesday")
    case 3:
        print("Wednesday")
    case _:
        print("Another day")
"""
CHECKPOINT = [
    predict("What does this print?", 'x = 2\nmatch x:\n    case 1:\n        print("one")\n    case 2:\n        print("two")\n    case _:\n        print("other")', ["one", "two", "other", "two\nother"], 1, "Only the first matching case runs; there is no fall-through in Python."),
    predict("What does this print?", 'x = 9\nmatch x:\n    case 1:\n        print("one")\n    case _:\n        print("other")', ["one", "other", "9", "Nothing"], 1, "No case matched 9, so case _ runs."),
    predict("What does this print?", 'd = "sun"\nmatch d:\n    case "sat" | "sun":\n        print("weekend")\n    case _:\n        print("weekday")', ["weekend", "weekday", "sun", "An error"], 0, "| lets one case match either value."),
    bug("Why does this fail?", 'x = 1\nmatch x\n    case 1:\n        print("one")', ["match x needs a colon at the end", "case must not be indented", "1 must be in quotes", "print needs two values"], 0, "The match line ends with a colon, like if."),
    bug("This should print \"other\" for any value but 1. Which line has the bug?", 'x = 5\nmatch x:\n    case 1:\n        print("one")\n    case else:\n        print("other")', ["Line 2", "Line 3", "Line 5", "No bug"], 2, "The default case is written case _:, not case else:."),
]

PROBLEMS = [
    P("type", "Day names", "Type this program. It reads a day number and prints its name.",
      'n = int(input())\nmatch n:\n    case 1:\n        print("Monday")\n    case 2:\n        print("Tuesday")\n    case 3:\n        print("Wednesday")\n    case _:\n        print("Later in the week")',
      tests=["1\n", "3\n", "6\n"],
      hints=["Each case is indented under match, and its code under the case.", "case _ catches every other number."],
      mistake="Forgetting the colon after match n or after a case."),
    P("type", "Menu choice", "Type this program. It reads a menu letter and prints the item.",
      'c = input()\nmatch c:\n    case "t":\n        print("Tea")\n    case "c":\n        print("Coffee")\n    case _:\n        print("Water")',
      tests=["t\n", "c\n", "x\n"],
      hints=["The cases compare text, so the letters are in quotes.", "Indent carefully: 4 spaces for case, 8 for print."],
      mistake="Writing case t: without quotes, which makes t a new name that matches everything."),
    P("fix", "Fix the default", "This program should print `Unknown` for any colour other than red or green. Fix the error.",
      'c = input()\nmatch c:\n    case "red":\n        print("Stop")\n    case "green":\n        print("Go")\n    case _:\n        print("Unknown")',
      starter='c = input()\nmatch c:\n    case "red":\n        print("Stop")\n    case "green":\n        print("Go")\n    default:\n        print("Unknown")',
      tests=["red\n", "green\n", "blue\n"],
      hints=["Python does not use default; it uses one special name.", "The catch-all case is case _:."],
      mistake="Writing default: as in other languages. Python has no default keyword; the catch-all is case _:."),
    P("fix", "Fix the quotes", "This program should print `Hot` for `summer` and `Cold` for `winter`, and `Mild` otherwise. It prints the wrong thing. Fix it.",
      's = input()\nmatch s:\n    case "summer":\n        print("Hot")\n    case "winter":\n        print("Cold")\n    case _:\n        print("Mild")',
      starter='s = input()\nmatch s:\n    case "summer":\n        print("Hot")\n    case "Winter":\n        print("Cold")\n    case _:\n        print("Mild")',
      tests=["summer\n", "winter\n", "rainy\n"],
      hints=["Matching text is case-sensitive.", "Look at the capital letter in one case."],
      mistake="Lowering the input instead of fixing the case value. Here the input is already small letters."),
    P("change", "Two values, one case", "This program prints `Weekend` only for `sat`. Change it so both `sat` and `sun` print `Weekend`, using `|` in one case.",
      'd = input()\nmatch d:\n    case "sat" | "sun":\n        print("Weekend")\n    case _:\n        print("Weekday")',
      starter='d = input()\nmatch d:\n    case "sat":\n        print("Weekend")\n    case _:\n        print("Weekday")',
      tests=["sat\n", "sun\n", "mon\n"],
      hints=["One case can list several values.", 'case "sat" | "sun":'],
      mistake='Writing case "sat" or "sun":. In a case, use | to join values.'),
    P("write", "Grade meaning", "Read a grade letter (`A`, `B`, `C` or anything else) and print `Excellent`, `Good`, `Fair`, or `Invalid` using match.",
      'g = input()\nmatch g:\n    case "A":\n        print("Excellent")\n    case "B":\n        print("Good")\n    case "C":\n        print("Fair")\n    case _:\n        print("Invalid")',
      tests=["A\n", "B\n", "C\n", "Z\n"],
      hints=["One case per letter.", "Finish with case _: for anything else."],
      mistake="Leaving out case _, so nothing is printed for other letters."),
    P("write", "Calculator", "Read a whole number, an operator (`+`, `-`, `*` or `/`) and another whole number, each on its own line. Print the result using match on the operator. For any other operator print `Unknown operator`.",
      'a = int(input())\nop = input()\nb = int(input())\nmatch op:\n    case "+":\n        print(a + b)\n    case "-":\n        print(a - b)\n    case "*":\n        print(a * b)\n    case "/":\n        print(a / b)\n    case _:\n        print("Unknown operator")',
      tests=["6\n+\n3\n", "6\n-\n3\n", "6\n*\n3\n", "6\n/\n3\n", "6\n%\n3\n"],
      hints=["match op: with one case for each operator.", "Each case prints a different calculation."],
      mistake="Matching on a or b instead of the operator."),
    P("write", "Month length", "Read a month number (1 to 12, not a leap year) and print how many days it has. Use match with `|` to group months: 2 has 28; 4, 6, 9, 11 have 30; the others have 31.",
      "m = int(input())\nmatch m:\n    case 2:\n        print(28)\n    case 4 | 6 | 9 | 11:\n        print(30)\n    case _:\n        print(31)",
      tests=["2\n", "4\n", "1\n", "11\n", "12\n"],
      hints=["Group the 30-day months in one case.", "case _ gives 31 for the rest."],
      mistake="Writing case 4, 6, 9, 11:, which matches a group of four values, not any one of them."),
    P("write", "Traffic light", "Read a colour and print what to do: `red` gives `Stop`, `yellow` or `amber` gives `Wait`, `green` gives `Go`. Ignore capital letters by matching on `colour.lower()`. Anything else gives `Broken light`.",
      'colour = input()\nmatch colour.lower():\n    case "red":\n        print("Stop")\n    case "yellow" | "amber":\n        print("Wait")\n    case "green":\n        print("Go")\n    case _:\n        print("Broken light")',
      tests=["RED\n", "Amber\n", "green\n", "blue\n", "yellow\n"],
      hints=["match colour.lower(): turns the text to small letters first.", "Use | for yellow and amber."],
      mistake="Writing capital letters in the cases while matching the lowered text."),
    P("write", "Command parser", "Read a command line such as `go north`, `look` or `quit`. Split it into words and match on the list: `[\"go\", direction]` prints `Going <direction>`, `[\"look\"]` prints `You see a room`, `[\"quit\"]` prints `Bye`, anything else prints `I do not understand`.",
      'words = input().split()\nmatch words:\n    case ["go", direction]:\n        print("Going", direction)\n    case ["look"]:\n        print("You see a room")\n    case ["quit"]:\n        print("Bye")\n    case _:\n        print("I do not understand")',
      tests=["go north\n", "look\n", "quit\n", "dance now please\n", "go\n"],
      hints=["input().split() gives a list of words.", "case [\"go\", direction]: matches two words and stores the second in direction."],
      mistake="Matching on the whole text instead of the list of words, so go north never matches."),
]
