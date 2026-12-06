# Topic 9: Strings and CASE (incl. pivot). Built with:
#   python3 scripts/sql/build_topic.py strings scripts/sql/topics/strings.py

PROBLEMS = [
    # ------------------------------------------------------------------ Easy
    {
        "code": "E1",
        "title": "Bank names in capitals",
        "text": "From the users table, return user_id, name and the bank name in upper case as bank_upper. Users "
                "with no bank keep NULL in bank_upper.",
        "dataset": "upi",
        "tables": ["users"],
        "examples": [
            ("user 2: Chaitra Shetty, bank 'Sahyadri Bank'", "2 | Chaitra Shetty | SAHYADRI BANK",
             "UPPER turns every letter into a capital and leaves spaces alone."),
            ("user 5: Harsha Reddy, bank NULL", "5 | Harsha Reddy | NULL",
             "UPPER(NULL) is NULL; there is nothing to convert."),
            ("users 1 and 4 both bank with 'Narmada Gramin Bank'", "both show NARMADA GRAMIN BANK",
             "Each row is converted on its own; no grouping happens."),
        ],
        "hints": [
            "There is a function that changes the case of a string.",
            "You want capitals, not small letters.",
            "UPPER(bank) AS bank_upper.",
        ],
        "answer": "SELECT user_id, name, UPPER(bank) AS bank_upper\nFROM users;",
        "how": "UPPER works row by row and returns the same text with every letter in capitals. A NULL input gives a "
               "NULL output, so users without a bank need no special care.",
        "commonMistake": "Wrapping it as COALESCE(UPPER(bank), '') which turns a missing bank into an empty string "
                         "instead of keeping NULL.",
        "similar": ["E6", "E17"],
        "mysql": "UPPER and LOWER work the same in MySQL (UCASE and LCASE are aliases).",
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E2",
        "title": "Long passenger names",
        "text": "From the bookings table, return pnr, the passenger name with spaces trimmed from both ends, and the "
                "length of that trimmed name as name_length, only for bookings whose trimmed passenger name is "
                "longer than 13 characters.",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("pnr 4210000204: 'Rutuja Deshmukh' (15 characters)", "4210000204 | Rutuja Deshmukh | 15",
             "15 is more than 13, so the booking is kept."),
            ("pnr 4210000101: 'Pallabi Gogoi' (13 characters)", "not returned",
             "Exactly 13 is not longer than 13."),
            ("a name stored as '  Jonali Bora ' with extra spaces", "length counted after TRIM",
             "LENGTH counts spaces too, so trim first and measure the trimmed text."),
        ],
        "hints": [
            "LENGTH counts characters, including spaces.",
            "Remove the spaces at the ends before measuring.",
            "WHERE LENGTH(TRIM(passenger)) > 13.",
        ],
        "answer": "SELECT pnr, TRIM(passenger) AS passenger, LENGTH(TRIM(passenger)) AS name_length\n"
                  "FROM bookings\nWHERE LENGTH(TRIM(passenger)) > 13;",
        "how": "TRIM removes leading and trailing spaces, and LENGTH counts the characters left (the space between "
               "first name and surname still counts). The same expression is used in SELECT and WHERE.",
        "commonMistake": "Measuring LENGTH(passenger) without TRIM, so names stored with stray spaces look longer "
                         "than they are.",
        "similar": ["E5", "E15"],
        "mysql": "MySQL LENGTH counts bytes; use CHAR_LENGTH for characters when names may hold non-English letters.",
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E3",
        "title": "Drop the Dr. prefix",
        "text": "Every doctor's name in the doctors table starts with 'Dr. ' (four characters). Return doctor_id, the "
                "name without that prefix as short_name, and department.",
        "dataset": "hospital",
        "tables": ["doctors"],
        "examples": [
            ("doctor 1: 'Dr. Tanvi Saxena', General Medicine", "1 | Tanvi Saxena | General Medicine",
             "Characters 1 to 4 are 'Dr. '; the name starts at character 5."),
            ("doctor 4: 'Dr. Biswajit Behera', ENT", "4 | Biswajit Behera | ENT",
             "SUBSTR(name, 5) keeps everything from the fifth character to the end."),
            ("all 5 sample doctors", "5 rows",
             "No filter; every doctor gets a short name."),
        ],
        "hints": [
            "You want the string from a fixed position to the end.",
            "SQLite counts string positions from 1.",
            "SUBSTR(name, 5) skips 'Dr. '.",
        ],
        "answer": "SELECT doctor_id, SUBSTR(name, 5) AS short_name, department\nFROM doctors;",
        "how": "SUBSTR(text, start) returns the text from position start to the end. Positions start at 1, so the "
               "four-character prefix 'Dr. ' is skipped with start 5. REPLACE(name, 'Dr. ', '') also works here.",
        "commonMistake": "Using SUBSTR(name, 4), which keeps the space after the dot (' Tanvi Saxena').",
        "similar": ["E12", "E13"],
        "mysql": "MySQL has SUBSTR and SUBSTRING with the same 1-based positions.",
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E4",
        "title": "Split the UPI id",
        "text": "For users who have a UPI id, split the trimmed upi_id at the '@'. Return user_id, the part before "
                "'@' as handle and the part after '@' as bank_code.",
        "dataset": "upi",
        "tables": ["users"],
        "examples": [
            ("user 1: 'subrat.s@narmada'", "1 | subrat.s | narmada",
             "'@' is at position 9, so the handle is characters 1-8 and the bank code starts at 10."),
            ("user 5: upi_id NULL", "not returned",
             "Only users who have a UPI id are listed."),
            ("an id stored as ' sasmita.m@bsbank' with a leading space", "sasmita.m | bsbank",
             "Trim first, otherwise the handle keeps the space and the position of '@' shifts."),
        ],
        "hints": [
            "Find where the '@' is first.",
            "INSTR(text, '@') gives its position; take what is before it and what is after it.",
            "SUBSTR(id, 1, INSTR(id, '@') - 1) and SUBSTR(id, INSTR(id, '@') + 1), with id = TRIM(upi_id).",
        ],
        "answer": "SELECT user_id,\n"
                  "       SUBSTR(TRIM(upi_id), 1, INSTR(TRIM(upi_id), '@') - 1) AS handle,\n"
                  "       SUBSTR(TRIM(upi_id), INSTR(TRIM(upi_id), '@') + 1) AS bank_code\n"
                  "FROM users\nWHERE upi_id IS NOT NULL;",
        "how": "INSTR returns the position of '@'. The handle is the text from 1 for (position - 1) characters, and "
               "the bank code is everything from position + 1 to the end. The same split works for email addresses.",
        "commonMistake": "Forgetting the -1 and +1, which leaves the '@' stuck to one of the two parts.",
        "similar": ["M1", "E5", "M15"],
        "mysql": "In MySQL use SUBSTRING_INDEX(upi_id, '@', 1) and SUBSTRING_INDEX(upi_id, '@', -1); LOCATE('@', "
                 "upi_id) is the INSTR equivalent (arguments swapped).",
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E5",
        "title": "First names only",
        "text": "Every customer name in the customers table is a first name and a surname separated by one space. "
                "Return customer_id and the first name as first_name (trim the name first).",
        "dataset": "food",
        "tables": ["customers"],
        "examples": [
            ("customer 1: 'Navdeep Gill'", "1 | Navdeep",
             "The space is at position 8, so the first name is the first 7 characters."),
            ("customer 5: 'Sangeetha Selvam'", "5 | Sangeetha",
             "Longer first name, later space; the same formula adapts."),
            ("a name stored as ' Ravi Kumar' with a leading space", "Ravi",
             "Without TRIM the first space found is the leading one and the result is empty."),
        ],
        "hints": [
            "The first name ends just before the first space.",
            "INSTR finds the space; SUBSTR cuts the text.",
            "SUBSTR(TRIM(name), 1, INSTR(TRIM(name), ' ') - 1).",
        ],
        "answer": "SELECT customer_id,\n       SUBSTR(TRIM(name), 1, INSTR(TRIM(name), ' ') - 1) AS first_name\n"
                  "FROM customers;",
        "how": "INSTR(TRIM(name), ' ') is the position of the space between the two words. Taking that many "
               "characters minus one from the start gives the first name.",
        "commonMistake": "Using INSTR(name, ' ') on the untrimmed name, so a leading space makes the first name "
                         "come out empty.",
        "similar": ["E4", "M14", "H3"],
        "mysql": "MySQL: SUBSTRING_INDEX(TRIM(name), ' ', 1).",
        "checks": [("h1", ""), ("h2", ""), ("h3", "UPDATE customers SET name = '  ' || name WHERE customer_id = 2;")],
    },
    {
        "code": "E6",
        "title": "Product slugs",
        "text": "Build a web-friendly slug for each product: the trimmed product name in lower case with every space "
                "replaced by a hyphen. Return product_id and slug.",
        "dataset": "kirana",
        "tables": ["products"],
        "examples": [
            ("product 1: 'Basmati Rice 5kg'", "1 | basmati-rice-5kg",
             "LOWER makes small letters and REPLACE swaps each space for '-'."),
            ("product 6: 'Masala Chips'", "6 | masala-chips",
             "Category being NULL does not matter here; only the name is used."),
            ("a name stored as 'Paneer 200g ' with a trailing space", "paneer-200g",
             "TRIM first, otherwise the trailing space becomes a trailing hyphen."),
        ],
        "hints": [
            "Two string functions, one inside the other, plus a trim.",
            "REPLACE(text, ' ', '-') swaps spaces.",
            "LOWER(REPLACE(TRIM(name), ' ', '-')).",
        ],
        "answer": "SELECT product_id, LOWER(REPLACE(TRIM(name), ' ', '-')) AS slug\nFROM products;",
        "how": "TRIM removes the end spaces, REPLACE changes every remaining space to a hyphen, and LOWER puts the "
               "result in small letters. The order of LOWER and REPLACE does not matter; TRIM must come before REPLACE.",
        "commonMistake": "Replacing before trimming, which turns stray end spaces into hyphens like 'paneer-200g-'.",
        "similar": ["E20", "E1"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E7",
        "title": "Name with city",
        "text": "Return customer_id and a label in the form 'name (city)', using the trimmed city. When the city is "
                "NULL, show 'city unknown' inside the brackets.",
        "dataset": "shop",
        "tables": ["customers"],
        "examples": [
            ("customer 1: Prasanta Behera, Delhi", "1 | Prasanta Behera (Delhi)",
             "|| joins the pieces in order."),
            ("customer 5: Sreejith Menon, city Hyderabad", "5 | Sreejith Menon (Hyderabad)",
             "Pincode is NULL here but is not part of the label."),
            ("a customer whose city is NULL", "Name (city unknown)",
             "Without COALESCE, anything || NULL is NULL and the whole label disappears."),
        ],
        "hints": [
            "SQLite joins strings with ||.",
            "Joining NULL to a string gives NULL.",
            "name || ' (' || COALESCE(TRIM(city), 'city unknown') || ')'.",
        ],
        "answer": "SELECT customer_id,\n       name || ' (' || COALESCE(TRIM(city), 'city unknown') || ')' AS label\n"
                  "FROM customers;",
        "how": "The || operator concatenates strings, but a single NULL piece makes the whole result NULL. COALESCE "
               "swaps a NULL city for the fallback text before joining.",
        "commonMistake": "Writing name || ' (' || city || ')' and getting a NULL label for every customer without a "
                         "city.",
        "similar": ["M14", "E19"],
        "mysql": "MySQL uses CONCAT(name, ' (', COALESCE(city, 'city unknown'), ')'); CONCAT also returns NULL if "
                 "any argument is NULL (CONCAT_WS skips NULLs).",
        "checks": [("h1", ""), ("h3", "UPDATE customers SET city = NULL WHERE customer_id = 3;")],
    },
    {
        "code": "E8",
        "title": "Salary bands",
        "text": "Label every employee by salary: 'high' for 3000000 or more, 'mid' for 1500000 or more, 'low' for "
                "anything below that, and 'unknown' when salary is NULL. Return emp_id, name and band.",
        "dataset": "hr",
        "tables": ["employees"],
        "examples": [
            ("emp 103: salary 3100000", "103 | Anurag Tiwari | high",
             "3100000 is at least 3000000, the first branch that matches."),
            ("emp 104: salary 2200000", "104 | Ketaki Jadhav | mid",
             "Below 3000000 but at least 1500000."),
            ("emp 107: salary 1400000", "107 | Kalpesh Desai | low",
             "No WHEN matches, so ELSE gives 'low'."),
        ],
        "hints": [
            "A searched CASE checks conditions top to bottom and stops at the first true one.",
            "Check NULL first, then the highest band.",
            "CASE WHEN salary IS NULL THEN 'unknown' WHEN salary >= 3000000 THEN 'high' WHEN salary >= 1500000 "
            "THEN 'mid' ELSE 'low' END.",
        ],
        "answer": "SELECT emp_id, name,\n"
                  "       CASE WHEN salary IS NULL THEN 'unknown'\n"
                  "            WHEN salary >= 3000000 THEN 'high'\n"
                  "            WHEN salary >= 1500000 THEN 'mid'\n"
                  "            ELSE 'low' END AS band\n"
                  "FROM employees;",
        "how": "CASE stops at the first WHEN that is true, so the bands can be written as simple lower limits from "
               "high to low. NULL is tested first because a NULL salary would otherwise fall to ELSE and look 'low'.",
        "commonMistake": "Writing the 'mid' test first, so 3500000 also matches salary >= 1500000 and is labelled "
                         "'mid'.",
        "similar": ["E18", "M13"],
        "checks": [("h1", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) VALUES "
                          "(901, 'Edge High', 1, 101, 3000000, '2024-01-01', 'Pune'), "
                          "(902, 'Edge Mid', 1, 101, 1500000, '2024-01-01', 'Pune'), "
                          "(903, 'Edge None', 1, 101, NULL, '2024-01-01', 'Pune');"),
                   ("h2", "")],
    },
    {
        "code": "E9",
        "title": "Booking status in words",
        "text": "Return pnr, passenger and status_text for every booking, where status 'CNF' becomes 'Confirmed', "
                "'RAC' becomes 'RAC', 'WL' becomes 'Waitlisted' and any other status becomes 'Other'.",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("pnr 4210000083: status CNF", "4210000083 | Jonali Bora | Confirmed",
             "The simple CASE compares status with each WHEN value."),
            ("pnr 4210000101: status WL", "4210000101 | Pallabi Gogoi | Waitlisted",
             "WL matches the third WHEN."),
            ("a booking with status 'CAN'", "... | Other",
             "No WHEN matches, so ELSE supplies 'Other' instead of NULL."),
        ],
        "hints": [
            "Each status maps to one fixed word.",
            "A simple CASE names the column once: CASE status WHEN ... THEN ...",
            "CASE status WHEN 'CNF' THEN 'Confirmed' WHEN 'RAC' THEN 'RAC' WHEN 'WL' THEN 'Waitlisted' ELSE "
            "'Other' END.",
        ],
        "answer": "SELECT pnr, passenger,\n"
                  "       CASE status WHEN 'CNF' THEN 'Confirmed'\n"
                  "                   WHEN 'RAC' THEN 'RAC'\n"
                  "                   WHEN 'WL' THEN 'Waitlisted'\n"
                  "                   ELSE 'Other' END AS status_text\n"
                  "FROM bookings;",
        "how": "A simple CASE compares one expression with a list of values. Without ELSE, a value not in the list "
               "gives NULL, so ELSE 'Other' is needed for unexpected statuses.",
        "commonMistake": "Leaving out ELSE, so a new status such as 'CAN' shows as NULL instead of 'Other'.",
        "similar": ["E10", "E14"],
        "checks": [("h1", ""), ("h3", "UPDATE bookings SET status = 'CAN' WHERE pnr = (SELECT MIN(pnr) FROM bookings);")],
    },
    {
        "code": "E10",
        "title": "Role codes",
        "text": "Return player_id, name and role_code for every player: 'BAT' for batter, 'BOWL' for bowler, 'AR' for "
                "all-rounder, and 'OTHER' for any other role.",
        "dataset": "cricket",
        "tables": ["players"],
        "examples": [
            ("player 1: Leena D'Souza, batter", "1 | Leena D'Souza | BAT",
             "batter matches the first WHEN."),
            ("player 3: Komal Desai, all-rounder", "3 | Komal Desai | AR",
             "The hyphen is part of the value, so compare with 'all-rounder' exactly."),
            ("a player whose role is 'wicketkeeper'", "... | OTHER",
             "Not in the list, so ELSE gives 'OTHER'; without ELSE it would be NULL."),
        ],
        "hints": [
            "Map each role value to a short code.",
            "Think about roles that are not in your list.",
            "CASE role WHEN 'batter' THEN 'BAT' ... ELSE 'OTHER' END.",
        ],
        "answer": "SELECT player_id, name,\n"
                  "       CASE role WHEN 'batter' THEN 'BAT'\n"
                  "                 WHEN 'bowler' THEN 'BOWL'\n"
                  "                 WHEN 'all-rounder' THEN 'AR'\n"
                  "                 ELSE 'OTHER' END AS role_code\n"
                  "FROM players;",
        "how": "The simple CASE lists the three known roles. Other data sets also have wicketkeepers, and ELSE "
               "catches them; the default without ELSE is NULL.",
        "commonMistake": "Testing only the three roles you can see and leaving out ELSE, so wicketkeepers get NULL.",
        "similar": ["E9", "E14"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E11",
        "title": "Big or small screen",
        "text": "Return user_id, title_id, watched_on and screen for every row of watch_history, where screen is 'big "
                "screen' for tv or laptop, 'small screen' for mobile or tablet, and 'unknown' when device is NULL.",
        "dataset": "streaming",
        "tables": ["watch_history"],
        "examples": [
            ("user 4 watched title 3 on 2024-03-04 on tv", "4 | 3 | 2024-03-04 | big screen",
             "tv is in the big-screen list."),
            ("user 1 watched title 5 on 2024-05-26 on mobile", "1 | 5 | 2024-05-26 | small screen",
             "mobile is in the small-screen list."),
            ("user 5 watched title 2 on 2024-06-14, device NULL", "5 | 2 | 2024-06-14 | unknown",
             "NULL is not IN any list, so it falls to ELSE."),
        ],
        "hints": [
            "Two devices share each label.",
            "IN (...) works inside a WHEN.",
            "CASE WHEN device IN ('tv', 'laptop') THEN 'big screen' WHEN device IN ('mobile', 'tablet') THEN 'small "
            "screen' ELSE 'unknown' END.",
        ],
        "answer": "SELECT user_id, title_id, watched_on,\n"
                  "       CASE WHEN device IN ('tv', 'laptop') THEN 'big screen'\n"
                  "            WHEN device IN ('mobile', 'tablet') THEN 'small screen'\n"
                  "            ELSE 'unknown' END AS screen\n"
                  "FROM watch_history;",
        "how": "A searched CASE can use any condition, including IN lists. A NULL device makes both IN tests unknown, "
               "so the row reaches ELSE.",
        "commonMistake": "Writing CASE device WHEN NULL THEN 'unknown', which never matches because NULL = NULL is "
                         "not true.",
        "similar": ["E9", "E8"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E12",
        "title": "Read the roll number",
        "text": "A roll number like '22CS001' holds the batch year (first two digits), a branch code (next two "
                "characters) and a serial. Return roll_no, the batch as '20' followed by the first two characters "
                "(batch), and characters 3-4 as branch_code.",
        "dataset": "placements",
        "tables": ["students"],
        "examples": [
            ("roll '22CS001'", "22CS001 | 2022 | CS",
             "Characters 1-2 are '22', so the batch is '2022'; characters 3-4 are 'CS'."),
            ("roll '21EC001'", "21EC001 | 2021 | EC",
             "The same positions work for every roll number."),
            ("roll '21CE003'", "21CE003 | 2021 | CE",
             "The serial 003 is not returned."),
        ],
        "hints": [
            "Fixed positions call for SUBSTR with a start and a length.",
            "SUBSTR(roll_no, 1, 2) is the year part.",
            "'20' || SUBSTR(roll_no, 1, 2) and SUBSTR(roll_no, 3, 2).",
        ],
        "answer": "SELECT roll_no,\n       '20' || SUBSTR(roll_no, 1, 2) AS batch,\n"
                  "       SUBSTR(roll_no, 3, 2) AS branch_code\nFROM students;",
        "how": "SUBSTR(text, start, length) cuts a fixed slice. The year slice is joined to '20' with || to make a "
               "four-digit batch.",
        "commonMistake": "Writing SUBSTR(roll_no, 3, 4) as if the third argument were an end position; it is a "
                         "length, so this returns 'CS00'.",
        "similar": ["E3", "E13"],
        "mysql": "MySQL: CONCAT('20', SUBSTRING(roll_no, 1, 2)).",
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E13",
        "title": "Masked account numbers",
        "text": "Return customer_id, the account number masked as 'XXXXXX' followed by its last four characters "
                "(masked), and type, for every row of accounts.",
        "dataset": "banking",
        "tables": ["accounts"],
        "examples": [
            ("account 'SB94578088' of customer 2", "2 | XXXXXX8088 | savings",
             "The last four characters are '8088'."),
            ("account 'FD71939902' of customer 3", "3 | XXXXXX9902 | fd",
             "Same rule for fixed deposits."),
            ("customer 1 holds four accounts", "four rows for customer 1",
             "Each account is masked on its own row."),
        ],
        "hints": [
            "You need the end of the string, not the start.",
            "SUBSTR accepts a negative start that counts from the end.",
            "'XXXXXX' || SUBSTR(account_no, -4).",
        ],
        "answer": "SELECT customer_id, 'XXXXXX' || SUBSTR(account_no, -4) AS masked, type\nFROM accounts;",
        "how": "A negative start in SUBSTR counts from the right, so SUBSTR(account_no, -4) is the last four "
               "characters whatever the length. || puts the mask in front.",
        "commonMistake": "Using SUBSTR(account_no, 7) which only works when every number has exactly 10 characters.",
        "similar": ["E12", "E3"],
        "mysql": "MySQL: CONCAT('XXXXXX', RIGHT(account_no, 4)).",
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E14",
        "title": "Gender in words",
        "text": "Return patient_id, name and gender_label for every patient: 'Male' for M, 'Female' for F, and 'Not "
                "given' for anything else including NULL.",
        "dataset": "hospital",
        "tables": ["patients"],
        "examples": [
            ("patient 1: Rakesh Choudhary, M", "1 | Rakesh Choudhary | Male",
             "M matches the first WHEN."),
            ("patient 4: Chaitra Kamath, F", "4 | Chaitra Kamath | Female",
             "F matches the second WHEN."),
            ("a patient with gender NULL", "... | Not given",
             "NULL matches no WHEN, so ELSE is used."),
        ],
        "hints": [
            "One column, a few fixed values.",
            "Use a simple CASE and do not forget the leftovers.",
            "CASE gender WHEN 'M' THEN 'Male' WHEN 'F' THEN 'Female' ELSE 'Not given' END.",
        ],
        "answer": "SELECT patient_id, name,\n"
                  "       CASE gender WHEN 'M' THEN 'Male'\n"
                  "                   WHEN 'F' THEN 'Female'\n"
                  "                   ELSE 'Not given' END AS gender_label\n"
                  "FROM patients;",
        "how": "A simple CASE compares gender with 'M' and 'F'. NULL never equals anything, so it lands in ELSE "
               "along with any unexpected code.",
        "commonMistake": "Leaving out ELSE and getting NULL for patients whose gender was not recorded.",
        "similar": ["E9", "E10"],
        "checks": [("h1", "UPDATE patients SET gender = NULL WHERE patient_id = 1;"), ("h2", "")],
    },
    {
        "code": "E15",
        "title": "Learners from Odisha",
        "text": "The state column in learners is typed by hand, so case and spaces vary. Return learner_id and name "
                "of every learner whose state is Odisha in any spelling of case, with or without extra spaces.",
        "dataset": "elearning",
        "tables": ["learners"],
        "examples": [
            ("learner 6: Prasanta Behera, state 'Odisha'", "6 | Prasanta Behera",
             "Exact match after cleaning."),
            ("a learner with state 'odisha ' (small o, trailing space)", "returned",
             "LOWER(TRIM(state)) turns it into 'odisha'."),
            ("learner 3: Harjeet Grewal, state NULL", "not returned",
             "NULL never equals 'odisha'."),
        ],
        "hints": [
            "Compare a cleaned version of the column.",
            "Remove end spaces and fix the case.",
            "WHERE LOWER(TRIM(state)) = 'odisha'.",
        ],
        "answer": "SELECT learner_id, name\nFROM learners\nWHERE LOWER(TRIM(state)) = 'odisha';",
        "how": "Cleaning the column on the fly with TRIM and LOWER and comparing with a lower-case literal catches "
               "every variant, such as 'Odisha', 'odisha ' and ' ODISHA'.",
        "commonMistake": "Writing WHERE state = 'Odisha', which misses rows with a trailing space or different case.",
        "similar": ["M2", "H10"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E16",
        "title": "Order status counts",
        "text": "Return one row from the orders table with three numbers: total orders (total), delivered orders "
                "(delivered) and cancelled orders (cancelled).",
        "dataset": "food",
        "tables": ["orders"],
        "examples": [
            ("all 12 sample orders", "12 | 7 | 3",
             "7 are delivered and 3 cancelled; the 2 pending orders count only in the total."),
            ("order 3: status pending", "adds 1 to total only",
             "The CASE gives 0 for it in both other columns."),
            ("order 2: status cancelled", "adds 1 to total and cancelled",
             "Only the matching CASE returns 1."),
        ],
        "hints": [
            "One row, so no GROUP BY.",
            "Turn each row into 1 or 0 for a status and add them up.",
            "SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END).",
        ],
        "answer": "SELECT COUNT(*) AS total,\n"
                  "       SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END) AS delivered,\n"
                  "       SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled\n"
                  "FROM orders;",
        "how": "CASE inside SUM turns each row into 1 when it has the status and 0 otherwise, so the sum is a count "
               "for that status. Several of these side by side give a count per status in a single pass.",
        "commonMistake": "Using WHERE status = 'delivered', which filters the rows for every column and breaks the "
                         "total.",
        "similar": ["M3", "M4"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E17",
        "title": "Clean coupon codes",
        "text": "Return order_id and coupon for every order, where coupon is the coupon_code trimmed and in upper "
                "case, or 'NONE' when there is no coupon.",
        "dataset": "shop",
        "tables": ["orders"],
        "examples": [
            ("order 5005: coupon 'NEWUSER'", "5005 | NEWUSER",
             "Already clean; it stays the same."),
            ("order 5001: coupon NULL", "5001 | NONE",
             "COALESCE replaces the NULL."),
            ("an order with coupon ' diwali10'", "... | DIWALI10",
             "TRIM drops the space and UPPER fixes the case."),
        ],
        "hints": [
            "Clean first, then handle the missing values.",
            "TRIM and UPPER can be nested.",
            "COALESCE(UPPER(TRIM(coupon_code)), 'NONE').",
        ],
        "answer": "SELECT order_id, COALESCE(UPPER(TRIM(coupon_code)), 'NONE') AS coupon\nFROM orders;",
        "how": "TRIM and UPPER both return NULL for a NULL input, so the cleaned value is still NULL when there is no "
               "coupon and COALESCE can replace it at the end.",
        "commonMistake": "Using UPPER(coupon_code) without TRIM, so ' DIWALI10' and 'DIWALI10' look like two "
                         "different coupons later.",
        "similar": ["E1", "M2"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E18",
        "title": "Price bands",
        "text": "Return product_id, name and band for every product: 'budget' when price is below 50, 'regular' when "
                "price is below 200, otherwise 'premium'.",
        "dataset": "kirana",
        "tables": ["products"],
        "examples": [
            ("product 7: Toned Milk 500ml, 28", "7 | Toned Milk 500ml | budget",
             "28 is below 50."),
            ("product 3: Curd 400g, 50", "3 | Curd 400g | regular",
             "50 is not below 50, so the second test decides."),
            ("product 1: Basmati Rice 5kg, 650", "1 | Basmati Rice 5kg | premium",
             "Neither test is true, so ELSE applies."),
        ],
        "hints": [
            "Bands are tested from the cheapest up.",
            "'Below 50' means < 50, not <= 50.",
            "CASE WHEN price < 50 THEN 'budget' WHEN price < 200 THEN 'regular' ELSE 'premium' END.",
        ],
        "answer": "SELECT product_id, name,\n"
                  "       CASE WHEN price < 50 THEN 'budget'\n"
                  "            WHEN price < 200 THEN 'regular'\n"
                  "            ELSE 'premium' END AS band\n"
                  "FROM products;",
        "how": "Testing from the lowest limit upwards means each WHEN only needs an upper limit, because cheaper rows "
               "were already caught by an earlier branch.",
        "commonMistake": "Using <= 50, which puts the 50-rupee curd and chilli powder in 'budget'.",
        "similar": ["E8", "M18"],
        "checks": [("h1", "INSERT INTO products (product_id, name, category, price) VALUES "
                          "(901, 'Edge Ghee 200', 'Dairy', 200.0);"),
                   ("h2", "")],
    },
    {
        "code": "E19",
        "title": "Episode codes",
        "text": "Return episode_id, title_id and code for every episode, where code looks like 'S01E02': the letter S, "
                "the season as two digits with a leading zero, the letter E, and the episode number as two digits.",
        "dataset": "streaming",
        "tables": ["episodes"],
        "examples": [
            ("episode 2: title 1, season 1, episode_no 2", "2 | 1 | S01E02",
             "printf('%02d', 1) gives '01'."),
            ("episode 7: title 6, season 1, episode_no 1", "7 | 6 | S01E01",
             "Each number is padded to two digits."),
            ("a season 12, episode 10 row", "S12E10",
             "Two-digit numbers need no padding."),
        ],
        "hints": [
            "The numbers need a leading zero when they are below 10.",
            "printf formats numbers; '%02d' pads to two digits with zeros.",
            "'S' || printf('%02d', season) || 'E' || printf('%02d', episode_no).",
        ],
        "answer": "SELECT episode_id, title_id,\n"
                  "       'S' || printf('%02d', season) || 'E' || printf('%02d', episode_no) AS code\n"
                  "FROM episodes;",
        "how": "printf('%02d', n) writes n as an integer at least two characters wide, padded with zeros. The pieces "
               "are then joined with ||.",
        "commonMistake": "Writing 'S0' || season, which gives 'S012' for season 12.",
        "similar": ["E7", "E12"],
        "mysql": "MySQL: CONCAT('S', LPAD(season, 2, '0'), 'E', LPAD(episode_no, 2, '0')).",
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E20",
        "title": "Staff email ids",
        "text": "Make an email id for each employee: the trimmed name in lower case with the space replaced by a dot, "
                "followed by '@staff.example'. Return emp_id and email.",
        "dataset": "hr",
        "tables": ["employees"],
        "examples": [
            ("emp 101: 'Soumik Banerjee'", "101 | soumik.banerjee@staff.example",
             "Lower case, dot instead of space, then the domain."),
            ("emp 102: 'Jignesh Desai'", "102 | jignesh.desai@staff.example",
             "Same pattern for everyone."),
            ("emp 110: Gurleen Gill, city NULL", "110 | gurleen.gill@staff.example",
             "City does not matter; only the name is used."),
        ],
        "hints": [
            "Clean the name, change the space, then add the domain.",
            "REPLACE(..., ' ', '.') and LOWER(...).",
            "LOWER(REPLACE(TRIM(name), ' ', '.')) || '@staff.example'.",
        ],
        "answer": "SELECT emp_id, LOWER(REPLACE(TRIM(name), ' ', '.')) || '@staff.example' AS email\nFROM employees;",
        "how": "TRIM, REPLACE and LOWER clean the name into 'first.surname', and || appends the fixed domain.",
        "commonMistake": "Skipping TRIM, so a name with a trailing space becomes 'first.surname.@staff.example'.",
        "similar": ["E6", "H3"],
        "mysql": "MySQL: CONCAT(LOWER(REPLACE(TRIM(name), ' ', '.')), '@staff.example').",
        "checks": [("h1", ""), ("h3", "")],
    },
    # ------------------------------------------------------------------ Medium
    {
        "code": "M1",
        "title": "Users per bank code",
        "text": "For users with a UPI id, take the part after '@' of the trimmed upi_id in lower case as bank_code. "
                "Return bank_code and the number of users with that code (users).",
        "dataset": "upi",
        "tables": ["users"],
        "examples": [
            ("users 1 and 4: 'subrat.s@narmada', 'anirban.g@narmada'", "narmada | 2",
             "Both ids end in 'narmada'."),
            ("user 2: 'chaitra.s@sahyadri'", "sahyadri | 1",
             "Only one user has this code."),
            ("user 5: upi_id NULL", "not counted",
             "Users without an id are left out."),
        ],
        "hints": [
            "First derive the code, then group by it.",
            "SUBSTR(id, INSTR(id, '@') + 1) is the part after '@'.",
            "GROUP BY LOWER(SUBSTR(TRIM(upi_id), INSTR(TRIM(upi_id), '@') + 1)).",
        ],
        "answer": "SELECT LOWER(SUBSTR(TRIM(upi_id), INSTR(TRIM(upi_id), '@') + 1)) AS bank_code,\n"
                  "       COUNT(*) AS users\n"
                  "FROM users\nWHERE upi_id IS NOT NULL\nGROUP BY bank_code;",
        "how": "The derived code is grouped like any column. Cleaning it (TRIM and LOWER) before grouping stops "
               "'narmada' and 'Narmada ' from being two groups.",
        "commonMistake": "Grouping by the full upi_id or by bank, which is a different column and can disagree with "
                         "the id.",
        "similar": ["E4", "M2", "H1"],
        "mysql": "MySQL: GROUP BY LOWER(SUBSTRING_INDEX(TRIM(upi_id), '@', -1)).",
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M2",
        "title": "Customers per city, cleaned",
        "text": "Cities in the customers table have stray spaces and mixed case. Return city (trimmed, in lower case, "
                "or 'unknown' when NULL) and the number of customers in it (customers).",
        "dataset": "food",
        "tables": ["customers"],
        "examples": [
            ("customer 1: 'Nagpur'", "nagpur | 1",
             "Trimmed and lower-cased before grouping."),
            ("customer 3: city NULL", "unknown | 1",
             "COALESCE gives NULL cities a group name."),
            ("two customers with ' Lucknow' and 'lucknow'", "lucknow | 2",
             "After cleaning they are the same city."),
        ],
        "hints": [
            "Group by a cleaned expression, not the raw column.",
            "LOWER(TRIM(city)) makes the variants equal.",
            "GROUP BY COALESCE(LOWER(TRIM(city)), 'unknown').",
        ],
        "answer": "SELECT COALESCE(LOWER(TRIM(city)), 'unknown') AS city,\n       COUNT(*) AS customers\n"
                  "FROM customers\nGROUP BY COALESCE(LOWER(TRIM(city)), 'unknown');",
        "how": "Grouping by the cleaned text puts ' Lucknow', 'Lucknow' and 'lucknow' in one group. COALESCE gives "
               "NULL cities the label 'unknown'.",
        "commonMistake": "Grouping by the raw city column, so 'Lucknow' and ' Lucknow' are counted as two cities.",
        "similar": ["E15", "M1", "H2"],
        "checks": [("h1", ""), ("h3", "UPDATE customers SET city = 'NAGPUR ' WHERE customer_id = 2;")],
    },
    {
        "code": "M3",
        "title": "Payment modes per customer",
        "text": "For each customer_id in orders, return customer_id and the number of their orders paid by UPI "
                "(upi), by card (card) and by COD (cod), as three columns.",
        "dataset": "shop",
        "tables": ["orders"],
        "examples": [
            ("customer 1: orders 5001 UPI, 5003 COD, 5008 UPI", "1 | 2 | 0 | 1",
             "Two UPI, no card, one COD."),
            ("customer 4: orders 5002 card, 5006 COD, 5007 card", "4 | 0 | 2 | 1",
             "Each column counts only its own mode."),
            ("customer 3: order 5005 UPI", "3 | 1 | 0 | 0",
             "Modes the customer never used show 0."),
        ],
        "hints": [
            "One row per customer, one column per payment mode.",
            "COUNT ignores NULL, and a CASE without ELSE gives NULL.",
            "COUNT(CASE WHEN payment_mode = 'UPI' THEN 1 END) and so on, GROUP BY customer_id.",
        ],
        "answer": "SELECT customer_id,\n"
                  "       COUNT(CASE WHEN payment_mode = 'UPI' THEN 1 END) AS upi,\n"
                  "       COUNT(CASE WHEN payment_mode = 'card' THEN 1 END) AS card,\n"
                  "       COUNT(CASE WHEN payment_mode = 'COD' THEN 1 END) AS cod\n"
                  "FROM orders\nGROUP BY customer_id;",
        "how": "This is a pivot: rows of payment modes become columns. Each CASE returns 1 for its mode and NULL "
               "otherwise, and COUNT counts only the non-NULL values.",
        "commonMistake": "Writing COUNT(CASE WHEN ... THEN 1 ELSE 0 END); COUNT counts the zeros too, so every "
                         "column equals the total.",
        "similar": ["M4", "E16", "M9"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M4",
        "title": "Booking status per train",
        "text": "Return train_no, name and the number of bookings with status CNF (cnf), RAC (rac) and WL (wl) for "
                "every train in the trains table. Trains with no bookings show 0 in all three.",
        "dataset": "trains",
        "tables": ["trains", "bookings"],
        "examples": [
            ("train 41011: bookings CNF, WL, CNF, CNF, CNF", "41011 | Thar Sunrise Express | 4 | 0 | 1",
             "Four confirmed, one waitlisted."),
            ("train 41027: CNF, RAC, RAC, CNF", "41027 | Kaveri Breeze Express | 2 | 2 | 0",
             "Each status lands in its own column."),
            ("train 41065: no bookings", "41065 | Malabar Coastline Express | 0 | 0 | 0",
             "The LEFT JOIN keeps the train; SUM over ELSE 0 gives 0."),
        ],
        "hints": [
            "Start from trains so every train appears.",
            "Pivot statuses into columns with a CASE inside an aggregate.",
            "trains LEFT JOIN bookings, then SUM(CASE WHEN b.status = 'CNF' THEN 1 ELSE 0 END) per train.",
        ],
        "answer": "SELECT t.train_no, t.name,\n"
                  "       SUM(CASE WHEN b.status = 'CNF' THEN 1 ELSE 0 END) AS cnf,\n"
                  "       SUM(CASE WHEN b.status = 'RAC' THEN 1 ELSE 0 END) AS rac,\n"
                  "       SUM(CASE WHEN b.status = 'WL' THEN 1 ELSE 0 END) AS wl\n"
                  "FROM trains t\nLEFT JOIN bookings b ON b.train_no = t.train_no\n"
                  "GROUP BY t.train_no, t.name;",
        "how": "The LEFT JOIN keeps trains without bookings as one row of NULLs, and the ELSE 0 makes their sums 0 "
               "instead of NULL. Each CASE counts one status.",
        "commonMistake": "Using an inner JOIN, so a train with no bookings disappears instead of showing zeros.",
        "similar": ["M3", "M5"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M5",
        "title": "Doctor appointment pivot",
        "text": "For every doctor, return doctor_id, name, the number of appointments that are completed (completed), "
                "cancelled (cancelled) and no-show (no_show), and the total fee of completed appointments "
                "(completed_fees, 0 when none). Include doctors with no appointments.",
        "dataset": "hospital",
        "tables": ["doctors", "appointments"],
        "examples": [
            ("doctor 2: appointments 6, 8, 9, 10, all completed, fees 1050+800+1200+950",
             "2 | Dr. Garima Chauhan | 4 | 0 | 0 | 4000.0",
             "All four are completed, so the fees add up to 4000."),
            ("doctor 4: appointments 2 (no-show), 3 (cancelled), 5 (no-show)",
             "4 | Dr. Biswajit Behera | 0 | 1 | 2 | 0",
             "No completed appointment, so completed_fees is 0."),
            ("doctor 5: no appointments", "5 | Dr. Bhavya Kondapalli | 0 | 0 | 0 | 0",
             "The LEFT JOIN keeps the doctor."),
        ],
        "hints": [
            "Doctors first, appointments joined so nobody is lost.",
            "Counts use COUNT(CASE ...); the fee uses SUM(CASE ... THEN fee END).",
            "COALESCE(SUM(CASE WHEN a.status = 'completed' THEN a.fee END), 0).",
        ],
        "answer": "SELECT d.doctor_id, d.name,\n"
                  "       COUNT(CASE WHEN a.status = 'completed' THEN 1 END) AS completed,\n"
                  "       COUNT(CASE WHEN a.status = 'cancelled' THEN 1 END) AS cancelled,\n"
                  "       COUNT(CASE WHEN a.status = 'no-show' THEN 1 END) AS no_show,\n"
                  "       COALESCE(SUM(CASE WHEN a.status = 'completed' THEN a.fee END), 0) AS completed_fees\n"
                  "FROM doctors d\nLEFT JOIN appointments a ON a.doctor_id = d.doctor_id\n"
                  "GROUP BY d.doctor_id, d.name;",
        "how": "Each CASE picks the rows for one status. COUNT counts them; SUM adds their fees. A doctor without "
               "completed appointments gets NULL from SUM, which COALESCE turns into 0.",
        "commonMistake": "Summing fee over all appointments, which adds the 1000 fee of a cancelled appointment to "
                         "the completed total.",
        "similar": ["M4", "M19"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M6",
        "title": "Units by payment mode",
        "text": "For every product that was sold at least once, return the product name and the total units sold by "
                "cash (cash_qty), card (card_qty) and UPI (upi_qty). Payment modes may be stored in any case.",
        "dataset": "kirana",
        "tables": ["products", "sales"],
        "examples": [
            ("Toned Milk 500ml: card 3, cash 6, card 1", "Toned Milk 500ml | 6 | 4 | 0",
             "Cash 6 units; card 3 + 1 = 4; no UPI."),
            ("Basmati Rice 5kg: cash 6, card 1", "Basmati Rice 5kg | 6 | 1 | 0",
             "Quantities are added, not rows counted."),
            ("Red Chilli Powder 100g: never sold", "not returned",
             "Only products with sales are listed."),
        ],
        "hints": [
            "You add qty, not count rows.",
            "Compare a lower-cased payment_mode so 'UPI' and 'upi' match.",
            "SUM(CASE WHEN LOWER(s.payment_mode) = 'cash' THEN s.qty ELSE 0 END) per product.",
        ],
        "answer": "SELECT p.name,\n"
                  "       SUM(CASE WHEN LOWER(s.payment_mode) = 'cash' THEN s.qty ELSE 0 END) AS cash_qty,\n"
                  "       SUM(CASE WHEN LOWER(s.payment_mode) = 'card' THEN s.qty ELSE 0 END) AS card_qty,\n"
                  "       SUM(CASE WHEN LOWER(s.payment_mode) = 'upi' THEN s.qty ELSE 0 END) AS upi_qty\n"
                  "FROM products p\nJOIN sales s ON s.product_id = p.product_id\n"
                  "GROUP BY p.product_id, p.name;",
        "how": "The CASE returns qty for rows of one mode and 0 for others, so SUM adds only that mode's units. "
               "LOWER makes the comparison safe whatever case the mode is stored in.",
        "commonMistake": "Comparing payment_mode = 'upi' when the data says 'UPI', so the UPI column is always 0.",
        "similar": ["M3", "M18"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M7",
        "title": "Orders per city by year",
        "text": "For each restaurant city, return city, the number of orders placed in 2024 (orders_2024) and in "
                "2025 (orders_2025) at restaurants in that city. Only cities that have at least one order.",
        "dataset": "food",
        "tables": ["restaurants", "orders"],
        "examples": [
            ("Chandigarh: Tulsi Tiffin Room orders 1, 3, 4 (2024) and 8 (2025)", "Chandigarh | 3 | 1",
             "Konkan Kinara, also in Chandigarh, has no orders but would add to the same row."),
            ("Coimbatore: Pind Tandoor Kothi orders 6 (2024), 7, 9, 11 (2025)", "Coimbatore | 1 | 3",
             "The year comes from order_time."),
            ("Guwahati: Green Leaf Bowls order 12 in 2025", "Guwahati | 0 | 1",
             "No 2024 orders, so that column is 0."),
        ],
        "hints": [
            "Join orders to restaurants to get the city.",
            "strftime('%Y', order_time) gives the year as text.",
            "COUNT(CASE WHEN strftime('%Y', o.order_time) = '2024' THEN 1 END), GROUP BY r.city.",
        ],
        "answer": "SELECT r.city,\n"
                  "       COUNT(CASE WHEN strftime('%Y', o.order_time) = '2024' THEN 1 END) AS orders_2024,\n"
                  "       COUNT(CASE WHEN strftime('%Y', o.order_time) = '2025' THEN 1 END) AS orders_2025\n"
                  "FROM restaurants r\nJOIN orders o ON o.restaurant_id = r.restaurant_id\nGROUP BY r.city;",
        "how": "Each year becomes a column by counting only the rows whose year matches. Grouping by city (not by "
               "restaurant) adds up all restaurants of a city.",
        "commonMistake": "Comparing strftime('%Y', ...) with the number 2024; strftime returns text, so the match "
                         "fails and the column is all zeros.",
        "similar": ["H2", "H6"],
        "mysql": "MySQL: YEAR(o.order_time) = 2024, or DATE_FORMAT(o.order_time, '%Y') = '2024'.",
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M8",
        "title": "Chart order by class",
        "text": "For bookings with travel_date 2024-10-31, return pnr, passenger and class, ordered by class in the "
                "order 1A, 2A, 3A, SL and then any other class, and by pnr within the same class.",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("2024-10-31: Gopika Menon in 2A", "first row: 4210000495 | Gopika Menon | 2A",
             "There is no 1A booking that day, so 2A comes first."),
            ("2024-10-31: five SL bookings", "follow in pnr order: 4210000101, 4210000204, ...",
             "Within SL the pnr breaks the tie."),
            ("bookings on 2024-10-30", "not returned",
             "Only the one travel date is listed."),
        ],
        "hints": [
            "Alphabetical order would put SL after 3A but would be wrong for other classes.",
            "Turn each class into a rank number and sort by it.",
            "ORDER BY CASE class WHEN '1A' THEN 1 WHEN '2A' THEN 2 WHEN '3A' THEN 3 WHEN 'SL' THEN 4 ELSE 5 END, pnr.",
        ],
        "answer": "SELECT pnr, passenger, class\nFROM bookings\nWHERE travel_date = '2024-10-31'\n"
                  "ORDER BY CASE class WHEN '1A' THEN 1 WHEN '2A' THEN 2 WHEN '3A' THEN 3 WHEN 'SL' THEN 4 ELSE 5 END,\n"
                  "         pnr;",
        "how": "A CASE in ORDER BY maps each class to a sort key, giving a business order that is not alphabetical. "
               "pnr is unique, so it makes the order fully defined.",
        "commonMistake": "Sorting by class directly, which only happens to look right because '1A' < '2A' < '3A' < "
                         "'SL' alphabetically and breaks for any other class such as 'CC'.",
        "similar": ["M20", "E9"],
        "ordered": True,
        "checks": [("h1", ""), ("h3", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) "
                                      "VALUES ('4219999991', 41011, 'Edge Chair', 30, 'CC', '2024-10-31', 'CNF'), "
                                      "('4219999992', 41011, 'Edge First', 40, '1A', '2024-10-31', 'CNF');")],
    },
    {
        "code": "M9",
        "title": "Costly products per category",
        "text": "For each category in products, return category, the number of products (products) and the number "
                "of products priced above 1500 (costly).",
        "dataset": "shop",
        "tables": ["products"],
        "examples": [
            ("Kitchen: pressure cooker 1874, tawa 899", "Kitchen | 2 | 1",
             "Only the cooker is above 1500."),
            ("Apparel: kurta 1169, dupatta 999", "Apparel | 2 | 0",
             "No product above 1500, so costly is 0."),
            ("Electronics: earbuds 1999, power bank 1349", "Electronics | 2 | 1",
             "One of the two qualifies."),
        ],
        "hints": [
            "Two counts per group: all products and some products.",
            "A CASE with no ELSE returns NULL, which COUNT skips.",
            "COUNT(CASE WHEN price > 1500 THEN 1 END).",
        ],
        "answer": "SELECT category, COUNT(*) AS products,\n"
                  "       COUNT(CASE WHEN price > 1500 THEN 1 END) AS costly\n"
                  "FROM products\nGROUP BY category;",
        "how": "COUNT(*) counts every product in the category. The CASE gives 1 for costly products and NULL for the "
               "rest, so COUNT of it counts only the costly ones; a WHERE would remove the cheap rows from both.",
        "commonMistake": "The ELSE trap: COUNT(CASE WHEN price > 1500 THEN 1 ELSE 0 END) counts the zeros too and "
                         "returns the same number as products.",
        "similar": ["M3", "M19"],
        "checks": [("h1", "INSERT INTO products (product_id, name, category, brand, price, mrp) VALUES "
                          "(901, 'Edge Mixer', 'Kitchen', 'Neer Kitchenware', 1500.0, 1800.0);"),
                   ("h2", "")],
    },
    {
        "code": "M10",
        "title": "Team list per department",
        "text": "For each department that has employees, return the department name (department) and team: the "
                "names of its employees joined with ', ', highest salary first, and by name when salaries tie.",
        "dataset": "hr",
        "tables": ["departments", "employees"],
        "examples": [
            ("Sales: Anurag Tiwari 3100000, Shwetha Kamath 2200000, Sangeetha Murugan 1400000, Amrendra Sinha 862500",
             "Sales | Anurag Tiwari, Shwetha Kamath, Sangeetha Murugan, Amrendra Sinha",
             "Names are listed by salary, highest first."),
            ("Engineering: Ketaki Jadhav and Jignesh Trivedi both earn 2200000",
             "... Jignesh Trivedi, Ketaki Jadhav ...",
             "On a tie the names go in alphabetical order."),
            ("Legal: no employees", "not returned",
             "Only departments with employees appear."),
        ],
        "hints": [
            "GROUP_CONCAT joins the values of a group into one string.",
            "In SQLite you can put an ORDER BY inside the aggregate call.",
            "GROUP_CONCAT(e.name, ', ' ORDER BY e.salary DESC, e.name).",
        ],
        "answer": "SELECT d.name AS department,\n"
                  "       GROUP_CONCAT(e.name, ', ' ORDER BY e.salary DESC, e.name) AS team\n"
                  "FROM departments d\nJOIN employees e ON e.dept_id = d.dept_id\nGROUP BY d.dept_id, d.name;",
        "how": "GROUP_CONCAT builds one string per department. The ORDER BY inside the call fixes the order of the "
               "names; without it the order is whatever the engine happens to read first.",
        "commonMistake": "Leaving out the ORDER BY inside GROUP_CONCAT, so the order of names is not guaranteed.",
        "similar": ["M11", "H5"],
        "mysql": "MySQL: GROUP_CONCAT(e.name ORDER BY e.salary DESC, e.name SEPARATOR ', ').",
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M11",
        "title": "Offer history per student",
        "text": "For each roll_no in offers, return roll_no and companies: the names of the companies it got offers "
                "from, joined with ', ' in order of offer_date (company name breaks ties). Repeat a company if it "
                "made more than one offer. Skip offers whose company is not in the companies table.",
        "dataset": "placements",
        "tables": ["offers", "companies"],
        "examples": [
            ("22ME002: Indrayani Consulting on 2024-12-13, Neelkanth Infra on 2024-11-21",
             "22ME002 | Neelkanth Infra, Indrayani Consulting",
             "The November offer comes first."),
            ("21EC001: four offers, three from Tarang Fintech",
             "21EC001 | Tarang Fintech, Chakra Semiconductors, Tarang Fintech, Tarang Fintech",
             "Every offer is listed, in date order."),
            ("22CS001: Neelkanth Infra 2024-12-16, Chakra Semiconductors 2025-03-01 (ctc NULL)",
             "22CS001 | Neelkanth Infra, Chakra Semiconductors",
             "A missing CTC does not matter; the offer still counts."),
        ],
        "hints": [
            "Join to get company names, then group by student.",
            "The order goes inside the aggregate.",
            "GROUP_CONCAT(c.name, ', ' ORDER BY o.offer_date, c.name).",
        ],
        "answer": "SELECT o.roll_no,\n"
                  "       GROUP_CONCAT(c.name, ', ' ORDER BY o.offer_date, c.name) AS companies\n"
                  "FROM offers o\nJOIN companies c ON c.company_id = o.company_id\nGROUP BY o.roll_no;",
        "how": "The inner join drops offers from unknown companies. GROUP_CONCAT with ORDER BY inside lists the "
               "companies in date order, with the name as tie-breaker.",
        "commonMistake": "Adding DISTINCT inside GROUP_CONCAT, which removes the repeated Tarang Fintech offers the "
                         "question asks to keep.",
        "similar": ["M10", "H10"],
        "mysql": "MySQL: GROUP_CONCAT(c.name ORDER BY o.offer_date, c.name SEPARATOR ', ').",
        "checks": [("h1", ""), ("h3", "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES "
                                      "('29XX001', 999, 10.0, '2024-09-01');")],
    },
    {
        "code": "M12",
        "title": "Matches played per team",
        "text": "A team plays in a match when it is team1 or team2. For every team in teams, return the team name and "
                "the number of matches it played (played), 0 for teams that never played.",
        "dataset": "cricket",
        "tables": ["teams", "matches"],
        "examples": [
            ("Hooghly Tigers (4): team2 in matches 1, 4, 5, 6 and team1 in match 2", "Hooghly Tigers | 5",
             "Both columns count, so stack them first."),
            ("Kaveri Tuskers (3): team2 in match 3, team1 in match 4", "Kaveri Tuskers | 2",
             "One appearance in each column."),
            ("Doaba Riders (5): never in a match", "Doaba Riders | 0",
             "The LEFT JOIN keeps it and COUNT of a NULL gives 0."),
        ],
        "hints": [
            "Turn the two team columns into one column of rows.",
            "UNION ALL stacks SELECT team1 and SELECT team2; UNION would drop repeats.",
            "WITH t AS (SELECT team1 AS team_id FROM matches UNION ALL SELECT team2 FROM matches), then teams LEFT "
            "JOIN t with COUNT(t.team_id).",
        ],
        "answer": "WITH t AS (\n  SELECT team1 AS team_id FROM matches\n  UNION ALL\n"
                  "  SELECT team2 FROM matches\n)\n"
                  "SELECT tm.name, COUNT(t.team_id) AS played\n"
                  "FROM teams tm\nLEFT JOIN t ON t.team_id = tm.team_id\nGROUP BY tm.team_id, tm.name;",
        "how": "This is an unpivot: two columns become rows with UNION ALL, one row per team per match. Counting the "
               "joined column (not *) gives 0 for teams with no match.",
        "commonMistake": "Using UNION instead of UNION ALL, which merges equal team ids and counts each team at "
                         "most once.",
        "similar": ["M17", "H9"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M13",
        "title": "Credit score bands",
        "text": "Group customers by credit band: 'no score' when credit_score is NULL, 'excellent' for 800 or more, "
                "'good' for 700 or more, otherwise 'fair'. Return band and the number of customers (customers).",
        "dataset": "banking",
        "tables": ["customers"],
        "examples": [
            ("customer 1: 819", "counts in excellent",
             "819 is at least 800."),
            ("customers 2, 3, 4, 6: 750, 700, 750, 750", "good | 4",
             "700 is exactly the lower limit and counts as good."),
            ("customer 5: NULL", "no score | 1",
             "NULL is checked first."),
        ],
        "hints": [
            "Build the band with CASE, then group by it.",
            "You can GROUP BY the alias in SQLite, or repeat the CASE.",
            "CASE WHEN credit_score IS NULL THEN 'no score' WHEN credit_score >= 800 THEN 'excellent' WHEN "
            "credit_score >= 700 THEN 'good' ELSE 'fair' END, then GROUP BY band.",
        ],
        "answer": "SELECT CASE WHEN credit_score IS NULL THEN 'no score'\n"
                  "            WHEN credit_score >= 800 THEN 'excellent'\n"
                  "            WHEN credit_score >= 700 THEN 'good'\n"
                  "            ELSE 'fair' END AS band,\n"
                  "       COUNT(*) AS customers\n"
                  "FROM customers\nGROUP BY band;",
        "how": "The CASE gives each customer a band; grouping by it counts each band. NULL goes first because "
               "otherwise it falls through to ELSE and is counted as 'fair'.",
        "commonMistake": "Leaving out the NULL test, so customers with no score are counted as 'fair'.",
        "similar": ["E8", "M18"],
        "mysql": "MySQL also allows GROUP BY the alias.",
        "checks": [("h1", "INSERT INTO customers (customer_id, name, city, pan_last4, credit_score, joined_on) VALUES "
                          "(901, 'Edge Score', 'Pune', '1111', 800, '2024-01-01');"),
                   ("h2", "")],
    },
    {
        "code": "M14",
        "title": "Greeting line",
        "text": "Return user_id and greeting for every user, where greeting is 'Hi ' followed by the first name of "
                "the trimmed name, then the plan in upper case inside brackets, like 'Hi Jignesh (BASIC)'. When plan "
                "is NULL, show 'NO PLAN' inside the brackets.",
        "dataset": "streaming",
        "tables": ["users"],
        "examples": [
            ("user 1: Jignesh Mehta, basic", "1 | Hi Jignesh (BASIC)",
             "First name from the text before the space; plan in capitals."),
            ("user 3: Bhaskar Baruah, premium", "3 | Hi Bhaskar (PREMIUM)",
             "Same pattern."),
            ("a user with plan NULL", "Hi Name (NO PLAN)",
             "Without COALESCE the whole greeting would be NULL."),
        ],
        "hints": [
            "Two jobs: cut out the first name, then join the pieces.",
            "SUBSTR(TRIM(name), 1, INSTR(TRIM(name), ' ') - 1) is the first name.",
            "'Hi ' || first_name || ' (' || COALESCE(UPPER(plan), 'NO PLAN') || ')'.",
        ],
        "answer": "SELECT user_id,\n"
                  "       'Hi ' || SUBSTR(TRIM(name), 1, INSTR(TRIM(name), ' ') - 1)\n"
                  "       || ' (' || COALESCE(UPPER(plan), 'NO PLAN') || ')' AS greeting\n"
                  "FROM users;",
        "how": "INSTR finds the space so SUBSTR can cut the first name. The pieces are joined with ||, and COALESCE "
               "guards the one piece that may be NULL.",
        "commonMistake": "Forgetting COALESCE, so a user without a plan gets a NULL greeting.",
        "similar": ["E5", "E7"],
        "mysql": "MySQL: CONCAT('Hi ', SUBSTRING_INDEX(TRIM(name), ' ', 1), ' (', COALESCE(UPPER(plan), 'NO PLAN'), "
                 "')').",
        "checks": [("h1", "UPDATE users SET plan = NULL WHERE user_id = 2;"), ("h3", "")],
    },
    {
        "code": "M15",
        "title": "Initials",
        "text": "Return user_id and initials for every user: the first letter of the first name and the first letter "
                "of the surname, both in capitals, from the trimmed name (for example 'SS' for Subrat Sahoo).",
        "dataset": "upi",
        "tables": ["users"],
        "examples": [
            ("user 1: 'Subrat Sahoo'", "1 | SS",
             "S from Subrat, S from Sahoo."),
            ("user 6: 'Royston Rodrigues'", "6 | RR",
             "The surname starts right after the space."),
            ("a name stored as 'shruti rastogi ' in small letters", "SR",
             "TRIM, then UPPER fixes the case."),
        ],
        "hints": [
            "The first initial is the first character; the second is right after the space.",
            "SUBSTR(text, INSTR(text, ' ') + 1, 1) is the letter after the space.",
            "UPPER(SUBSTR(TRIM(name), 1, 1) || SUBSTR(TRIM(name), INSTR(TRIM(name), ' ') + 1, 1)).",
        ],
        "answer": "SELECT user_id,\n"
                  "       UPPER(SUBSTR(TRIM(name), 1, 1) ||\n"
                  "             SUBSTR(TRIM(name), INSTR(TRIM(name), ' ') + 1, 1)) AS initials\n"
                  "FROM users;",
        "how": "The first letter is SUBSTR(name, 1, 1). The space position plus one is where the surname starts, and "
               "a length of 1 takes just its first letter. UPPER fixes names typed in small letters.",
        "commonMistake": "Not trimming, so a name with a leading space gives a blank first initial and the letter "
                         "after the leading space as the second.",
        "similar": ["E4", "E5"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M16",
        "title": "Lesson dates side by side",
        "text": "For each learner in lessons_done, return learner_id and the first date they finished lesson 1 "
                "(lesson_1), lesson 2 (lesson_2) and lesson 3 (lesson_3). A lesson not done shows NULL.",
        "dataset": "elearning",
        "tables": ["lessons_done"],
        "examples": [
            ("learner 1: lessons 1-4 on 2024-04-05, 04-06, 05-07, 06-07", "1 | 2024-04-05 | 2024-04-06 | 2024-05-07",
             "Lesson 4 is not asked for."),
            ("learner 5: lesson 1 on 2024-04-30, lesson 2 on 2024-05-31", "5 | 2024-04-30 | 2024-05-31 | NULL",
             "Lesson 3 was never done, so it stays NULL."),
            ("learner 4: lessons 1 and 2", "4 | 2024-05-20 | 2024-06-20 | NULL",
             "One row per learner, one column per lesson."),
        ],
        "hints": [
            "Rows of lessons become columns: a pivot.",
            "A CASE returning done_on for one lesson and NULL otherwise can be aggregated.",
            "MIN(CASE WHEN lesson_id = 1 THEN done_on END) AS lesson_1, and so on, GROUP BY learner_id.",
        ],
        "answer": "SELECT learner_id,\n"
                  "       MIN(CASE WHEN lesson_id = 1 THEN done_on END) AS lesson_1,\n"
                  "       MIN(CASE WHEN lesson_id = 2 THEN done_on END) AS lesson_2,\n"
                  "       MIN(CASE WHEN lesson_id = 3 THEN done_on END) AS lesson_3\n"
                  "FROM lessons_done\nGROUP BY learner_id;",
        "how": "Pivoting text or dates uses MIN or MAX around a CASE: only the matching lesson gives a value, the "
               "rest are NULL and ignored. MIN picks the first date if a lesson was repeated.",
        "commonMistake": "Using MAX, which picks the latest date when a lesson was finished twice; the question "
                         "asks for the first.",
        "similar": ["M3", "H8"],
        "checks": [("h1", ""), ("h3", "INSERT INTO lessons_done (learner_id, lesson_id, done_on) VALUES "
                                      "(1, 1, '2024-08-01');")],
    },
    {
        "code": "M17",
        "title": "Total spend per patient",
        "text": "A patient spends money through admission bills (bill_amount in admissions) and pharmacy bills "
                "(amount in pharmacy_bills). For each patient_id appearing in either table, return patient_id and "
                "total_spend, the sum of all their bills (missing amounts count as 0).",
        "dataset": "hospital",
        "tables": ["admissions", "pharmacy_bills"],
        "examples": [
            ("patient 6: admission 67000, pharmacy 420, 1200, 420", "6 | 69040.0",
             "Both 420 bills are kept; UNION would drop one of them."),
            ("patient 2: admissions 25000 and NULL, pharmacy 2010, 250, 2870", "2 | 30130.0",
             "The NULL bill is ignored by SUM."),
            ("patient 5: only pharmacy 5360", "5 | 5360.0",
             "A patient in one table still appears."),
        ],
        "hints": [
            "Stack the two kinds of bills into one list first.",
            "UNION ALL keeps equal rows; UNION removes them.",
            "WITH spend AS (SELECT patient_id, bill_amount AS amount FROM admissions UNION ALL SELECT patient_id, "
            "amount FROM pharmacy_bills), then SUM per patient with COALESCE.",
        ],
        "answer": "WITH spend AS (\n  SELECT patient_id, bill_amount AS amount FROM admissions\n  UNION ALL\n"
                  "  SELECT patient_id, amount FROM pharmacy_bills\n)\n"
                  "SELECT patient_id, COALESCE(SUM(amount), 0) AS total_spend\n"
                  "FROM spend\nGROUP BY patient_id;",
        "how": "UNION ALL puts both bill types into one column without removing repeats, then a normal GROUP BY adds "
               "them. COALESCE covers a patient whose only bill has no amount yet.",
        "commonMistake": "Using UNION, which drops one of two equal bills (patient 6 has two pharmacy bills of 420).",
        "similar": ["M12", "H9"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M18",
        "title": "Big and small bills",
        "text": "For each bill_no in sales, return bill_no, total (sum of qty times the product price) and size: "
                "'big' when the total is 1000 or more, otherwise 'small'.",
        "dataset": "kirana",
        "tables": ["sales", "products"],
        "examples": [
            ("bill 1003: 1 curd (50) and 6 basmati rice (650)", "1003 | 3950.0 | big",
             "50 + 3900 = 3950, at least 1000."),
            ("bill 1004: chips 20, Sona Masoori 420, 2 mustard oil 180", "1004 | 800.0 | small",
             "20 + 420 + 360 = 800, below 1000."),
            ("bill 1001: 1 chips, 3 milk, 3 curd", "1001 | 254.0 | small",
             "20 + 84 + 150 = 254."),
        ],
        "hints": [
            "First compute each bill's total with a join and SUM.",
            "A CASE can test an aggregate directly.",
            "CASE WHEN SUM(s.qty * p.price) >= 1000 THEN 'big' ELSE 'small' END, GROUP BY s.bill_no.",
        ],
        "answer": "SELECT s.bill_no, SUM(s.qty * p.price) AS total,\n"
                  "       CASE WHEN SUM(s.qty * p.price) >= 1000 THEN 'big' ELSE 'small' END AS size\n"
                  "FROM sales s\nJOIN products p ON p.product_id = s.product_id\nGROUP BY s.bill_no;",
        "how": "The SUM gives each bill's total. A CASE around the same aggregate labels the group; it is evaluated "
               "after grouping, like a HAVING condition.",
        "commonMistake": "Putting the CASE on the line amount (qty * price) instead of the bill total, which labels "
                         "lines, not bills.",
        "similar": ["E18", "M13"],
        "checks": [("h1", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                          "(9901, 950, 10, '2025-03-06', 'cash'); "
                          "INSERT INTO products (product_id, name, category, price) VALUES "
                          "(950, 'Edge Tin 1kg', 'Oil', 100.0);"),
                   ("h2", "")],
    },
    {
        "code": "M19",
        "title": "Rating spread per title",
        "text": "For every title, return the title name, the number of ratings with 4 or 5 stars (good), with 3 "
                "stars (okay) and with 1 or 2 stars (poor). Titles with no ratings show 0s.",
        "dataset": "streaming",
        "tables": ["titles", "ratings"],
        "examples": [
            ("Paanchvi Manzil Ka Chaukidar: stars 3, 3, 4", "Paanchvi Manzil Ka Chaukidar | 1 | 2 | 0",
             "One good rating and two okay ones."),
            ("Kolkata Kachori Club: one rating of 1 star", "Kolkata Kachori Club | 0 | 0 | 1",
             "1 star is poor."),
            ("Puneri Paati Detective: no ratings", "Puneri Paati Detective | 0 | 0 | 0",
             "LEFT JOIN keeps it; COUNT of NULLs is 0."),
        ],
        "hints": [
            "Every title must appear, rated or not.",
            "Three COUNT(CASE ...) columns, one per bucket.",
            "titles LEFT JOIN ratings, COUNT(CASE WHEN r.stars >= 4 THEN 1 END) AS good, ...",
        ],
        "answer": "SELECT t.name,\n"
                  "       COUNT(CASE WHEN r.stars >= 4 THEN 1 END) AS good,\n"
                  "       COUNT(CASE WHEN r.stars = 3 THEN 1 END) AS okay,\n"
                  "       COUNT(CASE WHEN r.stars <= 2 THEN 1 END) AS poor\n"
                  "FROM titles t\nLEFT JOIN ratings r ON r.title_id = t.title_id\nGROUP BY t.title_id, t.name;",
        "how": "Each bucket is a CASE that is 1 for matching stars and NULL otherwise; COUNT counts the 1s. The LEFT "
               "JOIN keeps unrated titles, whose single NULL row counts as 0 everywhere.",
        "commonMistake": "Joining with an inner JOIN, which drops titles that have no ratings yet.",
        "similar": ["M5", "M9"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M20",
        "title": "Loans by urgency",
        "text": "Return loan_id, status and amount for every loan, ordered with defaulted loans first, then active, "
                "then closed, then any other status; within the same status, larger amount first, then loan_id.",
        "dataset": "banking",
        "tables": ["loans"],
        "examples": [
            ("loan 2: defaulted, 510000", "first row: 2 | defaulted | 510000.0",
             "Defaulted loans come before everything else."),
            ("active loans 1 (2500000), 4 (2150000), 5 (580000), 6 (120000)", "next, in that order",
             "Within active, larger amounts first."),
            ("loan 3: closed, 520000", "last row",
             "Closed comes after active, whatever the amount."),
        ],
        "hints": [
            "The status order is neither alphabetical nor reverse alphabetical.",
            "Map each status to a number inside ORDER BY.",
            "ORDER BY CASE status WHEN 'defaulted' THEN 1 WHEN 'active' THEN 2 WHEN 'closed' THEN 3 ELSE 4 END, "
            "amount DESC, loan_id.",
        ],
        "answer": "SELECT loan_id, status, amount\nFROM loans\n"
                  "ORDER BY CASE status WHEN 'defaulted' THEN 1 WHEN 'active' THEN 2 WHEN 'closed' THEN 3 ELSE 4 END,\n"
                  "         amount DESC, loan_id;",
        "how": "The CASE turns the status into a rank used only for sorting. Amount DESC and then loan_id make the "
               "order unique.",
        "commonMistake": "Writing ORDER BY status, which sorts 'active' before 'closed' before 'defaulted', the "
                         "opposite of what is wanted.",
        "similar": ["M8", "H8"],
        "ordered": True,
        "checks": [("h2", ""), ("h3", "")],
    },
    # ------------------------------------------------------------------ Hard
    {
        "code": "H1",
        "title": "Send size pivot",
        "text": "For every user, return user_id, the trimmed name (name), and the number of successful payments they "
                "sent of under 1000 (small), 1000 to 9999.99 (medium) and 10000 or more (large), plus the number of "
                "failed payments they sent (failed). Users who sent nothing show 0s.",
        "dataset": "upi",
        "tables": ["users", "transactions"],
        "examples": [
            ("user 5 sent 14761, 14937, 250 (failed), 3996, 10089", "5 | Harsha Reddy | 0 | 1 | 3 | 1",
             "3996 is medium; 14761, 14937 and 10089 are large; 250 failed."),
            ("user 2 sent 1326 (failed), 2728 (failed), 2000", "2 | Chaitra Shetty | 0 | 1 | 0 | 2",
             "Failed payments only count in failed, whatever the amount."),
            ("user 6 sent nothing", "6 | Royston Rodrigues | 0 | 0 | 0 | 0",
             "The LEFT JOIN keeps the user."),
        ],
        "hints": [
            "Join users to the transactions they sent (sender_id) and keep users with none.",
            "Each column is a COUNT(CASE ...) with both the status and an amount range.",
            "COUNT(CASE WHEN t.status = 'success' AND t.amount >= 1000 AND t.amount < 10000 THEN 1 END) AS medium.",
        ],
        "answer": "SELECT u.user_id, TRIM(u.name) AS name,\n"
                  "       COUNT(CASE WHEN t.status = 'success' AND t.amount < 1000 THEN 1 END) AS small,\n"
                  "       COUNT(CASE WHEN t.status = 'success' AND t.amount >= 1000 AND t.amount < 10000 THEN 1 END) "
                  "AS medium,\n"
                  "       COUNT(CASE WHEN t.status = 'success' AND t.amount >= 10000 THEN 1 END) AS large,\n"
                  "       COUNT(CASE WHEN t.status = 'failed' THEN 1 END) AS failed\n"
                  "FROM users u\nLEFT JOIN transactions t ON t.sender_id = u.user_id\n"
                  "GROUP BY u.user_id, u.name;",
        "how": "The LEFT JOIN on sender_id gives each user their sent payments (or one NULL row). Each pivot column "
               "combines the status with an amount band, and COUNT skips the NULLs that CASE returns for other rows.",
        "commonMistake": "Forgetting the status test in the amount columns, so a failed 2728 also counts as a medium "
                         "payment.",
        "similar": ["M3", "M9", "H7"],
        "checks": [("h1", "INSERT INTO transactions (txn_id, sender_id, receiver_id, amount, txn_time, status) VALUES "
                          "(9901, 1, 2, 1000.0, '2025-05-01 10:00:00', 'success'), "
                          "(9902, 1, 2, 10000.0, '2025-05-02 10:00:00', 'success');"),
                   ("h2", ""), ("h3", "")],
    },
    {
        "code": "H2",
        "title": "Quarterly orders per city",
        "text": "Using orders placed in 2024 and the customer's city, return city and the number of orders in each "
                "quarter (q1 for Jan-Mar, q2 Apr-Jun, q3 Jul-Sep, q4 Oct-Dec). Clean the city first: trim it and "
                "write it with a capital first letter and the rest small (for example 'Chennai'); a NULL city "
                "becomes 'Unknown'. Skip orders whose customer is not in customers.",
        "dataset": "shop",
        "tables": ["customers", "orders"],
        "examples": [
            ("Delhi (customer 1): orders on 2024-02-03, 2024-05-04, 2024-11-25", "Delhi | 1 | 1 | 0 | 1",
             "One order each in Q1, Q2 and Q4."),
            ("Ahmedabad (customer 4): 2024-04-21, 2024-10-02, 2024-10-12", "Ahmedabad | 0 | 1 | 0 | 2",
             "Two October orders land in Q4."),
            ("Bengaluru (customer 2): 2024-08-08, plus two orders in 2025", "Bengaluru | 0 | 0 | 1 | 0",
             "Only 2024 orders count."),
        ],
        "hints": [
            "Clean the city: UPPER of the first letter joined to LOWER of the rest.",
            "strftime('%m', order_date) gives the month as '01' to '12'.",
            "COUNT(CASE WHEN strftime('%m', o.order_date) BETWEEN '01' AND '03' THEN 1 END) AS q1, with WHERE "
            "strftime('%Y', o.order_date) = '2024', grouped by the cleaned city.",
        ],
        "answer": "WITH c AS (\n"
                  "  SELECT customer_id,\n"
                  "         COALESCE(UPPER(SUBSTR(TRIM(city), 1, 1)) || LOWER(SUBSTR(TRIM(city), 2)), 'Unknown') AS city\n"
                  "  FROM customers\n)\n"
                  "SELECT c.city,\n"
                  "       COUNT(CASE WHEN strftime('%m', o.order_date) BETWEEN '01' AND '03' THEN 1 END) AS q1,\n"
                  "       COUNT(CASE WHEN strftime('%m', o.order_date) BETWEEN '04' AND '06' THEN 1 END) AS q2,\n"
                  "       COUNT(CASE WHEN strftime('%m', o.order_date) BETWEEN '07' AND '09' THEN 1 END) AS q3,\n"
                  "       COUNT(CASE WHEN strftime('%m', o.order_date) BETWEEN '10' AND '12' THEN 1 END) AS q4\n"
                  "FROM orders o\nJOIN c ON c.customer_id = o.customer_id\n"
                  "WHERE strftime('%Y', o.order_date) = '2024'\nGROUP BY c.city;",
        "how": "The CTE cleans each city once (trim, then capitalise the first letter and lower the rest), so "
               "'  Chennai ' and 'chennai' fall in one group. The quarter columns are a pivot over the month.",
        "commonMistake": "Grouping by the raw city, so 'Chennai' and '  Chennai ' come out as two rows with split "
                         "counts.",
        "similar": ["M7", "M2"],
        "mysql": "MySQL: CONCAT(UPPER(LEFT(TRIM(city), 1)), LOWER(SUBSTRING(TRIM(city), 2))) and QUARTER(order_date).",
        "checks": [("h1", "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
                          "(9901, 999, '2024-06-15', 'UPI', NULL);"),
                   ("h3", "")],
    },
    {
        "code": "H3",
        "title": "Unique logins",
        "text": "Each employee's login is their first name (from the trimmed name) in lower case. When two or more "
                "employees share that first name, each of them gets the first name followed by their emp_id "
                "instead (for example 'jignesh102'). Return emp_id and login for every employee.",
        "dataset": "hr",
        "tables": ["employees"],
        "examples": [
            ("emp 102 Jignesh Desai and emp 106 Jignesh Trivedi", "102 | jignesh102 and 106 | jignesh106",
             "The first name is shared, so both get their id added."),
            ("emp 101: Soumik Banerjee", "101 | soumik",
             "No one else is called Soumik."),
            ("emp 107: Kalpesh Desai", "107 | kalpesh",
             "Sharing a surname with emp 102 does not matter; only first names are compared."),
        ],
        "hints": [
            "First compute the plain login for everyone.",
            "You need to know how many employees share it, while keeping every row: a window count.",
            "COUNT(*) OVER (PARTITION BY login), then CASE WHEN that count > 1 THEN login || emp_id ELSE login END.",
        ],
        "answer": "WITH l AS (\n"
                  "  SELECT emp_id, LOWER(SUBSTR(TRIM(name), 1, INSTR(TRIM(name), ' ') - 1)) AS login\n"
                  "  FROM employees\n), c AS (\n"
                  "  SELECT emp_id, login, COUNT(*) OVER (PARTITION BY login) AS n\n  FROM l\n)\n"
                  "SELECT emp_id, CASE WHEN n > 1 THEN login || emp_id ELSE login END AS login\nFROM c;",
        "how": "The first CTE cuts out the lower-case first name. A window COUNT tells each row how many share it "
               "without collapsing rows, and the CASE appends emp_id only where needed.",
        "commonMistake": "Using GROUP BY login, which gives one row per first name and loses the employees.",
        "similar": ["E20", "E5"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H4",
        "title": "Delivery rate per customer",
        "text": "For every customer, return customer_id, name, total orders (orders), delivered orders (delivered), "
                "cancelled orders (cancelled) and delivered_pct, the share of their orders that were delivered as a "
                "percentage rounded to 2 decimals. Customers with no orders show 0, 0, 0 and NULL.",
        "dataset": "food",
        "tables": ["customers", "orders"],
        "examples": [
            ("customer 1: orders 3, 4 (pending), 7 (cancelled), 9, 10 (delivered)",
             "1 | Navdeep Gill | 5 | 2 | 1 | 40.0",
             "2 out of 5 delivered is 40%."),
            ("customer 3: orders 5, 8 delivered, 12 cancelled", "3 | Chaitra Rai | 3 | 2 | 1 | 66.67",
             "2 / 3 = 66.666..., rounded to 66.67."),
            ("customer 5: no orders", "5 | Sangeetha Selvam | 0 | 0 | 0 | NULL",
             "NULLIF avoids dividing by zero and gives NULL."),
        ],
        "hints": [
            "Start from customers and LEFT JOIN orders.",
            "Count orders with COUNT(o.order_id), not COUNT(*), so a customer without orders gets 0.",
            "ROUND(100.0 * SUM(CASE WHEN o.status = 'delivered' THEN 1 ELSE 0 END) / NULLIF(COUNT(o.order_id), 0), 2).",
        ],
        "answer": "SELECT c.customer_id, c.name,\n"
                  "       COUNT(o.order_id) AS orders,\n"
                  "       SUM(CASE WHEN o.status = 'delivered' THEN 1 ELSE 0 END) AS delivered,\n"
                  "       SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled,\n"
                  "       ROUND(100.0 * SUM(CASE WHEN o.status = 'delivered' THEN 1 ELSE 0 END)\n"
                  "             / NULLIF(COUNT(o.order_id), 0), 2) AS delivered_pct\n"
                  "FROM customers c\nLEFT JOIN orders o ON o.customer_id = c.customer_id\n"
                  "GROUP BY c.customer_id, c.name;",
        "how": "The LEFT JOIN keeps customers with no orders as one NULL row. COUNT(o.order_id) gives 0 for them, the "
               "CASE sums give 0, and NULLIF turns the zero divisor into NULL so the percentage is NULL. 100.0 forces "
               "decimal division.",
        "commonMistake": "Writing 100 * delivered / orders with integers, which uses integer division and gives 0 "
                         "or 100 instead of 66.67.",
        "similar": ["E16", "M4", "H8"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H5",
        "title": "Shared surnames",
        "text": "Using the trimmed passenger name in bookings (every name is a first name and a surname), find "
                "surnames that appear in 2 or more bookings. Return surname, the number of bookings (bookings) and "
                "first_names: the first names of those bookings joined with ', ' in alphabetical order.",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("Pallabi Gogoi and Barnali Gogoi", "Gogoi | 2 | Barnali, Pallabi",
             "Two bookings share the surname; first names are sorted."),
            ("Shruti Tiwari and Shalini Tiwari", "Tiwari | 2 | Shalini, Shruti",
             "Alphabetical: Shalini before Shruti."),
            ("Kundan Sinha, one booking", "not returned",
             "A surname seen only once is not listed."),
        ],
        "hints": [
            "Split each trimmed name at the space into first name and surname.",
            "Group by surname and keep groups with at least two rows.",
            "GROUP BY surname HAVING COUNT(*) >= 2, with GROUP_CONCAT(first_name, ', ' ORDER BY first_name).",
        ],
        "answer": "WITH p AS (\n"
                  "  SELECT SUBSTR(TRIM(passenger), 1, INSTR(TRIM(passenger), ' ') - 1) AS first_name,\n"
                  "         SUBSTR(TRIM(passenger), INSTR(TRIM(passenger), ' ') + 1) AS surname\n"
                  "  FROM bookings\n)\n"
                  "SELECT surname, COUNT(*) AS bookings,\n"
                  "       GROUP_CONCAT(first_name, ', ' ORDER BY first_name) AS first_names\n"
                  "FROM p\nGROUP BY surname\nHAVING COUNT(*) >= 2;",
        "how": "The CTE splits each name once. Grouping by surname with HAVING keeps shared surnames, and the ordered "
               "GROUP_CONCAT lists the first names alphabetically.",
        "commonMistake": "Splitting the untrimmed name, so 'Jonali Bora ' gives the surname 'Bora ' and does not "
                         "group with 'Bora'.",
        "similar": ["M10", "E5"],
        "mysql": "MySQL: SUBSTRING_INDEX(TRIM(passenger), ' ', -1) for the surname, GROUP_CONCAT(first_name ORDER BY "
                 "first_name SEPARATOR ', ').",
        "checks": [("h1", ""), ("h3", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) "
                                      "VALUES ('4219999991', 41011, 'Aarav Sinha ', 30, 'SL', '2024-11-01', 'CNF');")],
    },
    {
        "code": "H6",
        "title": "Team runs by season",
        "text": "For every team, return the team name, the runs scored by its players in matches played in 2024 "
                "(runs_2024) and in 2025 (runs_2025). A team with no runs in a year shows 0. Ignore batting rows "
                "whose match is not in matches.",
        "dataset": "cricket",
        "tables": ["teams", "players", "batting", "matches"],
        "examples": [
            ("Hooghly Tigers: Amrendra Jha 50, 36 (2024) and 5 (2025); Janhavi Kulkarni 20, 13 (2025)",
             "Hooghly Tigers | 86 | 38", "2024: 50 + 36; 2025: 20 + 13 + 5."),
            ("Thar Falcons: 42 and 12 in 2024; 4 and 14 in 2025", "Thar Falcons | 54 | 18",
             "Runs are split by the year of the match date."),
            ("Doaba Riders: no players", "Doaba Riders | 0 | 0",
             "Keep the team with LEFT JOINs and turn NULL sums into 0."),
        ],
        "hints": [
            "teams -> players -> batting -> matches, keeping teams with nothing.",
            "The year comes from match_date; pivot it into two columns.",
            "COALESCE(SUM(CASE WHEN strftime('%Y', m.match_date) = '2024' THEN b.runs END), 0), with LEFT JOINs "
            "from teams.",
        ],
        "answer": "SELECT t.name,\n"
                  "       COALESCE(SUM(CASE WHEN strftime('%Y', m.match_date) = '2024' THEN b.runs END), 0) AS runs_2024,\n"
                  "       COALESCE(SUM(CASE WHEN strftime('%Y', m.match_date) = '2025' THEN b.runs END), 0) AS runs_2025\n"
                  "FROM teams t\nLEFT JOIN players p ON p.team_id = t.team_id\n"
                  "LEFT JOIN batting b ON b.player_id = p.player_id\n"
                  "LEFT JOIN matches m ON m.match_id = b.match_id\n"
                  "GROUP BY t.team_id, t.name;",
        "how": "LEFT JOINs from teams keep teams without players or runs. A batting row whose match is missing gets a "
               "NULL date, so neither CASE counts it. COALESCE turns empty sums into 0.",
        "commonMistake": "Using inner joins, which drops teams that have no batting rows instead of showing 0 | 0.",
        "similar": ["M7", "M12"],
        "mysql": "MySQL: YEAR(m.match_date) = 2024.",
        "checks": [("h1", "INSERT INTO teams (team_id, name, home_city) VALUES (901, 'Edge Benchwarmers', 'Pune'); "
                          "INSERT INTO players (player_id, name, team_id, role) VALUES (901, 'Edge Spare', 901, 'batter');"),
                   ("h2", ""), ("h3", "")],
    },
    {
        "code": "H7",
        "title": "CTC bands per college",
        "text": "For every college with at least one offer, return the college name and how many of its students' "
                "offers have an undisclosed CTC (undisclosed, ctc_lpa NULL), under 5 LPA (low), 5 up to but not "
                "including 15 LPA (mid), and 15 LPA or more (high).",
        "dataset": "placements",
        "tables": ["colleges", "students", "offers"],
        "examples": [
            ("Brahmaputra Delta Institute of Technology: 27.2, NULL (22CS001), 15.1 (22ME001)",
             "Brahmaputra Delta Institute of Technology | 1 | 0 | 0 | 2",
             "27.2 and 15.1 are high; the NULL offer is undisclosed."),
            ("Ganga Valley Engineering College: 12.0, 12.2, 12.0, 3.7 (21EC001), 12.0, 4.6 (22ME002)",
             "Ganga Valley Engineering College | 0 | 2 | 4 | 0",
             "3.7 and 4.6 are low; the four 12s are mid."),
            ("Coromandel Coast Tech University: no students with offers", "not returned",
             "Only colleges with offers appear."),
        ],
        "hints": [
            "offers -> students -> colleges with inner joins.",
            "One COUNT(CASE ...) per band, including one for NULL.",
            "COUNT(CASE WHEN o.ctc_lpa >= 5 AND o.ctc_lpa < 15 THEN 1 END) AS mid.",
        ],
        "answer": "SELECT col.name,\n"
                  "       COUNT(CASE WHEN o.ctc_lpa IS NULL THEN 1 END) AS undisclosed,\n"
                  "       COUNT(CASE WHEN o.ctc_lpa < 5 THEN 1 END) AS low,\n"
                  "       COUNT(CASE WHEN o.ctc_lpa >= 5 AND o.ctc_lpa < 15 THEN 1 END) AS mid,\n"
                  "       COUNT(CASE WHEN o.ctc_lpa >= 15 THEN 1 END) AS high\n"
                  "FROM colleges col\nJOIN students s ON s.college_id = col.college_id\n"
                  "JOIN offers o ON o.roll_no = s.roll_no\nGROUP BY col.college_id, col.name;",
        "how": "Two joins attach each offer to a college. The four CASE buckets cover every offer exactly once: NULL "
               "is tested on its own because NULL fails every comparison.",
        "commonMistake": "Leaving out the undisclosed column and assuming low + mid + high equals all offers; NULL "
                         "CTC offers fall into none of them.",
        "similar": ["H1", "M9"],
        "equivalent": {"L7 join: JOIN -> LEFT JOIN": "colleges LEFT JOIN students is followed by an inner JOIN to "
                       "offers on s.roll_no, which drops every row the LEFT JOIN added (their roll_no is NULL), so "
                       "the result is the same on all data."},
        "checks": [("h1", "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES "
                          "((SELECT MIN(roll_no) FROM students WHERE college_id IS NOT NULL), 1, 5.0, '2025-01-10'), "
                          "((SELECT MIN(roll_no) FROM students WHERE college_id IS NOT NULL), 2, 15.0, '2025-01-11');"),
                   ("h2", ""),
                   ("h3", "INSERT INTO colleges (college_id, name, city, tier) VALUES (950, 'Edge Hills College', 'Ooty', 3); "
                          "INSERT INTO students (roll_no, name, branch, cgpa, college_id) VALUES "
                          "('29ZZ001', 'Edge Student', 'ME', 7.0, 950);")],
    },
    {
        "code": "H8",
        "title": "EMI health label",
        "text": "For each loan_id in emi_payments, return loan_id, on_time (EMIs paid on or before the due date), "
                "late (paid after the due date), unpaid (paid_date NULL) and health: 'risk' if any EMI is unpaid, "
                "else 'watch' if any EMI was late, else 'clean'.",
        "dataset": "banking",
        "tables": ["emi_payments"],
        "examples": [
            ("loan 1: paid 2023-12-06 (due 12-08), 2024-01-20 (due 01-08), 2024-02-08 (due 02-08)",
             "1 | 2 | 1 | 0 | watch", "Paying on the due date counts as on time; one late EMI makes it 'watch'."),
            ("loan 2: one paid on time, two not paid", "2 | 1 | 0 | 2 | risk",
             "Any unpaid EMI makes it 'risk', checked before 'watch'."),
            ("loan 4: paid 2024-02-09 (due 02-10) and 2024-03-10 (due 03-10)", "4 | 2 | 0 | 0 | clean",
             "No late or unpaid EMI."),
        ],
        "hints": [
            "First count the three kinds per loan, then label from those counts.",
            "A CTE with the counts keeps the label readable.",
            "SUM(CASE WHEN paid_date <= due_date THEN 1 ELSE 0 END) and so on, then CASE WHEN unpaid > 0 THEN 'risk' "
            "WHEN late > 0 THEN 'watch' ELSE 'clean' END.",
        ],
        "answer": "WITH c AS (\n"
                  "  SELECT loan_id,\n"
                  "         SUM(CASE WHEN paid_date <= due_date THEN 1 ELSE 0 END) AS on_time,\n"
                  "         SUM(CASE WHEN paid_date > due_date THEN 1 ELSE 0 END) AS late,\n"
                  "         SUM(CASE WHEN paid_date IS NULL THEN 1 ELSE 0 END) AS unpaid\n"
                  "  FROM emi_payments\n  GROUP BY loan_id\n)\n"
                  "SELECT loan_id, on_time, late, unpaid,\n"
                  "       CASE WHEN unpaid > 0 THEN 'risk' WHEN late > 0 THEN 'watch' ELSE 'clean' END AS health\n"
                  "FROM c;",
        "how": "ISO dates compare correctly as text, so paid_date <= due_date means on time. A NULL paid_date fails "
               "both comparisons and is counted only by the IS NULL bucket. The outer CASE checks the worst state "
               "first.",
        "commonMistake": "Checking late before unpaid in the label, so a loan with both late and unpaid EMIs is "
                         "called 'watch' instead of 'risk'.",
        "similar": ["H4", "M20", "M16"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H9",
        "title": "Activity summary per user",
        "text": "Treat watching (watch_history, watched_on), rating (ratings, rated_on) and subscribing "
                "(subscriptions, start_date) as activities. For every user in users, return user_id, name, the "
                "number of watches (watches), ratings (ratings) and subscriptions (subs), and the date of their "
                "first activity of any kind (first_activity, NULL if none).",
        "dataset": "streaming",
        "tables": ["users", "watch_history", "ratings", "subscriptions"],
        "examples": [
            ("user 1: watches on 2024-05-26 and 2025-04-24, 2 ratings, subscriptions from 2023-12-23",
             "1 | Jignesh Mehta | 2 | 2 | 2 | 2023-12-23", "The earliest date across all three tables is the "
             "first subscription."),
            ("user 4: 5 watches from 2024-03-04, rating on 2024-02-26, subscription 2023-11-09",
             "4 | Barnali Bora | 5 | 1 | 1 | 2023-11-09", "All activity is stacked before taking MIN."),
            ("user 6: only a subscription on 2024-04-16", "6 | Nagesh Shetty | 0 | 0 | 1 | 2024-04-16",
             "Kinds with no rows count 0."),
        ],
        "hints": [
            "Stack the three tables into one list of (user_id, kind, date) rows.",
            "UNION ALL them in a CTE, then LEFT JOIN users to it.",
            "COUNT(CASE WHEN a.kind = 'watch' THEN 1 END) for each kind and MIN(a.day) for the first activity.",
        ],
        "answer": "WITH a AS (\n"
                  "  SELECT user_id, 'watch' AS kind, watched_on AS day FROM watch_history\n  UNION ALL\n"
                  "  SELECT user_id, 'rating', rated_on FROM ratings\n  UNION ALL\n"
                  "  SELECT user_id, 'sub', start_date FROM subscriptions\n)\n"
                  "SELECT u.user_id, u.name,\n"
                  "       COUNT(CASE WHEN a.kind = 'watch' THEN 1 END) AS watches,\n"
                  "       COUNT(CASE WHEN a.kind = 'rating' THEN 1 END) AS ratings,\n"
                  "       COUNT(CASE WHEN a.kind = 'sub' THEN 1 END) AS subs,\n"
                  "       MIN(a.day) AS first_activity\n"
                  "FROM users u\nLEFT JOIN a ON a.user_id = u.user_id\nGROUP BY u.user_id, u.name;",
        "how": "Unpivoting three event tables into one with UNION ALL avoids the row blow-up of joining them side by "
               "side. A label column records the source, CASE-in-COUNT splits it back into columns, and MIN finds "
               "the earliest date.",
        "commonMistake": "Joining users to all three tables at once, which multiplies rows (2 watches x 2 ratings x "
                         "2 subs = 8) and inflates every count.",
        "similar": ["M17", "M12"],
        "checks": [("h1", "INSERT INTO users (user_id, name, city, plan, signup_date) VALUES "
                          "(901, 'Edge Idle', 'Pune', 'basic', '2025-01-01');"),
                   ("h2", ""), ("h3", "")],
    },
    {
        "code": "H10",
        "title": "Branch summary, cleaned",
        "text": "Branch names in students have stray spaces and mixed case. Group students by branch trimmed and in "
                "upper case (branch). Return branch, the number of students (students), the average cgpa rounded to "
                "2 decimals (avg_cgpa, ignoring NULLs) and rolls, the roll numbers joined with ',' in ascending "
                "order. Order by students descending, then branch.",
        "dataset": "placements",
        "tables": ["students"],
        "examples": [
            ("CE: 21CE001 8.25, 22CE001 NULL, 21CE002 8.47, 21CE003 7.23", "CE | 4 | 7.98 | 21CE001,21CE002,21CE003,22CE001",
             "(8.25 + 8.47 + 7.23) / 3 = 7.983, rounded 7.98; the NULL cgpa is skipped."),
            ("CSE, ECE and ME have 2 students each", "they follow CE in the order CSE, ECE, ME",
             "Ties on students are broken by branch name."),
            ("a branch stored as '  CSE ' or 'cse'", "counted under CSE",
             "UPPER(TRIM(branch)) merges the variants."),
        ],
        "hints": [
            "Group by the cleaned branch, not the raw one.",
            "AVG skips NULL; GROUP_CONCAT can sort inside the call.",
            "GROUP BY UPPER(TRIM(branch)) with GROUP_CONCAT(roll_no, ',' ORDER BY roll_no), ORDER BY students DESC, "
            "branch.",
        ],
        "answer": "SELECT UPPER(TRIM(branch)) AS branch,\n"
                  "       COUNT(*) AS students,\n"
                  "       ROUND(AVG(cgpa), 2) AS avg_cgpa,\n"
                  "       GROUP_CONCAT(roll_no, ',' ORDER BY roll_no) AS rolls\n"
                  "FROM students\nGROUP BY UPPER(TRIM(branch))\nORDER BY students DESC, branch;",
        "how": "Cleaning inside GROUP BY merges spellings of the same branch. AVG ignores NULL cgpa, GROUP_CONCAT "
               "with an inner ORDER BY lists the rolls in order, and the outer ORDER BY with the branch tie-breaker "
               "fixes the row order.",
        "commonMistake": "Grouping by the raw branch, so '  CSE ' and 'CSE' become separate rows with smaller counts.",
        "similar": ["E15", "M11", "M2"],
        "ordered": True,
        "mysql": "MySQL: GROUP_CONCAT(roll_no ORDER BY roll_no SEPARATOR ',').",
        "checks": [("h1", ""), ("h3", "")],
    },
]
