#!/usr/bin/env python3
"""Generator for the PHP / WordPress Developer learning path (roadmap + quiz). Run: python3 scripts/paths/php-wordpress-developer.py"""
import json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def sl(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40].strip('-')


def yt(name, handle, lang='English'):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=''):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


NM7 = [
    {"kind": "nm7", "title": "Nm7 Practice tests", "url": "/me/practice", "note": "Timed practice questions"},
    {"kind": "nm7", "title": "Nm7 Interview preparation", "url": "/me/feedback", "note": "Practise and get feedback on your answers"},
]


def step(n, title, time, core, adv, pro, avoid, edge, resources, milestone='', note=''):
    return {
        "n": n, "title": title, "time": time, "milestone": milestone, "note": note,
        "groups": [
            {"label": "Core", "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in core]},
            {"label": "Advanced", "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in adv]},
        ],
        "tips": {"pro": pro, "avoid": avoid, "edge": edge},
        "resources": resources, "id": f"s{n}",
    }


def projects_step(time, milestone, note, demo_label, projects, pro, avoid, edge, resources):
    return {
        "n": 9, "title": "Projects", "time": time, "milestone": milestone, "note": note, "demoLabel": demo_label,
        "projects": projects,
        "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
        "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": resources, "id": "s9",
    }


def interview_step(time, framework, rounds, pro, avoid, edge):
    return {
        "n": 10, "title": "Interview preparation on Nm7", "time": time, "milestone": "", "note": "", "framework": framework,
        "groups": [{"label": "Rounds", "topics": [{"id": f"s10-{sl(t)}", "title": t} for t in rounds]}],
        "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": NM7, "id": "s10",
    }


# Where the right answer sits, rotated per step so it is spread over all four slots.
SLOTS = [1, 3, 0, 2, 3, 1, 2, 0]


def Q(level, q, right, wrong, why, code='', **check):
    """right: the correct option; wrong: three wrong options. check: how the generator's checker verifies code
    (lang='js'|'php'|'sql'|'cpp' with optional setup, verify=python expression, or hand=True)."""
    return {"level": level, "q": q, "right": right, "wrong": wrong, "why": why, "code": code, "check": check}


def quiz_step(n, key, qs, tasks):
    out = []
    for i, x in enumerate(qs):
        slot = SLOTS[(i + 3 * n) % len(SLOTS)]
        opts = list(x["wrong"])
        opts.insert(slot, x["right"])
        out.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": x["code"], "options": opts,
                    "answer": slot, "why": x["why"], "_check": x["check"]})
    return {"key": key, "questions": out, "tasks": tasks}


def finish(road, quiz_steps):
    """Fills in the topic count, returns (road, quiz) with the checker-only fields removed from the quiz."""
    n = sum(len(g["topics"]) for s in road["steps"] for g in s["groups"])
    road["line"] = road["line"].replace("{N}", str(n))
    ids = [t["id"] for s in road["steps"] for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    quiz = {"passPct": 70, "steps": {}}
    for i, st in enumerate(quiz_steps):
        quiz["steps"][f"s{i + 1}"] = {"key": st["key"], "questions": [{k: v for k, v in q.items() if k != "_check"} for q in st["questions"]], "tasks": st["tasks"]}
    return road, quiz, n


def write(road_id, road, quiz):
    for kind, data in (("roadmaps", road), ("quizzes", quiz)):
        path = os.path.join(ROOT, "frontend", "src", "content", kind, road_id + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

ID = "php-wordpress-developer"


def build():
    S = []
    S.append(step(1, "HTML, CSS and JavaScript basics", "4 weeks",
        ["HTML page structure", "Semantic tags and forms", "CSS selectors and the box model", "Flexbox and Grid", "Responsive design and media queries",
         "JavaScript basics", "DOM and events"],
        ["Fetch API and JSON", "Accessibility basics", "Browser DevTools", "Git and GitHub basics"],
        ["Build small pages every day; copy a real site's layout to practise.", "Check every page on a phone screen in DevTools."],
        ["Using tables or fixed widths for page layout.", "Copying CSS frameworks without learning plain CSS."],
        ["A layout that works from 320px phones to wide screens", "A form that is easy to use with only a keyboard"],
        [web("MDN: Learn web development", "https://developer.mozilla.org/en-US/docs/Learn"),
         web("freeCodeCamp Responsive Web Design", "https://www.freecodecamp.org/learn/2022/responsive-web-design/"),
         yt("Kevin Powell", "KevinPowell"), yt("Traversy Media", "TraversyMedia"), yt("CodeWithHarry", "CodeWithHarry", "Hindi")],
        note="WordPress themes are HTML, CSS and a little PHP. Good front-end basics make every later step easier."))
    S.append(step(2, "PHP fundamentals", "4 weeks",
        ["Installing PHP with XAMPP or Laragon", "Variables and data types", "Strings and string functions", "Arrays (indexed and associative)",
         "Loops and conditions", "Functions", "Forms with $_GET and $_POST", "include and require"],
        ["Sessions and cookies", "Classes and objects", "Namespaces and Composer", "Errors and exceptions", "PHP 8 features (match, named arguments, nullsafe)"],
        ["Write a small PHP script every day and run it in the browser and the terminal.", "Turn on error reporting while you develop."],
        ["Learning from very old PHP 5 tutorials.", "Trusting form input without checking it."],
        ["A multi-step form that keeps values between pages with sessions", "Autoloading your own classes with Composer"],
        [web("PHP manual", "https://www.php.net/manual/en/"), web("PHP: The Right Way", "https://phptherightway.com"),
         yt("Program With Gio", "ProgramWithGio"), yt("Thapa Technical", "ThapaTechnical", "Hindi"), yt("CodeWithHarry", "CodeWithHarry", "Hindi")]))
    S.append(step(3, "MySQL and PHP with databases", "3 weeks",
        ["MySQL and phpMyAdmin", "Tables, keys and data types", "CRUD queries", "Joins", "Connecting with PDO", "Prepared statements",
         "A login system with password_hash"],
        ["GROUP BY reports", "Indexes", "Transactions", "Pagination with LIMIT and OFFSET", "Backups with mysqldump"],
        ["Use prepared statements for every query that has user input.", "Design tables on paper before you create them."],
        ["Storing passwords as plain text or md5.", "Showing raw database errors to visitors."],
        ["A paginated, searchable list of 10,000 rows", "Booking the last seat safely when two people click together"],
        [web("MySQL documentation", "https://dev.mysql.com/doc/"), web("PDO in the PHP manual", "https://www.php.net/manual/en/book.pdo.php"),
         yt("Program With Gio", "ProgramWithGio"), yt("freeCodeCamp", "freecodecamp")],
        milestone="PHP intern"))
    S.append(step(4, "WordPress basics", "3 weeks",
        ["Installing WordPress locally", "The dashboard", "Posts vs pages", "Categories, tags and menus", "The block editor (Gutenberg)",
         "Installing and choosing plugins", "Users and roles", "Media library"],
        ["Block themes and full site editing", "Page builders and their trade-offs", "Permalinks and SEO plugins", "Multilingual sites"],
        ["Build sites for real people around you: a shop, a tutor, a clinic.", "Keep plugins few and well maintained."],
        ["Installing nulled (pirated) themes or plugins; they often carry malware.", "Using admin as the username."],
        ["A bilingual site in English and Hindi", "Handing over a site so the client can edit it alone"],
        [web("Learn WordPress (free courses)", "https://learn.wordpress.org"), web("WordPress documentation", "https://wordpress.org/documentation/"),
         yt("WPBeginner", "wpbeginner")],
        milestone="WordPress Developer (junior)"))
    S.append(step(5, "WordPress theme development", "4 weeks",
        ["Theme files (style.css, functions.php, index.php)", "The template hierarchy", "The Loop", "Template tags", "Enqueueing scripts and styles",
         "Child themes", "Custom post types", "Custom fields with ACF"],
        ["theme.json and global styles", "Block patterns", "Custom queries with WP_Query", "Turning a Figma design into a theme"],
        ["Start from a starter theme and read every file.", "Follow the WordPress coding standards."],
        ["Editing a parent theme directly.", "Hard-coding script and style tags in header.php."],
        ["A course listing with filters by category", "A theme that scores well on mobile speed tests"],
        [web("Theme handbook", "https://developer.wordpress.org/themes/"), web("Template hierarchy", "https://developer.wordpress.org/themes/basics/template-hierarchy/"),
         web("Advanced Custom Fields docs", "https://www.advancedcustomfields.com/resources/"), yt("Traversy Media", "TraversyMedia")]))
    S.append(step(6, "Plugins, WooCommerce and APIs", "4 weeks",
        ["Plugin file structure", "Actions and filters", "Shortcodes", "Nonces and capabilities", "WooCommerce setup", "Products, cart and checkout",
         "Payment gateways and GST tax settings"],
        ["The WordPress REST API", "Custom REST endpoints", "WooCommerce hooks and templates", "AJAX in WordPress", "WP-CLI"],
        ["Use hooks instead of editing core, theme or plugin files.", "Escape every output and sanitise every input."],
        ["Editing WooCommerce plugin files directly.", "Building a plugin when an existing well-kept one already does the job."],
        ["Shipping charges by PIN code", "A REST endpoint used by a mobile app"],
        [web("Plugin handbook", "https://developer.wordpress.org/plugins/"), web("REST API handbook", "https://developer.wordpress.org/rest-api/"),
         web("WooCommerce documentation", "https://woocommerce.com/documentation/"), web("WP-CLI", "https://wp-cli.org"), yt("WPBeginner", "wpbeginner")],
        milestone="WordPress Developer, WooCommerce Developer"))
    S.append(step(7, "Laravel essentials", "4 weeks",
        ["Composer and installing Laravel", "Routing", "Controllers", "Blade templates", "Eloquent models", "Migrations and seeders", "Validation",
         "Authentication with Breeze"],
        ["Eloquent relationships", "Middleware", "API resources and Sanctum", "Queues and jobs", "Testing with PHPUnit or Pest"],
        ["Follow the official docs; they are short and clear.", "Use artisan commands to create files the Laravel way."],
        ["Writing raw SQL everywhere when Eloquent does it safely.", "Putting all logic in routes/web.php."],
        ["Sending 1,000 emails with a queue", "An API with token login for a mobile app"],
        [web("Laravel documentation", "https://laravel.com/docs"), web("Laracasts (many free series)", "https://laracasts.com"),
         yt("Laravel Daily", "LaravelDaily"), yt("Program With Gio", "ProgramWithGio")],
        note="Many PHP jobs ask for Laravel along with WordPress. It shows you can build custom apps, not only sites."))
    S.append(step(8, "Security, speed, hosting and maintenance", "3 weeks",
        ["Shared hosting and cPanel", "Domains, DNS and SSL", "Migrating a site", "Backups", "Caching plugins", "Image optimisation", "Core Web Vitals"],
        ["Security plugins and hardening", "SQL injection and XSS in PHP", "Staging sites", "VPS hosting with Nginx", "Updates and maintenance plans"],
        ["Test every update on a staging copy first.", "Keep two backups in two places, and test a restore."],
        ["Leaving old, unused plugins and themes installed.", "Sharing one admin login with everyone."],
        ["Cleaning up a hacked site", "Moving a busy site to a new host with no downtime"],
        [web("WordPress hardening guide", "https://developer.wordpress.org/advanced-administration/security/hardening/"),
         web("Web Vitals (web.dev)", "https://web.dev/articles/vitals"), web("OWASP Top 10", "https://owasp.org/www-project-top-ten/"),
         web("Let's Encrypt", "https://letsencrypt.org/getting-started/"), yt("WPBeginner", "wpbeginner")]))
    projects = [
        {"id": "s9-business-site-for-a-local-shop", "title": "Business site for a local shop",
         "brief": "Custom or child theme for a real shop or tutor: services, gallery, contact form, Google Map, WhatsApp button, mobile-first and fast."},
        {"id": "s9-woocommerce-store", "title": "WooCommerce store",
         "brief": "Store for a handloom or snacks seller: 20 products, variations, GST tax rates, shipping zones, a payment gateway in test mode and order emails."},
        {"id": "s9-custom-wordpress-plugin", "title": "Custom WordPress plugin",
         "brief": "Event registration or appointment plugin with a shortcode, an admin list page, settings, a REST endpoint, nonces and capability checks."},
        {"id": "s9-laravel-pg-management-app", "title": "Laravel PG management app",
         "brief": "Rooms, tenants and monthly rent in rupees with Eloquent relationships, Breeze login, reports and feature tests."},
    ]
    S.append(projects_step("6 weeks", "PHP Developer (fresher), WordPress Developer",
        "A project ticks only when you add its GitHub link and a live site link.", "Live site link", projects,
        ["Build at least one site for a real person and ask for a short review.", "Show speed scores and a before-and-after if you improved a site."],
        ["Themes bought and changed only by colour.", "Live sites with test content and broken links."],
        ["A site in two languages", "A short screen recording of the admin side for clients"],
        [web("WordPress theme directory (for study)", "https://wordpress.org/themes/"), web("Laravel starter kits", "https://laravel.com/docs/starter-kits")]))
    S.append(interview_step("2 weeks", "Requirements -> Pages and data -> Theme or app structure -> Security -> Speed -> Hosting and handover",
        ["PHP and MySQL basics", "WordPress themes and hooks", "WooCommerce and plugins", "Laravel basics", "Live task (fix a bug or build a small page)",
         "Explaining your own sites"],
        ["Explain the template hierarchy and actions vs filters with examples.", "Be ready to fix a broken page or write a small plugin live."],
        ["Calling yourself a developer when you only install themes.", "Not knowing how you would secure a site."],
        ["Explaining how you made a slow site fast", "Talking about a site you moved or rescued"]))
    road = {
        "id": ID, "title": "PHP / WordPress Developer",
        "line": "Build and look after websites with PHP and WordPress: HTML and CSS, PHP and MySQL, themes, plugins, WooCommerce, Laravel, security, speed and hosting. 10 steps, {N} topics, practice questions in every step.",
        "motto": "WordPress runs a huge share of the web. Every shop, school and clinic needs a site that works.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "Student or new graduate", "time": "6-7 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already builds websites or codes in another language", "time": "3-4 months", "quick": ["s1", "s2"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds PHP or WordPress sites at work", "time": "6-8 weeks", "known": ["s1", "s2", "s4"]},
        ],
        "freshersTip": "Tip for freshers: also apply for PHP trainee, WordPress Developer intern, Web Developer and Laravel trainee roles. Agencies in every city hire for these, and freelance site work is a good start too.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Build responsive pages with HTML, CSS and JavaScript", "Write secure PHP with MySQL and PDO", "Build custom WordPress themes",
                   "Write plugins and set up WooCommerce stores", "Build a small app with Laravel", "Host, secure, speed up and maintain sites"],
        "steps": S,
    }

    Z = []
    Z.append(quiz_step(1, "web", [
        Q("easy", "Which HTML tag is right for the main navigation links?", "<nav>", ["<aside>", "<footer>", "<article>"], "Semantic tags help screen readers and SEO."),
        Q("easy", "In the CSS box model, which part is outside the border?", "Margin", ["Padding", "Content", "Line height"], "Padding is inside the border; margin is outside."),
        Q("medium", "Which CSS puts items in a row that wraps onto new lines on small screens?", "display: flex; flex-wrap: wrap;", ["display: block;", "float: none;", "position: absolute;"], "Grid with auto-fit also works."),
        Q("medium", "What does this JavaScript print?", "3", ["2", "lassi", "undefined"], "push adds one item, so there are three.",
          code="const items = ['tea', 'coffee'];\nitems.push('lassi');\nconsole.log(items.length);", lang="js"),
        Q("easy", "When does a media query like @media (max-width: 600px) apply?", "Only when the screen is 600px wide or less", ["Only when it is more than 600px wide", "Always", "Only when printing"], "Write mobile styles first, then add wider ones."),
        Q("medium", "What does this JavaScript print?", "string number", ["number number", "string string", "42 42"], "Quotes make a string; no quotes make a number.",
          code="console.log(typeof '42', typeof 42);", lang="js"),
        Q("easy", "Which attribute makes a form field compulsory in HTML?", "required", ["needed", "mandatory", "important"], "Check on the server too; browsers can be bypassed."),
        Q("medium", "What does this JavaScript print?", "6-16-10", ["3-8-5", "6,16,10", "30"], "map doubles each item; join puts '-' between them.",
          code="const nums = [3, 8, 5];\nconsole.log(nums.map(n => n * 2).join('-'));", lang="js"),
        Q("hard", "What does document.querySelector('.btn') return?", "The first element with class btn, or null if there is none",
          ["Every element with class btn", "An error if there are two", "The last element with class btn"], "querySelectorAll returns all matches."),
        Q("hard", "What does this JavaScript print?", "53 2", ["8 2", "53 53", "8 8"], "+ with a string joins text; - always converts to numbers.",
          code="console.log('5' + 3, '5' - 3);", lang="js"),
    ], ["Build a responsive one-page site for a local tuition centre: header, courses grid, timings table and a contact form.",
        "Add a JavaScript FAQ accordion and a form check that shows an error for a mobile number that is not 10 digits."]))
    Z.append(quiz_step(2, "php", [
        Q("easy", "What does this PHP code print?", "Hello, Kiran!", ["Hello, $name!", "Hello, !", "Error"], "Double-quoted strings replace variables with their values.",
          code='$name = "Kiran";\necho "Hello, $name!";', lang="php"),
        Q("medium", "What does this PHP code print?", "15", ["510", "Error", "5"], "PHP turns the numeric string \"5\" into a number for +.",
          code='$a = "5";\n$b = 10;\necho $a + $b;', lang="php"),
        Q("medium", "What does this PHP code print?", "Bengaluru", ["Hyderabad", "KA", "Array"], "Associative arrays are read by key.",
          code="$city = ['TS' => 'Hyderabad', 'KA' => 'Bengaluru'];\necho $city['KA'];", lang="php"),
        Q("medium", "What does this PHP code print?", "3 90", ["90 3", "3 55", "217"], "count gives the number of items; max gives the largest.",
          code='$marks = [55, 72, 90];\necho count($marks) . " " . max($marks);', lang="php"),
        Q("easy", "Which superglobal holds data from a form sent with method=\"post\"?", "$_POST", ["$_GET", "$_SERVER", "$_FILES only"], "Always validate and sanitise it."),
        Q("easy", "What is the difference between include and require?", "require stops with a fatal error if the file is missing; include only warns",
          ["include is faster", "require works only for HTML", "There is no difference"], "Use require for files the page cannot work without."),
        Q("medium", "What does this PHP code print?", "WORD", ["WORDPRESS", "WORDP", "PRESS"], "substr takes 4 characters from position 0; strtoupper makes them capital.",
          code='echo strtoupper(substr("wordpress", 0, 4));', lang="php"),
        Q("hard", "What does this PHP 8 code print?", "mid", ["low", "high", "3"], "match(true) returns the first arm whose condition is true.",
          code='$x = 3;\necho match(true) {\n    $x < 2 => "low",\n    $x < 5 => "mid",\n    default => "high",\n};', lang="php"),
        Q("hard", "What does this PHP code print?", "118", ["100", "118.18", "18"], "100 x 1.18 = 118; PHP prints the float 118.0 as 118.",
          code="function addTax(float $price, float $rate = 0.18): float {\n    return round($price * (1 + $rate), 2);\n}\necho addTax(100);", lang="php"),
        Q("easy", "Where does PHP keep data for one visitor across page loads, like their user id after login?", "In the session ($_SESSION)",
          ["In a global variable", "In php.ini", "In the HTML title"], "Call session_start() first."),
    ], ["Write 20 small PHP scripts: GST calculator, marks to grade, reversing a string, sorting names and similar.",
        "Build a PHP contact form that checks name, email and a 10-digit mobile number, keeps values on error and shows a thank-you message."]))
    Z.append(quiz_step(3, "mysql", [
        Q("easy", "Which tool in XAMPP lets you manage MySQL in the browser?", "phpMyAdmin", ["cPanel", "Composer", "WP-CLI"], "Good for learning; use SQL too."),
        Q("medium", "products(name, price) has ('Pen', 10), ('Bag', 450), ('Book', 120). What does this return?", "Bag, Book", ["Book, Bag", "Pen", "Bag, Book, Pen"],
          "Only prices above 100, highest first.", code="SELECT name FROM products WHERE price > 100 ORDER BY price DESC;", lang="sql",
          setup="CREATE TABLE products(name, price); INSERT INTO products VALUES ('Pen',10),('Bag',450),('Book',120);"),
        Q("medium", "Why use prepared statements with PDO?", "They keep user input separate from the SQL, which stops SQL injection",
          ["They make pages look better", "They are required for SELECT", "They cache images"], "Bind values with placeholders like :email."),
        Q("easy", "Which PHP function should you use to store a password?", "password_hash()", ["md5()", "base64_encode()", "str_rot13()"], "Check it later with password_verify()."),
        Q("medium", "users(id, city) has (1, 'Chennai'), (2, 'Kochi'), (3, 'Chennai'), (4, 'Madurai'). What does this return?", "Chennai 2",
          ["Chennai 2, Kochi 1, Madurai 1", "Kochi 1", "4"], "HAVING keeps only groups with more than one row.",
          code="SELECT city, COUNT(*) FROM users GROUP BY city HAVING COUNT(*) > 1;", lang="sql",
          setup="CREATE TABLE users(id, city); INSERT INTO users VALUES (1,'Chennai'),(2,'Kochi'),(3,'Chennai'),(4,'Madurai');"),
        Q("medium", "For page 3 with 10 posts per page, which clause is right?", "LIMIT 10 OFFSET 20", ["LIMIT 30 OFFSET 10", "LIMIT 3 OFFSET 10", "LIMIT 20 OFFSET 10"], "Skip the first 20 rows, then take 10."),
        Q("easy", "Which SQL statement removes rows from a table?", "DELETE", ["DROP COLUMN", "REMOVE", "TRUNCATE COLUMN"], "Always add a WHERE clause."),
        Q("hard", "Two people book the last seat at the same moment. What prevents a double booking?", "A transaction with a row lock, or a unique constraint, so only one booking succeeds",
          ["Refreshing the page", "A bigger server", "Client-side JavaScript checks"], "The database must enforce it, not the browser."),
        Q("hard", "Why does password_hash() give a different string each time for the same password?", "It adds a random salt; password_verify() still checks it correctly",
          ["It is broken", "It uses the current time as the password", "It encrypts with your IP address"], "Salts stop lookup-table attacks."),
        Q("easy", "What does a foreign key do?", "Links a row to a row in another table, like orders.user_id to users.id", ["Encrypts a column", "Makes a column bold", "Deletes old rows"], "It keeps related data consistent."),
    ], ["Build a student registration system in PHP and MySQL: add, list, edit and delete with PDO prepared statements.",
        "Add login with password_hash and sessions, and a paginated list with search by name."]))
    Z.append(quiz_step(4, "wp", [
        Q("easy", "What is the difference between posts and pages in WordPress?", "Posts are dated and listed in categories and feeds; pages are standalone, like About or Contact",
          ["Pages are only for images", "Posts cannot have images", "They are the same"], "Blogs use posts; fixed content uses pages."),
        Q("easy", "Which WordPress role can manage plugins and settings?", "Administrator", ["Editor", "Author", "Subscriber"], "Give clients the lowest role they need."),
        Q("medium", "Before installing a plugin, what should you check?", "Recent updates, active installs, reviews and that it supports your WordPress version",
          ["Only that its logo looks good", "That it is the biggest plugin", "Nothing; all plugins are safe"], "Abandoned plugins are a common security hole."),
        Q("easy", "What is the WordPress block editor also called?", "Gutenberg", ["Elementor", "Divi", "Yoast"], "It builds content from blocks."),
        Q("medium", "Why set permalinks to 'Post name'?", "Clean, readable URLs like /contact-us/ help visitors and SEO", ["It makes the site load faster", "It hides the admin area", "It is needed for HTTPS"], "Change them early; changing later breaks links."),
        Q("medium", "A client wants to edit the homepage text themselves. A good setup is…", "editable blocks or custom fields, so they change text without touching code",
          ["giving them FTP access", "hard-coding text in PHP", "asking them to email every change"], "Plan for the client's daily use."),
        Q("medium", "Which file holds the database name and password for a WordPress site?", "wp-config.php", ["functions.php", ".htaccess", "index.php"], "Never share or commit it."),
        Q("hard", "Page builders like Elementor are quick, but a common cost is…", "heavier pages and lock-in to that builder's layouts",
          ["they cannot show images", "they stop all plugins", "they need a paid domain"], "Know when a lighter block theme is better."),
        Q("hard", "What does full site editing with a block theme let you do?", "Edit headers, footers and templates in the Site Editor using blocks",
          ["Edit WordPress core files", "Edit the database in the browser", "Change PHP versions"], "Templates become blocks, not only PHP files."),
        Q("easy", "Where do you upload images for posts and pages?", "Media Library", ["Plugins page", "Settings > General", "Users page"], "Compress images before uploading."),
    ], ["Set up WordPress locally and build a 5-page site for a dental clinic (Home, About, Services, Gallery, Contact) with menus and a contact form.",
        "Make the same site bilingual (English and Hindi or your language) and set up an SEO plugin with titles and descriptions."]))
    Z.append(quiz_step(5, "theme", [
        Q("easy", "Which two files are the minimum for a classic WordPress theme?", "style.css and index.php", ["functions.php and header.php", "theme.json and app.js", "wp-config.php and index.html"], "style.css holds the theme header comment."),
        Q("easy", "Why make a child theme instead of editing the parent theme?", "Parent theme updates will not wipe out your changes", ["Child themes load faster", "WordPress needs two themes", "Parents cannot have CSS"], "Override only what you need."),
        Q("medium", "What does The Loop do in a WordPress template?", "Goes through the posts for the current request and outputs each one", ["Repeats the page forever", "Loads plugins", "Backs up the site"], "while ( have_posts() ) : the_post(); ..."),
        Q("medium", "How should a theme add its CSS file?", "With wp_enqueue_style() hooked to wp_enqueue_scripts",
          ["A link tag hard-coded in header.php", "Inside a post's content", "By editing wp-config.php"], "Enqueueing avoids duplicates and handles dependencies."),
        Q("medium", "For a single blog post, which of these templates does WordPress try first?", "single.php", ["singular.php", "index.php", "archive.php"], "The template hierarchy goes from specific to general."),
        Q("easy", "What is a custom post type used for?", "Content that is not a post or page, like Courses or Properties", ["Changing the font", "Adding users", "Storing passwords"], "Register it with register_post_type()."),
        Q("medium", "What does the_title() do inside The Loop?", "Prints the current post's title", ["Changes the browser tab title only", "Returns all titles", "Deletes the title"], "get_the_title() returns it instead of printing."),
        Q("hard", "After a custom WP_Query loop, why call wp_reset_postdata()?", "To restore the main query's post so later template tags show the right post",
          ["To delete the custom query's posts", "To clear the cache", "To log the user out"], "Otherwise the sidebar or footer may show the wrong post."),
        Q("hard", "What is theme.json used for?", "Setting global styles and settings like colours, fonts and spacing for the editor and the site",
          ["Storing posts", "Listing plugins", "Saving user passwords"], "It is central to block themes."),
        Q("easy", "What does ACF (Advanced Custom Fields) let you do?", "Add extra fields like price or location to posts and show them in templates", ["Speed up hosting", "Write SQL", "Send emails"], "Show values with get_field() or the_field()."),
    ], ["Turn a free HTML template into a WordPress theme with header.php, footer.php, The Loop, menus and enqueued assets.",
        "Add a Course custom post type with ACF fields (fee in rupees, duration) and an archive page that lists courses."]))
    Z.append(quiz_step(6, "plugin", [
        Q("easy", "What is the difference between actions and filters?", "Actions run your code at a point; filters change a value and return it",
          ["They are the same", "Filters run only in the admin", "Actions must return a value"], "add_action and add_filter attach your functions."),
        Q("easy", "What does add_shortcode('offer', 'my_offer') let editors do?", "Type [offer] in content to show what my_offer() returns", ["Create an offer post type", "Send offer emails", "Add a menu item"], "Shortcodes must return, not echo."),
        Q("medium", "Why check a nonce when saving a form in the admin?", "To confirm the request came from your form and stop CSRF", ["To speed up saving", "To check spelling", "To compress the data"], "Use wp_nonce_field() and check_admin_referer()."),
        Q("medium", "What does current_user_can('manage_options') check?", "Whether the current user has admin-level capability", ["Whether the user is online", "Whether options exist", "Whether the user has paid"], "Check capabilities before every privileged action."),
        Q("easy", "What is WooCommerce?", "A free WordPress plugin that turns a site into an online store", ["A hosting company", "A PHP framework", "A payment app"], "Extensions add gateways and shipping."),
        Q("easy", "Where do you set up GST rates for products in WooCommerce?", "In WooCommerce tax settings (tax rates and tax classes)", ["In wp-config.php", "In the theme's style.css", "In the Media Library"], "Confirm the right rates with the client's accountant."),
        Q("medium", "What does the WordPress REST API let a mobile app do?", "Read and write site content as JSON over HTTP, for example at /wp-json/wp/v2/posts",
          ["Edit PHP files", "Run SQL directly", "Install themes on the phone"], "Authenticated requests can create content."),
        Q("hard", "In a custom REST route, what is permission_callback for?", "It decides who may call the endpoint; leaving it open can expose data",
          ["It formats the JSON", "It sets the URL", "It caches the response"], "Return true only for public data."),
        Q("hard", "How do you change a WooCommerce template safely?", "Copy it into your theme's woocommerce folder and edit the copy",
          ["Edit the file inside the WooCommerce plugin", "Change the database", "Edit WordPress core"], "Plugin updates would erase direct edits."),
        Q("medium", "What does WP-CLI let you do?", "Manage WordPress from the terminal: update plugins, create users, search and replace URLs", ["Design themes visually", "Write emails", "Host the site"], "Great for many sites and for automation."),
    ], ["Write a plugin that adds an enquiry form shortcode, saves entries to a custom table and lists them on an admin page, with nonces and capability checks.",
        "Set up a WooCommerce store with 10 products, GST tax rates, shipping zones for two states and a payment gateway in test mode."]))
    Z.append(quiz_step(7, "laravel", [
        Q("easy", "Which command creates a new Laravel project?", "composer create-project laravel/laravel shop", ["npm create laravel shop", "php new laravel shop", "wp laravel install"], "The laravel new installer works too."),
        Q("easy", "What is Blade in Laravel?", "Laravel's templating engine", ["A database", "A testing tool", "A hosting service"], "Blade files end in .blade.php."),
        Q("medium", "Route::get('/orders/{id}', [OrderController::class, 'show']) means…", "a GET request to /orders/5 calls show() with id 5",
          ["every request goes to show()", "it deletes order 5", "it creates a new order"], "Route parameters are passed to the method."),
        Q("medium", "What does Order::where('status', 'paid')->count() return?", "The number of paid orders", ["All paid orders as a list", "The first paid order", "true or false"], "Eloquent builds and runs the SQL for you."),
        Q("medium", "Why use migrations in Laravel?", "Database changes are versioned in code, so every developer and server gets the same schema",
          ["They make queries faster", "They back up the database", "They are only for testing"], "Run them with artisan."),
        Q("easy", "Which command runs pending migrations?", "php artisan migrate", ["php artisan serve", "composer migrate", "php migrate.php"], "migrate:rollback undoes the last batch."),
        Q("medium", "$request->validate(['email' => 'required|email']) does what if the email is missing?", "Sends the user back to the form with an error message",
          ["Saves an empty email", "Crashes the app", "Sends an email"], "Errors are available in the view as $errors."),
        Q("hard", "In Blade, {{ $name }} escapes output. Why does that matter?", "It stops XSS by turning HTML into harmless text", ["It makes text bold", "It speeds up rendering", "It translates the text"], "{!! !!} prints raw HTML; use it rarely."),
        Q("hard", "An admin clicks a button that sends 5,000 emails. What is the right approach?", "Dispatch a queued job and let a worker send them, so the request returns fast",
          ["Send them all inside the controller", "Use a for loop in Blade", "Ask users to refresh the page"], "Queues keep the app responsive."),
        Q("easy", "What does Laravel Breeze give you?", "Ready login, registration and password reset pages", ["A payment gateway", "A WordPress theme", "A hosting panel"], "A good start for any app with users."),
    ], ["Build a Laravel app for a PG or hostel: rooms, tenants and monthly rent, with Eloquent relationships, validation and Breeze login.",
        "Add a JSON API for rooms with Sanctum tokens and write 5 feature tests."]))
    Z.append(quiz_step(8, "hosting", [
        Q("easy", "What is cPanel?", "A hosting control panel for files, databases, email and domains", ["A WordPress theme", "A PHP framework", "A browser"], "Most shared hosts in India offer cPanel or something like it."),
        Q("easy", "What does an SSL certificate let the site use?", "HTTPS", ["FTP", "SMTP", "SSH"], "Let's Encrypt gives free certificates."),
        Q("medium", "Moving a WordPress site to a new domain needs…", "a search and replace of the old URL in the database that handles serialised data, for example with WP-CLI",
          ["only copying the theme folder", "renaming index.php", "nothing; WordPress updates URLs itself"], "A plain text replace can break serialised options."),
        Q("medium", "How does a caching plugin speed up a site?", "It serves ready-made HTML instead of running PHP and SQL on every visit", ["It deletes old posts", "It shrinks the database", "It upgrades PHP"], "Clear the cache after design changes."),
        Q("medium", "What does LCP (Largest Contentful Paint) measure?", "How fast the main content of the page shows", ["How many links a page has", "Server disk space", "The number of plugins"], "Aim for 2.5 seconds or less."),
        Q("easy", "What is a good backup habit for a business site?", "Automatic regular backups stored off the server, with a tested restore",
          ["One backup when the site launches", "Backups on the same server only", "No backups if the host is good"], "A backup you cannot restore is not a backup."),
        Q("medium", "What does this PHP code print?", "&lt;b&gt;Hi&lt;/b&gt;", ["<b>Hi</b>", "Hi", "b Hi b"], "htmlspecialchars turns < and > into safe entities.",
          code='$comment = "<b>Hi</b>";\necho htmlspecialchars($comment);', lang="php"),
        Q("hard", "Why is this PHP line dangerous?", "User input goes straight into the SQL, which allows SQL injection",
          ["It is too long", "GET is slower than POST", "Emails cannot be searched"], "Use a prepared statement with a placeholder.",
          code="$sql = \"SELECT * FROM users WHERE email = '\" . $_GET['email'] . \"'\";", concept=True),
        Q("hard", "What do the keys and salts in wp-config.php do?", "They secure login cookies; changing them logs everyone out", ["They store the database password", "They speed up images", "They set the site language"], "Change them after a security incident."),
        Q("easy", "Which image format is usually smallest for photos on the web today?", "WebP", ["BMP", "TIFF", "PSD"], "AVIF is another modern option."),
    ], ["Deploy your WordPress site to shared hosting with a domain, free SSL, daily backups and a caching plugin, and get a good mobile speed score.",
        "Harden the site: security plugin, login limits, strong admin passwords, file editing turned off in wp-config.php, and a one-page maintenance checklist for the client."]))
    Z.append(quiz_step(9, "proj", [
        Q("easy", "What makes a PHP or WordPress project stand out?", "A live site that is fast, secure and works on phones, plus clean code on GitHub", ["Only screenshots", "A bought theme with a new logo", "A long list of plugins"], "Interviewers open the live link first."),
        Q("medium", "Which description of a WordPress project is strongest?", "Built a custom WooCommerce theme for a handloom seller; 40 products, GST set up, mobile speed score 90+; live on their domain",
          ["Made a WordPress site", "Know PHP and WordPress", "Installed plugins"], "Specific, measured and checkable."),
        Q("easy", "What should a project README for a custom theme or plugin include?", "What it does, how to install it, screenshots and the live link",
          ["Your hosting password", "Only the title", "The wp-config.php file"], "Never commit passwords or config files."),
        Q("medium", "An interviewer asks why you wrote a custom plugin instead of using an existing one. A good answer…", "explains the need, what existing plugins lacked and the trade-off of maintaining your own",
          ["says plugins are always bad", "says it was faster to copy code", "avoids the question"], "Show you weighed the choice."),
        Q("medium", "Before sharing a live site link, what should you check?", "Forms work, there are no broken links or test content, and it loads fast on a phone",
          ["It looks fine only on your laptop", "Debug mode is on", "The admin password is admin"], "First impressions count."),
    ], []))
    return road, Z


if __name__ == "__main__":
    road, Z = build()
    road, quiz, n = finish(road, Z)
    write(ID, road, quiz)
    print(ID, "topics", n)
