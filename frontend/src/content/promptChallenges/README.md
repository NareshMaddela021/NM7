# Prompt challenges: data format

Practice > Prompt challenges (`/me/practice/prompt-challenges`). A student writes a prompt for a work task, sees its
exact token count and checks it against a checklist. Free: no AI or LLM is called anywhere, no API key, no cost.

Everything about a role is data in this folder. Adding a role needs no code: write its file, mark it live in
`roles.json`, run the script, run the tests.

## Files

- `roles.json`: the 15 roles in display order, `{ "id", "title", "status": "live" | "later" }`. A `later` role shows
  as Coming later on the roles page.
- `<role id>.json`: one file per live role (for example `data-analyst.json`).
- `../../lib/promptChallenges/parity.json`: shared scoring cases run by both the browser and the server tests.
- `backend/app/prompt_challenges/keys.json`: the server's copy of what scoring needs. Generated, never edited.

## A role file

```json
{
  "role": "data-analyst",
  "title": "Data Analyst",
  "line": "One sentence for the role card.",
  "challenges": [ ...50 challenges... ]
}
```

Each role has exactly 50 challenges: 20 `easy`, 20 `medium`, 10 `hard`, in that order. Ids are
`<role prefix>-<e|m|h><two digits>`, unique across all roles (for example `da-e01`, `ai-h10`). Use a short prefix
per role and keep it for good: results and points are stored by id.

## A challenge

| Field | What it is |
| --- | --- |
| `id`, `level` | as above |
| `title` | short, plain, says the task (for example "Sort support emails in one line") |
| `company` | always a made-up company, written "Name (a made-up ...)" |
| `scenario` | the work situation in 1 to 3 sentences |
| `output` | the required output shape, in words |
| `outputExample` | optional: one example of a good output |
| `samples` | exactly 2 sample inputs, shown to the student |
| `hidden` | exactly 6 more inputs of the same kind. Not shown: the page says "6 more inputs like these are used when Run on AI arrives". |
| `mustHaves` | exactly 5, see below |
| `reference` | a short, strong prompt that meets all 5 must-haves. Shown only after the student reaches 90. |
| `refTokens` | the reference prompt's token count. Written by the script; never typed by hand. |

All content is original and made up: companies, people, numbers, emails (use example.com), phone numbers (use
9000000000-style numbers). Never copy from an outside site. Never use a real brand. No emojis, arrows or symbol
characters anywhere (the noEmoji test fails the build).

## Must-haves and concept groups

```json
{
  "id": "labels",
  "text": "Lists the four labels",
  "hint": "List the labels: Billing, Technical, Account, Other.",
  "concepts": [["billing", "payment"], ["technical", "tech", "bug"], ["account"], ["other"]]
}
```

- `id`: unique inside the challenge. `text`: what the student sees as met or missed. `hint`: shown when missed; it
  says what to add, without giving the whole answer away.
- `concepts`: a list of concept groups. The must-have is met when **every** group is found in the prompt. A group is
  found when **any** of its synonyms is.
- A synonym can be one word or a phrase. Matching ignores case, punctuation, accents and word order, reads one to
  ten as digits, and compares light word stems (labels, labelled, labelling all match label; summarise matches
  summarize). A phrase matches when all its words appear within (its length + 3) words of each other, in any order.
- Write generous synonym lists: every way a student might say it. Negations are not understood ("do not use JSON"
  still contains json), so avoid groups that a "do not" sentence would meet by accident.
- Contractions split into words: "don't invent" becomes "don t invent", which does not match "do not invent". Add
  both spellings.
- A generic prompt ("Please help me with this task and do a good job.") should meet none of the 5.

## Score

Score out of 100 = checklist 75 + fewer tokens 25 (`lib/promptChallenges/scoring.js`, copied line by line in
`backend/app/prompt_challenges/match.py`).

- Checklist: 15 points per must-have met.
- Fewer tokens: `round(25 x min(1, refTokens / tokens) x met / 5)`. Full 25 at or below the reference length, then
  in proportion as the prompt grows (1.25x keeps 20, 2x keeps 12.5), scaled by the share of must-haves met so a tiny
  prompt that misses the point gets nothing. Rounding is half up in both languages.
- 90 or more for the first time: +10 practice points, once per challenge (server side, `points_rules.PROMPT`).

Tokens are counted in the browser with gpt-tokenizer (MIT licence, cl100k_base encoding), loaded only on the
challenge page. The server cannot run that tokenizer, so it never accepts a count below a lower bound of the same
encoding (each run of letters is at least one token).

## Adding a role (later PRs)

1. Write `<role id>.json` with 50 challenges as above.
2. Set its `status` to `live` in `roles.json`.
3. `cd frontend && node scripts/prompt-challenges.mjs` (sets every `refTokens`, formats the files, writes
   `backend/app/prompt_challenges/keys.json`).
4. Run `node_modules/.bin/vitest run src/lib/promptChallenges` and the backend test
   `pytest --noconftest tests/test_prompt_challenges.py`. They check the schema (5 must-haves, 2 samples, 6 hidden,
   20/20/10), that every reference prompt scores 90 or more, that `refTokens` and `keys.json` are up to date, and the
   no-emoji rule.
