#!/usr/bin/env python3
"""Generate the SQLite practice datasets for the SQL practice feature.

Writes one JSON file per dataset family to
frontend/src/content/sql/datasets/<id>.json with the shape

    {"id", "name", "about", "schema", "visible", "hidden": {"h1", "h2", "h3"}}

Each problem run = a fresh SQLite database: schema + ONE of visible/h1/h2/h3.
Every hidden set is a complete alternative set of rows for all tables.

  visible : tiny, readable by eye (5-15 rows per table)
  h1      : small, NULL-heavy
  h2      : larger, tie-heavy (RANK vs DENSE_RANK vs ROW_NUMBER differ)
  h3      : medium, orphans / duplicates / messy strings

All hidden sets also carry boundary dates (leap day, month ends, Dec 31 /
Jan 1), streaks with gaps and unmatched lookup rows.

All names (people, businesses, teams, banks, shows, colleges, trains) are
fictional. Standard library only and fully deterministic (one
random.Random(seed) per family and set, no current-date calls).

Usage:  python3 scripts/sql/make_datasets.py
"""
import datetime as dtm
import json
import os
import random
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "frontend", "src", "content", "sql", "datasets")
KINDS = ("visible", "h1", "h2", "h3")

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def d(s):
    return dtm.date.fromisoformat(s)


def ds(x):
    return x.isoformat()


def addd(x, n):
    if isinstance(x, str):
        x = d(x)
    return x + dtm.timedelta(days=n)


def rdate(rng, a, b):
    a, b = d(a), d(b)
    return a + dtm.timedelta(days=rng.randint(0, (b - a).days))


def rtime(rng, day, h0=8, h1=23):
    if isinstance(day, str):
        day = d(day)
    return "%s %02d:%02d:%02d" % (ds(day), rng.randint(h0, h1 - 1), rng.randint(0, 59), rng.randint(0, 59))


def add_months(day, m):
    """Same day-of-month m months later, clamped to month end."""
    y, mo = divmod(day.month - 1 + m, 12)
    y += day.year
    mo += 1
    for dd in (day.day, 30, 29, 28):
        try:
            return dtm.date(y, mo, min(day.day, dd))
        except ValueError:
            continue
    raise ValueError(day)


def streak(start, n1=5, gap=2, n2=2):
    """n1 consecutive days, then `gap` missing days, then n2 more days."""
    s = d(start)
    return [addd(s, i) for i in range(n1)] + [addd(s, n1 + gap + i) for i in range(n2)]


EDGE_DATES = ["2024-02-29", "2024-12-31", "2025-01-01", "2024-03-01", "2024-01-31",
              "2025-02-28", "2025-03-31", "2024-06-30", "2024-07-01"]

PROF = {
    "visible": dict(null=0.12, tie=0.25, orph=0, dup=0, messy=0),
    "h1": dict(null=0.35, tie=0.25, orph=1, dup=1, messy=1),
    "h2": dict(null=0.08, tie=0.65, orph=1, dup=1, messy=1),
    "h3": dict(null=0.12, tie=0.3, orph=3, dup=3, messy=4),
}


def sz(kind, v, a, b, c):
    return {"visible": v, "h1": a, "h2": b, "h3": c}[kind]


def money(rng, P, lo, hi, step=1, pool=None):
    if pool and rng.random() < P["tie"]:
        return float(rng.choice(pool))
    return float(rng.randrange(lo, hi + 1, step))


def maybe(rng, P, v, scale=1.0):
    return None if rng.random() < P["null"] * scale else v


def messify(rng, s):
    if s is None:
        return s
    return rng.choice([s.lower(), s.upper(), " " + s, s + " ", "  " + s + " ", s.lower() + " "])


def mess_col(rng, rows, col, n):
    """Apply messify to column `col` of n distinct random rows."""
    idx = [i for i, r in enumerate(rows) if r[col] is not None]
    for i in rng.sample(idx, min(n, len(idx))):
        rows[i][col] = messify(rng, rows[i][col])


def lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(round(v, 2))
    return "'" + str(v).replace("'", "''") + "'"


def ins(table, cols, rows):
    if not rows:
        return ""
    body = ",\n".join("(" + ", ".join(lit(x) for x in r) + ")" for r in rows)
    return "INSERT INTO %s (%s) VALUES\n%s;" % (table, ", ".join(cols), body)


# --------------------------------------------------------------------------
# fictional name pools
# --------------------------------------------------------------------------

FIRST = {
    "north": (["Vaibhav", "Kshitij", "Anurag", "Tarun", "Mayank", "Devansh"],
              ["Shalini", "Garima", "Ankita", "Ritika", "Shruti", "Tanvi"]),
    "punjab": (["Gurpreet", "Jaspreet", "Manjot", "Harjeet", "Navdeep"],
               ["Simranjeet", "Jasleen", "Harleen", "Navneet", "Gurleen"]),
    "maharashtra": (["Omkar", "Sanket", "Tejas", "Nilesh", "Prathamesh", "Aniket"],
                    ["Rutuja", "Janhavi", "Sayali", "Gauri", "Ketaki", "Mrunmayi"]),
    "gujarat": (["Chirag", "Parth", "Jignesh", "Dhaval", "Kalpesh"],
                ["Hetal", "Dhara", "Komal", "Krupa", "Bhavna"]),
    "goa": (["Royston", "Clifford", "Savio", "Melwyn"],
            ["Leena", "Fiona", "Sharon", "Cheryl"]),
    "tamil": (["Karthik", "Senthil", "Arun", "Prakash", "Vignesh", "Bala"],
              ["Meenakshi", "Keerthana", "Nithya", "Revathi", "Kaviya", "Sangeetha"]),
    "telugu": (["Venkat", "Srinivas", "Naveen", "Harsha", "Charan", "Sai"],
               ["Anusha", "Sravani", "Lavanya", "Bhavya", "Sirisha", "Haritha"]),
    "kannada": (["Manjunath", "Girish", "Shreyas", "Praveen", "Nagesh"],
                ["Shwetha", "Pallavi", "Rashmi", "Spoorthi", "Chaitra"]),
    "kerala": (["Vishnu", "Sreejith", "Anoop", "Midhun", "Jithin", "Arjun"],
               ["Anjana", "Aswathy", "Gopika", "Athira", "Reshma", "Nimmy"]),
    "bengal": (["Arnab", "Subhajit", "Sayan", "Anirban", "Soumik", "Debashish"],
               ["Moumita", "Payel", "Sohini", "Rituparna", "Debolina", "Tanushree"]),
    "odisha": (["Satyajit", "Biswajit", "Prasanta", "Subrat"],
               ["Sasmita", "Lipsa", "Smruti", "Pragyan"]),
    "assam": (["Rituraj", "Bhaskar", "Pranjal", "Hiren"],
              ["Pallabi", "Jonali", "Barnali", "Rimjhim"]),
    "bihar": (["Rakesh", "Amrendra", "Shashank", "Kundan"],
              ["Khushboo", "Sweta", "Archana", "Nidhi"]),
}
SUR = {
    "north": ["Srivastava", "Tiwari", "Saxena", "Chauhan", "Agarwal", "Rastogi", "Bhatnagar"],
    "punjab": ["Gill", "Sandhu", "Dhillon", "Grewal", "Bajwa", "Virk"],
    "maharashtra": ["Patil", "Deshmukh", "Kulkarni", "Gaikwad", "Pawar", "Jadhav", "Bhosale"],
    "gujarat": ["Shah", "Mehta", "Desai", "Trivedi", "Parikh", "Vyas"],
    "goa": ["D'Souza", "Fernandes", "D'Costa", "Pereira", "Rodrigues"],
    "tamil": ["Iyer", "Krishnan", "Subramanian", "Raman", "Murugan", "Selvam"],
    "telugu": ["Reddy", "Naidu", "Chowdary", "Goud", "Yadavalli", "Kondapalli"],
    "kannada": ["Gowda", "Shetty", "Hegde", "Bhat", "Kamath", "Rai"],
    "kerala": ["Nair", "Menon", "Pillai", "Kurup", "Panicker", "Varghese"],
    "bengal": ["Banerjee", "Mukherjee", "Chatterjee", "Bose", "Ghosh", "Dutta"],
    "odisha": ["Mohanty", "Panda", "Pradhan", "Sahoo", "Behera"],
    "assam": ["Baruah", "Gogoi", "Bora", "Saikia", "Kalita"],
    "bihar": ["Jha", "Sinha", "Thakur", "Choudhary", "Prasad"],
}
REGIONS = sorted(FIRST)
# combos that coincide with well-known public figures / fictional characters
BLACKLIST = {"Arjun Reddy", "Srinivas Reddy", "Ishita Dutta", "Sohini Sarkar", "Pallavi Joshi",
             "Anirban Bose", "Arjun Menon", "Debashish Mohanty", "Gurpreet Gill",
             "Harleen Sandhu", "Jasleen Grewal", "Rituparna Sen", "Sai Naidu"}

CITIES = ["Mumbai", "Pune", "Delhi", "Bengaluru", "Chennai", "Hyderabad", "Kolkata", "Ahmedabad",
          "Jaipur", "Lucknow", "Kochi", "Indore", "Bhopal", "Nagpur", "Surat", "Patna",
          "Bhubaneswar", "Guwahati", "Chandigarh", "Coimbatore", "Mysuru", "Visakhapatnam",
          "Madurai", "Nashik"]
STATES = ["Maharashtra", "Karnataka", "Tamil Nadu", "Kerala", "Telangana", "Andhra Pradesh",
          "West Bengal", "Odisha", "Assam", "Bihar", "Uttar Pradesh", "Gujarat", "Rajasthan",
          "Punjab", "Madhya Pradesh", "Delhi"]


class NameGen:
    def __init__(self, rng):
        self.rng = rng
        self.used = set()

    def person(self, gender=None):
        for _ in range(500):
            reg = self.rng.choice(REGIONS)
            g = gender or self.rng.choice("MF")
            first = self.rng.choice(FIRST[reg][0 if g == "M" else 1])
            n = "%s %s" % (first, self.rng.choice(SUR[reg]))
            if n in BLACKLIST or n in self.used:
                continue
            self.used.add(n)
            return n, g
        raise RuntimeError("name pool exhausted")

    def name(self, gender=None):
        return self.person(gender)[0]


def pick_active(lst, n_unused):
    """All but the last n_unused ids (those are left unreferenced on purpose)."""
    return lst[: max(1, len(lst) - n_unused)]


# --------------------------------------------------------------------------
# 1 food delivery
# --------------------------------------------------------------------------

RESTAURANTS = [("Tulsi Tiffin Room", "South Indian"), ("Konkan Kinara", "Seafood"),
               ("Dilli Zaika Corner", "North Indian"), ("Amma's Mess", "South Indian"),
               ("Nawabi Degh House", "Mughlai"), ("Thali Thikana", "Gujarati"),
               ("Bengal Rasoi Ghar", "Bengali"), ("Malabar Pathiri Point", "Kerala"),
               ("Mysore Masala Mane", "South Indian"), ("Chaat Chaupal", "Street Food"),
               ("Momo Mountain Hut", "Tibetan"), ("Pind Tandoor Kothi", "Punjabi"),
               ("Indori Poha Stall", "Street Food"), ("Green Leaf Bowls", "Healthy")]


def gen_food(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nc, nr, npt, no = sz(kind, 6, 8, 22, 15), sz(kind, 5, 5, 10, 8), sz(kind, 4, 4, 8, 6), sz(kind, 12, 18, 60, 42)
    cust = [[i, ng.name(), maybe(rng, P, rng.choice(CITIES)), ds(rdate(rng, "2023-06-01", "2025-03-31"))]
            for i in range(1, nc + 1)]
    if kind == "visible":
        cust[2][2] = None
    rest = [[i + 1, n, c, rng.choice(CITIES)] for i, (n, c) in enumerate(rng.sample(RESTAURANTS, nr))]
    part = [[i, ng.name(), rng.choice(["bike", "scooter", "cycle"])] for i in range(1, npt + 1)]
    ac = pick_active([c[0] for c in cust], 2 if kind != "h2" else 3)
    ar = pick_active([r[0] for r in rest], 1)
    ap = pick_active([p[0] for p in part], 1)
    pool = [199, 249, 299, 349, 499, 650]
    orders = []
    for _ in range(no):
        st = rng.choices(["delivered", "cancelled", "pending"], [75, 15, 10])[0]
        pid = rng.choice(ap) if st == "delivered" or rng.random() < 0.3 else None
        orders.append([None, rng.choice(ac), rng.choice(ar), pid,
                       rtime(rng, rdate(rng, "2024-01-01", "2025-06-30"), 9, 23),
                       money(rng, P, 120, 1800, 1, pool), st])
    if kind == "visible":
        orders[1][5] = orders[4][5] = 349.0  # tie
        orders[6][6], orders[6][3] = "cancelled", None
    else:
        for i, e in enumerate(EDGE_DATES):
            orders[i][4] = rtime(rng, e, 9, 23)
        orders[0][4] = ds(d("2024-12-31")) + " 23:59:59"
        orders[1][4] = "2025-01-01 00:00:00"
        c0 = ac[0]
        for day in streak("2024-10-07"):
            orders.append([None, c0, rng.choice(ar), rng.choice(ap), rtime(rng, day, 12, 22), 299.0, "delivered"])
        for k in range(P["dup"]):
            src = list(orders[3 + k])
            orders.append(src)                       # exact duplicate (new order_id)
            near = list(src)
            near[4] = src[4][:11] + "23:10:00"       # same customer/restaurant/day
            orders.append(near)
        orders[5][5] = 0.0                           # fully coupon-paid
        orders[5][6] = "delivered"
        orph = [[None, 999, ar[0], ap[0], "2024-08-15 13:00:00", 410.0, "delivered"],
                [None, ac[1], 99, ap[0], "2024-09-02 20:15:00", 560.0, "delivered"],
                [None, ac[2], ar[1], 77, "2025-02-11 19:45:00", 275.0, "pending"]]
        orders += orph[: P["orph"]]
        if kind == "h1":
            for o in orders[8:14]:
                o[3] = None
        mess_col(rng, cust, 2, P["messy"])
    orders.sort(key=lambda o: o[4])
    for i, o in enumerate(orders, 1):
        o[0] = i
    return [("customers", ["customer_id", "name", "city", "joined_on"], cust),
            ("restaurants", ["restaurant_id", "name", "cuisine", "city"], rest),
            ("delivery_partners", ["partner_id", "name", "vehicle"], part),
            ("orders", ["order_id", "customer_id", "restaurant_id", "partner_id", "order_time", "amount", "status"], orders)]


SCHEMA_FOOD = """CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT, joined_on TEXT);
CREATE TABLE restaurants (restaurant_id INTEGER PRIMARY KEY, name TEXT, cuisine TEXT, city TEXT);
CREATE TABLE delivery_partners (partner_id INTEGER PRIMARY KEY, name TEXT, vehicle TEXT);
CREATE TABLE orders (order_id INTEGER PRIMARY KEY, customer_id INTEGER, restaurant_id INTEGER, partner_id INTEGER, order_time TEXT, amount REAL, status TEXT);"""

# --------------------------------------------------------------------------
# 2 UPI payments
# --------------------------------------------------------------------------

BANKS = [("Sahyadri Bank", "sahyadri"), ("Ganga Co-op Bank", "gangacoop"), ("Kaveri Urban Bank", "kaveri"),
         ("Narmada Gramin Bank", "narmada"), ("Vindhya Bank", "vindhya"), ("Brahmaputra Sahakari Bank", "bsbank")]


def upi_handle(name, h, rng):
    first, last = name.lower().replace("'", "").split(" ", 1)
    return "%s.%s@%s" % (first, last[0], h)


def gen_upi(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nu, nt = sz(kind, 6, 9, 20, 15), sz(kind, 14, 20, 60, 42)
    banks = BANKS[:4] if kind == "visible" else BANKS
    users = []
    for i in range(1, nu + 1):
        n = ng.name()
        b, h = rng.choice(banks)
        users.append([i, n, b, upi_handle(n, h, rng)])
    if kind == "visible":
        users[4][2], users[4][3] = None, None   # wallet-only user, bank not linked
    elif kind == "h1":
        for u in users[5:8]:
            u[2], u[3] = None, None
    else:
        users[-2][2], users[-2][3] = None, None
    if kind != "visible":
        mess_col(rng, users, 1, P["messy"])
    au = pick_active([u[0] for u in users], 1)
    pool = [100, 250, 500, 1000, 2000]
    tx = []
    for _ in range(nt):
        s, r = rng.sample(au, 2)
        st = rng.choices(["success", "failed", "pending"], [80, 13, 7])[0]
        amt = money(rng, P, 10, 15000, 1, pool) if rng.random() < 0.85 else float(rng.randint(1, 99999)) / 2
        tx.append([None, s, r, round(amt, 2), rtime(rng, rdate(rng, "2024-01-01", "2025-06-30"), 6, 23), st])
    if kind == "visible":
        tx[2][3] = tx[7][3] = 500.0
        tx[9][5] = "failed"
    else:
        for i, e in enumerate(EDGE_DATES):
            tx[i][4] = rtime(rng, e, 0, 23)
        tx[0][4], tx[1][4] = "2024-12-31 23:59:58", "2025-01-01 00:00:01"
        s0, r0 = au[0], au[1]
        for day in streak("2024-11-18", 6, 1, 3):         # daily rent-split streak
            tx.append([None, s0, r0, 150.0, rtime(rng, day, 8, 10), "success"])
        for k in range(P["dup"]):                           # failed then retried
            base = tx[10 + k]
            t = base[4]
            tx.append([None, base[1], base[2], base[3], t[:-2] + "%02d" % ((int(t[-2:]) + 30) % 60), "success"])
            base[5] = "failed"
            tx.append(list(base))                           # exact duplicate row, new txn_id
        if kind == "h3":
            tx.append([None, au[2], au[2], 1.0, "2024-05-05 05:05:05", "failed"])   # self transfer
            users.append([nu + 1, users[0][1], users[0][2], users[0][3].replace("@", "1@")])  # same name
            mess_col(rng, users, 3, 3)
        orph = [[None, au[0], 404, 750.0, "2024-07-14 18:30:00", "success"],
                [None, 999, au[1], 1200.0, "2025-04-01 09:00:00", "pending"],
                [None, au[3], 888, 20.0, "2024-10-10 10:10:10", "failed"]]
        tx += orph[: P["orph"]]
    tx.sort(key=lambda t: t[4])
    for i, t in enumerate(tx, 1):
        t[0] = i
    return [("users", ["user_id", "name", "bank", "upi_id"], users),
            ("transactions", ["txn_id", "sender_id", "receiver_id", "amount", "txn_time", "status"], tx)]


SCHEMA_UPI = """CREATE TABLE users (user_id INTEGER PRIMARY KEY, name TEXT, bank TEXT, upi_id TEXT);
CREATE TABLE transactions (txn_id INTEGER PRIMARY KEY, sender_id INTEGER, receiver_id INTEGER, amount REAL, txn_time TEXT, status TEXT);"""

# --------------------------------------------------------------------------
# 3 cricket league
# --------------------------------------------------------------------------

TEAMS = [("Konkan Waves", "Mumbai", "Sea Link Ground"), ("Thar Falcons", "Jaipur", "Sandstone Oval"),
         ("Kaveri Tuskers", "Bengaluru", "Cubbon Meadows Ground"), ("Hooghly Tigers", "Kolkata", "Riverbank Stadium"),
         ("Doaba Riders", "Chandigarh", "Shivalik Park"), ("Malwa Mavericks", "Indore", "Rajwada Ground"),
         ("Godavari Blazers", "Hyderabad", "Deccan Rock Stadium"), ("Nilgiri Hawks", "Coimbatore", "Blue Hills Oval")]
ROLES = ["batter", "bowler", "all-rounder", "wicketkeeper"]


def gen_cricket(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nt = sz(kind, 5, 5, 8, 7)
    teams = [[i + 1, n, c] for i, (n, c, g) in enumerate(TEAMS[:nt])]
    ground = {i + 1: g for i, (n, c, g) in enumerate(TEAMS)}
    playing = pick_active([t[0] for t in teams], 1)    # last team has no matches (and no players)
    per = sz(kind, 3, 4, 6, 5)
    players = []
    pid = 1
    for t in playing:
        for k in range(per):
            players.append([pid, ng.name(), t, ROLES[k % 4] if k < 4 else rng.choice(ROLES)])
            pid += 1
    if kind != "visible":
        players.append([pid, ng.name(), None, "bowler"]); pid += 1          # unsigned player
        if kind == "h3":
            players.append([pid, ng.name(), 99, "batter"]); pid += 1        # orphan team
            players.append([pid, players[0][1], playing[1], "bowler"]); pid += 1  # same name, other team
            mess_col(rng, teams, 2, 2)
    by_team = {}
    for p in players:
        by_team.setdefault(p[2], []).append(p[0])
    nm = sz(kind, 6, 8, 14, 12)
    dates = sorted(rdate(rng, "2024-03-20", "2024-05-25") if rng.random() < 0.5 else rdate(rng, "2025-03-20", "2025-05-25")
                   for _ in range(nm))
    if kind != "visible":
        dates[0], dates[1], dates[2] = d("2024-02-29"), d("2024-12-31"), d("2025-01-01")
        dates[4] = dates[3]                                   # double header
        dates.sort()
    matches = []
    for i, day in enumerate(dates, 1):
        a, b = rng.sample(playing, 2)
        w = rng.choice([a, b])
        if rng.random() < {"visible": 0, "h1": 0.3, "h2": 0.08, "h3": 0.1}[kind]:
            w = None
        matches.append([i, ds(day), a, b, w, ground[a]])
    if kind == "visible":
        matches[3][4] = None
    if kind == "h3":
        matches.append([nm + 1, "2025-04-12", playing[0], 99, playing[0], ground[playing[0]]])
    if kind == "h1":
        matches[2][5] = None
    runs_pool = [0, 12, 25, 30, 50]
    bat = []
    vis_per = 1
    for m in matches:
        for t in (m[2], m[3]):
            ids = by_team.get(t, [])
            k = vis_per if kind == "visible" else rng.randint(2, 3 if kind != "h1" else 4)
            for p in rng.sample(ids, min(k, len(ids))):
                if rng.random() < P["tie"]:
                    r = rng.choice(runs_pool)
                else:
                    r = int(rng.expovariate(1 / 22))
                bl = max(1, int(r * rng.uniform(0.7, 1.6))) if r else rng.randint(1, 6)
                if kind == "h1" and rng.random() < 0.15:
                    r, bl = None, None                          # did not bat
                bat.append([m[0], p, r, bl])
    if kind == "visible":
        bat = bat[:15]
        bat[0][2], bat[5][2] = 42, 42
        bat[0][3], bat[5][3] = 30, 35
    else:
        bat[1][2] = 0; bat[1][3] = 1                            # golden duck
    if kind == "h3":
        bat.append([77, players[1][0], 18, 12])                 # orphan match
    return [("teams", ["team_id", "name", "home_city"], teams),
            ("players", ["player_id", "name", "team_id", "role"], players),
            ("matches", ["match_id", "match_date", "team1", "team2", "winner", "venue"], matches),
            ("batting", ["match_id", "player_id", "runs", "balls"], bat)]


SCHEMA_CRICKET = """CREATE TABLE teams (team_id INTEGER PRIMARY KEY, name TEXT, home_city TEXT);
CREATE TABLE players (player_id INTEGER PRIMARY KEY, name TEXT, team_id INTEGER, role TEXT);
CREATE TABLE matches (match_id INTEGER PRIMARY KEY, match_date TEXT, team1 INTEGER, team2 INTEGER, winner INTEGER, venue TEXT);
CREATE TABLE batting (match_id INTEGER, player_id INTEGER, runs INTEGER, balls INTEGER, PRIMARY KEY (match_id, player_id));"""

# --------------------------------------------------------------------------
# 4 campus placements
# --------------------------------------------------------------------------

COLLEGES = [("Nilgiri Ridge Institute of Technology", "Coimbatore", 1), ("Ganga Valley Engineering College", "Patna", 2),
            ("Sahyadri Peaks College of Engineering", "Pune", 1), ("Vindhya Range Institute of Science", "Bhopal", 2),
            ("Coromandel Coast Tech University", "Chennai", 1), ("Brahmaputra Delta Institute of Technology", "Guwahati", 3),
            ("Malwa Plateau College of Engineering", "Indore", 3), ("Konkan Shore Institute of Technology", "Nashik", 2)]
COMPANIES = [("Megh Cloudworks", "IT Services"), ("Tarang Fintech", "Fintech"), ("Ankur Agritech", "Agritech"),
             ("Vyom Aerospace", "Aerospace"), ("Saral Retail Systems", "Retail"), ("Neelkanth Infra", "Construction"),
             ("Indrayani Consulting", "Consulting"), ("Kesar Analytics", "Analytics"), ("Pravah Motors Pvt Ltd", "Automotive"),
             ("Chakra Semiconductors", "Semiconductors")]
BRANCHES = [("CSE", "CS"), ("ECE", "EC"), ("ME", "ME"), ("CE", "CE"), ("EE", "EE"), ("IT", "IT")]


def gen_placements(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    ncol, ns, nco, no = sz(kind, 4, 4, 7, 6), sz(kind, 10, 15, 40, 28), sz(kind, 5, 5, 10, 8), sz(kind, 10, 12, 50, 32)
    cols = [[i + 1, n, c, t] for i, (n, c, t) in enumerate(rng.sample(COLLEGES, ncol))]
    acol = pick_active([c[0] for c in cols], 1)
    cpool = [7.5, 8.0, 8.25, 9.1]
    studs = []
    seq = {}
    for _ in range(ns):
        br, code = rng.choice(BRANCHES if kind != "visible" else BRANCHES[:4])
        yy = rng.choice(["21", "22"])
        seq[(yy, code)] = seq.get((yy, code), 0) + 1
        cg = rng.choice(cpool) if rng.random() < P["tie"] else round(rng.uniform(5.6, 9.8), 2)
        studs.append(["%s%s%03d" % (yy, code, seq[(yy, code)]), ng.name(), br, maybe(rng, P, cg, 0.6), rng.choice(acol)])
    if kind == "visible":
        studs[3][3] = None
        studs[1][3] = studs[6][3] = 8.25
    comps = [[i + 1, n, s] for i, (n, s) in enumerate(rng.sample(COMPANIES, nco))]
    aco = pick_active([c[0] for c in comps], 1)
    placed = [s[0] for s in studs[: int(len(studs) * 0.7)]]
    ppool = [4.5, 6.0, 8.0, 12.0, 18.0]
    offers = []
    for _ in range(no):
        ctc = rng.choice(ppool) if rng.random() < P["tie"] else round(rng.uniform(3.2, 32), 1)
        offers.append([rng.choice(placed), rng.choice(aco), maybe(rng, P, ctc, 0.4),
                       ds(rdate(rng, "2024-08-01", "2025-04-30"))])
    if kind == "visible":
        offers[2][2] = offers[5][2] = 12.0
        offers[8][2] = None
    else:
        for i, e in enumerate(["2024-12-31", "2025-01-01", "2025-02-28", "2024-08-01"]):
            offers[i][3] = e
        studs[-1][4] = studs[-1][4] if kind != "h3" else 99            # orphan college
        for k in range(P["dup"]):
            offers.append(list(offers[6 + k]))                         # exact duplicate row
        if kind in ("h1", "h3"):
            studs.append([studs[0][0][:4] + "%03d" % 900, studs[0][1], studs[0][2], studs[0][3], studs[0][4]])  # same name & cgpa
        orph = [["23XX999", aco[0], 9.5, "2024-11-11"], [placed[0], 99, 14.0, "2024-10-01"],
                [placed[1], aco[1], 7.0, "2025-03-15"]]
        offers += orph[: P["orph"]] if kind == "h3" else orph[:1]
        mess_col(rng, studs, 2, P["messy"])
    return [("colleges", ["college_id", "name", "city", "tier"], cols),
            ("students", ["roll_no", "name", "branch", "cgpa", "college_id"], studs),
            ("companies", ["company_id", "name", "sector"], comps),
            ("offers", ["roll_no", "company_id", "ctc_lpa", "offer_date"], offers)]


SCHEMA_PLACEMENTS = """CREATE TABLE colleges (college_id INTEGER PRIMARY KEY, name TEXT, city TEXT, tier INTEGER);
CREATE TABLE students (roll_no TEXT PRIMARY KEY, name TEXT, branch TEXT, cgpa REAL, college_id INTEGER);
CREATE TABLE companies (company_id INTEGER PRIMARY KEY, name TEXT, sector TEXT);
CREATE TABLE offers (roll_no TEXT, company_id INTEGER, ctc_lpa REAL, offer_date TEXT);"""

# --------------------------------------------------------------------------
# 5 kirana store
# --------------------------------------------------------------------------

GROCERY = [("Toor Dal 1kg", "Pulses", 160), ("Moong Dal 1kg", "Pulses", 140), ("Basmati Rice 5kg", "Grains", 650),
           ("Sona Masoori Rice 5kg", "Grains", 420), ("Wheat Atta 5kg", "Grains", 260), ("Sunflower Oil 1L", "Oil", 150),
           ("Mustard Oil 1L", "Oil", 180), ("Glucose Biscuits", "Snacks", 10), ("Masala Chips", "Snacks", 20),
           ("Bhujia 200g", "Snacks", 50), ("Toned Milk 500ml", "Dairy", 28), ("Paneer 200g", "Dairy", 90),
           ("Curd 400g", "Dairy", 50), ("Turmeric Powder 100g", "Spices", 40), ("Red Chilli Powder 100g", "Spices", 50),
           ("Garam Masala 50g", "Spices", 60), ("Bath Soap", "Personal Care", 40), ("Coconut Hair Oil 200ml", "Personal Care", 95),
           ("Tea Powder 250g", "Beverages", 140), ("Filter Coffee 200g", "Beverages", 150)]


def gen_kirana(rng, kind):
    P = PROF[kind]
    npr, target = sz(kind, 8, 8, 18, 14), sz(kind, 13, 22, 60, 42)
    items = rng.sample(GROCERY, npr)
    prods = [[i + 1, n, c, float(p)] for i, (n, c, p) in enumerate(items)]
    prods[-3][2] = None                         # uncategorised item (every set)
    if kind == "h1":
        prods[-2][3] = None                     # new item, price not set
        prods[2][2] = None
    ap = pick_active([p[0] for p in prods], 2 if kind != "visible" else 1)
    if kind == "visible":
        days = [d("2025-03-0%d" % i) for i in (1, 2, 3, 5)]
    else:
        days = streak("2024-12-26", 6, 1, 4) + [d(e) for e in EDGE_DATES] + \
               [rdate(rng, "2024-01-01", "2025-06-30") for _ in range(6)]
    sales = []
    bill = 1001
    days_sorted = sorted(days)
    i = 0
    while len(sales) < target:
        day = days_sorted[i % len(days_sorted)] if i < len(days_sorted) else rng.choice(days_sorted)
        i += 1
        mode = rng.choices(["cash", "UPI", "card"], [40, 50, 10])[0]
        if kind == "h1" and rng.random() < 0.15:
            mode = None
        for p in rng.sample(ap, rng.randint(1, 3 if kind == "visible" else 4)):
            q = rng.choice([1, 1, 2]) if rng.random() < P["tie"] else rng.randint(1, 6)
            sales.append([bill, p, q, ds(day), mode])
        bill += 1
    sales.sort(key=lambda s: (s[3], s[0]))
    # renumber bills in date order
    remap, nb = {}, 1001
    for s in sales:
        if s[0] not in remap:
            remap[s[0]] = nb
            nb += 1
        s[0] = remap[s[0]]
    if kind == "visible":
        sales = sales[:14]
    else:
        for k in range(P["dup"]):
            sales.append(list(sales[4 + k * 3]))      # same line scanned twice
        if kind == "h3":
            sales.append([nb, 99, 2, "2025-01-15", "cash"])        # unknown product
            sales.append([nb + 1, ap[0], 0, "2025-01-15", "UPI"])  # voided line, qty 0
            sales.append([nb + 1, ap[1], 3, "2025-01-15", "UPI"])
            mess_col(rng, prods, 1, 3)
        elif kind == "h2":
            sales.append([nb, 98, 1, "2025-02-01", "card"])
    return [("products", ["product_id", "name", "category", "price"], prods),
            ("sales", ["bill_no", "product_id", "qty", "sale_date", "payment_mode"], sales)]


SCHEMA_KIRANA = """CREATE TABLE products (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);
CREATE TABLE sales (bill_no INTEGER, product_id INTEGER, qty INTEGER, sale_date TEXT, payment_mode TEXT);"""

# --------------------------------------------------------------------------
# 6 HR
# --------------------------------------------------------------------------

DEPTS = ["Engineering", "Sales", "Finance", "Human Resources", "Operations", "Marketing", "Customer Support", "Legal"]


def gen_hr(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nd = sz(kind, 5, 5, 8, 7)
    depts = [[i + 1, n] for i, n in enumerate(DEPTS[:nd - 1] + ["Legal"])]
    adepts = [x[0] for x in depts[:-1]]                       # Legal has nobody
    levels = sz(kind, [1, 2, 3, 4, 2], [1, 2, 3, 4, 5], [1, 3, 6, 12, 20, 8], [1, 2, 5, 9, 14])
    base = [5600000, 3400000, 2200000, 1400000, 900000, 600000]
    emps, prev = [], []
    eid = 101
    for lv, cnt in enumerate(levels):
        cur = []
        for k in range(cnt):
            if lv == 0:
                mgr, dept = None, None
            else:
                m = prev[k % len(prev)] if k < len(prev) else rng.choice(prev)
                mgr = m[0]
                dept = m[2] if (m[2] and rng.random() < 0.85) else rng.choice(adepts)
                if lv == 1:
                    dept = adepts[k % len(adepts)]
            if rng.random() < P["tie"]:
                sal = base[lv]
            else:
                sal = base[lv] + rng.randrange(-300000, 300001, 25000) * (1 if lv < 2 else 0.5)
            sal = int(sal)
            j = rdate(rng, "2016-01-01", "2023-12-31") if lv < 2 else rdate(rng, "2019-01-01", "2025-06-30")
            row = [eid, ng.name(), dept, mgr, sal, ds(j), maybe(rng, P, rng.choice(CITIES[:12]))]
            emps.append(row)
            cur.append(row)
            eid += 1
        prev = cur
    if kind == "visible":
        emps[6][4] = emps[7][4] = 1400000
        emps[0][6] = "Mumbai"
    else:
        for r, e in zip(emps[-5:], ["2024-02-29", "2024-12-31", "2025-01-01", "2024-03-01", "2025-03-31"]):
            r[5] = e
        if kind == "h1":
            emps[-1][4] = None                                 # salary not yet fixed
        for k in range(P["dup"]):                              # same name, different person
            src = emps[-2 - k]
            emps.append([eid, src[1], src[2], src[3], src[4], src[5], src[6]]); eid += 1
        if kind == "h3":
            emps.append([eid, ng.name(), 99, emps[1][0], 1200000, "2024-09-09", "Pune"]); eid += 1   # unknown dept
            emps.append([eid, ng.name(), adepts[0], 999, 800000, "2023-04-01", "Delhi"]); eid += 1  # manager left
            emps.append([eid, ng.name(), None, emps[0][0], 650000, "2025-01-06", None]); eid += 1   # no dept
        mess_col(rng, emps, 6, P["messy"])
    return [("departments", ["dept_id", "name"], depts),
            ("employees", ["emp_id", "name", "dept_id", "manager_id", "salary", "join_date", "city"], emps)]


SCHEMA_HR = """CREATE TABLE departments (dept_id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE employees (emp_id INTEGER PRIMARY KEY, name TEXT, dept_id INTEGER, manager_id INTEGER, salary INTEGER, join_date TEXT, city TEXT);"""

# --------------------------------------------------------------------------
# 7 trains
# --------------------------------------------------------------------------

TRAINS = [(41011, "Thar Sunrise Express", "Jaipur", "Delhi"), (41027, "Kaveri Breeze Express", "Mysuru", "Chennai"),
          (41043, "Vindhya Starlight Mail", "Bhopal", "Patna"), (41059, "Hooghly Dawn Express", "Kolkata", "Bhubaneswar"),
          (41065, "Malabar Coastline Express", "Kochi", "Mumbai"), (41071, "Nilgiri Mist Express", "Coimbatore", "Bengaluru"),
          (41087, "Godavari Night Mail", "Hyderabad", "Visakhapatnam"), (41093, "Doaba Link Express", "Chandigarh", "Lucknow")]


def gen_trains(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    ntr, nb = sz(kind, 5, 5, 8, 7), sz(kind, 14, 20, 60, 40)
    trains = [list(t) for t in TRAINS[:ntr]]
    at = pick_active([t[0] for t in trains], 1)
    peak = ["2024-10-30", "2024-10-31", "2024-11-01"]
    pnr = 4210000000
    bk = []
    for _ in range(nb):
        pnr += rng.randint(3, 97)
        age = rng.choice([8, 30, 45, 62]) if rng.random() < P["tie"] else rng.randint(1, 82)
        day = d(rng.choice(peak)) if rng.random() < 0.3 else rdate(rng, "2024-01-01", "2025-06-30")
        bk.append([str(pnr), rng.choice(at), ng.name(), maybe(rng, P, age, 0.5),
                   rng.choices(["SL", "3A", "2A"], [50, 35, 15])[0], ds(day),
                   rng.choices(["CNF", "RAC", "WL"], [65, 15, 20])[0]])
    if kind == "visible":
        bk[3][3] = None
        bk[1][3] = bk[8][3] = 34
    else:
        for i, e in enumerate(EDGE_DATES):
            bk[i][5] = e
        for k in range(P["dup"]):                               # same person, same train & date, new PNR
            pnr += 11
            src = bk[12 + k]
            bk.append([str(pnr)] + src[1:6] + ["WL"])
        if kind == "h3":
            pnr += 5
            bk.append([str(pnr), 99999, ng.name(), 40, "SL", "2025-05-05", "CNF"])     # unknown train
            pnr += 5
            bk.append([str(pnr), at[0], ng.name(), 0, "3A", "2024-12-31", "CNF"])      # infant, age 0
            mess_col(rng, bk, 2, P["messy"])
        else:
            pnr += 5
            bk.append([str(pnr), 99999, ng.name(), 27, "2A", "2025-01-20", "RAC"])
            mess_col(rng, bk, 2, P["messy"])
    return [("trains", ["train_no", "name", "from_station", "to_station"], trains),
            ("bookings", ["pnr", "train_no", "passenger", "age", "class", "travel_date", "status"], bk)]


SCHEMA_TRAINS = """CREATE TABLE trains (train_no INTEGER PRIMARY KEY, name TEXT, from_station TEXT, to_station TEXT);
CREATE TABLE bookings (pnr TEXT PRIMARY KEY, train_no INTEGER, passenger TEXT, age INTEGER, class TEXT, travel_date TEXT, status TEXT);"""

# --------------------------------------------------------------------------
# 8 e-learning
# --------------------------------------------------------------------------


def gen_elearning(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nl, target = sz(kind, 6, 10, 25, 18), sz(kind, 15, 28, 60, 45)
    last_signup = "2024-06-30" if kind != "h2" else "2024-09-30"
    learners = [[i, ng.name(), maybe(rng, P, rng.choice(STATES)), ds(rdate(rng, "2024-01-01", last_signup))]
                for i in range(1, nl + 1)]
    if kind == "visible":
        learners[2][2] = None
        learners[4][3] = learners[1][3]
    else:
        learners[1][3] = "2024-02-29"
        learners[3][2] = None
        learners[2][3] = "2024-01-31"
    active = learners[:-1]                                # last learner never starts
    rows, keep = [], []
    streak_id = active[0][0]
    if kind == "visible":
        plan = {active[0][0]: 4, active[1][0]: 4, active[2][0]: 3, active[3][0]: 2, active[4][0]: 2}
        for lid, cnt in plan.items():
            sd = d(learners[lid - 1][3])
            day = sd
            for lesson in range(1, cnt + 1):
                day = addd(day, rng.choice([1, 1, 2, 9, 31]))
                rows.append([lid, lesson, ds(day)])
        rows = rows[:15]
    else:
        for L in active:
            sd = d(L[3])
            lesson = 1
            ret = rng.uniform(0.35, 0.85)
            for m in range(7):
                if m and rng.random() > ret ** m:
                    break
                for _ in range(rng.randint(1, 3)):
                    day = add_months(sd, m) + dtm.timedelta(days=rng.randint(0, 27))
                    rows.append([L[0], lesson, ds(day)])
                    lesson += 1
                    if rng.random() < 0.08:                     # redo of the same lesson on another day
                        rows.append([L[0], lesson - 1, ds(addd(day, rng.randint(1, 5)))])
        rows = [r for r in rows if r[0] != streak_id]
        if len(rows) > target:
            rows = rng.sample(rows, target)
        sday = streak("2024-03-04", 5, 2, 3)
        keep = [[streak_id, i + 1, ds(x)] for i, x in enumerate(sday)]
        keep += [[streak_id, 9, "2024-12-31"], [streak_id, 10, "2025-01-01"], [streak_id, 11, "2025-02-01"]]
        rows += keep
        for k in range(P["dup"]):
            rows.append(list(rows[k * 2]))                      # exact duplicate row
        if kind == "h3":
            rows.append([999, 1, "2024-05-01"])
            rows.append([998, 2, "2024-05-02"])
            mess_col(rng, learners, 2, P["messy"])
        else:
            rows.append([999, 1, "2024-04-01"])
            mess_col(rng, learners, 2, P["messy"])
    rows.sort(key=lambda r: (r[2], r[0], r[1]))
    return [("learners", ["learner_id", "name", "state", "signup_date"], learners),
            ("lessons_done", ["learner_id", "lesson_id", "done_on"], rows)]


SCHEMA_ELEARNING = """CREATE TABLE learners (learner_id INTEGER PRIMARY KEY, name TEXT, state TEXT, signup_date TEXT);
CREATE TABLE lessons_done (learner_id INTEGER, lesson_id INTEGER, done_on TEXT);"""

# --------------------------------------------------------------------------
# 9 streaming
# --------------------------------------------------------------------------

TITLES = [("Paanchvi Manzil Ka Chaukidar", "series", "Comedy", "Hindi", 2024, None),
          ("Dhaba No. 9", "movie", "Drama", "Hindi", 2023, 128),
          ("Madurai Midnight Kitchen", "series", "Drama", "Tamil", 2025, None),
          ("Kolkata Kachori Club", "movie", "Comedy", "Bengali", 2024, 112),
          ("Godavari Gang Returns", "movie", "Action", "Telugu", 2025, 151),
          ("Puneri Paati Detective", "series", "Thriller", "Marathi", 2024, None),
          ("Kayal Lighthouse", "movie", "Thriller", "Malayalam", 2022, 134),
          ("Mallige Mane Mysteries", "series", "Thriller", "Kannada", 2025, None),
          ("Chandni Chowk Cyclists", "movie", "Family", "Hindi", 2021, 98),
          ("Thoothukudi Tide", "series", "Action", "Tamil", 2023, None),
          ("Hostel Room 13B", "series", "Comedy", "Telugu", 2024, None),
          ("Sundarban Signal", "movie", "Documentary", "Bengali", 2025, 76)]
PLANS = {"basic": 149.0, "standard": 299.0, "premium": 499.0}


def gen_streaming(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nu, nti = sz(kind, 6, 8, 20, 14), sz(kind, 6, 6, 12, 10)
    users = [[i, ng.name(), maybe(rng, P, rng.choice(CITIES)), rng.choice(list(PLANS)),
              ds(rdate(rng, "2023-09-01", "2025-03-31"))] for i in range(1, nu + 1)]
    if kind == "visible":
        users[3][2] = None
        tl = TITLES[:6]
    else:
        tl = rng.sample(TITLES, nti)
        if not any(t[1] == "movie" for t in tl):
            tl[0] = TITLES[1]
    titles = [[i + 1, n, ty, g, la, y, du] for i, (n, ty, g, la, y, du) in enumerate(tl)]
    eps = []
    eid = 1
    ep_plan_vis = [3, 3, 2]
    si = 0
    for t in titles:
        if t[2] != "series":
            continue
        if kind == "visible":
            seasons = [(1, ep_plan_vis[si])]
            si += 1
        else:
            seasons = [(s, rng.randint(2, 4)) for s in range(1, rng.randint(1, 2) + 1)]
        for s, ne in seasons:
            for e in range(1, ne + 1):
                eps.append([eid, t[0], s, e, rng.choice([24, 30, 45]) if rng.random() < P["tie"] else rng.randint(20, 55)])
                eid += 1
    if kind == "h3":
        eps.append([eid, 99, 1, 1, 40]); eid += 1          # episode of unknown title
    ep_by_title = {}
    for e in eps:
        ep_by_title.setdefault(e[1], []).append(e)
    au = pick_active([u[0] for u in users], 1)
    watchable = pick_active([t for t in titles], 1)
    devices = ["mobile", "tv", "laptop", "tablet"]
    nw = sz(kind, 15, 22, 60, 40)
    wh = []
    for _ in range(nw):
        t = rng.choice(watchable)
        if t[2] == "series":
            e = rng.choice(ep_by_title[t[0]])
            full, epid = e[4], e[0]
        else:
            full, epid = t[6], None
        mins = full if rng.random() < P["tie"] else rng.randint(3, full)
        wh.append([rng.choice(au), t[0], epid, ds(rdate(rng, "2024-01-01", "2025-06-30")), mins,
                   maybe(rng, P, rng.choice(devices), 0.3)])
    if kind == "visible":
        wh[2][4] = wh[9][4] = 30
    else:
        for i, e in enumerate(EDGE_DATES):
            wh[i][3] = e
        ser = next(t for t in watchable if t[2] == "series")
        for k, day in enumerate(streak("2024-08-10", 4, 1, 2)):     # binge streak
            e = ep_by_title[ser[0]][k % len(ep_by_title[ser[0]])]
            wh.append([au[0], ser[0], e[0], ds(day), e[4], "tv"])
        for k in range(P["dup"]):
            wh.append(list(wh[10 + k]))                              # rewatch logged twice
        orph = [[au[1], 99, None, "2024-09-09", 50, "mobile"], [999, titles[0][0], None, "2025-01-05", 20, "tv"],
                [au[2], 98, None, "2024-02-29", 10, "laptop"]]
        wh += orph[: P["orph"]]
    wh.sort(key=lambda w: (w[3], w[0]))
    nr = sz(kind, 10, 10, 35, 25)
    pairs = [(u, t[0]) for u in au for t in watchable]
    rng.shuffle(pairs)
    rpool = [4, 4, 5, 3]
    ratings = [[u, t, rng.choice(rpool) if rng.random() < P["tie"] else rng.randint(1, 5),
                ds(rdate(rng, "2024-01-01", "2025-06-30"))] for u, t in pairs[:nr]]
    if kind != "visible":
        ratings[0][3], ratings[1][3] = "2024-12-31", "2025-01-01"
    if kind == "h3":
        ratings.append([au[0], 99, 2, "2024-06-06"])
    subs = []
    nsub = sz(kind, 8, 10, 25, 18)
    for u in users:
        if len(subs) >= nsub:
            break
        if kind != "visible" and u[0] == users[-1][0]:
            continue                                             # never subscribed
        start = d(u[4])
        plan = u[3]
        if rng.random() < 0.45:
            end = addd(add_months(start, rng.randint(1, 8)), -1)
            subs.append([u[0], plan, ds(start), ds(end), PLANS[plan]])
            if rng.random() < 0.7:
                plan2 = rng.choice(list(PLANS))
                subs.append([u[0], plan2, ds(addd(end, 1)), None, PLANS[plan2]])
        else:
            subs.append([u[0], plan, ds(start), None, PLANS[plan]])                # still active
    subs = subs[:nsub]
    if kind == "h3":
        subs.append([999, "basic", "2024-04-01", None, 149.0])
        subs.append([subs[0][0], "premium", subs[0][2], None, 499.0])     # overlapping plan
        mess_col(rng, users, 2, P["messy"])
    elif kind != "visible":
        subs.append([users[0][0], "standard", "2024-12-31", "2025-01-30", 0.0])   # free trial month
        mess_col(rng, users, 2, P["messy"])
    return [("users", ["user_id", "name", "city", "plan", "signup_date"], users),
            ("titles", ["title_id", "name", "type", "genre", "language", "release_year", "duration_min"], titles),
            ("episodes", ["episode_id", "title_id", "season", "episode_no", "duration_min"], eps),
            ("watch_history", ["user_id", "title_id", "episode_id", "watched_on", "minutes_watched", "device"], wh),
            ("ratings", ["user_id", "title_id", "stars", "rated_on"], ratings),
            ("subscriptions", ["user_id", "plan", "start_date", "end_date", "amount"], subs)]


SCHEMA_STREAMING = """CREATE TABLE users (user_id INTEGER PRIMARY KEY, name TEXT, city TEXT, plan TEXT, signup_date TEXT);
CREATE TABLE titles (title_id INTEGER PRIMARY KEY, name TEXT, type TEXT, genre TEXT, language TEXT, release_year INTEGER, duration_min INTEGER);
CREATE TABLE episodes (episode_id INTEGER PRIMARY KEY, title_id INTEGER, season INTEGER, episode_no INTEGER, duration_min INTEGER);
CREATE TABLE watch_history (user_id INTEGER, title_id INTEGER, episode_id INTEGER, watched_on TEXT, minutes_watched INTEGER, device TEXT);
CREATE TABLE ratings (user_id INTEGER, title_id INTEGER, stars INTEGER, rated_on TEXT, PRIMARY KEY (user_id, title_id));
CREATE TABLE subscriptions (user_id INTEGER, plan TEXT, start_date TEXT, end_date TEXT, amount REAL);"""

# --------------------------------------------------------------------------
# 10 banking
# --------------------------------------------------------------------------

BRANCHES_B = ["Andheri West", "Koramangala", "Salt Lake", "Anna Nagar", "Banjara Hills", "Kothrud",
              "Civil Lines", "Navrangpura"]
LOAN_AMT = {"home": (1500000, 9000000, 100000), "car": (300000, 1500000, 50000),
            "personal": (50000, 800000, 10000), "education": (200000, 2500000, 50000)}


def emi(p, rate, n):
    r = rate / 1200
    return round(p * r * (1 + r) ** n / ((1 + r) ** n - 1))


def gen_banking(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nc, na, nl, ne = sz(kind, 6, 8, 20, 15), sz(kind, 8, 10, 30, 22), sz(kind, 6, 6, 16, 12), sz(kind, 15, 26, 60, 45)
    cpool = [750, 700, 820]
    cust = [[i, ng.name(), maybe(rng, P, rng.choice(CITIES)), "%04d" % rng.randint(0, 9999),
             maybe(rng, P, rng.choice(cpool) if rng.random() < P["tie"] else rng.randint(320, 890)),
             ds(rdate(rng, "2019-01-01", "2025-03-31"))] for i in range(1, nc + 1)]
    if kind == "visible":
        cust[4][4] = None
        cust[1][4] = cust[3][4] = 750
        cust[2][3] = "0042"
    ac = pick_active([c[0] for c in cust], 1)
    accts = []
    seen = set()
    bpool = [0, 10000, 25000, 100000]
    for _ in range(na):
        ty = rng.choices(["savings", "current", "fd"], [60, 20, 20])[0]
        while True:
            no = {"savings": "SB", "current": "CA", "fd": "FD"}[ty] + "%08d" % rng.randint(0, 99999999)
            if no not in seen:
                seen.add(no)
                break
        bal = float(rng.choice(bpool)) if rng.random() < P["tie"] else round(rng.uniform(500, 900000), 2)
        accts.append([no, rng.choice(ac), ty, rng.choice(BRANCHES_B[: 5 if kind == "visible" else 8]), bal,
                      ds(rdate(rng, "2019-06-01", "2025-05-31"))])
    if kind == "visible":
        accts[2][4] = 0.0
    lc = ac[: max(2, len(ac) - 2)]
    loans = []
    rate_pool = [8.5, 9.25, 10.5, 12.0]
    for i in range(1, nl + 1):
        ty = rng.choice(list(LOAN_AMT))
        lo, hi, st = LOAN_AMT[ty]
        rate = rng.choice(rate_pool) if rng.random() < max(P["tie"], 0.5) else round(rng.uniform(7.9, 15.5), 2)
        ten = rng.choice({"home": [120, 180, 240], "car": [36, 60], "personal": [12, 24, 36], "education": [60, 84]}[ty])
        loans.append([i, rng.choice(lc), ty, float(rng.randrange(lo, hi + 1, st)), rate, ten,
                      ds(rdate(rng, "2023-06-01", "2024-12-31")),
                      rng.choices(["active", "closed", "defaulted"], [65, 20, 15])[0]])
    if kind != "visible":
        loans[0][6] = "2024-01-31"                    # EMIs fall on month ends (Feb 29!)
        loans[1][6] = "2023-12-31"
        loans[0][7] = "active"
    else:
        loans[0][7], loans[1][7], loans[2][7] = "active", "defaulted", "closed"
    per = max(2, ne // nl)
    pays = []
    for L in loans:
        amt = float(emi(L[3], L[4], L[5]))
        start = d(L[6])
        k = per if kind != "visible" else (3 if L[0] <= 3 else 2)
        if L[7] == "closed":
            k = min(k, 3)
        for m in range(1, k + 1):
            due = add_months(start, m)
            if L[7] == "defaulted" and m >= k - 1:
                paid = None
            elif rng.random() < P["null"] * 0.5:
                paid = None
            else:
                paid = ds(addd(due, rng.choice([-2, -1, 0, 0, 0, 3, 12])))
            pays.append([L[0], ds(due), paid, amt])
    if kind == "visible":
        pays = pays[:15]
        if not any(p[2] is None for p in pays):
            pays[-1][2] = None
    else:
        if kind == "h3":
            pays.append([99, "2024-06-05", "2024-06-05", 15000.0])          # unknown loan
            loans.append([nl + 1, 999, "personal", 100000.0, 14.0, 12, "2024-04-01", "active"])
            cust.append([nc + 1, cust[0][1], cust[0][2], cust[0][3], None, "2025-05-05"])   # possible duplicate customer
            mess_col(rng, cust, 2, P["messy"])
        else:
            accts.append(["SB99999999", 999, "savings", "Kothrud", 1500.0, "2024-07-01"])
            mess_col(rng, cust, 2, P["messy"])
    return [("customers", ["customer_id", "name", "city", "pan_last4", "credit_score", "joined_on"], cust),
            ("accounts", ["account_no", "customer_id", "type", "branch", "balance", "opened_on"], accts),
            ("loans", ["loan_id", "customer_id", "type", "amount", "interest_rate", "tenure_months", "start_date", "status"], loans),
            ("emi_payments", ["loan_id", "due_date", "paid_date", "amount"], pays)]


SCHEMA_BANKING = """CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT, pan_last4 TEXT, credit_score INTEGER, joined_on TEXT);
CREATE TABLE accounts (account_no TEXT PRIMARY KEY, customer_id INTEGER, type TEXT, branch TEXT, balance REAL, opened_on TEXT);
CREATE TABLE loans (loan_id INTEGER PRIMARY KEY, customer_id INTEGER, type TEXT, amount REAL, interest_rate REAL, tenure_months INTEGER, start_date TEXT, status TEXT);
CREATE TABLE emi_payments (loan_id INTEGER, due_date TEXT, paid_date TEXT, amount REAL, PRIMARY KEY (loan_id, due_date));"""

# --------------------------------------------------------------------------
# 11 hospital (admin / billing only)
# --------------------------------------------------------------------------

DEPARTMENTS_H = ["General Medicine", "Orthopaedics", "Paediatrics", "ENT", "Dermatology", "Ophthalmology",
                 "Physiotherapy", "Dental"]
WARDS = ["General", "Semi-Private", "Private", "Day Care"]


def gen_hospital(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    npat, ndoc = sz(kind, 8, 10, 25, 18), sz(kind, 5, 5, 8, 7)
    pats = []
    for i in range(1, npat + 1):
        n, g = ng.person()
        pats.append([i, n, g, maybe(rng, P, rng.randint(1, 86), 0.4), maybe(rng, P, rng.choice(CITIES))])
    if kind == "visible":
        pats[5][4] = None
        pats[1][3] = pats[6][3] = 34
    docs = []
    for i in range(1, ndoc + 1):
        docs.append([i, "Dr. " + ng.name(), DEPARTMENTS_H[(i - 1) % len(DEPARTMENTS_H)],
                     rng.choice([5, 12, 20]) if rng.random() < P["tie"] else rng.randint(2, 30)])
    if kind == "visible":
        docs[1][3] = docs[3][3] = 12
    ap = pick_active([p[0] for p in pats], 1)
    ad = pick_active([x[0] for x in docs], 1)
    na = sz(kind, 12, 18, 60, 40)
    fpool = [300.0, 500.0, 800.0]
    appts = []
    for _ in range(na):
        st = rng.choices(["completed", "cancelled", "no-show"], [70, 18, 12])[0]
        fee = rng.choice(fpool) if rng.random() < max(P["tie"], 0.5) else float(rng.randrange(200, 1501, 50))
        if st == "cancelled" and rng.random() < 0.5:
            fee = 0.0
        appts.append([None, rng.choice(ap), rng.choice(ad), ds(rdate(rng, "2024-01-01", "2025-06-30")), st, fee])
    if kind != "visible":
        for i, e in enumerate(EDGE_DATES):
            appts[i][3] = e
        for k, day in enumerate(streak("2024-09-02", 5, 2, 2)):          # daily physio-style visits
            appts.append([None, ap[0], ad[-1], ds(day), "completed", 300.0])
        for k in range(P["dup"]):
            appts.append(list(appts[12 + k]))                             # double-booked same slot
        orph = [[None, ap[1], 99, "2024-08-08", "completed", 500.0], [None, 999, ad[0], "2025-02-14", "no-show", 500.0],
                [None, ap[2], 98, "2024-11-30", "cancelled", 0.0]]
        appts += orph[: P["orph"]]
        if kind == "h1":
            for a in appts[3:7]:
                a[5] = None                                                # fee not recorded
    else:
        appts[4][5] = 0.0
        appts[4][4] = "cancelled"
    appts.sort(key=lambda a: (a[3], a[1]))
    for i, a in enumerate(appts, 1):
        a[0] = i
    nadm = sz(kind, 5, 8, 18, 12)
    adms = []
    bpool = [25000.0, 40000.0, 12500.0]
    for i in range(1, nadm + 1):
        a = rdate(rng, "2024-01-01", "2025-06-20")
        stay = rng.randint(0, 9)
        bill = rng.choice(bpool) if rng.random() < P["tie"] else float(rng.randrange(4000, 180001, 500))
        adms.append([i, rng.choice(ap), rng.choice(WARDS), ds(a), ds(addd(a, stay)), bill])
    adms[-1][4], adms[-1][5] = None, None                                # still admitted
    if kind != "visible":
        adms[0][3], adms[0][4] = "2024-12-30", "2025-01-02"
        adms[1][3], adms[1][4] = "2024-02-28", "2024-03-01"
        adms[2][4] = adms[2][3]                                          # same-day discharge
        if kind == "h1":
            adms[-2][4], adms[-2][5] = None, None
        if kind == "h3":
            adms.append([nadm + 1, 999, "General", "2025-03-03", "2025-03-05", 9000.0])
            adms.append([nadm + 2, adms[3][1], adms[3][2], adms[3][3], adms[3][4], adms[3][5]])   # duplicate entry
    else:
        adms[1][5] = adms[2][5] = 25000.0
    nph = sz(kind, 8, 12, 40, 25)
    ppool = [150.0, 420.0, 999.0]
    ph = [[i, rng.choice(ap[:-1] if len(ap) > 2 else ap), ds(rdate(rng, "2024-01-01", "2025-06-30")),
           rng.choice(ppool) if rng.random() < P["tie"] else float(rng.randrange(60, 6001, 10))] for i in range(1, nph + 1)]
    if kind == "visible":
        ph[2][3] = ph[5][3] = 420.0
    else:
        ph[0][2], ph[1][2] = "2024-12-31", "2025-01-01"
        ph[2][3] = 0.0                                                    # fully waived
        if kind == "h3":
            ph.append([nph + 1, 999, "2024-10-10", 250.0])
            mess_col(rng, pats, 4, P["messy"])
        else:
            mess_col(rng, pats, 4, P["messy"])
    return [("patients", ["patient_id", "name", "gender", "age", "city"], pats),
            ("doctors", ["doctor_id", "name", "department", "experience_years"], docs),
            ("appointments", ["appt_id", "patient_id", "doctor_id", "appt_date", "status", "fee"], appts),
            ("admissions", ["admission_id", "patient_id", "ward", "admit_date", "discharge_date", "bill_amount"], adms),
            ("pharmacy_bills", ["bill_id", "patient_id", "bill_date", "amount"], ph)]


SCHEMA_HOSPITAL = """CREATE TABLE patients (patient_id INTEGER PRIMARY KEY, name TEXT, gender TEXT, age INTEGER, city TEXT);
CREATE TABLE doctors (doctor_id INTEGER PRIMARY KEY, name TEXT, department TEXT, experience_years INTEGER);
CREATE TABLE appointments (appt_id INTEGER PRIMARY KEY, patient_id INTEGER, doctor_id INTEGER, appt_date TEXT, status TEXT, fee REAL);
CREATE TABLE admissions (admission_id INTEGER PRIMARY KEY, patient_id INTEGER, ward TEXT, admit_date TEXT, discharge_date TEXT, bill_amount REAL);
CREATE TABLE pharmacy_bills (bill_id INTEGER PRIMARY KEY, patient_id INTEGER, bill_date TEXT, amount REAL);"""

# --------------------------------------------------------------------------
# 12 online shop
# --------------------------------------------------------------------------

PRODUCTS_S = [("Steel Pressure Cooker 5L", "Kitchen", "Neer Kitchenware", 2499), ("Non-stick Tawa", "Kitchen", "Neer Kitchenware", 899),
              ("Cotton Kurta", "Apparel", "Saanjh Apparel", 1299), ("Silk Dupatta", "Apparel", "Saanjh Apparel", 999),
              ("Running Shoes", "Footwear", "Pankh Footwear", 2999), ("Kolhapuri Chappal", "Footwear", "Pankh Footwear", 799),
              ("Bluetooth Earbuds", "Electronics", "Urja Electronics", 1999), ("Power Bank 10000mAh", "Electronics", "Urja Electronics", 1499),
              ("LED Desk Lamp", "Home", "Kesari Home", 699), ("Cotton Bedsheet Set", "Home", "Kesari Home", 1599),
              ("Aloe Vera Gel", "Beauty", "Tulsi Naturals", 299), ("Herbal Shampoo", "Beauty", "Tulsi Naturals", 349),
              ("Brass Diya Set", "Home", "Kesari Home", 499), ("Smart Watch", "Electronics", "Urja Electronics", 3999),
              ("Copper Water Bottle", "Kitchen", "Neer Kitchenware", 649), ("Denim Jacket", "Apparel", "Saanjh Apparel", 2199),
              ("Yoga Mat", "Fitness", "Kasrat Gear", 799), ("Dumbbell Pair 5kg", "Fitness", "Kasrat Gear", 1899)]
PINCODES = {"Mumbai": "400053", "Pune": "411038", "Delhi": "110054", "Bengaluru": "560034", "Chennai": "600040",
            "Hyderabad": "500034", "Kolkata": "700091", "Ahmedabad": "380009", "Jaipur": "302001", "Lucknow": "226001",
            "Kochi": "682020", "Indore": "452001"}
COUPONS = ["DIWALI10", "NEWUSER", "FLAT100"]


def gen_shop(rng, kind):
    P = PROF[kind]
    ng = NameGen(rng)
    nc, npd, no = sz(kind, 6, 8, 20, 15), sz(kind, 8, 8, 18, 14), sz(kind, 10, 15, 34, 26)
    cities = list(PINCODES)
    cust = []
    for i in range(1, nc + 1):
        c = rng.choice(cities)
        cust.append([i, ng.name(), maybe(rng, P, c, 0.5), maybe(rng, P, PINCODES[c], 0.5),
                     ds(rdate(rng, "2023-06-01", "2025-04-30"))])
    if kind == "visible":
        cust[4][3] = None
    prods = []
    for i, (n, cat, b, mrp) in enumerate(rng.sample(PRODUCTS_S, npd) if kind != "visible" else PRODUCTS_S[:8], 1):
        disc = rng.choice([0, 0.1, 0.2, 0.25])
        prods.append([i, n, cat, b, float(round(mrp * (1 - disc))), float(mrp)])
    pmap = {p[0]: p for p in prods}
    ac = pick_active([c[0] for c in cust], 2)
    apd = pick_active([p[0] for p in prods], 2)
    orders = []
    for _ in range(no):
        cp = rng.choice(COUPONS) if rng.random() < 0.35 else None
        orders.append([None, rng.choice(ac), ds(rdate(rng, "2024-01-01", "2025-06-30")),
                       rng.choices(["COD", "UPI", "card"], [30, 50, 20])[0], cp])
    if kind == "visible":
        orders[3][2] = orders[4][2]
    else:
        for i, e in enumerate(EDGE_DATES):
            orders[i][2] = e
        for day in streak("2024-10-28", 4, 2, 2):
            orders.append([None, ac[0], ds(day), "UPI", "DIWALI10"])
        if kind == "h3":
            for o in rng.sample(orders, 3):
                if o[4]:
                    o[4] = messify(rng, o[4])
            orders[-1][4] = " diwali10"
    orders.sort(key=lambda o: (o[2], o[1]))
    for i, o in enumerate(orders, 1):
        o[0] = 5000 + i
    items = []
    for o in orders:
        k = 1 if kind == "visible" and o[0] % 3 else rng.randint(1, 2 if kind in ("visible", "h2") else 3)
        for p in rng.sample(apd, k):
            price = pmap[p][4] if rng.random() < 0.8 else pmap[p][5]
            q = 1 if rng.random() < P["tie"] + 0.3 else rng.randint(2, 4)
            items.append([o[0], p, q, price])
    if kind == "visible":
        items = items[:15]
        keep = {it[0] for it in items}
        orders = [o for o in orders if o[0] in keep] if len(keep) >= 5 else orders
    else:
        items[2][3] = 0.0                                              # free gift line
        for k in range(P["dup"]):
            items.append(list(items[5 + k]))                           # same line twice
        if kind == "h3":
            items.append([orders[0][0], 99, 1, 450.0])                  # unknown product
            items.append([9999, apd[0], 1, prods[0][4]])                # unknown order
            cust.append([nc + 1, cust[0][1], cust[0][2], cust[0][3], "2025-05-01"])   # duplicate signup
            mess_col(rng, cust, 2, 3)
        else:
            mess_col(rng, cust, 2, P["messy"])
    reasons = ["damaged", "wrong size", "not as described", "changed mind"]
    nret = sz(kind, 5, 5, 12, 10)
    odate = {o[0]: d(o[2]) for o in orders}
    cand = [it for it in items if it[0] in odate]
    rets = []
    for it in rng.sample(cand, min(nret, len(cand))):
        rets.append([it[0], it[1], ds(addd(odate[it[0]], rng.randint(1, 10))),
                     maybe(rng, P, rng.choice(reasons), 0.6)])
    if kind == "visible":
        rets[1][3] = None
    elif kind == "h3":
        rets.append([orders[1][0], apd[-1], "2025-01-01", "wrong size"])   # item never in that order
        rets.append([8888, apd[0], "2024-03-01", "damaged"])
    carts = []
    ncart = sz(kind, 6, 8, 25, 18)
    for _ in range(ncart):
        carts.append([rng.choice([c[0] for c in cust]), rng.choice([p[0] for p in prods]),
                      rtime(rng, rdate(rng, "2025-01-01", "2025-06-30"), 7, 23)])
    carts[0][1] = prods[-1][0]                                          # never ordered, only carted
    carts[1][0] = cust[-1][0] if kind != "h3" else cust[-2][0]          # customer who never ordered
    if kind != "visible":
        carts.append(list(carts[2]))                                    # duplicate add
        carts.append([carts[2][0], carts[2][1], carts[2][2][:11] + "23:59:59"])
        if kind == "h3":
            carts.append([999, prods[0][0], "2025-02-02 10:00:00"])
    return [("customers", ["customer_id", "name", "city", "pincode", "signup_date"], cust),
            ("products", ["product_id", "name", "category", "brand", "price", "mrp"], prods),
            ("orders", ["order_id", "customer_id", "order_date", "payment_mode", "coupon_code"], orders),
            ("order_items", ["order_id", "product_id", "qty", "price"], items),
            ("returns", ["order_id", "product_id", "return_date", "reason"], rets),
            ("carts", ["customer_id", "product_id", "added_on"], carts)]


SCHEMA_SHOP = """CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT, pincode TEXT, signup_date TEXT);
CREATE TABLE products (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, brand TEXT, price REAL, mrp REAL);
CREATE TABLE orders (order_id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, payment_mode TEXT, coupon_code TEXT);
CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, qty INTEGER, price REAL);
CREATE TABLE returns (order_id INTEGER, product_id INTEGER, return_date TEXT, reason TEXT);
CREATE TABLE carts (customer_id INTEGER, product_id INTEGER, added_on TEXT);"""

# --------------------------------------------------------------------------
# registry
# --------------------------------------------------------------------------

FAMILIES = [
    ("food", "Food Delivery", "Customers ordering from restaurants through a food delivery app, with delivery partners.",
     SCHEMA_FOOD, gen_food, 101),
    ("upi", "UPI Payments", "Users of fictional banks sending money to each other over UPI.", SCHEMA_UPI, gen_upi, 202),
    ("cricket", "Cricket League", "A fictional T20 league: teams, players, matches and batting scorecards.",
     SCHEMA_CRICKET, gen_cricket, 303),
    ("placements", "Campus Placements", "Engineering students from fictional colleges and the job offers they received.",
     SCHEMA_PLACEMENTS, gen_placements, 404),
    ("kirana", "Kirana Store", "A neighbourhood grocery store's products and bill lines.", SCHEMA_KIRANA, gen_kirana, 505),
    ("hr", "Company HR", "Employees, departments and a multi-level reporting chain at a fictional company.",
     SCHEMA_HR, gen_hr, 606),
    ("trains", "Train Bookings", "Fictional express trains and passenger ticket bookings.", SCHEMA_TRAINS, gen_trains, 707),
    ("elearning", "E-learning", "Learners on an online course platform and the lessons they finished over several months.",
     SCHEMA_ELEARNING, gen_elearning, 808),
    ("streaming", "Streaming App", "A fictional streaming app with Indian-language movies and series, viewing history, ratings and subscriptions.",
     SCHEMA_STREAMING, gen_streaming, 909),
    ("banking", "Retail Banking", "Bank customers, their accounts, loans and monthly EMI payments.",
     SCHEMA_BANKING, gen_banking, 1010),
    ("hospital", "Hospital Admin", "Hospital front-office and billing records: patients, doctors, appointments, admissions and pharmacy bills.",
     SCHEMA_HOSPITAL, gen_hospital, 1111),
    ("shop", "Online Shop", "An online shop's customers, products, orders, returns and shopping carts.",
     SCHEMA_SHOP, gen_shop, 1212),
]


def build(fid, seed, gen):
    out, counts = {}, {}
    for k, kind in enumerate(KINDS):
        rng = random.Random(seed * 10 + k)
        tables = gen(rng, kind)
        out[kind] = "\n".join(ins(t, c, r) for t, c, r in tables)
        counts[kind] = {t: len(r) for t, c, r in tables}
    return out, counts


def dump(doc):
    lines = []
    for k in ("id", "name", "about", "schema", "visible", "hidden"):
        lines.append("%s: %s" % (json.dumps(k), json.dumps(doc[k], ensure_ascii=False, separators=(",", ":"))))
    return "{\n" + ",\n".join(lines) + "\n}\n"


def check(path):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    assert set(doc) == {"id", "name", "about", "schema", "visible", "hidden"}, path
    assert set(doc["hidden"]) == {"h1", "h2", "h3"}, path
    sets = {"visible": doc["visible"], **doc["hidden"]}
    for name, sql in sets.items():
        con = sqlite3.connect(":memory:")
        try:
            con.executescript(doc["schema"])
            con.executescript(sql)
            tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for t in tables:
                n = con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
                if n == 0:
                    raise AssertionError("%s/%s: table %s is empty" % (doc["id"], name, t))
        except Exception as e:
            raise RuntimeError("%s [%s] failed to load: %s" % (path, name, e)) from e
        finally:
            con.close()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    report = {}
    for fid, name, about, schema, gen, seed in FAMILIES:
        data, counts = build(fid, seed, gen)
        doc = {"id": fid, "name": name, "about": about, "schema": schema, "visible": data["visible"],
               "hidden": {"h1": data["h1"], "h2": data["h2"], "h3": data["h3"]}}
        path = os.path.join(OUT_DIR, fid + ".json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(dump(doc))
        report[fid] = counts
    for fid, *_ in FAMILIES:
        check(os.path.join(OUT_DIR, fid + ".json"))
    for fid, counts in report.items():
        tables = list(counts["visible"])
        print(fid)
        for t in tables:
            print("  %-18s %s" % (t, " / ".join(str(counts[k][t]) for k in KINDS)))
    print("OK: %d families written to %s and verified in sqlite3" % (len(FAMILIES), OUT_DIR))


if __name__ == "__main__":
    main()
