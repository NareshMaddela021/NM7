# Writing the NLP course

This guide is for everyone who writes NLP course content. Follow it exactly: the tests check most of it
(`src/lib/nlcourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`, and this
course's own rules in `src/lib/nlcourse/check.js`). The course is built like Deep learning
(`content/courses/dl/WRITING.md`) and Machine learning (`content/courses/ml/WRITING.md`); where they differ, this file
says so. The finished sample is 2.2 TF-IDF: copy its shape and depth.

The source of every lesson is the video script (`nlp-lessons.md`, one section per video: the exact voice lines, code,
tables and numbers). Pages and videos must match: teach the same examples and numbers, with a bit more detail, never
word for word.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who know Python (nm7 Python course) and the machine learning basics
(nm7 Machine learning course: features and labels, train and test, logistic regression, overfitting), and nothing
about language processing yet. Telugu-first, long format.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Telugu leads every sentence** of the step text. Every sentence starts in Telugu; English appears only for
  technical words. Never write an English sentence followed by its Telugu in brackets. A step's text opens with a
  Telugu sentence. Practice questions, quizzes, key points and the recap are in English (as in Machine learning and
  Deep learning), and their examples may be Telugu or Tenglish text.
- **Every new word: Telugu first, then the English term.** In the lesson text write the Telugu words first and the
  English term in brackets: "పద పౌనఃపున్యం (term frequency)". Each step-through file has `words`, 1 to 6 entries
  `{ "te": "అరుదుతనం", "en": "inverse document frequency", "meaning": "..." }` (`te` in Telugu script, at most 60
  characters).
- **Indian examples.** Where a method is used: complaint desks of a shopping or food app, a college notice board and
  its search box, news apps in Telugu, shop bills for accounts, farmers' help lines by voice, bank and electricity
  office messages, railway announcements, resumes for a fresher job. Describe the kind of work ("a shopping app", "a
  college website"), never a real company, bank, app or brand (the tool names of section 8 are fine).
- **Made-up names only.** People: Asha, Ravi, Priya, Kiran, Sneha, Arjun, Meena, Sita, Anil. Shops and places: the
  datasets' own (Sri Balaji Electricals, Kaveri Textiles, Station Road Mobiles, Lake View Hardware, Mango Garden
  Stationery; "a made-up college"; "a made-up shopping app"). City names (Hyderabad, Vijayawada, Guntur) may appear as
  places in sentences.
- No emojis, no arrows (`->`, `=>` or the arrow sign), no check marks, no links out of nm7. Plain hyphens only. Write
  "A then B" or "A gives B", also in code comments and printed output.
- **Telugu text shows in the Noto Sans Telugu web font** everywhere on the site, inside code blocks and the code
  editor too (`styles/tokens.css --font-mono` and every code font stack end with it; `src/styles/teluguFont.test.js`
  checks). Write Telugu in code and output as it is, never as escapes, except inside a regex range
  (`[\u0C00-\u0C7F]`).
- Lesson titles are fixed: they match the video files (`content/nlcourse/videos.txt`, "<number> <title>.mp4", which
  Admin's Upload many matches). Never change a title in `order.json`, `course.json` or `videos.txt` (checked against
  the syllabus).

## 1. Numbers must match the videos

The videos were recorded separately, some with real runs of spaCy, scikit-learn, sentence-transformers, NLLB, T5,
Whisper and MMS. Where a lesson's text reports a result, it reports the video's number, as the video's result
("వీడియోలో నిజంగా నడిపినప్పుడు ..."), never a new number, including the honest failures below. Anything not measured in
a video is labelled as an example ("ఉదాహరణకు", "an example"). Practice problems compute their own numbers on the
course data, and those numbers are whatever the generator prints.

| Lesson | The video's result (use exactly) |
| --- | --- |
| 0.3 Your tools | `"Order 45821 delivered on Monday"` has 5 words; `re.findall(r"\d+", text)` gives `['45821']`; spaCy lemmas of "The boys were playing games": the, boy, be, play, game; `len("ఫోన్ బాగుంది")` is 12 |
| 1.1 Finding patterns with regular expressions | On "Order 45821 delivered on 12-03-2026. Call 9876543210. Paid Rs. 1,250": `\d+` gives 45821, 12, 03, 2026, 9876543210, 1, 250; `[6-9]\d{9}` gives 9876543210; the date and amount patterns give 12-03-2026 and 1,250; `r"\S+@\S+"` takes ravi@shop.in with the full stop after it |
| 1.2 Splitting into words and sentences | spaCy cut "Dr. Rao didn't like the 5G phone." into Dr. / Rao / did / n't / like / the / 5 / G / phone / . (it split 5G); cutting at ". " gave four pieces for two sentences; `doc.sents` gave the two right sentences |
| 1.3 Stop words, stemming and lemmatisation | spaCy's stop words removed this, is, not, at, all from "this phone is not good at all", leaving "phone good"; stems (real): playing play, plays play, studies studi, university univers, universe univers; lemmas (real): boys boy, were be, playing play, feet foot, better well (should be good) |
| 1.4 Cleaning Telugu and Tenglish | `\w+` cut వర్షం పడింది into వర, ష, పడ, ద; `[\u0C00-\u0C7F]+` keeps whole words; the clean rules turn bagundi, baagundi, bagundhi, bagundiii into bagundi (count 4); clean("Chaalaaa  bagundhi") is "chala bagundi" |
| 2.1 Bag of words | Reviews "food super food", "food cold", "delivery late": vocabulary cold, delivery, food, late, super; counts [0 0 2 0 1], [1 0 1 0 0], [0 1 0 1 0]; "food late refund" gives [0, 0, 1, 1, 0] (refund ignored); "good not bad" and "bad not good" both [1, 1, 1]; 10,000 reviews x 20,000 words = 200 million boxes |
| 2.2 TF-IDF | By hand on "the food is good", "the food is cold", "the delivery is late": TF of good 1 / 4 = 0.25; IDF the 0, food ln(3 / 2) = 0.41, good ln(3) = 1.10; TF x IDF the 0, food 0.10, good 0.27. Log: 10 of 10 gives 0, 1 of 10 gives 2.3, 1 of 1,000,000 gives 13.8. scikit-learn (real): the new message "naa refund raledu" scores 0.85 with "refund inka raledu", 0.33 with "order inka raledu", 0 with the other three; scikit-learn's numbers for the first review: the 0.39, food 0.50, good 0.66. The default `TfidfVectorizer` cuts వర్షం to వర; `token_pattern=r"\S+"` keeps వర్షం |
| 2.3 N-grams | "service not good" and "service good not bad" with `ngram_range=(1, 2)` give 9 columns; letter pieces of bagundi: bag, agu, gun, und, ndi; of bagundhi: bag, agu, gun, und, ndh; column sizes 20,000 / 200,000 / 600,000 are typical sizes (an example) |
| 2.4 Text similarity | Jaccard {phone, good} and {phone, bad} = 1 / 3 = 0.33; edit distances cat bat 1, refnd refund 1, bagundi bagundhi 1, kitten sitting 3; `difflib.get_close_matches("refnd", ...)` gives refund; cosine [2, 1, 0] with [4, 2, 0] 1.00, with [1, 1, 1] 0.77, with [0, 0, 3] 0.00; Jaccard {bus, late, today} and {bus, late} = 0.67 |
| 3.1 News topic classifier | 240 made-up headlines, 60 per topic, only 109 different; new headlines: politics 0.83, business 0.91, films 0.61; **100 percent on its own headlines but 9 of 12 (75 percent) on 12 fresh ones** |
| 3.2 Reading the mistakes | The three wrong ones (real): "wicket keeper retires from test cricket" called films, "film star joins a political party" called films, "minister watches the final match" called cricket; top words films: film, movie, sequel; business: company, factory; cricket: the, match, squad; fixes: 9 of 12, then 10 of 12 without words like "the", still 10 of 12 with 10 mixed headlines added ("film star joins a political party" fixed, "movie on a cricket captain announced" newly wrong) |
| 4.1 Parts of speech | "I will BOOK a ticket": VERB; "I read a BOOK": NOUN (real); in "Ravi quickly booked a blue auto" quickly ADV, booked VERB, blue ADJ, auto NOUN and Ravi NOUN (should be PROPN) |
| 4.2 Finding names, places and dates | "Virat Kohli scored 82 runs in Hyderabad on Sunday" (real): Virat Kohli PERSON, 82 CARDINAL, Sunday DATE, **Hyderabad ORG (wrong: a city)**; "Sita joined <a real company> in Vijayawada on 5 March 2026": **Sita missed**, the company ORG, Vijayawada GPE, the date DATE (the pages write the made-up Kaveri Textiles for the company; Apple stays only in the fruit example below); "Apple prices rose in Guntur market": Apple ORG (it is the fruit), Guntur GPE; person names found 1 of 2 |
| 4.3 Pulling details from a bill | The bill (made up) gives {'no': 'SB-1042', 'date': '14-02-2026', 'total': '3,422.00'}; "Grand Total 3,422" and "TOTAL: Rs 3422.00" found nothing with the first pattern and were found with `total\D*([\d,]+(?:\.\d\d)?)` and `re.I`; 2,900.00 + 18 percent tax = 3,422.00 |
| 5.1 Topic modelling | NMF on 120 messages (real): "food taste cold bad super", "delivery late rider order rude", "money payment cut refund failed"; LDA mixed "food money taste refund super"; delivery 45 percent, money 35 percent, food 20 percent are example numbers |
| 5.2 Grouping similar messages | On 9 messages (real): the food group came out clean, delivery and refund got mixed up |
| 6.1 Keyword search | `rank_bm25` on six college notices (real): "exam fee date" put "last date for exam fee payment" first with 2.78; "money for hostel": hostel fee 1.39, exam fee 0.63; cash, libary and పరీక్ష scored 0. The video's six notices are not in the script, so the page's by-hand BM25 on its own 8 notices prints 2.88 and 1.78 beside the video's numbers, each labelled (same order) |
| 6.2 Search by meaning | `paraphrase-multilingual-MiniLM-L12-v2` (real): library 0.87, money for hostel room 0.86, hostel fee ela kattali 0.86, college bus eppudu vastundi 0.54 (all right); Telugu letters 0.30 and 0.38 (right but unsure); best biryani in town 0.14 (say not sure), canteen food rates 0.40 gave the hostel fee (wrong); "food is great" and "the meal was excellent" 0.75, "phone is good" and "phone is not good" 0.71 |
| 6.3 Measuring search quality | A yes no yes no no, B no no yes yes yes: precision at 3 A 0.67, B 0.33; recall at 3 A 1.0 (2 of 2), B 0.33 (1 of 3); MRR of 1, 1/3, 1/2, 0 is 0.46; no yes no no gives 0.5 |
| 7.1 Summarising | TF-IDF sentence scores (real) 2.41, 2.20, 1.96, 2.00, 2.79, keeping sentences 1 and 5; T5 small wrote "the lab has 60 computers and fast internet. students can use the lab from 9 am to 8 pm." (true, but the main news is missing) |
| 7.2 Translation | NLLB (real): ఫోన్ చాలా బాగుంది "The phone is great.", నా డబ్బు ఇంకా రాలేదు "My money hasn't arrived yet.", రేపు వర్షం పడుతుంది "It's going to rain tomorrow."; Where is my order? నా ఆర్డర్ ఎక్కడ ఉంది?, The exam is on Monday. పరీక్ష సోమవారం ఉంది.; **it breaks proverbs**: తల ప్రాణం తోకకు వచ్చింది "head came to life on the tail", Break a leg! ఒక లెగ్ విచ్ఛిన్నం!, and "phone chala bagundi" came back unchanged |
| 7.3 Models for Telugu and Hindi | Pieces (real), mBERT / MuRIL / XLM-R: ఫోన్ చాలా బాగుంది 6 / 6 / 3, phone chala bagundi 6 / 4 / 4, फोन बहुत अच्छा है 6 / 4 / 4 |
| 8.1 Speech to text | Whisper on our Telugu voice (real): tiny wrote English letters, half right; small wrote Hindi letters; medium **poor Telugu that repeats itself**; with `task="translate"` medium **translated to English well**: "Hello, my payment got cut but I didn't get the order. Please give me my money back."; "my order has NOT come" heard as "my order has come": WER 1 / 5 = 0.20; "bus is late today" heard as "bus is late": 0.25 |
| 8.2 Text to speech | `facebook/mms-tts-tel` (real): **it silently skipped the English word** in "మీ order రేపు వస్తుంది" (ఆర్డర్ in Telugu letters was read) and **the digits** in "బిల్లు 1250 రూపాయలు" (వెయ్యి రెండు వందల యాభై in words was read) |
| 9.1 Project - complaint sorter | 30 made-up training messages (10 per team), 12 fresh test messages: TF-IDF words 8 of 12, TF-IDF letters 8 of 12, embeddings 11 of 12 (**8 of 12 to 11 of 12**); the one mistake "taste asalu baledu" (quality) called delivery at 0.47, the only message under the 0.5 line |
| 9.2 Project - resume and job matcher | TF-IDF (real): Asha 0.27, Ravi 0.06, Meena 0.00, Kiran 0.69, reproduced exactly by the step with the video's texts (`resumes.csv` rows 1 to 4, `TfidfVectorizer(stop_words="english")` fitted on the job and the four resumes in that order); embeddings: Asha 0.52, Ravi 0.26, Meena 0.54, Kiran 0.72; the repeat share over 0.4 flags Kiran (12 words, 7 different: 0.42) |
| 9.3 Project - voice note helper | **Three clean clips** made in a quiet place: saree not arrived delivery 0.76, payment cut no order refund 0.91, mixer not working quality 0.72: **3 of 3**; writing Telugu first, then sorting: 1 of 3. Never claim more than three clean clips show |
| 9.4 NLP interview questions | The projects' own numbers: 8 of 12 to 11 of 12 (9.1) |

## 2. The resume matcher rule (9.2) and privacy

- The tool only sorts the pile; it never says no to anyone. A person reads and decides. Say it in the step text, the
  recap, the cheat sheet and the assignment.
- Name, photo, age, gender, village, religion and caste are removed before any score; the model never sees them.
  `resumes.csv` has name, age and gender only so a problem can drop them first; religion and caste are never
  collected, not even as made-up values.
- Never train on who was hired in the past (old unfairness becomes a new rule).
- Messages and voices are private: hide phone numbers and names (1.1, 4.2) before sharing data; ask before recording a
  voice and delete it when done (8.1, 9.3); never copy a real person's voice without written permission (8.2).
- A medicine label or anything about health goes to a person before it is printed (7.2). Danger words (gas, fire,
  blood) go to a person at once (9.3).

## 3. The lesson order and "nothing before its lesson"

A lesson may only use what was taught in it or earlier. The course order is `content/nlcourse/order.json`. This table
says what each lesson teaches (may be used from there on). When you write a lesson, keep to it; if a lesson teaches
more or less, change its row in the same pull request. "Read only" means code shown to read with the Google Colab note
(section 8), never run in practice.

| Lesson | Teaches (may be used from here on) |
| --- | --- |
| 0.1 What is NLP | NLP = computers working with human text and speech; five kinds of work (sort, find, search, change, listen); why language is hard (one word two meanings, sarcasm, many spellings); raw text, clean, numbers, model; no code |
| 0.2 NLP around you in India | Where NLP is used (keyboard, email spam, maps, captions, shopping search); 22 official languages, voice, Tenglish; where it still fails (dialects, sarcasm, noise); privacy: remove names and numbers; no code |
| 0.3 Your tools | re, scikit-learn, spaCy, Hugging Face, Colab (the right tool for the job); plain Python `lower()`, `split()`, `len()`; `re.findall(r"\d+", text)`; Python keeps Telugu (`split()` works, `len` counts letters and signs); `!pip install` and the spaCy download line read only; practice here is plain Python in the browser; the six steps |
| 1.1 Finding patterns with regular expressions | Raw strings; `\d \w \s . [abc] [6-9]`, `+ * ? {n} {m,n}`; `re.findall`, `re.search` and `group(1)`, `re.sub`; groups `( )`; greedy `.*` and lazy `.*?`; the Indian mobile `[6-9]\d{9}`, PIN `[1-9]\d{5}`, date `\d{2}-\d{2}-\d{4}`, amount `Rs\.? ?([\d,]+)`, email `\w+@\w+\.\w+`; hiding numbers with `[PHONE]`; testing a pattern on ten examples; regex finds shape, not meaning |
| 1.2 Splitting into words and sentences | Tokens and tokenising; `str.split()` leaves punctuation glued ("it," is not "it"); `re.findall(r"\w+", text.lower())` for English and Tenglish (Telugu in 1.4); `str.strip(".,!?")`; `|` in a pattern (or: `#\w+|\w+` keeps hashtags whole); cutting sentences at ". " fails at Dr. and Rs.: a small list of short forms; words, word pieces (Deep learning course 12.1 Tokens, linked, not repeated) and letters; emojis, hashtags and links decided first; one tokenizer for training and new text; spaCy tokens and `doc.sents` read only |
| 1.3 Stop words, stemming and lemmatisation | A stop word set and removing it with a comprehension, keeping not, no, never; a rule stemmer that cuts the first ending that fits, in the order ies (to i), ing, ity, ed, es, s, e, only when 3 or more letters stay (the video's stems), and its mistakes; lemmas from a small dictionary (were be, feet foot); stem vs lemma (speed, a real word); never for BERT or GPT; English rules break Tenglish (bus to bu); spaCy `is_stop`, `lemma_` and NLTK's `PorterStemmer` read only |
| 1.4 Cleaning Telugu and Tenglish | `\w+` cuts Telugu (వర, ష); the Telugu range `[\u0C00-\u0C7F]+` and the course word rule `re.findall(r"[\u0C00-\u0C7F]+|\w+", text.lower())`; is a message in Telugu script; the Tenglish clean (lower, strip, `re.sub(r"(.)\1{2,}", r"\1", t)`, aa to a, dh to d, spaces); a small spelling dictionary (chaala chala, gud good); counting words in a plain dict (`d[w] = d.get(w, 0) + 1`; `Counter` comes in 2.1); guessing the language of a message (Telugu letters, a list of common English words, else Tenglish); protected names; keep the original text; never make every double letter single (good, god) |
| 2.1 Bag of words | A vocabulary (the sorted different words), counting with `collections.Counter`, one row of counts per text, a new text's unknown words ignored, order lost (good not bad = bad not good), sparse (mostly zeros, `X.nnz` the non-zero boxes, `toarray()` only for small tables); `CountVectorizer` `fit_transform`, `transform`, `get_feature_names_out`; fit on training text only; the spam filter is the Machine learning course's 7.4 (linked, not repeated) |
| 2.2 TF-IDF | TF = count / words in the text; df (texts that have the word); IDF = ln(N / df) with `math.log`; TF x IDF; the top word of a text; why the log; scikit-learn's numbers: smooth IDF `ln((1 + N) / (1 + df)) + 1`, raw counts x IDF, each row divided by its length `sqrt(sum of squares)`; the match score of two rows as the dot product of length-1 rows (the name cosine comes in 2.4); `TfidfVectorizer` `fit_transform` on old messages, `transform` on new ones, `get_feature_names_out`, `idf_`, `token_pattern=r"\S+"` for Telugu; what it cannot do (synonyms, order, spelling) |
| 2.3 N-grams | Bigrams and trigrams with `zip(words, words[1:])` (n words give n - 1 bigrams); a count table with bigrams; `ngram_range=(1, 2)`, `min_df=2`; the column price; letter n-grams `word[i:i + 3]` and `analyzer="char_wb"` for Tenglish spellings; make pairs before removing stop words |
| 2.4 Text similarity | Jaccard on word sets (`len(a & b) / len(a | b)`); edit distance (insert, delete, change) by a table, row by row, and the closest word within a limit (1 for short words, 2 for longer); `difflib.get_close_matches` and its cutoff; cosine `a @ b / (norm a x norm b)` (`np.linalg.norm`) on counts and TF-IDF rows, length does not matter; which one when; close numbers can hide opposite meanings (not); embeddings come in 6.2 |
| 3.1 News topic classifier | Text classification; `make_pipeline(TfidfVectorizer(), LogisticRegression(C=10))`, `fit`, `predict`, `predict_proba`, `classes_` (logistic regression is the Machine learning course's 5.4); remove repeats before splitting (`list(dict.fromkeys(X))`); a fresh test set; own data vs fresh scores (section 1); balanced topics; by hand in practice: a word-score or nearest-average TF-IDF sorter in plain Python |
| 3.2 Reading the mistakes | Error analysis: listing the wrong ones with truth and guess, a confusion count per pair of topics, top words per topic from `coef_` (`argsort()[-4:]`, or sorted by weight with ties by the word), removing small words with `TfidfVectorizer(stop_words=[...])`, two topics in one line, the four kinds of mistakes (bad label, missing words, two topics, even people argue), one fix can break another (same score, different mistakes), never tune on the test set |
| 4.1 Parts of speech | NOUN, VERB, ADJ, ADV, PROPN; a word's job depends on its neighbours (book); spaCy `pos_` and `lemma_` read only (section 1); in practice: a small tag dictionary with neighbour rules (after will or to: verb; after a, an, the: noun; a capital after the first word: PROPN), scoring a tagger word by word against the truth, counting tags and adjectives with `Counter`, ADJ then NOUN pairs; a tagger learns word and tag counts from tagged sentences (`defaultdict(Counter)`); tag before lowercasing; the English model knows English only |
| 4.2 Finding names, places and dates | NER labels PERSON, GPE, ORG, DATE, MONEY, CARDINAL; spaCy `ents` and the entity ruler read only (section 1); in practice: your own list of names and places looked up before any model (a gazetteer, your list wins), capital-letter guesses and where they fail, regex for fixed shapes (phone, PIN, GSTIN, dates in three shapes joined by `|`); whole words with `\b` and `re.escape`, `re.subn` to count replacements, `re.finditer` and `m.start()` to keep sentence order, earlier rules win on overlaps; found, missed, wrong label and extra against the truth; hiding names; never trust NER alone for privacy |
| 4.3 Pulling details from a bill | Information extraction: one pattern per field in a dict, `re.search(...)` and `group(1)` or None, `re.I`, the kinder total pattern `total\D*([\d,]+(?:\.\d\d)?)`, GSTIN `\d{2}[A-Z]{5}\d{4}[A-Z]\dZ\w`, text to a number `float(s.replace(",", ""))`, the item amounts from the item lines, the check rule (items x 1.18 within 1 of the total, else a person), missing means empty and flagged, never 0 (an average over the found values only); regex vs NER vs a language model (GenAI course); `to_excel` read only |
| 5.1 Topic modelling | Topics as groups of words that keep appearing together; the person names them; by hand: word pairs per message with `itertools.combinations` and `Counter`, pairs linked into groups; NMF on TF-IDF (`NMF(n_components=k, random_state=0, solver="mu")`, `components_`, top words with `argsort()[::-1][:5]`, a word's topic from its column, `fit_transform` or `transform` and the top messages per topic, each message's main topic with `argmax(axis=1)` and the shares) and LDA (named, read only); the number of topics is your choice; you asked for k so it gives k. `solver="mu"` because the default coordinate-descent solver of scikit-learn 1.8 stops with "ndarray is not C-contiguous" on numpy 2.5 (checked 2027-01-01, also with a dense C-contiguous `X.toarray()`); "mu" is plain numpy and gives the same topics everywhere |
| 5.2 Grouping similar messages | Clustering messages (topics group words); embeddings from sentence-transformers read only (embeddings are the Deep learning course's 12.2, linked); in practice on TF-IDF rows or given vectors: K-means (the Machine learning course's 13.1) by hand (nearest centre by squared distance, centres to the mean, until nothing moves) and with `KMeans(init=<given rows>, n_init=1)`, squared distance vs cosine distance (`1 - cosine`), DBSCAN with cosine (13.4): neighbours within eps, core messages, -1 as no group; the most typical message (nearest the centre by dot product), group sizes, clean or mixed against the teams afterwards; read five per group |
| 6.1 Keyword search | Search as scoring every document and sorting; an inverted index (a dict of word to the set of documents, `setdefault`; `&` for documents with every word); BM25 by hand the way `rank_bm25`'s `BM25Okapi` does it (k1 1.5, b 0.75, IDF `ln((N - n + 0.5) / (n + 0.5))`, a negative IDF replaced by 0.25 x the average IDF, the average length), `BM25Okapi` read only (section 1); where it fails (cash, libary, Telugu); quick helps (a synonym list, a final s, `difflib.get_close_matches` with `cutoff=0.8`, edit distance 2.4); the same cleaning for the question and the documents; exact codes like SB-1042 |
| 6.2 Search by meaning | Semantic search: embeddings with `normalize_embeddings=True` read only; cosine as a dot product of length-1 vectors, the best answer by `argmax`; a threshold to say "not sure" chosen on your own questions; the same model for questions and answers; hybrid search (0.5 x keyword plus 0.5 x meaning scores); RAG is the GenAI engineering course's 7.1 (linked, not repeated); practice on small given vectors |
| 6.3 Measuring search quality | A test set of real questions with their right answers (`queries.csv`); precision at k, recall at k, the reciprocal rank and MRR as their averages; which measure for which app; comparing two searches, or one setting before and after, with numbers; questions written by people, not copied from the documents |
| 7.1 Summarising | Extractive vs abstractive; sentences cut at . ! ? (no short forms); sentence scores as the sum of a sentence's TF-IDF row (`TfidfVectorizer(stop_words="english")`, or by hand the scikit-learn way) or by word counts; keeping the top k in their original order (`argsort()[-k:]`, `sorted`); T5 small read only (section 1); the four questions for any summary (main news from a person's main words, new words as a rough fact check, numbers right by regex, short: at most half the words); length limits: cut into parts under the limit, summarise each part, then join |
| 7.2 Translation | Word by word vs by meaning (a dictionary, unknown words marked); encoder and decoder (the Deep learning course's 13.4 and 14.1, linked); NLLB read only with `src_lang="tel_Telu"` and `eng_Latn` (section 1); checking a translation: back translation Jaccard on word sets, numbers by regex (commas removed, sorted lists), output equal to the input (not changed), a glossary of fixed words, a translation memory (reuse, close by Jaccard, new), a person who knows both; health words send a line to a person; Tenglish to Telugu letters first (the 1.4 clean and a word list, unknown words counted); licences (NLLB not for business, IndicTrans2) |
| 7.3 Models for Telugu and Hindi | Multilingual models mBERT, XLM-R and MuRIL (BERT is the Deep learning course's 14.1, fine-tuning its 14.3, linked); piece counts as a one-minute test (section 1), pieces per word, joining `##` pieces back into words; the real test: your own 200 labelled messages, 50 fresh ones, right answers per model and per language, too close to call when the best leads by 1 or less; script detection by Unicode range (Telugu `\u0C00-\u0C7F`, Devanagari `\u0900-\u097F`, Latin) and a Tenglish word list; model cards (languages, licence, size) checked in order; `AutoTokenizer` read only; in practice the tokenizer outputs are given lines |
| 8.1 Speech to text | ASR: sound (16,000 numbers a second) to a sound picture (25 ms windows every 10 ms, `np.fft.rfft`) to text; faster-whisper read only with `language="te"` and `task="translate"` (section 1); WER = (changed + missing + extra words) / words said, by edit distance on words (2.4), and walking the table back to count each kind; cleaning both sides the same way; a small WER can hide a lost "not" (not-word counts); comparing two models over many clips; spelling fixes with `difflib.get_close_matches`, then WER again; four free improvements and clip checks; consent before recording, delete when done |
| 8.2 Text to speech | TTS: text, clean text, model, sound wave (16,000 numbers a second; seconds = numbers / rate; a 16-bit wav file is 2 bytes a number plus a 44-byte header); MMS `VitsModel` and `wavfile.write` read only; the silent skips (section 1); the fix: an English to Telugu word list, numbers to Telugu words up to 9999 (`ONES`, `TENS`; వేల or వందల when more follows, వేలు or వందలు at the end; వెయ్యి; నూట or వంద), codes digit by digit, times with the part of the day, `re.sub` with a function, then `re.findall(r"[A-Za-z0-9]+", ...)` to warn about what is left; words read back into a number as a check; writing for the ear; written permission before copying a voice |
| 9.1 Project - complaint sorter | End to end on `messages.csv`: balanced data and a fresh test, clean (1.4), TF-IDF words vs letter n-grams (`char_wb`, team centres, or by hand: nearest team by cosine on word counts, letter-piece shares) and the video's embeddings result (section 1), logistic regression (`predict_proba`, `classes_`), reading the mistakes and the mixed-up pairs, the 0.5 confidence line that sends a message to a person (and what another line does), an "other" tray checked before the model (the assignment's test files add an `other` team), corrected labels added every week; 12 test messages are too few to promise anything |
| 9.2 Project - resume and job matcher | End to end on `jobs.csv` and `resumes.csv`: drop name, age and gender first (section 2), TF-IDF cosine (the video's exact texts, `resumes.csv` rows 1 to 4, reproduce 0.27, 0.06, 0.00 and 0.69 with `TfidfVectorizer(stop_words="english")` fitted on the job and the four resumes; by hand the scikit-learn way) and the video's embeddings result, shared words and Jaccard, the repeat share `1 - len(set(words)) / len(words)` above 0.4 flagged for a person, has and missing skills (the skills after "Skills:", whole words in order) as the reason, the job's word for the same work; never train on past hiring decisions; the tool only sorts, a person decides; use it on your own resume (only true words) |
| 9.3 Project - voice note helper | Voice, English text (Whisper translate), the 9.1 sorter, the team; the video's three clean clips (section 1); a fixed, checked reply per team read aloud (8.2); three safety rules (under 0.5 a person listens, danger words such as gas, fire, blood go to a person now, delete the voice after 30 days with `datetime.date`); keep the voice and the text next to the label; in practice on `voice_notes.csv` heard texts: a key-word vote sorter with a sure share, team words learned from the train messages, said vs heard with WER, a readiness verdict |
| 9.4 NLP interview questions | Short model answers (bag of words vs TF-IDF, stem vs lemma, when not to remove stop words, TF-IDF vs embeddings with your own numbers, 95 percent accuracy on uneven classes, testing a search, Tenglish, a mistake your model made, NER in one line, "I have not used it"); plain Python coding tasks as new variations of the course's (tidying typed phone numbers with `re.fullmatch`, naming the cleaning steps that changed a text, bigram counts, the lazy model, one edit away, precision and recall, precision at k and MRR, WER with lost not words, what b does in BM25, letter-piece spelling fixes, a take-home with an honest report); GenAI, MLOps and Agentic AI as next courses |

Conventions every lesson keeps (2.2 depends on them):

- Words: `text.lower().split()` for the course's made-up messages (they have no punctuation) unless a lesson says
  otherwise; from 1.4 on the course word rule `re.findall(r"[\u0C00-\u0C7F]+|\w+", text.lower())` when text has
  punctuation or Telugu letters. Say in every prompt which rule the problem uses.
- Logs are natural logs (`math.log`). By-hand IDF is `ln(N / df)` (the video's); scikit-learn's is the smooth one
  (2.2). Say which one a problem wants.
- Vocabulary order is sorted (as scikit-learn's `get_feature_names_out`); ties are broken by the word in sorted order,
  and the prompt says so. Better: choose test data with no ties.
- Never glue a comma or `%` to a printed number (`0.85,` or `85%`): the tolerance check splits the output on spaces.
  Write the word percent, and put no comma after a number. Print numbers with f-strings (`f"{x:.2f}"`).
- The step-through's `goal` is one line of at most 240 characters (checked).

## 4. The course datasets (`content/nlcourse/datasets.json`)

Nine small made-up files, used across the whole course. Practice problems make their own rows with the **same file
name and the same columns** (a subset is fine; checked). Read them with `csv.DictReader(open("messages.csv",
encoding="utf-8"))`, never pandas.

| File | Rows are | Columns | Used in |
| --- | --- | --- | --- |
| `messages.csv` | Complaints to a made-up shopping and food app, Telugu, English and Tenglish | `msg_id, lang, text, team, split` (team delivery / refund / quality; 30 train, 12 test) | cleaning, counts, TF-IDF, similarity, sorting, grouping, 9.1 |
| `reviews.csv` | Product reviews, Telugu, English and Tenglish | `review_id, lang, text, label` (positive / negative) | cleaning, stop words, bag of words, n-grams |
| `headlines.csv` | News headlines in four topics | `headline_id, text, topic, split` (40 train rows, 32 different; 12 fresh) | 3.1, 3.2 |
| `bills.csv` | Shop bills as text, one bill per quoted cell | `bill_id, text` | 1.1, 4.3 |
| `notices.csv` | College notices | `notice_id, text` | Chapter 6 |
| `queries.csv` | Search questions and their right notices | `query_id, query, relevant` (ids separated by spaces) | 6.3 |
| `jobs.csv` | Job posts for freshers | `job_id, title, text` | 9.2 |
| `resumes.csv` | Resume summaries | `resume_id, name, age, gender, text` (name, age, gender dropped before scoring) | 9.2 |
| `voice_notes.csv` | Voice notes as text | `note_id, said, heard, team` | 8.1, 9.3 |

`lang` is `te` (Telugu letters), `en` or `tenglish` (Telugu words in English letters). Text with a comma is quoted in
the CSV. The datasets are not the videos' data: a video's numbers are reported as the video's results (section 1),
and a problem on the course data prints its own numbers.

## 5. Where things live

| What | File |
| --- | --- |
| Course order (Start here, chapters, lessons, numbers, exam rules) | `content/nlcourse/order.json` |
| The 30 video file names | `content/nlcourse/videos.txt` |
| The nine datasets | `content/nlcourse/datasets.json` |
| Step-through (Understand) and new words | `content/courses/nl/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/nl/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/nlcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/nl/quizzes/nl-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 to 0.3, three videos with read-along pages) | `content/nlcourse/start/*.json` |

Chapter 0 of the syllabus is Start here: 0.1 to 0.3 (`nl-start-what`, `nl-start-india`, `nl-start-tools`) are videos
with a read-along page, no practice and no quiz. Then Chapters 1 to 9, 27 lessons (30 video slots in all). Lesson ids
are `nl-<chapter>-<n>` (`nl-2-2` is 2.2). There is no quick check and there are no grand assignments. A lesson is
finished when its course file has `"finished": true`; then all three of its files are checked. When a chapter is
finished, add `"quiz": "nl-q<n>"` to that chapter in `content/courses/nl/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course nl` so the server knows the new lessons.

## 6. Lesson anatomy (every lesson, in this order)

1. **Intro card** (course file `intro`): a picture (`caption`), a one-line `example`, the `name` and a one-line
   `definition`, and `usedIn` with Indian uses.
2. **Watch**: the video (until it is uploaded, the step-through stands in).
3. **Understand** (step-through, 4 to 7 steps). Together the steps cover: what it is (picture), why it is needed,
   where it is used (Indian examples in the text), how it works step by step (code steps), 2 to 3 worked examples
   with code that the step text explains line by line, one `guess` step (the check question), one `mistake` step (the
   common mistake and its fix), and the last step names the idea. Then `keyPoints` and `recap`.
4. **Cheat sheet** and **5-question quiz** (extras).
5. **Practise**: 10 problems, 4 Easy, 4 Medium, 2 Hard.
6. **Assignment**: 1 bigger problem (Medium or Hard) that joins this lesson with earlier ones, usually on a course
   dataset.

Easy = one idea, a few lines, one formula. Medium = a loop, two ideas together, or a decision from numbers. Hard = a
small workflow on a course CSV with careful output.

## 7. Practice: plain Python in the browser

spaCy, sentence-transformers, Hugging Face Transformers, rank_bm25, Whisper and NLTK do not run in the browser's
Python (Pyodide: numpy 2.4, scikit-learn 1.8). So every practice problem and assignment is a Python program that works
the NLP step out by hand: a regex, cleaning Tenglish, word counts, TF-IDF, n-grams, Jaccard, edit distance, cosine, an
inverted index, BM25, precision at k, recall at k, MRR, WER, a threshold.

- Plain Python with `re`, `math`, `collections`, `csv`, `difflib` and the rest of the standard library: leave
  `"packages"` out. Add `"packages": ["numpy"]` when the solution imports numpy, and `"scikit-learn"` only where the
  Machine learning course runs it the same way (`CountVectorizer`, `TfidfVectorizer`, `LogisticRegression`, `KMeans`,
  `DBSCAN`, `NMF`, `metrics`). Never pandas, `spacy`, `transformers`, `sentence_transformers`, `rank_bm25`, `whisper`
  or `torch` (checked).
- **Every test gives its own data**: input lines read with `input()` (one message per line, or numbers) or a course
  CSV in the test's `files`. Other data in every test, so a program that prints a fixed answer fails the hidden tests
  (checked: printing the first example's answer must fail). The problem's `files` are the first test's.
- **Numbers with decimals need a `tolerance`** (absolute: `0.01` for 2 decimals, `0.001` for 3). Say the rounding in
  the prompt. Words, labels and line counts must match exactly. Prefer exact outputs (words, counts, ids).
- **Stable on every machine**: no answer on a rounding edge (a value like 0.125 printed with 2 decimals), no ties in a
  top word or a best match unless the prompt breaks them, random numbers seeded (`random.seed(0)`,
  `np.random.default_rng(0)`, `random_state=0`). The generator re-runs every solution with every input number nudged
  by 1e-10 and checks that the printed answer does not move.
- Print plain values (f-strings, `round`, `int`). Never a dtype, a numpy repr (`np.float64(0.5)`), a sparse matrix,
  `nan` or `inf` (checked).
- Problem fields are the Deep learning course's. Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display
  `2.2.1` ... `2.2.10`, the assignment `Assignment 2.2`. We write 6 tests, the first 3 are the examples, each with a
  `why` that walks through the numbers. Hints: idea, approach, outline. Tutorial: 2 to 6 steps and a why.
- **Every number is computed by running code**, never typed: a generator script builds the rows, runs the solution
  on each test and fills `out` and the example `why` texts.
- `lib/nlcourse/solutions.test.js` runs every solution, starter and "printed answer" in python3 with the browser's
  harness. The solution must pass every test; the starter and a printed first answer must fail; no cheat sheet example
  may pass a problem.

## 8. spaCy and Hugging Face code: to read, with the Google Colab note

The step-through and the cheat sheet show spaCy, sentence-transformers, Hugging Face Transformers (T5, NLLB, MMS),
rank_bm25 and faster-whisper code **as comments** inside a program that runs in plain Python, after a line
`# spaCy, to read (try it in Google Colab):` (or `# Hugging Face, ...`, `# rank_bm25, ...`, `# Whisper, ...`), so the
step still runs in the browser (checked: a step-through program imports only the standard library, numpy and sklearn,
and a step that shows such code says "Google Colab").

- Model downloads are blocked where the course is checked, so this code is checked for imports and shapes only; its
  numbers are the video's results (section 1), said so in the text ("వీడియోలో నిజంగా నడిపినప్పుడు").
- scikit-learn code that the browser runs (`TfidfVectorizer`, `CountVectorizer`, `LogisticRegression`) is real code in
  the step and must print what its comment says.
- Every step-through program must print exactly its `answer` in python3 (checked).

## 9. Links, not repeats

Some ideas belong to other nm7 courses. Name the course and the lesson (number and title) in one sentence and move on;
never teach them again here. nm7 has no links out, so this is text, not a URL.

| Idea | Say |
| --- | --- |
| Spam filter | Machine learning course, 7.4 Spam filter with Naive Bayes (`ml-7-4`) |
| Logistic regression, K-means, DBSCAN | Machine learning course, 5.4 Multi-class classification, 13.1 K-means, 13.4 DBSCAN |
| Tokens and word pieces | Deep learning course, 12.1 Tokens (`dl-12-1`) |
| Embeddings | Deep learning course, 12.2 Word embeddings (`dl-12-2`) |
| Attention | Deep learning course, 13.1 Attention idea and 13.2 Self-attention step by step (`dl-13-1`, `dl-13-2`) |
| BERT and GPT | Deep learning course, 14.1 BERT and GPT families (`dl-14-1`) |
| Fine-tuning | Deep learning course, 14.3 Fine-tuning for Telugu reviews (`dl-14-3`) |
| RAG | GenAI engineering course, 7.1 RAG in pictures (`ge-7-1`) |

## 10. The step-through (`content/courses/nl/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Every step is
`"program": true`: `prompt` is the code (data built inline so it is on screen; at most 40 lines) and `answer` what it
really prints (the generator runs it). `frames` and `revealFrames` are written by `node scripts/nl-steps.mjs <id>`;
never by hand. Step text at most 700 characters: explain the code line by line there.

## 11. Cheat sheet and quiz (`content/courses/nl/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`; a spaCy or Hugging Face example is comments only, with
the Colab note), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4 options, one right answer (vary its position) and an
`explain`. **A cheat sheet example never solves a practice problem of the same lesson** (checked twice:
`lib/lessons/cheatSheetLeak.test.js` and `lib/nlcourse/solutions.test.js`).

## 12. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "nl-q2", "course": "nl", "chapter": 2, "title": "Chapter 2 quiz: Text to numbers",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no answers
  in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.nl-q2`. Until a chapter's quiz is
  written, the chapter lists no quiz.
- The final exam (`content/courses/nl/exam.json`): it opens only when every chapter is done, 85 percent to pass, 3
  tries, 24 hours between. Passing it earns the course certificate "NLP, step by step". The bank has 45
  multiple-choice questions, 5 per chapter (ids `nl-ch<n>-m1` to `-m5`; every bank keeps 40 to 60 questions,
  `lib/lessons/extras/examValidate.js`); a try takes 27 of them in 65 minutes, 3 from every chapter (`settings.mix`,
  one rule per chapter; 23 of 27 right is 85.2 percent and passes, 22 is 81.5 and fails). The answers are in the file but no browser code imports it:
  `scripts/lesson_extras.py` copies it to `backend/app/lessons/course_tests.json` and the server marks the paper. Every
  number in a question is computed and checked by a script, like the chapter quizzes, and no exam question repeats a
  chapter quiz question.

## 13. Checks

```
node scripts/nl-steps.mjs && node scripts/nl-steps.mjs --check
OMP_NUM_THREADS=1 npx vitest run src/lib/nlcourse src/lib/lessons/cheatSheetLeak.test.js \
  src/pages/me/courses/mode/NlCourseMode.test.jsx src/styles/teluguFont.test.js
cd ../backend && uv run python scripts/dsacourse_keys.py --course nl && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_nlcourse.py
```
