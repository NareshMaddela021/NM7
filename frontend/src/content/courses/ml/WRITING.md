# Writing the Machine learning course

This guide is for everyone who writes Machine learning course content. Follow it exactly: the tests check most of it
(`src/lib/mlcourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`, and this
course's own rules in `src/lib/mlcourse/check.js`). The course is built like Data analysis
(`content/courses/da/WRITING.md`) and Statistics (`content/courses/st/WRITING.md`); where they differ, this file says
so. The finished sample is 3.3 Gradient descent: copy its shape.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who know Python (nm7 Python course), pandas (Data analysis) and basic
statistics (mean, standard deviation, correlation), and nothing about machine learning yet. Telugu-first, long format.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** In the lesson text write the Telugu words first and the
  English term in brackets: "అడుగు పరిమాణం (learning rate)". Each step-through file has `words`, 1 to 6 entries
  `{ "te": "వాలు", "en": "gradient", "meaning": "..." }` (`te` in Telugu script, at most 60 characters).
- **Indian examples.** Where a method is used: UPI fraud checks, loan approval, telecom churn, food delivery times,
  crop yields, flat prices in a city. Describe the kind of work ("a lending app", "a telecom company"), never a real
  company, bank, app or brand.
- **Made-up names only.** People: Asha, Ravi, Priya, Kiran, Sneha, Arjun, Meena. Places and businesses: the five
  datasets' own (Kaveri Nagar, Lake View, Mango Garden, Station Road, Sitara Telecom, Godavari Stores).
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- Lesson titles are fixed: they match the video files (`content/mlcourse/videos.txt`, "<number> <title>.mp4", which
  Admin's Upload many matches). Never change a title in `order.json`, `course.json` or `videos.txt`.

## 1. The lesson order and "nothing before its lesson"

A lesson may only use what was taught in it or earlier. The course order is `content/mlcourse/order.json`. Writers
check this by hand, with this table (add a row when you finish a lesson; keep it short).

| Lesson | Teaches (may be used from here on) |
| --- | --- |
| 0.1 What is machine learning | Learning rules from data, model, training, predicting, regression vs classification in words |
| 0.2 How a model learns | Features, label, cost (how wrong, as one number), training lowers the cost, test data |
| 0.3 ML around you in India | Where ML is used; no code |
| 0.4 Your tools | numpy arrays (`np.array`, `np.mean`, `+ - * /` and `** 2` on arrays), pandas, `import sklearn`, fit / predict |
| 1.1 Features and labels | Rows are examples; `X = df[[...]]` (a table) or `df.drop(columns="label")`, `y = df["..."]` (a column); `X.shape`; number features only for now; fit / predict with the same feature columns |
| 1.2 Types of learning | Supervised (label given), unsupervised (no label; groups read and named by a person), reinforcement (rewards, running average); IDs are not features; a rule learned from labels (midpoint of two class means) |
| 1.3 Regression vs classification | Number targets vs group targets (0/1 or text is classification); average miss `mean(abs(pred - y))` for regression, share right for classification; baselines: the mean and the most common class |
| 1.4 Train, validation and test split | `train_test_split(X, y, test_size=..., random_state=..., stratify=y)`; fit on train only; choose on validation (two splits, 60/20/20); test once |
| 1.5 Overfitting and underfitting | Train score vs test score; train/test MSE with `np.mean((pred - y) ** 2)`; accuracy `np.mean(pred == y)`; underfitting (both errors high) vs overfitting (big gap); baselines `y_train.mean()` / `y_train.mode()[0]`; `DecisionTreeRegressor/Classifier(max_depth=..., random_state=0)` as a complexity knob (how a tree works is Chapter 9) |
| 1.6 Bias and variance | Bias = average prediction minus truth, variance = `np.var` of predictions over samples (`df.sample(frac=..., random_state=seed)`); MSE = bias squared + variance; more rows cure variance, a more flexible model or better features cure bias; averaging scores over several splits |
| 1.7 The ML workflow | Question, load, clean (`drop_duplicates()`, `dropna()`), split, fit, evaluate against a baseline, predict new rows built as a DataFrame with X's columns; refit on all clean rows; workflow as a function |
| 2.1 First look at a dataset | `df.shape`, `head()`, `df.info()` (Dtype, Non-Null Count), `df.describe()` (rows by name, `.loc["min", col]`), `value_counts(normalize=True)`, `count()`, class balance |
| 2.2 Missing values | `isna().sum()`, `dropna()` / `dropna(subset=[target])`, `fillna()` (median for numbers, `mode()[0]` for text, group median with `groupby().transform("median")`), `SimpleImputer(strategy="mean"/"median"/"most_frequent")` with `statistics_`, fit on train and transform test |
| 2.3 Outliers | `quantile(0.25/0.75)`, IQR, fences Q1 - 1.5 IQR and Q3 + 1.5 IQR, masks with `|` and `&`, fix, drop or `clip(lower, upper)`, fences learned on train |
| 2.4 Encoding categories | `pd.get_dummies(df, columns=[...], dtype=int, drop_first=True)`, `reindex(columns=..., fill_value=0)`, `OneHotEncoder(handle_unknown="ignore", sparse_output=False, drop="first")` with `categories_` and `get_feature_names_out()`, `np.hstack` of number and encoded columns; why numbering categories 1, 2, 3 is wrong |
| 2.5 Feature scaling | `(x - mean) / std` with `np.std`, `StandardScaler` (`mean_`, `scale_`), `MinMaxScaler` (`data_min_`, `data_max_`), fit / transform / `fit_transform`, fit on train only, transform test and new rows |
| 2.6 Pipelines | `Pipeline([(name, step), ..., ("model", ...)])`, `named_steps`, `ColumnTransformer` (`remainder`, `get_feature_names_out`, `named_transformers_`), `OneHotEncoder(handle_unknown="ignore")`, a Pipeline as a ColumnTransformer step, `select_dtypes` |
| 2.7 Data leakage | Target leakage (known at prediction time?), a near-perfect correlation as a warning sign, `duplicated()` / `drop_duplicates()` before the split, fit every step on the training rows only (Pipeline), counting test rows also in train with `merge` |
| 3.1 Line of best fit | `price = w * x + b` (slope, intercept); `LinearRegression().fit(X, y)` with X a table (`df[[...]]` or `reshape(-1, 1)`); `coef_[0]`, `intercept_`; `predict` on a DataFrame with the same columns |
| 3.2 Cost function | Error = prediction - actual; MSE = `np.mean((pred - y) ** 2)` (no 1/2); `mean_squared_error(y_true, y_pred)`; the cost as a bowl over w; train vs test MSE; a mean-price baseline |
| 3.3 Gradient descent | Gradients `dw`, `db`; update with a learning rate; iterations; stopping when the cost settles; scaling first; `SGDRegressor(random_state=0)` in a Pipeline |
| 3.4 Multiple linear regression | several columns in X; `zip(cols, coef_)` (one weight per column, others held fixed); compare weights only after `StandardScaler` (`named_steps`); locality through `pd.get_dummies` or `OneHotEncoder` in a `ColumnTransformer`; choosing features by test MSE |
| 3.5 Polynomial regression | x squared as a new column (`np.column_stack([x, x ** 2])`), `PolynomialFeatures(degree=d, include_bias=False)`, `get_feature_names_out`, interaction terms, `Pipeline([PolynomialFeatures, LinearRegression])`, choosing the degree on validation/test rows, high degrees overfit and go wild outside the data |
| 3.6 Assumptions and residuals | Residual = actual - predicted (opposite sign of the 3.2 error); outliers by abs(residual) > 2 * std; the five assumptions (linearity, independent errors, constant spread, roughly normal residuals, no near-copy features); smile/funnel checks; `df[cols].corr()` for multicollinearity; grouping residuals by an unused feature |
| 3.7 Regression metrics | MAE, MSE, RMSE (`np.sqrt`), R squared (1 - ss_res / ss_tot), adjusted R squared, MAPE; `mean_absolute_error`, `mean_squared_error`, `r2_score`, `mean_absolute_percentage_error`, `model.score`; a mean-price baseline from the training rows; report on test rows |

Conventions every lesson keeps (3.3 depends on them):

- **Cost** is the mean squared error with no 1/2: `np.mean((w * x + b - y) ** 2)`. So the gradients are
  `dw = 2 * np.mean(error * x)` and `db = 2 * np.mean(error)` with `error = w * x + b - y`. 3.2 must define the cost
  this way.
- In hand-written examples the area is in thousands of square feet (`x = area_sqft / 1000`) so the numbers stay small.
- pandas 3 (also in the browser) gives text columns the dtype `str`, not `object`: never test `dtype == object`; use
  `pd.api.types.is_numeric_dtype`.
- In a generated `sms.csv`, quote any text that contains a comma, or `pd.read_csv` fails.
- A model or split that shuffles always gets `random_state` (0 in examples, 42 for `train_test_split` in assignments,
  or what the task says).

## 2. The course datasets (`content/mlcourse/datasets.json`)

Five small made-up datasets, used across the whole course so students meet the same columns again and again. Each has
a file name, the meaning of every column, its target and a 20-row sample. Practice problems make their own rows with
the **same file name and the same columns** (a subset is fine; checked), so a student who learnt `flats.csv` once
can read any flats problem.

| File | Rows are | Columns | Target |
| --- | --- | --- | --- |
| `flats.csv` | Flats for sale in one city | `area_sqft, bedrooms, age_years, locality, price_lakh` | `price_lakh` (regression) |
| `loans.csv` | Personal loan applicants | `age, income_lakh, loan_lakh, credit_score, years_employed, defaulted` | `defaulted` 0/1 |
| `churn.csv` | Sitara Telecom customers | `tenure_months, monthly_bill, data_gb, complaints, plan, churned` | `churned` 0/1 |
| `customers.csv` | Godavari Stores customers | `customer_id, age, annual_income_lakh, spend_score, visits_per_month` | none (clustering) |
| `sms.csv` | SMS messages | `label, text` | `label` spam / ham |

Data note: every value is made up, generated with a fixed seed so it looks real (bigger flats cost more, Station Road
is cheaper than Lake View, low credit scores default more, customers with more complaints churn more, spam talks about
prizes and links). Localities are Kaveri Nagar, Lake View, Mango Garden and Station Road. Prices, incomes and loans are in lakh rupees,
bills in rupees. A problem may add a missing value or an outlier on purpose
when its lesson is about them (2.2, 2.3); say so in the prompt.

## 3. Where things live

| What | File |
| --- | --- |
| Course order (Start here, chapters, lessons, numbers, exam rules) | `content/mlcourse/order.json` |
| The 96 video file names | `content/mlcourse/videos.txt` |
| The five datasets | `content/mlcourse/datasets.json` |
| Step-through (Understand) and new words | `content/courses/ml/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/ml/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/mlcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/ml/quizzes/ml-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 to 0.4, four videos with read-along pages) | `content/mlcourse/start/*.json` |

Chapter 0 of the syllabus is Start here: 0.1 to 0.4 are videos with a read-along page, no practice and no quiz. Then
Chapters 1 to 20, 92 lessons (96 video slots in all). Lesson ids are `ml-<chapter>-<n>` (`ml-3-3` is 3.3 Gradient
descent). There is no quick check and there are no grand assignments. A lesson is finished when its course file has
`"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz id
(`"quiz": "ml-q<n>"`) to that chapter in `content/courses/ml/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course ml` so the server knows the new lessons.

## 4. Lesson anatomy (every lesson, in this order)

1. **Intro card** (course file `intro`): a picture (`caption`), a one-line `example`, the `name` and a one-line
   `definition`, and `usedIn` with Indian uses.
2. **Watch**: the video (until it is uploaded, the step-through stands in).
3. **Understand** (step-through, 4 to 7 steps). Together the steps cover: what it is (picture), why it is needed,
   where it is used (Indian examples in the text), how it works step by step (code steps), 2 to 3 worked examples
   with numpy or scikit-learn code that the frames explain line by line, one `guess` step (the check question), one
   `mistake` step (the common mistake and its fix), and the last step names the idea. Then `keyPoints` and `recap`.
4. **Cheat sheet** and **5-question quiz** (extras).
5. **Practise**: 10 problems, 4 Easy, 4 Medium, 2 Hard.
6. **Assignment**: 1 bigger problem (Medium or Hard) that joins this lesson with earlier ones, usually a small
   end-to-end task on a course dataset (read, clean, split, fit, score).

Difficulty mix inside the 10: Easy = one idea, a few lines, a formula or one scikit-learn call. Medium = a loop, two
ideas together, or a decision from numbers. Hard = a small workflow (split, pipeline, compare) with careful output.

## 5. Practice: Python programs with numpy, pandas and scikit-learn, on CSV files

Every practice problem and assignment is a Python program with `"packages": ["numpy", "pandas", "scikit-learn"]`
(pandas always; the other two as needed). The browser's Python (Pyodide: numpy 2.4, pandas 3.0, scikit-learn 1.8)
loads them before the program runs (`lib/coding/engine-coding.js`, `PACKAGE_SETUP` in `lib/coding/harnessStdio.js`).
The practice screen is the same unified coding layout as every course: Description (with 3 worked examples),
Tutorial, Hints, Discuss, My submissions, Run and Submit.

- The data is a course CSV in the test's `files` (`{ "flats.csv": "area_sqft,...\n..." }`), written into the
  program's folder before it runs. The program reads it with `pd.read_csv("flats.csv")` and prints its answer.
  **Every test has its own file** with other rows (other sizes, ranges, edge cases), so a program that prints a fixed
  answer fails the hidden tests (checked: printing the first example's answer must fail). The problem's `files` are
  the first test's.
- **Numbers with decimals need a `tolerance`** (absolute, for example `0.01` when the task prints 2 decimals, `0.1`
  for 1 decimal): a printed number within it of the expected one still passes, so the last digit may differ between
  numpy versions or the order of a sum. Words, labels and line counts must still match exactly. The checker refuses a
  problem whose output has decimals and no tolerance. Say the rounding in the prompt ("2 decimals, f\"{x:.2f}\"").
- **Random models get `random_state`.** Any split or model that shuffles (`train_test_split`, `SGDRegressor`, forests,
  `KMeans`, ...) must be given `random_state` in the solution and in the prompt (checked), so every run prints the
  same thing. Choose test data where the answer does not sit on a knife edge (a decision far from its threshold).
- Print plain values: `round(x, 2)`, f-strings, `int(n)`. Never print a dtype, a Series' `Name: ..., dtype` line, a
  numpy repr (`np.float64(3.0)`), `nan` or `inf` (all checked).
- Imports: numpy, pandas, scikit-learn and the Python standard library only (checked). The solution starts
  `import pandas as pd`.
- Problem fields are the Data analysis course's (see `content/courses/da/WRITING.md` section 2), plus `tolerance`.
  Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `3.3.1` ... `3.3.10`, the assignment
  `Assignment 3.3`. At least 5 tests (we write 6), the first 3 are the examples, each with a `why` that walks through
  the numbers. Hints: idea, approach, outline. Tutorial: 2 to 6 steps and a why. A `mistake` (text, why).
- **Every number is computed by running code**, never typed: write a generator script that builds the rows, runs
  the solution on each test and fills `out` and the example `why` texts.
- `lib/mlcourse/solutions.test.js` runs every solution, starter and "printed answer" in python3 with numpy, pandas 3
  and scikit-learn and the same harness as the browser (skipped where python3 lacks them; install scikit-learn 1.8 to
  run it). The solution must pass every test; the starter and a printed first answer must fail.

## 6. The step-through (`content/courses/ml/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Every step is
`"program": true`: `prompt` is the code (the data built inline with `np.array` or `pd.DataFrame({...})` so it is on
screen; at most 40 lines) and `answer` what it really prints (the generator runs it). `frames` and `revealFrames` are
written by `node scripts/ml-steps.mjs <id>`; never by hand. Step text at most 700 characters: explain the code line by
line there.

## 7. Cheat sheet and quiz (`content/courses/ml/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4
options, one right answer (vary its position) and an `explain`. **A cheat sheet example never solves a practice
problem of the same lesson**: use other variable names and other data (for example rent instead of price), and keep
examples short pieces, not whole programs. This is checked twice: `lib/lessons/cheatSheetLeak.test.js` (no example
shares most of its code with a solution) and `lib/mlcourse/solutions.test.js` (each example is run against every
problem and must fail).

## 8. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "ml-q3", "course": "ml", "chapter": 3, "title": "Chapter 3 quiz: Linear regression",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.ml-q3`. Until a
  chapter's quiz is written, the chapter lists no quiz and the course page shows it as coming soon.
- The final exam (`content/courses/ml/exam.json`, added with the question bank): it opens only when every chapter is
  done, 85% to pass, 3 tries, 24 hours between. Passing it earns the course certificate.

## 9. Checks

```
node scripts/ml-steps.mjs
npx vitest run src/lib/mlcourse src/lib/lessons/cheatSheetLeak.test.js src/pages/me/courses/mode/MlCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course ml && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_mlcourse.py
```
