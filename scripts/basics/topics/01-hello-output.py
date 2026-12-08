from kit import P, bug, predict

NAME = "Hello world and output"
LEARN = [
    "A program is a list of instructions that the computer runs from top to bottom.",
    "print() shows text on the screen. Put the text inside quotes: print(\"Hello\").",
    "Each print() starts a new line. print() with nothing inside prints an empty line.",
    "Separate several values with commas: print(\"Age\", 20) puts one space between them.",
    "sep= changes that space and end= changes the new line at the end.",
]
EXAMPLE = """
print("Hello, World!")
print("I am learning Python.")
print("Age", 20)
print("a", "b", "c", sep="-")
"""
CHECKPOINT = [
    predict("What does this print?", 'print("Good", "morning")', ["Goodmorning", "Good morning", "Good, morning", '"Good" "morning"'], 1,
            "Values separated by commas are printed with one space between them."),
    predict("What does this print?", 'print("A", end="")\nprint("B")', ["A\nB", "AB", "A B", "B"], 1,
            "end=\"\" stops print from going to a new line, so B comes right after A."),
    predict("What does this print?", 'print(1, 2, 3, sep="+")', ["1 2 3", "6", "1+2+3", "123"], 2,
            "sep is put between the values. Nothing is added up: it just prints the text."),
    bug("Which line has the bug?", 'print("Hi")\nPrint("Bye")',
        ["Line 1", "Line 2", "Both lines", "No bug"], 1, "Python is case-sensitive: print must be written in small letters."),
    bug("Why does this code fail?", 'print("Hello)', ["print needs a capital P", "The closing quote is missing", "Text cannot be printed", "There must be two lines"], 1,
        "Every opening quote needs a closing quote: print(\"Hello\")."),
]

PROBLEMS = [
    P("type", "Your first program", "Type this program exactly and press Run, then Submit. It prints one line.",
      'print("Hello, World!")',
      hints=["Copy every character: the capital H and W, the comma and the exclamation mark.", "The text goes inside double quotes, inside the brackets of print."],
      mistake="Writing hello, world! in small letters. The check is case-sensitive, so it must be exactly Hello, World!"),
    P("type", "Two lines", "Type this program. Each print() puts its text on its own line.",
      'print("Welcome to Nm7")\nprint("Let us learn to code")',
      hints=["There are two print() calls, one on each line.", "Check the spelling of every word inside the quotes."],
      mistake="Putting both sentences inside one print(). Then they come out on the same line."),
    P("fix", "Fix the quotes", "This program should print `I love Python`, but it does not run. Fix it.",
      'print("I love Python")',
      starter='print("I love Python)',
      hints=["Read the error message: it points to the line with the problem.", "Text needs a quote at the start and another at the end."],
      mistake="Adding the missing quote in the wrong place, for example after the bracket. The quote must come before the closing bracket."),
    P("fix", "Fix the capital letter", "This program should print `Good morning`, but it gives an error. Fix it.",
      'print("Good morning")',
      starter='Print("Good morning")',
      hints=["Python cares about capital and small letters.", "The command is print, all in small letters."],
      mistake="Changing the text inside the quotes. The text is fine; the name of the command is the problem."),
    P("change", "Join with dashes", "This program prints `10 20 30`. Change it so it prints `10-20-30` instead, using sep.",
      'print(10, 20, 30, sep="-")',
      starter="print(10, 20, 30)",
      hints=["sep= sets what goes between the values.", 'Add sep="-" after the last value, inside the brackets.'],
      mistake='Writing print("10-20-30"). It prints the same text, but the task is to use sep.'),
    P("write", "A small card", "Write a program that prints this card exactly, line by line:\n\n```\nName: Asha\nCity: Pune\n\nThank you\n```\n\nThere is an empty line before `Thank you`.",
      'print("Name: Asha")\nprint("City: Pune")\nprint()\nprint("Thank you")',
      hints=["Use one print() for each line.", "print() with nothing inside prints the empty line."],
      mistake='Forgetting the empty line, or printing a space for it. Use print() on its own.'),
]
