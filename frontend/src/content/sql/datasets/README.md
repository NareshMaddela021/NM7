# SQL practice datasets

One JSON file per dataset family. Each file has this shape:

```
{"id", "name", "about", "schema", "visible", "hidden": {"h1", "h2", "h3"}}
```

Each problem run uses a fresh SQLite database: `schema` plus ONE of `visible` / `h1` / `h2` / `h3`.
Each hidden set is a complete set of rows for every table. It replaces `visible`, it is not added to it.

- `visible`: small (5-15 rows per table), so you can check answers by eye. Has at least one NULL and one tie.
- `h1`: small and full of NULLs.
- `h2`: larger, with many exact ties (so RANK, DENSE_RANK and ROW_NUMBER give different results).
- `h3`: medium-sized, with orphan foreign keys, duplicate and near-duplicate rows, and strings with odd case or extra spaces.

All hidden sets also include boundary dates (2024-02-29, month ends, 2024-12-31 / 2025-01-01), streaks with gaps, lookup rows that nothing references, and zero amounts (never negative ones).
No FOREIGN KEY or CHECK constraints are declared.

| id | tables |
|---|---|
| food | customers, restaurants, delivery_partners, orders |
| upi | users, transactions |
| cricket | teams, players, matches, batting |
| placements | colleges, students, companies, offers |
| kirana | products, sales |
| hr | departments, employees (manager chain 5+ levels deep) |
| trains | trains, bookings |
| elearning | learners, lessons_done |
| streaming | users, titles, episodes, watch_history, ratings, subscriptions |
| banking | customers, accounts, loans, emi_payments |
| hospital | patients, doctors, appointments, admissions, pharmacy_bills (admin and billing only) |
| shop | customers, products, orders, order_items, returns, carts |

All names are fictional: people, banks, brands, restaurants, teams, grounds, colleges, companies, trains and shows.
People's names are random first-name and surname pairs from regional pools.

## Regenerate

```
python3 scripts/sql/make_datasets.py
```

The script uses only the standard library and gives the same output every time it runs.
It loads every file into sqlite3 (schema plus each data set) and raises an error if any of them fails.
Do not hand-edit the JSON. Change the generator and run it again.
