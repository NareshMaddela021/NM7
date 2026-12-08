from kit import P, bug, predict

NAME = "Variables"
LEARN = [
    "A variable is a name that holds a value: age = 20 puts 20 in a box called age.",
    "The = sign means 'store the value on the right in the name on the left'. It is not 'equals' as in maths.",
    "You can change a variable later: age = age + 1 makes it one bigger.",
    "Names use letters, digits and _, cannot start with a digit, and are case-sensitive (Age and age are different).",
    "print(age) prints the value; print(\"age\") prints the word age.",
]
EXAMPLE = """
name = "Asha"
age = 20
print(name, "is", age)
age = age + 1
print("Next year:", age)
"""
CHECKPOINT = [
    predict("What does this print?", "x = 5\nx = x + 3\nprint(x)", ["5", "3", "8", "x + 3"], 2, "x starts as 5, then x + 3 is 8 and is stored back in x."),
    predict("What does this print?", 'city = "Delhi"\nprint("city")', ["Delhi", "city", '"city"', "An error"], 1, "Inside quotes it is just the word city, not the variable."),
    predict("What does this print?", "a = 2\nb = a\na = 9\nprint(b)", ["2", "9", "a", "11"], 0, "b got the value 2 when b = a ran. Changing a later does not change b."),
    bug("Which line has the bug?", "total = 10\nprint(Total)", ["Line 1", "Line 2", "Both lines", "No bug"], 1, "Names are case-sensitive: Total is not the same name as total."),
    bug("Why does this fail?", "2nd_place = \"Ravi\"\nprint(2nd_place)", ["Names cannot start with a digit", "Text needs single quotes", "print needs two values", "Ravi is a reserved word"], 0, "A variable name may contain digits but cannot start with one: second_place works."),
]

PROBLEMS = [
    P("type", "Store and print", "Type this program. It stores a name in a variable and prints it.",
      'name = "Ravi"\nprint(name)',
      hints=["The variable name has no quotes; the text value has quotes.", "print(name) prints what is inside the variable."],
      mistake='Writing print("name"). That prints the word name, not Ravi.'),
    P("type", "Change a variable", "Type this program and see how the value changes.",
      "score = 10\nprint(score)\nscore = 25\nprint(score)",
      hints=["The second = replaces the old value.", "There are two print() lines, so two lines of output."],
      mistake="Thinking a variable keeps both values. It keeps only the last one stored."),
    P("fix", "Fix the name", "This program should print `Pune`, but it stops with an error. Fix it.",
      'city = "Pune"\nprint(city)',
      starter='city = "Pune"\nprint(City)',
      hints=["Read the error: it says a name is not defined.", "Capital and small letters must match exactly."],
      mistake="Changing the first line to City and forgetting the second. Both names must be spelt the same way."),
    P("fix", "Fix the order", "This program should print `100`, but it gives an error. Fix it.",
      "marks = 100\nprint(marks)",
      starter="print(marks)\nmarks = 100",
      hints=["Python runs the lines from top to bottom.", "A variable must get its value before it is used."],
      mistake="Thinking the order of lines does not matter. A name must be stored before it is printed."),
    P("change", "Grow by one", "This program prints `5`. Change it so the value of `count` goes up by 1 before printing, so it prints `6`. Keep the first line.",
      "count = 5\ncount = count + 1\nprint(count)",
      starter="count = 5\nprint(count)",
      hints=["You need a new line between the two lines.", "count = count + 1 adds one to count."],
      mistake="Changing the first line to count = 6. The task is to add 1 using the variable."),
    P("write", "Two variables", "Make a variable `item` with the text `Pen` and a variable `price` with the number `10`. Print them on one line so the output is `Pen 10`.",
      'item = "Pen"\nprice = 10\nprint(item, price)',
      hints=["Make the two variables first, one on each line.", "print(item, price) puts a space between them."],
      mistake="Putting the number in quotes is fine here, but writing print(\"item\", \"price\") prints the names, not the values."),
    P("write", "Swap two values", "`a` holds `3` and `b` holds `7`. Write a program that swaps them, then prints `a = 7` on the first line and `b = 3` on the second.\n\nStart with `a = 3` and `b = 7`.",
      'a = 3\nb = 7\na, b = b, a\nprint("a =", a)\nprint("b =", b)',
      hints=["You can use a third variable to hold one value for a moment.", "Python can also swap in one line: a, b = b, a"],
      mistake="Writing a = b and then b = a. After the first line both are 7, so the 3 is lost."),
    P("write", "Total bill", "A cup of tea costs 15 and a samosa costs 20. Store each price in its own variable, add them in a third variable `total`, and print `Total: 35`.",
      'tea = 15\nsamosa = 20\ntotal = tea + samosa\nprint("Total:", total)',
      hints=["Make tea = 15 and samosa = 20.", "total = tea + samosa, then print \"Total:\" and total with a comma."],
      mistake='Printing "Total: 35" as fixed text. Use the variables so the total changes when a price changes.'),
    P("change", "Many updates", "The program prints the final value of `money`. Change only the last update line so that the final value printed is `150` instead of `90`.",
      "money = 100\nmoney = money - 20\nmoney = money + 70\nprint(money)",
      starter="money = 100\nmoney = money - 20\nmoney = money + 10\nprint(money)",
      hints=["Work out the value after the second line: 100 - 20.", "80 plus what makes 150?"],
      mistake="Changing the first line instead of the last update. Only the last money = ... line should change."),
    P("write", "Three in a row", "Make `x = 4`. Then make `y` twice `x`, and `z` equal to `y` plus `x`. Print `x`, `y` and `z` on one line separated by spaces: `4 8 12`.",
      "x = 4\ny = x * 2\nz = y + x\nprint(x, y, z)",
      hints=["* means multiply: x * 2.", "Work out y first, then z uses y."],
      mistake="Working out z before y has a value. Each line can only use names made above it."),
]
