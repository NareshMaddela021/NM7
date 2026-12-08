"""MS Office: 40 easy, 40 medium, 20 hard questions on Word, Excel (formulas, functions, references, charts, pivot
tables, data tools), PowerPoint and Outlook.

Build with:  python3 scripts/aptitude/build_topic.py ms-office scripts/aptitude/topics/ms-office.py --balance

Every Excel formula question carries "excel" (the cells and the formula, or a formula copied from one cell to
another): the builder works the value out with its spreadsheet evaluator (scripts/aptitude/tech_verify.py) and
refuses to write unless exactly one option equals it. The cells shown in the question are printed from the same
dict the evaluator reads. Shortcuts are the Windows ones.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from techkit import Topic, cells_text  # noqa: E402

t = Topic(seconds={"easy": 30, "medium": 45, "hard": 75})
add = t.add


def xl(level, sub, cells, formula, right, wrong, hints, solution, shortcut, ask=None):
    """An Excel question whose answer the builder works out: the cells, then the formula."""
    shown = f"In a sheet, {cells_text(cells)}.\n" if cells else ""
    text = shown + (ask or f"What does **{formula}** return?")
    return add(level, sub, text, right, wrong, hints, solution, shortcut, excel={"cells": cells, "formula": formula},
               extra_seconds=15)


def copied(level, formula, src, dst, right, wrong, hints, solution, shortcut, ask=None):
    text = ask or f"Cell {src} holds **{formula}**. You copy {src} and paste it into {dst}. What formula does {dst} show?"
    return add(level, "excel-references", text, right, wrong, hints, solution, shortcut,
               excel={"copy": [formula, src, dst]}, extra_seconds=15)


# ============================================ EASY ============================================

add("easy", "word", "In MS Word, which shortcut opens Find and Replace with the Replace box ready?", "Ctrl + H",
    [("Ctrl + F", "Ctrl + F opens Find (the Navigation pane); it does not replace."),
     ("Ctrl + R", "Ctrl + R aligns the paragraph to the right."),
     ("Ctrl + E", "Ctrl + E centres the paragraph.")],
    ["Find alone has its own shortcut; Replace has another.", "The letter is not the first letter of Replace.",
     "It is the letter right after G on the keyboard row."],
    "Ctrl + H opens the Find and Replace dialog on the Replace tab, where you type what to find and what to put in its place.",
    "F finds, H replaces (think of H as 'Here, change it').")
add("easy", "word", "In MS Word, which shortcut starts a new page at the cursor (a manual page break)?", "Ctrl + Enter",
    [("Shift + Enter", "Shift + Enter adds a line break inside the same paragraph."),
     ("Alt + Enter", "Alt + Enter repeats the last action in Word."),
     ("Enter", "Enter only starts a new paragraph; text moves to a new page only when the page fills.")],
    ["It uses the key you press at the end of a paragraph.", "Combine it with the key used for most shortcuts.",
     "Shift with it gives a line break, not a page break."],
    "Ctrl + Enter inserts a page break, so whatever follows the cursor begins on a new page.",
    "Enter = new paragraph, Shift + Enter = new line, Ctrl + Enter = new page.")
add("easy", "word", "Which Word feature copies the formatting of selected text (font, size, colour) so you can apply it to other text?",
    "Format Painter",
    [("Styles pane", "Styles apply saved formats; they do not pick up the format of the text you selected."),
     ("Clear Formatting", "Clear Formatting removes formatting instead of copying it."),
     ("Paste Special", "Paste Special controls how copied content is pasted, not copying a look onto other text.")],
    ["Its icon is a paintbrush on the Home tab.", "Click it once to apply once, double-click to keep applying.",
     "Its name says it paints a format."],
    "Format Painter (the paintbrush on the Home tab) picks up the formatting of the selection and paints it on the next text you select.",
    "Paintbrush = copy the look, not the words.")
add("easy", "word", "To build an automatic table of contents in Word, what should the chapter and section titles use?",
    "Heading styles (Heading 1, Heading 2 and so on)",
    [("Bold text in a larger font", "Bold or large text is only a look; Word cannot tell it is a heading."),
     ("Text boxes", "Text in text boxes is not picked up by the table of contents."),
     ("Numbered lists", "A numbered list is a list format, not a heading level.")],
    ["The table of contents reads a document's structure.", "The structure comes from styles, not from how text looks.",
     "Heading 1 for chapters, Heading 2 for sections."],
    "References > Table of Contents lists every paragraph that uses a Heading style, at its level, with page numbers it can update.",
    "No heading styles, no automatic contents.")
add("easy", "word", "Which Word feature records every insertion and deletion so a reviewer can accept or reject each change?",
    "Track Changes",
    [("Compare", "Compare finds differences between two saved versions; it does not record changes as you type."),
     ("Comments", "Comments add notes beside the text; they do not record edits."),
     ("AutoCorrect", "AutoCorrect fixes typing mistakes automatically; it keeps no record for review.")],
    ["It is on the Review tab.", "Edits show in colour with the author's name.",
     "Each change can be accepted or rejected later."],
    "With Track Changes on (Review tab), Word marks every edit; the reviewer then accepts or rejects them one by one or all at once.",
    "Review tab: Track Changes records, Accept / Reject decides.")
add("easy", "word", "A college sends the same admission letter to 500 students, each with the student's own name and course from an Excel list. Which Word feature does this?",
    "Mail Merge",
    [("Templates", "A template gives a starting layout but does not fill in each student's details."),
     ("Find and Replace", "Find and Replace would mean editing and saving 500 copies by hand."),
     ("Track Changes", "Track Changes records edits; it does not make personalised copies.")],
    ["One letter, many names from a list.", "The list is the data source.",
     "The feature joins (merges) the letter with the list."],
    "Mail Merge combines a main document with a data source (such as an Excel sheet) and makes one copy per row, filling fields like Name and Course.",
    "Same letter + a list of people = Mail Merge.")
add("easy", "word", "What is the default file extension of a Word document saved in Word 2007 or later?", ".docx",
    [(".doc", ".doc is the older Word 97-2003 format."),
     (".dotx", ".dotx is a Word template, not a document."),
     (".docm", ".docm is a Word document that can hold macros.")],
    ["Newer Office formats end in an extra letter.", "The extra letter is x (XML based).",
     "m means macros, t means template."],
    "Since Word 2007 a normal document is saved as .docx; .doc is the old format, .docm allows macros and .dotx is a template.",
    "x = normal, m = macros, t (in .dotx) = template.")
add("easy", "word", "In Word, which key runs the Spelling and Grammar check?", "F7",
    [("F5", "F5 opens Go To (Find and Replace on the Go To tab)."),
     ("F1", "F1 opens Help."),
     ("F12", "F12 opens Save As.")],
    ["It is a function key.", "Shift with the same key opens the Thesaurus.", "It is between F6 and F8."],
    "F7 starts the Spelling and Grammar check; Shift + F7 opens the Thesaurus.",
    "F7 for spelling, Shift + F7 for synonyms.")

add("easy", "excel-basics", "In Excel, what does the cell reference **C5** mean?", "Column C, row 5",
    [("Row C, column 5", "Excel writes the column letter first and the row number second."),
     ("The fifth sheet, cell C", "A cell reference names a column and a row, not a sheet number."),
     ("Five cells starting at C", "A range would be written with a colon, like C1:C5.")],
    ["Columns have letters, rows have numbers.", "The letter comes first.", "C is the third column."],
    "A cell reference is the column letter followed by the row number: C5 is where column C meets row 5.",
    "Letter = column, number = row.")
add("easy", "excel-basics", "In Excel, every formula must begin with which character?", "=",
    [("#", "# appears in error values such as #N/A, not at the start of a formula."),
     ("$", "$ fixes a row or column in a reference; it does not start a formula."),
     ("@", "@ is used for implicit intersection in newer Excel, not to start a formula.")],
    ["Without it, Excel treats the entry as text or a number.", "It is the sign used in maths for 'equals'.",
     "Type it, then the formula."],
    "A formula starts with an equals sign, for example =A1+A2; without it Excel stores what you typed as text or a number.",
    "Start with = to calculate.")
add("easy", "excel-basics", "A cell in Excel shows **#####**. What is the most likely reason?",
    "The column is too narrow to show the number or date",
    [("The formula has a spelling mistake", "A misspelt function shows #NAME?, not hashes."),
     ("The cell is divided by zero", "Division by zero shows #DIV/0!."),
     ("The sheet is protected", "Protection stops editing; it does not hide values as hashes.")],
    ["Try making the column wider.", "The value is fine; it just does not fit.", "Double-click the column border."],
    "Excel fills a cell with # signs when a number or date is wider than the column. Widen the column (double-click the border) and the value shows.",
    "Hashes = make the column wider.")
add("easy", "excel-basics", "Which Excel feature keeps the header row visible while you scroll down a long list?", "Freeze Panes",
    [("Split", "Split divides the window into panes that scroll separately; it is not the usual way to pin a header."),
     ("Wrap Text", "Wrap Text shows long text on several lines inside a cell."),
     ("Merge and Center", "Merge and Center joins cells into one; it does not pin rows.")],
    ["It is on the View tab.", "It pins rows above or columns to the left of a cell.", "Freeze Top Row is one of its choices."],
    "View > Freeze Panes > Freeze Top Row keeps row 1 on screen while the rest of the sheet scrolls.",
    "Freeze the top row, scroll the rest.")
add("easy", "excel-basics", "In Excel, which shortcut inserts AutoSum (a SUM of the cells above or to the left)?", "Alt + =",
    [("Ctrl + S", "Ctrl + S saves the workbook."),
     ("Ctrl + =", "Ctrl + = is not the AutoSum shortcut."),
     ("Shift + S", "Shift + S just types a capital S.")],
    ["It uses the equals key.", "It is not Ctrl this time.", "Hold the key left of the space bar on most laptops' left side."],
    "Alt + = types =SUM( ) with the range of numbers above (or to the left) already selected.",
    "Alt + = = AutoSum.")
add("easy", "excel-basics", "Which Excel tool shows a drop-down list in a cell so people can only pick allowed values (for example, a list of branches)?",
    "Data Validation",
    [("Conditional Formatting", "Conditional Formatting changes how a cell looks; it does not limit what is typed."),
     ("Filter", "A filter hides rows; it does not control entries."),
     ("Flash Fill", "Flash Fill fills a pattern from examples.")],
    ["It is on the Data tab.", "It checks what is typed into the cell.", "Choose Allow: List."],
    "Data > Data Validation > Allow: List with the allowed values gives the cell a drop-down and rejects anything else.",
    "Validation = rules on what goes in.")
add("easy", "excel-basics", "Which Excel feature colours cells automatically, for example marks in red when they are below 40?",
    "Conditional Formatting",
    [("Data Validation", "Data Validation limits what can be typed; it does not colour cells."),
     ("Cell Styles", "Cell Styles apply a fixed look, not one that depends on the value."),
     ("Sort", "Sorting reorders rows; it does not colour them.")],
    ["The colour depends on a condition.", "It is on the Home tab.", "Highlight Cells Rules > Less Than."],
    "Home > Conditional Formatting > Highlight Cells Rules > Less Than 40 colours each cell whose value is under 40 and updates when the value changes.",
    "Format on a condition = Conditional Formatting.")
add("easy", "excel-charts", "Which chart best shows how a shop's monthly sales changed over a year?", "Line chart",
    [("Pie chart", "A pie shows parts of one whole, not change over time."),
     ("Scatter chart", "Scatter shows how two number columns relate, not a time series of one value."),
     ("Doughnut chart", "A doughnut is a pie with a hole; it also shows parts of a whole.")],
    ["The months are in order.", "You want to see the rise and fall.", "Points joined left to right."],
    "A line chart joins the monthly values in order, so the trend (rise, fall, peaks) is easy to see.",
    "Trend over time = line.")
add("easy", "excel-charts", "Which chart best shows how one month's household budget is split between rent, food, travel and savings?",
    "Pie chart",
    [("Line chart", "A line chart is for change over time."),
     ("Scatter chart", "Scatter is for the relationship between two number columns."),
     ("Stock chart", "A stock chart shows high, low and close prices.")],
    ["You are showing parts of one total.", "The parts add up to 100%.", "Slices of a circle."],
    "A pie chart shows each part as a slice of one whole, which suits a single month's budget split.",
    "Parts of one whole = pie (one series only).")
add("easy", "excel-data", "In an Excel pivot table, a numeric field dragged to the Values area is summarised how, by default?",
    "Sum",
    [("Count", "Count is the default for a text field, not a numeric one."),
     ("Average", "Average must be chosen in Value Field Settings."),
     ("Max", "Max must be chosen in Value Field Settings.")],
    ["Numbers are usually added up.", "Text fields are counted instead.", "Change it in Value Field Settings."],
    "A pivot table adds up a numeric field by default (Sum of ...); a text field is counted. Value Field Settings changes it.",
    "Numbers sum, text counts.")
add("easy", "excel-data", "Which Excel tool splits **Ravi,Kumar,Pune** in one cell into three cells at each comma?", "Text to Columns",
    [("Merge and Center", "Merge joins cells; it does not split text."),
     ("Wrap Text", "Wrap Text only shows the text on more lines in the same cell."),
     ("Remove Duplicates", "Remove Duplicates deletes repeated rows.")],
    ["It is on the Data tab.", "You choose a delimiter.", "The delimiter here is a comma."],
    "Data > Text to Columns > Delimited > Comma splits the text at each comma into neighbouring cells.",
    "Split at a character = Text to Columns.")

xl("easy", "excel-formulas", {"A1": 12, "A2": 18, "A3": 30}, "=SUM(A1:A3)", "60",
   [("30", "Gave only the last cell."), ("3", "Counted the cells instead of adding them."), ("20", "Took the average instead of the sum.")],
   ["SUM adds every number in the range.", "A1:A3 means A1, A2 and A3.", "12 + 18 + 30."],
   "SUM(A1:A3) adds the three cells: 12 + 18 + 30 = 60.", "SUM = add the range.")
xl("easy", "excel-formulas", {"B1": 40, "B2": 55, "B3": 70, "B4": 35}, "=AVERAGE(B1:B4)", "50",
   [("200", "That is the sum; AVERAGE divides it by the count."), ("70", "That is the largest value."), ("52.5", "Divided by the wrong count or added wrongly.")],
   ["Average = total / how many.", "Total is 200.", "There are 4 numbers."],
   "40 + 55 + 70 + 35 = 200, and 200 / 4 = 50.", "Sum, then divide by the count.")
xl("easy", "excel-formulas", {"C1": 25, "C2": "Absent", "C3": 40, "C4": 15}, "=COUNT(C1:C4)", "3",
   [("4", "COUNT skips text; COUNTA would give 4."), ("80", "That is the sum, not a count."), ("1", "Counted the text cell only.")],
   ["COUNT counts cells that hold numbers.", "Is 'Absent' a number?", "Three cells hold numbers."],
   "COUNT counts only numbers: 25, 40 and 15. 'Absent' is text, so the answer is 3.", "COUNT = numbers, COUNTA = anything not empty.")
xl("easy", "excel-formulas", {"D1": "Asha", "D2": 21, "D3": "Pune"}, "=COUNTA(D1:D4)", "3",
   [("1", "Counted only the number."), ("4", "D4 is empty; COUNTA skips empty cells."), ("2", "Counted only the text cells.")],
   ["COUNTA counts cells that are not empty.", "D4 has nothing in it.", "Text and numbers both count."],
   "COUNTA counts every non-empty cell: Asha, 21 and Pune. D4 is blank, so the answer is 3.", "COUNTA = not empty.")
xl("easy", "excel-formulas", {"A1": 72}, '=IF(A1>=40,"Pass","Fail")', "Pass",
   [("Fail", "72 is 40 or more, so the condition is true."), ("TRUE", "IF returns the value for true, not the word TRUE."), ("72", "IF returns one of the two texts, not the cell.")],
   ["Check the condition first.", "Is 72 >= 40?", "True gives the second argument."],
   "72 >= 40 is true, so IF returns its second argument, \"Pass\".", "IF(test, if true, if false).")
xl("easy", "excel-formulas", {"A1": 8, "A2": 15, "A3": 3, "A4": 11}, "=MAX(A1:A4)-MIN(A1:A4)", "12",
   [("15", "That is only the maximum."), ("3", "That is only the minimum."), ("37", "That is the sum of the cells.")],
   ["Find the largest and the smallest.", "Largest is 15, smallest is 3.", "Subtract."],
   "MAX is 15 and MIN is 3, so the formula gives 15 - 3 = 12 (the range of the data).", "MAX - MIN = the spread.")
xl("easy", "excel-formulas", {}, '=LEN("Hyderabad")', "9",
   [("8", "Missed one letter while counting."), ("10", "Counted one extra character."), ("H", "LEN returns a count, not a letter.")],
   ["LEN counts characters.", "Count the letters of Hyderabad.", "H-y-d-e-r-a-b-a-d."],
   "Hyderabad has 9 letters, so LEN returns 9.", "LEN = number of characters, spaces included.",
   ask='How many characters does Excel count in the city name: **=LEN("Hyderabad")**?')
xl("easy", "excel-formulas", {}, '=LEFT("Bengaluru",3)', "Ben",
   [("uru", "That is RIGHT, which takes letters from the end."), ("Beng", "Took 4 letters instead of 3."), ("B", "Without a count LEFT gives 1 letter, but here the count is 3.")],
   ["LEFT takes letters from the start.", "The second argument is how many.", "The first 3 letters."],
   "LEFT(text, 3) returns the first 3 characters: Ben.", "LEFT from the start, RIGHT from the end, MID from the middle.",
   ask='A student code starts with the first three letters of the city. What does **=LEFT("Bengaluru",3)** give?')
xl("easy", "excel-formulas", {"A1": "Priya", "B1": "Nair"}, '=A1&" "&B1', "Priya Nair",
   [("Nair Priya", "The order is A1 first, then B1."), ("Priya", "The & joins B1 too."), ("A1 B1", "A1 and B1 are not in quotes, so Excel reads the cells, not the letters.")],
   ["& joins text.", "The middle part is a space in quotes.", "A1, then a space, then B1."],
   "& joins pieces of text in order: Priya, a space, Nair.", "& is the short way to CONCATENATE.")
xl("easy", "excel-formulas", {}, "=10+20/5", "14",
   [("6", "Added first; Excel divides before it adds."), ("4", "Used only part of the formula."), ("30", "Ignored the division.")],
   ["Excel follows the usual order of operations.", "Division comes before addition.", "20 / 5 is 4."],
   "Division first: 20 / 5 = 4, then 10 + 4 = 14.", "Brackets, then ^, then * and /, then + and -.",
   ask="Excel follows an order of operations. Typed in an empty cell, what is the result of **=10+20/5**?")

copied("easy", "=A1+B1", "C1", "C2", "=A2+B2",
       [("=A1+B1", "A relative reference changes when the formula is copied."), ("=B1+C1", "Moving down changes the row, not the column."), ("=A2+B1", "Both references are relative, so both move.")],
       ["The references have no $ sign.", "Moving one row down adds 1 to each row number.", "Columns stay the same."],
       "Relative references move with the formula. Copying from C1 to C2 moves one row down, so A1 becomes A2 and B1 becomes B2.",
       "No $: everything moves by the same rows and columns as the cell.",
       ask="C1 adds two marks with **=A1+B1**. You drag the fill handle from C1 down one row. What formula appears in C2?")

add("easy", "powerpoint", "In PowerPoint, which key starts the slide show from the first slide?", "F5",
    [("Shift + F5", "Shift + F5 starts from the current slide."),
     ("F7", "F7 runs the spelling check."),
     ("Esc", "Esc ends a slide show.")],
    ["It is a function key.", "Adding Shift starts from the current slide.", "It is between F4 and F6."],
    "F5 runs the show from slide 1; Shift + F5 runs it from the slide you are on; Esc ends it.",
    "F5 from the start, Shift + F5 from here.")
add("easy", "powerpoint", "In PowerPoint, what is the difference between a transition and an animation?",
    "A transition is the effect between slides; an animation moves an object on a slide",
    [("A transition moves an object; an animation changes slides", "This swaps the two."),
     ("They are two names for the same thing", "They are set on different tabs and do different things."),
     ("Transitions work only on pictures", "Transitions apply to whole slides.")],
    ["They are on two different tabs.", "One works on a whole slide.", "The other works on a title, picture or shape."],
    "A transition plays when one slide changes to the next (Transitions tab); an animation makes an object on a slide enter, move or exit (Animations tab).",
    "Transition = between slides, animation = inside a slide.")
add("easy", "powerpoint", "Which PowerPoint view shows all slides as small thumbnails so you can drag them into a new order?",
    "Slide Sorter",
    [("Notes Page", "Notes Page shows one slide with its speaker notes."),
     ("Reading View", "Reading View plays the slides in a window."),
     ("Outline View", "Outline View shows the text of the slides, not thumbnails to drag.")],
    ["It is on the View tab.", "Its name says it puts slides in order.", "Thumbnails of every slide in a grid."],
    "Slide Sorter view shows every slide as a thumbnail; drag a thumbnail to move that slide.",
    "Sort slides in Slide Sorter.")
add("easy", "powerpoint", "In PowerPoint, which shortcut adds a new slide?", "Ctrl + M",
    [("Ctrl + N", "Ctrl + N opens a new presentation."),
     ("Ctrl + S", "Ctrl + S saves the file."),
     ("Ctrl + D", "Ctrl + D duplicates the selected slide or object, it does not add a blank layout slide.")],
    ["It is not Ctrl + N (that is a new file).", "It is the letter next to N.", "Think 'More slides'."],
    "Ctrl + M inserts a new slide after the current one; Ctrl + N creates a whole new presentation.",
    "N = new file, M = more slides.")
add("easy", "powerpoint", "In PowerPoint, where do you change the font and logo once so that every slide follows it?", "Slide Master",
    [("Format Painter", "Format Painter copies formatting to one selection at a time."),
     ("Slide Sorter", "Slide Sorter is for reordering slides."),
     ("Reuse Slides", "Reuse Slides imports slides from another file.")],
    ["It is on the View tab.", "It controls the layouts behind all slides.", "Change it once, every slide follows."],
    "View > Slide Master edits the master and its layouts; fonts, colours and a logo placed there appear on every slide using them.",
    "Change once for all = Slide Master.")

add("easy", "outlook", "In an Outlook email, who can see the addresses typed in the **Bcc** box?", "Only the sender",
    [("Everyone who gets the email", "That is how To and Cc work; Bcc stays hidden."),
     ("Only the people in the To box", "To recipients do not see Bcc addresses."),
     ("Only the people in the Cc box", "Cc recipients do not see Bcc addresses either.")],
    ["B stands for blind.", "Each Bcc person gets the email, but the others do not see them.",
     "Use it to email many people without sharing their addresses."],
    "Bcc (blind carbon copy) sends a copy without showing that address to anyone else; only the sender sees the Bcc list.",
    "Bcc = hidden copy.")
add("easy", "outlook", "In Outlook, which feature sends an automatic reply saying you are on leave while you are away?",
    "Automatic Replies (Out of Office)",
    [("Rules", "Rules sort or move mail; Automatic Replies is the leave message."),
     ("Signatures", "A signature is added to emails you write."),
     ("Recall This Message", "Recall tries to pull back an email you already sent.")],
    ["It replies on its own.", "It is under File > Info.", "Also called Out of Office."],
    "File > Automatic Replies (Out of Office) sends a set reply to people who email you during the dates you choose.",
    "Away from work = Automatic Replies.")
add("easy", "outlook", "In Outlook, what does **Reply All** do?",
    "Replies to the sender and everyone in To and Cc",
    [("Replies to the sender only", "That is Reply."),
     ("Sends the email to a new person", "That is Forward."),
     ("Replies to the Bcc list too", "Bcc addresses are hidden, so Reply All cannot reach them.")],
    ["Compare it with Reply.", "Think about who else got the email openly.", "Bcc people stay out."],
    "Reply All addresses the sender plus everyone in the To and Cc lines; Bcc recipients are not included because nobody else sees them.",
    "Reply = sender, Reply All = sender + To + Cc.")
add("easy", "general", "In MS Office programs, which shortcut undoes the last action?", "Ctrl + Z",
    [("Ctrl + Y", "Ctrl + Y redoes (or repeats) an action."),
     ("Ctrl + U", "Ctrl + U underlines."),
     ("Ctrl + X", "Ctrl + X cuts the selection.")],
    ["It is in the bottom-left letter row.", "Its partner Ctrl + Y redoes.", "Next to X on the keyboard."],
    "Ctrl + Z undoes the last action; Ctrl + Y redoes it.", "Z undoes, Y redoes.")

# ============================================ MEDIUM ============================================

add("medium", "word", "A report has portrait pages, but one wide table must sit on a landscape page in the middle. What do you insert before and after that page?",
    "Section breaks (Next Page)",
    [("Page breaks", "A page break starts a new page but keeps the same page setup."),
     ("Column breaks", "A column break moves text to the next column."),
     ("Text wrapping breaks", "A text wrapping break moves text below a picture.")],
    ["Orientation is a page setup setting.", "Page setup can change only at a certain kind of break.",
     "Layout > Breaks > Next Page."],
    "Page setup (orientation, margins, headers) can differ by section. A Next Page section break before and after the table lets only that section be landscape.",
    "Different layout = new section.")
add("medium", "word", "In Word, what does double-clicking the Format Painter button do?",
    "Keeps it on so you can paint the format on several places, until you press Esc",
    [("Applies the format to the whole document", "It applies only where you click or select."),
     ("Removes all formatting", "That is Clear Formatting."),
     ("Saves the format as a new style", "Saving a style is done from the Styles gallery.")],
    ["A single click works once.", "Double-click locks it on.", "Esc turns it off."],
    "One click on Format Painter applies the copied format once; a double-click keeps it active for many selections until you press Esc or click it again.",
    "Single = once, double = until Esc.")
add("medium", "word", "In a Word mail merge, what is the data source?",
    "The list (for example an Excel sheet) holding each person's details",
    [("The letter with the fields", "That is the main document."),
     ("The finished merged letters", "Those are the output."),
     ("The printer used for printing", "The printer has nothing to do with the data.")],
    ["Mail merge has a main document and one more file.", "The other file has one row per person.",
     "Its column names become the merge fields."],
    "A mail merge joins a main document with a data source: a list such as an Excel sheet, where each row is a person and each column (Name, Course) becomes a merge field.",
    "Main document = the letter, data source = the list.")
add("medium", "word", "In Word, what does **Shift + F3** do to selected text?",
    "Changes its case (lowercase, UPPERCASE, Capitalise Each Word)",
    [("Opens the Thesaurus", "That is Shift + F7."),
     ("Makes it bold", "Bold is Ctrl + B."),
     ("Repeats the last search", "Shift + F4 repeats Find, not Shift + F3.")],
    ["It cycles through options each time you press it.", "It is about capital letters.", "Pressing it again changes it again."],
    "Shift + F3 cycles the selection through lowercase, UPPERCASE and Capitalise Each Word.",
    "Shift + F3 = shift the case.")
add("medium", "word", "In Word, which option keeps a heading on the same page as the paragraph after it?",
    "Keep with next",
    [("Widow/Orphan control", "That stops single lines of a paragraph being left alone at the top or bottom of a page."),
     ("Page break before", "That always starts the paragraph on a new page."),
     ("Don't hyphenate", "That only stops words being split with hyphens.")],
    ["It is in Paragraph > Line and Page Breaks.", "The heading should travel with the next paragraph.",
     "Heading styles have it turned on already."],
    "Keep with next (Paragraph > Line and Page Breaks) moves a paragraph to the next page if the following paragraph does, so a heading is never stranded at the bottom.",
    "Keep with next = never a lonely heading.")
add("medium", "word", "A thesis needs page numbers in Roman numerals (i, ii) for the front pages and 1, 2, 3 from Chapter 1. What makes this possible?",
    "A section break before Chapter 1, with page numbering set per section",
    [("Two separate documents only", "One document with sections is enough."),
     ("Typing the page numbers by hand", "Typed numbers will not update when pages move."),
     ("A page break with Restart Numbering", "Numbering format and restart are set per section, so a section break is needed.")],
    ["Page number formats can change only between sections.", "Unlink the new section's footer from the previous one.",
     "Then Format Page Numbers > Start at 1."],
    "Insert a Next Page section break before Chapter 1. In the new section, unlink the footer from the previous section and set Format Page Numbers to 1, 2, 3 starting at 1; the first section keeps i, ii, iii.",
    "Different numbering = different section.")
add("easy", "word", "In Word, what is a footnote?",
    "A note at the bottom of the same page, linked to a number in the text",
    [("A note collected at the end of the document", "That is an endnote."),
     ("The text in the page footer", "The footer repeats on every page; a footnote belongs to one reference."),
     ("A comment shown in the margin", "That is a review comment.")],
    ["It is on the References tab.", "It appears at the foot of a page.", "Endnotes go to the end instead."],
    "References > Insert Footnote puts a number in the text and the note at the bottom of that page; endnotes collect the notes at the end of the document.",
    "Foot of the page = footnote, end of the document = endnote.")

add("medium", "excel-basics", "While editing a formula in Excel, which key cycles a reference through A1, $A$1, A$1 and $A1?", "F4",
    [("F2", "F2 starts editing the cell."),
     ("F9", "F9 recalculates (or shows the value of the selected part of a formula)."),
     ("F12", "F12 opens Save As.")],
    ["It adds and removes $ signs.", "Put the cursor on the reference first.", "It is the key between F3 and F5."],
    "With the cursor on a reference, F4 cycles it through $A$1 (absolute), A$1 (row fixed), $A1 (column fixed) and A1 (relative).",
    "F4 = fix it.")
add("medium", "excel-basics", "An Excel cell shows **#NAME?**. Which is the most likely cause?",
    "A function name is misspelt, such as =SUMM(A1:A5)",
    [("A number is divided by zero", "That gives #DIV/0!."),
     ("A lookup value was not found", "That gives #N/A."),
     ("A referenced cell was deleted", "That gives #REF!.")],
    ["Excel does not recognise a word in the formula.", "Check the spelling of the function.",
     "Text without quotes causes it too."],
    "#NAME? means Excel met a name it does not know: a misspelt function, an undefined named range, or text typed without quotes.",
    "#NAME? = Excel does not know that name.")
add("medium", "excel-basics", "An Excel formula =B2*C2 changes to show **#REF!** after a column is deleted. Why?",
    "A cell the formula pointed to no longer exists",
    [("The result is too big", "Very large results do not show #REF!."),
     ("The cells contain text", "Text in arithmetic gives #VALUE!."),
     ("The column is too narrow", "A narrow column shows #####.")],
    ["REF is short for reference.", "Something the formula used was removed.", "Deleting a column can remove a referenced cell."],
    "#REF! appears when a formula refers to a cell that was deleted (or pasted over), so the reference is no longer valid.",
    "#REF! = broken reference.")
add("medium", "excel-basics", "How many rows does a worksheet have in Excel 2007 and later?", "1,048,576",
    [("65,536", "That was the limit in Excel 2003 and earlier."),
     ("16,384", "That is the number of columns (A to XFD)."),
     ("1,000,000", "The limit is a power of two, not a round million.")],
    ["It is a power of two.", "It is just over a million.", "2 to the power 20."],
    "Excel 2007 and later have 2^20 = 1,048,576 rows and 2^14 = 16,384 columns (A to XFD).",
    "Rows 2^20, columns 2^14.")
add("medium", "excel-basics", "In Excel, what does **Ctrl + ;** (semicolon) do in a cell?", "Enters today's date as a fixed value",
    [("Enters the current time", "That is Ctrl + Shift + ;."),
     ("Enters =TODAY()", "=TODAY() changes every day; Ctrl + ; types a fixed date."),
     ("Starts a comment", "A new note or comment is Shift + F2.")],
    ["It is a date or time shortcut.", "The value does not change tomorrow.", "Add Shift for the time."],
    "Ctrl + ; types today's date as a fixed value; Ctrl + Shift + ; types the current time. =TODAY() updates each day instead.",
    "Ctrl + ; date, Ctrl + Shift + ; time.")
add("medium", "excel-data", "In Excel, you type 'RAVI' next to 'ravi.k@mail.in' and 'NEHA' next to 'neha.s@mail.in', then press Ctrl + E. What fills the rest of the column?",
    "Flash Fill, following the pattern of your examples",
    [("AutoSum", "AutoSum is Alt + = and adds numbers."),
     ("AutoFill of a series", "AutoFill continues series such as 1, 2, 3 or months; it does not learn text patterns."),
     ("Goal Seek", "Goal Seek finds an input for a target result.")],
    ["You gave examples of a pattern.", "Excel guesses the rest.", "The shortcut is Ctrl + E."],
    "Flash Fill (Ctrl + E or Data > Flash Fill) learns a pattern from the examples you typed and fills the column the same way.",
    "Show two examples, Ctrl + E does the rest.")
add("medium", "excel-data", "Which Excel tool finds what input a formula needs to reach a result you want, such as the marks needed in the last exam for an 80% average?",
    "Goal Seek",
    [("Scenario Manager", "Scenario Manager saves and compares sets of inputs; it does not solve for one."),
     ("Data Validation", "Data Validation restricts entries."),
     ("Pivot Table", "A pivot table summarises data.")],
    ["It works backwards from a result.", "It is under What-If Analysis.", "Set cell, To value, By changing cell."],
    "Data > What-If Analysis > Goal Seek changes one input cell until a formula cell reaches the value you set.",
    "Know the answer, need the input = Goal Seek.")
add("medium", "excel-data", "An Excel pivot table's source data has changed. What must you do for the pivot table to show the new numbers?",
    "Refresh the pivot table",
    [("Nothing; it updates as you type", "Pivot tables keep a cache and update only when refreshed."),
     ("Recreate the pivot table", "Refresh is enough unless the data range itself changed."),
     ("Press F9 to recalculate the sheet", "F9 recalculates formulas but not pivot caches.")],
    ["Pivot tables keep their own copy of the data.", "That copy is the pivot cache.", "PivotTable Analyze > Refresh."],
    "A pivot table reads from a cache. After the source changes, PivotTable Analyze > Refresh (Alt + F5) reloads it.",
    "Changed data? Refresh the pivot.")
add("medium", "excel-data", "In a pivot table, what does a slicer do?", "Gives buttons that filter the pivot table by a field's values",
    [("Splits a cell into two", "That is not a pivot feature."),
     ("Adds a calculated field", "Calculated fields are added from Fields, Items and Sets."),
     ("Sorts the source data", "A slicer filters; it does not change the source.")],
    ["It is a visual filter.", "Click a value to show only that value.", "One button per item, for example per city."],
    "A slicer shows one button per value of a field; clicking buttons filters the pivot table (and connected charts) to those values.",
    "Slicer = filter buttons.")
add("medium", "excel-charts", "Which Excel chart shows whether study hours and test scores of 50 students are related?", "Scatter chart",
    [("Pie chart", "A pie shows parts of one whole."),
     ("Line chart", "A line chart joins values in order, which suits time, not two measures per student."),
     ("Stacked column chart", "Stacked columns compare totals and their parts.")],
    ["Each student has two numbers.", "Plot one against the other.", "Look for a pattern in the dots."],
    "A scatter (XY) chart plots each student as a dot with hours on one axis and score on the other, showing any relationship.",
    "Two measures per item = scatter.")
add("medium", "excel-charts", "What are Excel sparklines?", "Tiny charts that fit inside a single cell",
    [("Animated chart effects", "Sparklines are static mini charts."),
     ("Error bars on a chart", "Error bars show the spread around a point."),
     ("Lines between chart labels", "Those are leader lines.")],
    ["They live in a cell.", "Insert > Sparklines.", "Line, Column or Win/Loss."],
    "Sparklines (Insert > Sparklines) draw a small line, column or win/loss chart inside one cell, often beside a row of data.",
    "Chart in a cell = sparkline.")

xl("medium", "excel-formulas", {"A2": "Pune", "A3": "Delhi", "A4": "Pune", "A5": "Agra", "B2": 120, "B3": 80, "B4": 60, "B5": 40},
   '=SUMIF(A2:A5,"Pune",B2:B5)', "180",
   [("120", "Added only the first Pune row."), ("300", "Added all the sales, ignoring the condition."), ("2", "That is COUNTIF, the number of Pune rows.")],
   ["SUMIF adds the third range where the first matches.", "Pune is in rows 2 and 4.", "120 + 60."],
   "Rows 2 and 4 say Pune, so SUMIF adds B2 and B4: 120 + 60 = 180.", "SUMIF(where to look, what to match, what to add).")
xl("medium", "excel-formulas", {"B1": 35, "B2": 72, "B3": 40, "B4": 18, "B5": 90}, '=COUNTIF(B1:B5,">=40")', "3",
   [("2", "Left out 40; >= includes it."), ("4", "Counted 35 as well."), ("202", "Added the values instead of counting.")],
   ["Count the cells that meet the condition.", ">= means 40 or more.", "72, 40 and 90."],
   "The values 40 or more are 72, 40 and 90, so COUNTIF returns 3.", "COUNTIF counts; the condition is in quotes.")
xl("medium", "excel-formulas", {"A1": 101, "A2": 102, "A3": 103, "B1": "Asha", "B2": "Ravi", "B3": "Meena"},
   "=VLOOKUP(102,A1:B3,2,FALSE)", "Ravi",
   [("102", "Column 2 is asked for, not the ID column."), ("Asha", "Took the first row instead of the matching one."), ("#N/A", "102 is in the first column, so it is found.")],
   ["Find 102 in the first column.", "FALSE asks for an exact match.", "Return column 2 of that row."],
   "VLOOKUP finds 102 in A1:A3 (row 2) and returns column 2 of that row: Ravi.", "VLOOKUP(what, table, column number, FALSE for exact).")
xl("medium", "excel-formulas", {"A1": 0, "A2": 5000, "A3": 10000, "B1": "0%", "B2": "5%", "B3": "10%"},
   "=VLOOKUP(7500,A1:B3,2,TRUE)", "5%",
   [("10%", "Approximate match takes the largest value not above 7500, which is 5000."), ("#N/A", "TRUE means approximate match, so a near value is accepted."), ("0%", "5000 is the closest value below 7500, not 0.")],
   ["TRUE means approximate match.", "It finds the largest value that is less than or equal to 7500.", "That is 5000."],
   "With TRUE (approximate match, first column sorted), VLOOKUP takes the largest value not greater than 7500, which is 5000, and returns 5%.",
   "Approximate = the slab you fall into.")
xl("medium", "excel-formulas", {"A1": 66, "B1": 58}, '=IF(AND(A1>=60,B1>=60),"Eligible","Not eligible")', "Not eligible",
   [("Eligible", "AND needs both conditions; B1 is below 60."), ("FALSE", "IF returns the text, not the AND result."), ("TRUE", "AND is false here, and IF returns text anyway.")],
   ["AND is true only if every condition is true.", "Is 58 >= 60?", "So the IF takes the false branch."],
   "A1 >= 60 is true but B1 >= 60 is false, so AND is false and IF returns \"Not eligible\".", "AND = all must pass, OR = any one passes.")
xl("medium", "excel-formulas", {"A1": 45, "B1": 82}, '=IF(OR(A1>=80,B1>=80),"Merit","Regular")', "Merit",
   [("Regular", "OR needs only one condition true; B1 is 82."), ("TRUE", "IF returns the text, not TRUE."), ("45", "IF returns one of its two texts.")],
   ["OR is true if any condition is true.", "Is 82 >= 80?", "So the IF takes the true branch."],
   "B1 >= 80 is true, so OR is true and IF returns \"Merit\".", "OR = at least one passes.")
xl("medium", "excel-formulas", {}, "=ROUND(2.675,2)", "2.68",
   [("2.67", "Excel rounds a 5 in the next place up (away from zero)."), ("2.7", "That is rounding to 1 decimal place."), ("3", "That is rounding to 0 decimal places.")],
   ["Keep 2 decimal places.", "Look at the third decimal digit.", "It is 5, so round up."],
   "Rounding 2.675 to 2 places looks at the third digit, 5, so it rounds up to 2.68.", "ROUND(number, places): 5 or more goes up.",
   ask="A price of 2.675 rupees per unit must be shown to two decimal places. What does **=ROUND(2.675,2)** give?")
xl("medium", "excel-formulas", {}, '=MID("PLACEMENT",4,3)', "CEM",
   [("ACE", "Started at position 3 instead of 4."), ("PLA", "That is LEFT(...,3)."), ("ENT", "That is RIGHT(...,3).")],
   ["MID(text, start, length).", "Position 4 of PLACEMENT is C.", "Take 3 letters from there."],
   "P-L-A-C-E-M-E-N-T: position 4 is C, and 3 letters from there are CEM.", "Count from 1, then take the length.",
   ask='Which three letters does **=MID("PLACEMENT",4,3)** pull out of the word?')
xl("medium", "excel-formulas", {"A1": 50, "B1": 0}, '=IFERROR(A1/B1,"Check")', "Check",
   [("#DIV/0!", "IFERROR replaces the error with its second argument."), ("0", "Dividing by zero is an error, not 0."), ("50", "The division does not return A1.")],
   ["What is 50 / 0 in Excel?", "It is the #DIV/0! error.", "IFERROR swaps any error for its second argument."],
   "50 / 0 gives #DIV/0!, and IFERROR returns its second argument instead: \"Check\".", "IFERROR(value, what to show on an error).")
xl("medium", "excel-formulas", {"A1": "2024-25"}, '=SUBSTITUTE(A1,"-","/")', "2024/25",
   [("2024-25", "SUBSTITUTE replaces the hyphen; the text changes."), ("202425", "The hyphen is replaced by a slash, not removed."), ("2024/-25", "The hyphen is replaced, not kept beside the slash.")],
   ["SUBSTITUTE(text, old, new).", "The old text is the hyphen.", "Each hyphen becomes a slash."],
   "SUBSTITUTE swaps every \"-\" in A1 for \"/\", giving 2024/25.", "SUBSTITUTE swaps text by content; REPLACE swaps by position.",
   ask="The academic year in A1 should use a slash. What does **=SUBSTITUTE(A1,\"-\",\"/\")** show?")
xl("medium", "excel-formulas", {"A1": 1, "A2": 2, "A3": 3, "B1": 4, "B2": 5, "B3": 6}, "=SUMPRODUCT(A1:A3,B1:B3)", "32",
   [("21", "Added all six numbers instead of multiplying pairs."), ("90", "Multiplied the two sums (6 x 15)."), ("720", "Multiplied all six numbers.")],
   ["Multiply each pair in the same position.", "1 x 4, 2 x 5, 3 x 6.", "Then add the products."],
   "SUMPRODUCT multiplies matching cells and adds: 4 + 10 + 18 = 32.", "SUMPRODUCT = sum of pairwise products.")
xl("medium", "excel-formulas", {"A1": "Mango", "A2": "Apple", "A3": "Guava", "A4": "Banana"}, '=MATCH("Guava",A1:A4,0)', "3",
   [("A3", "MATCH gives the position, not the cell address."), ("Guava", "MATCH returns a number, not the value."), ("2", "Counted from 0; MATCH counts from 1.")],
   ["MATCH returns a position in the range.", "0 means exact match.", "Mango is 1st."],
   "Guava is the 3rd item in A1:A4, so MATCH returns 3.", "MATCH = where is it? INDEX = what is there?")
xl("medium", "excel-formulas", {}, "=INT(-3.7)", "-4",
   [("-3", "INT rounds down to the lower integer; -4 is lower than -3.7."), ("3", "The sign stays."), ("-3.7", "INT removes the decimal part by rounding down.")],
   ["INT rounds down.", "Down means towards minus infinity.", "Which whole number is just below -3.7?"],
   "INT rounds down to the next lower integer. Below -3.7 that is -4. (TRUNC would give -3.)", "INT goes down, TRUNC cuts off.",
   ask="INT keeps only a whole number, but which one? Find the value of **=INT(-3.7)**.")

copied("medium", "=A2*$B$1", "C2", "C5", "=A5*$B$1",
       [("=A5*$B$4", "$B$1 is absolute; both $ signs keep it fixed."), ("=A2*$B$1", "A2 is relative, so it moves down 3 rows."), ("=A5*B4", "The $ signs do not disappear when copying.")],
       ["Which parts have $ signs?", "$B$1 never moves.", "A2 moves down 3 rows."],
       "Copying 3 rows down moves the relative A2 to A5; the absolute $B$1 stays as it is.",
       "$ before the letter fixes the column, $ before the number fixes the row.",
       ask="Prices are in column A and the GST rate sits in B1. C2 has **=A2*$B$1**, and it is copied down to C5. Which formula does C5 hold?")
copied("medium", "=SUM(A1:A3)", "A4", "B4", "=SUM(B1:B3)",
       [("=SUM(A1:A3)", "The references are relative, so they move one column right."), ("=SUM(B2:B4)", "Copying across changes the column only, not the rows."), ("=SUM(A2:A4)", "Moving right changes the column letter, not the rows.")],
       ["The range has no $ signs.", "The paste is one column to the right.", "Rows stay the same."],
       "Copying one column right turns A1:A3 into B1:B3.", "Across changes letters, down changes numbers.",
       ask="A4 totals a column with **=SUM(A1:A3)**. If A4 is copied one cell to the right, into B4, what does B4 contain?")
copied("medium", "=B2/$B$10", "C2", "C7", "=B7/$B$10",
       [("=B7/$B$15", "$B$10 is absolute and stays."), ("=C7/$B$10", "Copying down does not change the column."), ("=B2/$B$10", "B2 is relative and moves 5 rows.")],
       ["Count how many rows down: 2 to 7.", "B2 moves by that many rows.", "$B$10 stays fixed."],
       "From C2 to C7 is 5 rows down, so B2 becomes B7 and $B$10 stays: =B7/$B$10 (each value as a share of the total in B10).",
       "Divide by a fixed total with $ on both parts.",
       ask="To find each branch's share, C2 has **=B2/$B$10**, where B10 is the grand total. After filling it down to C7, what is in C7?")

add("medium", "powerpoint", "During a PowerPoint slide show, which key turns the screen black until you press it again?", "B",
    [("W", "W turns the screen white."),
     ("Esc", "Esc ends the show."),
     ("H", "H goes to a hidden slide.")],
    ["It is a single letter.", "It is the first letter of the colour.", "W does the same with white."],
    "In a slide show, B blacks the screen and W whitens it; press the key again (or any key) to return.",
    "B for black, W for white.")
add("medium", "powerpoint", "Which PowerPoint feature lets the speaker see notes and the next slide on the laptop while the audience sees only the current slide?",
    "Presenter View",
    [("Reading View", "Reading View plays the show in a window."),
     ("Notes Page view", "Notes Page is an editing and printing view."),
     ("Slide Sorter", "Slide Sorter is for ordering slides.")],
    ["It needs a second screen or projector.", "The speaker's screen shows extra things.", "Notes, a timer and the next slide."],
    "Presenter View shows the speaker the notes, the next slide and a timer on one screen while the projector shows only the slide.",
    "Speaker sees more = Presenter View.")
add("medium", "powerpoint", "Which PowerPoint feature records how long you spend on each slide so the show can advance by itself?",
    "Rehearse Timings",
    [("Slide Transition duration", "Duration sets how long the transition effect itself takes."),
     ("Record Audio", "Recording audio adds sound, not slide timings."),
     ("Animation Pane", "The Animation Pane orders effects on one slide.")],
    ["It is on the Slide Show tab.", "You practise the talk while it measures time.", "The times are saved per slide."],
    "Slide Show > Rehearse Timings runs the show with a timer and saves the time spent on each slide, so the show can advance on its own.",
    "Practise once, timings saved.")
add("medium", "outlook", "In Outlook, which feature automatically moves every email from a certain sender into a chosen folder?", "Rules",
    [("Categories", "Categories colour-code items but do not move them."),
     ("Flags", "Flags mark items for follow-up."),
     ("Focused Inbox", "Focused Inbox splits mail into Focused and Other; it does not move mail to your own folder by sender.")],
    ["It acts on new mail as it arrives.", "If a condition is met, do an action.", "Home > Rules > Create Rule."],
    "A rule (Home > Rules) checks each new email against conditions such as the sender and runs actions such as moving it to a folder.",
    "Condition + action = rule.")
add("medium", "outlook", "In Outlook, what does **Ctrl + F** do when an email is selected?", "Forwards the email",
    [("Opens Find", "In Word and Excel it finds, but in Outlook it forwards; search is Ctrl + E."),
     ("Flags the email", "Flagging uses Insert or the flag icon."),
     ("Adds the sender to contacts", "That is done from the sender's contact card.")],
    ["Outlook shortcuts differ from Word.", "Search in Outlook is Ctrl + E.", "Think of F for Forward here."],
    "In Outlook, Ctrl + F forwards the selected message (Ctrl + R replies, Ctrl + Shift + R replies to all); Ctrl + E moves to the search box.",
    "Outlook: R reply, F forward, E search.")
add("medium", "outlook", "When you send a meeting request in Outlook, what lets you see when the invitees are free before you pick a time?",
    "Scheduling Assistant",
    [("Automatic Replies", "Automatic Replies send leave messages."),
     ("Quick Steps", "Quick Steps run a set of actions on emails."),
     ("Sweep", "Sweep clears mail from a sender in Outlook on the web.")],
    ["It is inside the meeting window.", "It shows busy and free times side by side.", "Its name says it helps you schedule."],
    "In a meeting request, Scheduling Assistant shows each invitee's busy and free times (from their calendars) so you can pick a slot that works.",
    "Free/busy grid = Scheduling Assistant.")
add("medium", "general", "Which file type can store Excel macros?", ".xlsm",
    [(".xlsx", ".xlsx cannot keep macros; Excel asks you to save as .xlsm."),
     (".xltx", ".xltx is a template without macros."),
     (".csv", "A CSV file holds plain values only, no formatting or macros.")],
    ["The extension ends in a letter for macros.", "x means no macros.", "m means macro-enabled."],
    "A workbook with VBA macros must be saved as .xlsm (macro-enabled); .xlsx drops the macros.",
    "m = macros.")

# ============================================ HARD ============================================

xl("hard", "excel-formulas", {}, "=-2^2", "4",
   [("-4", "In Excel, the minus sign is applied before ^, so it is (-2)^2."), ("-2", "The power is still applied."), ("0", "No subtraction happens here.")],
   ["Excel's order: negation comes before ^.", "So the formula is (-2)^2.", "In maths you would get -4; Excel differs."],
   "Excel applies the leading minus (negation) before the power, so =-2^2 is (-2)^2 = 4. Write =-(2^2) or =0-2^2 for -4.",
   "Excel: a leading minus binds tighter than ^.",
   ask="A trainee types **=-2^2** into a blank cell and expects -4. What does Excel actually show?")
xl("hard", "excel-formulas", {}, "=MOD(-7,3)", "2",
   [("-1", "Excel's MOD takes the sign of the divisor (3), so the result is positive."), ("1", "Took the remainder of 7 / 3 and ignored the sign."), ("-2", "The result has the sign of the divisor, not of -7.")],
   ["MOD(n, d) = n - d x INT(n / d).", "INT(-7/3) = INT(-2.33) = -3.", "-7 - 3 x (-3)."],
   "MOD(n, d) = n - d x INT(n/d) = -7 - 3 x (-3) = -7 + 9 = 2. The result takes the sign of the divisor.",
   "Excel's MOD has the sign of the divisor.",
   ask="Remainders with a negative number are tricky. What value does Excel give for **=MOD(-7,3)**?")
xl("hard", "excel-formulas", {"A1": 85}, '=IF(A1>=90,"A",IF(A1>=75,"B",IF(A1>=60,"C","D")))', "B",
   [("A", "85 is below 90, so the first test fails."), ("C", "The second test, 85 >= 75, already returns B."), ("D", "D is reached only when every test fails.")],
   ["Tests run from the outside in.", "85 >= 90? No.", "85 >= 75? Yes."],
   "85 >= 90 is false, so the next IF runs: 85 >= 75 is true, giving \"B\". Later tests are never reached.", "Nested IF stops at the first true test.")
xl("hard", "excel-formulas", {"A1": "E01", "A2": "E02", "A3": "E03", "B1": "Kiran", "B2": "Divya", "B3": "Arjun", "C1": 52000, "C2": 61000, "C3": 47000},
   '=INDEX(C1:C3,MATCH("E03",A1:A3,0))', "47000",
   [("3", "That is what MATCH returns; INDEX turns it into the value."), ("Arjun", "INDEX reads column C, not column B."), ("52000", "MATCH finds E03 in row 3, not row 1.")],
   ["Work out the MATCH first.", "E03 is the 3rd item.", "INDEX(C1:C3, 3)."],
   "MATCH(\"E03\", A1:A3, 0) = 3, and INDEX(C1:C3, 3) is C3 = 47000.", "INDEX + MATCH: MATCH finds the row, INDEX reads it.")
xl("hard", "excel-formulas", {"A1": "Sales", "A2": "HR", "A3": "Sales", "A4": "IT", "A5": "Sales", "B1": 30, "B2": 45, "B3": 50, "B4": 60, "B5": 20},
   '=COUNTIFS(A1:A5,"Sales",B1:B5,">25")', "2",
   [("3", "Counted every Sales row, ignoring the second condition."), ("4", "Counted rows above 25 in any department."), ("80", "Added the matching values instead of counting.")],
   ["Both conditions must hold in the same row.", "Sales rows: 1, 3, 5.", "Which of those have more than 25?"],
   "Sales rows are 1 (30), 3 (50) and 5 (20); only 30 and 50 are over 25, so COUNTIFS returns 2.", "COUNTIFS = every pair of range and condition at once.")
xl("hard", "excel-formulas", {"A1": 10, "A3": 0, "A4": 20}, "=AVERAGE(A1:A4)", "10",
   [("7.5", "AVERAGE skips the empty cell; it does not treat it as 0."), ("15", "The 0 in A3 is a number and is counted."), ("30", "That is the sum.")],
   ["AVERAGE ignores empty cells.", "A zero is a real number.", "(10 + 0 + 20) / 3."],
   "The empty A2 is skipped but the 0 in A3 counts: (10 + 0 + 20) / 3 = 10.", "Blank is ignored, zero is counted.",
   ask="A2 is empty. What does **=AVERAGE(A1:A4)** return?")
xl("hard", "excel-formulas", {}, '=SEARCH("e","Excel")', "1",
   [("4", "That is FIND, which is case-sensitive and skips the capital E."), ("#VALUE!", "SEARCH ignores case, so it finds the capital E."), ("2", "Positions start at 1, and E is first.")],
   ["SEARCH does not care about capital letters.", "FIND does.", "Where is the first e or E?"],
   "SEARCH ignores case, so the capital E at position 1 counts: the answer is 1. FIND(\"e\",\"Excel\") would give 4.", "SEARCH ignores case, FIND does not.",
   ask='At which position does **=SEARCH("e","Excel")** find the letter it is looking for?')
xl("hard", "excel-formulas", {"A1": "Grade", "B1": "A", "C1": "B", "D1": "C", "A2": "Bonus", "B2": 15000, "C2": 9000, "D2": 4000},
   '=HLOOKUP("C",A1:D2,2,FALSE)', "4000",
   [("9000", "Took column C of the sheet instead of the column whose header is C."), ("C", "Row 2 is asked for, not row 1."), ("#N/A", "C is in the header row, so it is found.")],
   ["HLOOKUP searches the top row.", "Find the header \"C\".", "Return row 2 of that column."],
   "HLOOKUP finds \"C\" in A1:D1 (column D of the sheet) and returns row 2 of that column: 4000.", "VLOOKUP looks down, HLOOKUP looks across.")
xl("hard", "excel-formulas", {"A1": 5, "A2": 12, "A3": 9, "A4": 12, "A5": 3}, "=LARGE(A1:A5,2)+SMALL(A1:A5,2)", "17",
   [("21", "Took 9 as the second largest; the repeated 12 counts twice."), ("15", "Took the largest and smallest values."), ("16", "Used 12 + 4 or another wrong pair.")],
   ["LARGE(r, 2) is the 2nd biggest, counting repeats.", "Sorted: 12, 12, 9, 5, 3.", "SMALL(r, 2) is 5."],
   "Sorted high to low: 12, 12, 9, 5, 3. The 2nd largest is 12 (repeats count) and the 2nd smallest is 5, so 12 + 5 = 17.",
   "Repeats count as separate values in LARGE and SMALL.")

copied("hard", "=$A1*B$1", "B2", "D4", "=$A3*D$1",
       [("=$A1*D$1", "$A1 fixes only the column, so its row moves from 1 to 3."), ("=$C3*D$3", "The fixed parts ($A and $1) do not move."), ("=$A3*B$1", "B$1 fixes the row only, so its column moves to D.")],
       ["Move 2 columns right and 2 rows down.", "$A1: column fixed, row moves.", "B$1: row fixed, column moves."],
       "From B2 to D4 is 2 columns right and 2 rows down. $A1 keeps column A and its row becomes 3; B$1 keeps row 1 and its column becomes D.",
       "Mixed references: only the part without $ moves.",
       ask="A multiplication grid uses mixed references. B2 contains **=$A1*B$1**; it is pasted into D4. What formula is in D4?")
copied("hard", "=A$1+$B2", "C3", "E6", "=C$1+$B5",
       [("=C$4+$D5", "The $ parts (row 1 and column B) do not move."), ("=A$1+$B2", "The parts without $ do move."), ("=C$1+$D5", "$B fixes the column, so B stays.")],
       ["Count the move: C to E is 2 columns, 3 to 6 is 3 rows.", "A$1: the column moves, the row is fixed.", "$B2: the column is fixed, the row moves."],
       "C3 to E6 is 2 columns right and 3 rows down. A$1 becomes C$1 and $B2 becomes $B5.",
       "Move only what has no $ in front of it.",
       ask="Moving a formula with mixed references two columns right and three rows down: C3 has **=A$1+$B2** and it is copied to E6. What does E6 read?")

add("hard", "excel-data", "In Excel, what is the main difference between VLOOKUP and XLOOKUP when you leave out the match argument?",
    "VLOOKUP defaults to approximate match; XLOOKUP defaults to exact match",
    [("Both default to exact match", "VLOOKUP's fourth argument defaults to TRUE (approximate)."),
     ("VLOOKUP defaults to exact; XLOOKUP to approximate", "This is the wrong way round."),
     ("XLOOKUP has no exact match", "Exact match is XLOOKUP's default.")],
    ["Think of what VLOOKUP does without FALSE.", "Many wrong VLOOKUP answers come from that default.", "XLOOKUP was designed to fix it."],
    "VLOOKUP's range_lookup defaults to TRUE (approximate, needs sorted data), which causes many silent wrong answers. XLOOKUP defaults to exact match and can also look left.",
    "Always add FALSE to VLOOKUP; XLOOKUP is exact already.")
add("hard", "excel-data", "In a pivot table of sales by region, you want each region's share of the grand total as a percentage. What do you change?",
    "Show Values As: % of Grand Total",
    [("Summarize Values By: Average", "Average gives the mean per region, not its share."),
     ("Add a slicer for region", "A slicer filters regions; it does not compute shares."),
     ("Sort the regions in descending order", "Sorting changes the order, not the values.")],
    ["The value stays a sum, but is shown differently.", "Value Field Settings has a second tab.", "Its name starts with Show Values As."],
    "In Value Field Settings > Show Values As, choose % of Grand Total; each region's sum is shown as its share of the total.",
    "Share of total = Show Values As, not Summarize By.")
add("hard", "excel-data", "A chart must show monthly revenue (in lakh) and profit margin (in %) together. What is the best way?",
    "A combo chart with the margin on a secondary axis",
    [("A pie chart of both", "A pie shows one series as parts of a whole."),
     ("Two series on the same axis", "Percentages near 10 would be squashed flat next to values in lakh."),
     ("A stacked column chart", "Stacking adds values together, which makes no sense for rupees and percentages.")],
    ["The two series use very different scales.", "Each needs its own axis.", "Columns for one, a line for the other."],
    "A combo chart draws revenue as columns on the main axis and margin as a line on a secondary axis, so both scales are readable.",
    "Different units = secondary axis.")
add("hard", "excel-data", "In Excel, the formula =SUM(Table1[Amount]) uses what kind of reference?", "A structured reference to a table column",
    [("A named range typed by hand", "Table1[Amount] comes from an Excel table and grows with it, without defining a name."),
     ("An external workbook link", "External links include the workbook name in square brackets before the sheet name."),
     ("An array constant", "Array constants are values in braces, like {1,2,3}.")],
    ["The data was made into a table with Ctrl + T.", "The column is named, not addressed by letters.", "It grows when rows are added."],
    "After Ctrl + T, a table's columns can be referred to by name, like Table1[Amount]. These structured references expand automatically as the table grows.",
    "Ctrl + T, then refer to columns by name.")
add("hard", "word", "In a Word mail merge, how do you send letters only to the students whose city is Pune?",
    "Filter the recipient list (Edit Recipient List > Filter) where City equals Pune",
    [("Delete the other rows from the main document", "The main document has no rows; the list is in the data source."),
     ("Use Find and Replace after merging", "Replacing text cannot remove letters from the output."),
     ("Insert a section break per city", "Section breaks change layout, not which records merge.")],
    ["The choice of recipients is made on the list.", "Mailings tab.", "Edit Recipient List has Filter and Sort."],
    "Mailings > Edit Recipient List > Filter lets you keep only records where City equals Pune, so only those letters are produced.",
    "Choose who gets it in the recipient list.")
add("hard", "word", "A Word document's headings were typed in bold 16 pt instead of using styles. The table of contents is empty. What is the quickest fix?",
    "Apply Heading 1 / Heading 2 styles to the headings, then update the table",
    [("Make the headings bigger", "Size does not make text a heading for the table of contents."),
     ("Insert a new table of contents", "A new table still finds no heading styles."),
     ("Convert the document to PDF", "Converting changes nothing about the headings.")],
    ["The table of contents reads styles.", "Select All Text With Similar Formatting helps.", "Then right-click the table: Update Field."],
    "The table of contents lists paragraphs with Heading styles. Select the bold headings (Select > Select All Text With Similar Formatting), apply Heading 1 or 2, then update the table.",
    "Styles first, contents second.")
add("hard", "powerpoint", "In PowerPoint, which transition animates matching objects smoothly from one slide to the next (for example, a picture that moves and grows)?",
    "Morph",
    [("Fade", "Fade dissolves the whole slide; it does not move matching objects."),
     ("Push", "Push slides the whole new slide in."),
     ("Fly In", "Fly In is an animation for one object, not a transition between slides.")],
    ["Duplicate the slide, move or resize objects, then apply it.", "It is a transition, not an animation.", "Its name means 'change shape'."],
    "Morph compares two slides and animates objects that appear on both, moving, resizing or recolouring them smoothly.",
    "Duplicate, change, Morph.")
add("hard", "outlook", "When does Outlook's Recall This Message usually succeed?",
    "When the recipient is in the same Exchange organisation and has not opened the email yet",
    [("Always, for any email address", "Recall cannot reach outside mail systems such as other email providers."),
     ("Only if the email had an attachment", "Attachments have nothing to do with recall."),
     ("Only within 24 hours", "There is no fixed time limit; it depends on the mailbox and whether the email was read.")],
    ["It needs the recipient's mailbox to be on the same mail server system.", "Opened messages are hard to recall.", "Outside addresses cannot be recalled."],
    "Recall works only for recipients in the same Microsoft Exchange or Microsoft 365 organisation, and usually only while the message is unread; for outside addresses it fails.",
    "Same organisation and unread, or it will not work.")
add("hard", "general", "A teacher's Excel marks sheet is shared. Students may type in column D only, and nothing else may change. What should she do?",
    "Unlock the cells in column D, then protect the sheet",
    [("Protect the sheet only", "All cells are locked by default, so column D would be locked too."),
     ("Hide all the other columns", "Hidden columns can be unhidden, and they are still editable."),
     ("Save the file as PDF", "A PDF cannot be typed into like a sheet.")],
    ["Every cell is locked by default.", "Locking does nothing until the sheet is protected.", "Unlock what must stay editable first."],
    "Cells are locked by default but locking takes effect only when the sheet is protected. Unlock column D (Format Cells > Protection), then Review > Protect Sheet.",
    "Unlock the inputs, then protect.")

QUESTIONS = t.done()
