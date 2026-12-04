# Search Console: the 404 list and how to map what is left

What this PR already fixed (no list needed):

- Old article addresses that moved (`/blog/what-is-asuraa` and the two other old About Asuraa articles) now send a
  301 to the new article.
- A second address of the same page now sends a 301 (or Vercel's 308) to the real one: `/index.html`, `/home`,
  addresses ending in `/` (for example `/jobs/` and `/blog/`), `www.nm7.si` and `http://`.
- A few common old names (`/resume-builder`, `/ats-checker`, `/blog/tag/...`, `/feed`, `/sitemap_index.xml`)
  now send a 301 to the right page.
- Links inside articles that pointed at a missing or moved article now point straight at the right page.
- Closed jobs: the job page answers "This job has closed" (410) with similar open jobs (the bot-ready PR). That is
  the right answer for a job that has ended, so Google drops it. Nothing more to do for those.
- The sitemaps list only live pages: no closed jobs, no moved articles, no empty category pages, and no salary
  pages while the salary guide is hidden.

The rest of the 75 URLs need the real list from Search Console. Steps:

## 1. Export the 404 list (2 minutes)

1. Open https://search.google.com/search-console and pick the `nm7.si` property.
2. Left menu: **Indexing > Pages**.
3. Scroll to **Why pages aren't indexed** and click the row **Not found (404)**.
4. Top right, click **Export** (the arrow icon) and choose **Download CSV**.
5. Open the downloaded zip. The file you need is **Table.csv** (the list of URLs and the last crawl date).

Do the same for **Crawled - currently not indexed** and **Discovered - currently not indexed** if you want those
checked too; the same script reads them.

## 2. Get suggestions

Send Table.csv to the developer (or run it yourself in the `frontend` folder):

```
node scripts/gsc-404-map.mjs Table.csv
```

For each URL it says one of:

- **already redirected**: fixed by this PR, nothing to do.
- **a second address of a page**: fixed by this PR (slash, capitals, www, http).
- **a job that closed or was removed**: nothing to add (410 or 404 with a link to open jobs).
- **an old article address**: it suggests the closest live article. Check that it is really the same topic, then
  paste the printed lines into `frontend/src/lib/seo/redirects.js` and `frontend/vercel.json`. A test checks the two
  files match and that no redirect points at a missing page or at another redirect.
- **look at it by hand**: anything else (often spam links from other sites, which can stay 404).

## 3. Tell Google

After the change is live, go back to **Pages > Not found (404)** and click **Validate fix**. Google rechecks the
URLs over the next days to weeks. A 404 for a page that never existed is normal and does not hurt the site.

## Sitemaps to submit

In **Indexing > Sitemaps**, submit only `https://nm7.si/sitemap.xml` (it is now a sitemap index that lists the pages,
jobs and, once the salary guide is shown, salaries sitemaps). Remove `sitemap-salaries.xml` if it was submitted on its
own: while the salary guide is hidden it has no pages and answers 404 on purpose.
