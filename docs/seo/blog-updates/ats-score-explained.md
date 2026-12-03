---
slug: ats-score-explained
url: https://nm7.si/blog/ats-score-explained
queries: ["ats score"]
cms: own
author: Nm7 Team
published: 2026-10-16
updated: 2026-12-01
merged_from: ["what-is-a-good-ats-score"]
title_and_meta: unchanged (the Search Console fixes PR owns them)
---
# ATS Score Explained: What It Means and Why "100% ATS-Friendly" Is a Myth

Live page: https://nm7.si/blog/ats-score-explained  
Search Console queries this page owns: "ats score"

## What changed and why

Adds a 40-60 word quick answer block, a 'What is a good ATS score?' section from Greenhouse's own docs, a table of how Nm7's ATS check scores a resume (from frontend/src/lib/atsScore.js), 2 more FAQs and sources. The older article what-is-a-good-ats-score now redirects here (backend/app/blog/rebrand.py), so one page owns this query family.

## Paste steps

1. Open Hygraph, project **nm7-blog**, model **Post**, and open the entry with slug `ats-score-explained`.
2. Leave **title**, **seoTitle** and **seoDescription** as they are. The Search Console fixes PR owns those; if it has landed a new title or description for this page, keep that one.
3. **excerpt**: replace it with the text under "Excerpt" below.
4. **content** is Rich Text. Open this file on GitHub (the normal rendered view, not Raw), select the rendered text between the "Body" heading and the "FAQ entries" heading, copy it and paste it over the whole content. Check that headings stay headings (H2 for "##", H3 for "###"), the quick answer stays a quote block, and the tables and links came through.
5. Keep the FAQ as the "Frequently asked questions" heading with each question as an H3 and its answer under it: the site now builds the FAQPage JSON-LD from that heading (frontend/src/lib/blog/faq.js), so there is no separate FAQ field to fill.
6. Author stays **Nm7 Team** (the site's only author entry).
7. Click **Save**, then **Publish**. The site rebuilds the blog on the next deploy.
8. After the next deploy, open https://nm7.si/blog/ats-score-explained and check: the quick answer box is first, the byline says "By Nm7 Team · Published ... · Updated ..." and the page source has an FAQPage JSON-LD block.

## Excerpt

What an ATS score really is, what counts as a good one, how Nm7's ATS check scores a resume, and why "100% ATS-friendly" is a myth.

## Body

<!-- body:start -->
> **Quick answer:** An ATS score is a number from an online resume checker, or a match label inside some hiring software. There is no official or universal ATS score, and different tools score the same resume differently. Use a score only to find fixable problems: unreadable text, missing headings, missing contact details or job skills you really have.

## What is an ATS score?

The phrase "ATS score" is used for two different things, and people often mix them up.

### 1. Online resume checker scores

Many websites let you upload your resume and get a score, like 72 out of 100. These tools run their own checks. They may look at your layout, headings, length, action verbs and keywords. The score is their own opinion, based on their own rules.

### 2. Match or ranking inside a hiring system

Some ATS (Applicant Tracking System) software and job portals can compare a resume to a job post and show a match level or rank candidates. How this works depends on the system and on how the company has set it up. Many companies do not rely on it at all and simply search and filter.

The key point: the checker website does not know what the company's system does. Its score is not the company's score.

## Is there one official ATS score?

No. There is no single standard, no official body and no shared formula. Different ATS products work differently. Even two companies using the same software may set up different filters and screening questions.

That is why you can upload the same resume to two checker websites and get two very different numbers. Neither number tells you if a recruiter will call you.

## What is a good ATS score?

There is no official "good" number, because each tool sets its own rules and each employer sets up its own system. What hiring software documents is a match against criteria the employer chooses, not a universal score.

For example, Greenhouse's [Talent Matching documentation](https://support.greenhouse.io/hc/en-us/articles/41396009937307-Talent-Matching) groups candidates into five match categories: strong, good, partial, limited and needs manual review. Its [FAQ](https://support.greenhouse.io/hc/en-us/articles/41131886674075-Talent-Matching-FAQ) says the match is measured against a calibration the hiring team defines and weights, and that the recruiter chooses how to prioritise candidates. Candidates marked "needs manual review" must be given a match level by a person. Both pages were last updated on 30 November 2026 when we checked.

So the same resume can be a strong match for one job and a limited match for another. A useful target is not a number but a resume that is easy to read and honestly covers the main skills in the job post.

## How does Nm7's ATS check score a resume?

For a resume made in the free [Nm7 resume builder](https://nm7.si/builder), the ATS check in your account gives a score out of 100 from simple, visible checks, so you can see exactly why you got it:

| Check | Points |
|---|---|
| Name, email and phone | 10 |
| LinkedIn link | 5 |
| Summary of 150 to 450 characters | 10 |
| Experience or projects | 10 |
| At least half of your bullets have a number | 15 |
| Bullets start with strong action verbs | 10 |
| 8 or more relevant skills | 10 |
| Education with dates | 5 |
| ATS-safe layout (one column, no photo) | 10 |
| Fits about one page | 5 |
| Matches the job description (only when you paste one) | 10 |

Some checks give partial points, and the total is scaled to 100. Like any checker, it is a guide to fixable problems, not the score a company's system gives you.

## Why is "100% ATS-friendly" a myth?

You will see templates and tools that promise a "100% ATS-friendly" resume. Here is why that claim does not hold up:

- **There are many systems.** No one can test a resume against every ATS that every company uses.
- **Parsing is never perfect.** Even a clean resume can have a field read wrongly sometimes, such as a date or a job title.
- **Keywords change for every job.** A resume that matches a data analyst job will not match an accounts job. "Friendly" depends on the job, not just the design.
- **Humans make the final call.** After the system, a recruiter reads your resume. A perfectly parsed resume with weak content still will not get shortlisted.

A better goal is: "easy for software to read, and strong for a human to read."

## What actually matters, if not the score?

Instead of chasing a number, check these things. They are within your control and they help with almost every system.

1. **Readable file:** a text-based PDF or .docx, not a scanned image.
2. **Simple layout:** one column, no tables for main content, no text boxes.
3. **Standard headings:** Summary, Experience, Education, Skills, Projects, Certifications.
4. **Contact details in the body:** not only in the page header or footer.
5. **Relevant keywords:** the real skill names from the job post that you truly have. See our [ATS resume keywords guide with a worked example](https://nm7.si/blog/ats-resume-keywords).
6. **Clear results:** bullets that show what you did and what changed.
7. **Correct form answers:** screening questions like location, notice period or qualification can matter as much as the resume.

## How should I use online ATS checkers?

Checkers are not useless. Use them as a rough helper, not a judge.

- **Good use:** spotting missing sections, a heading the tool could not find, or a skill from the job post you forgot to mention.
- **Good use:** testing if your text can be read at all. If the tool shows your name as blank, something is wrong with the file.
- **Bad use:** adding the same keyword again and again to push the score up.
- **Bad use:** adding skills you do not have because the tool said they were "missing".
- **Bad use:** hiding keywords in white text. Recruiters can find it, and it damages trust.

If a checker gives you 60 and your resume is clean, clear and honest, you do not need to panic.

## Example: a high score that still fails, and a lower score that works

Here are two made-up examples to show the difference.

**Resume A (high checker score):** lists 40 skills, including many copied from the job post. The bullets say "Responsible for SQL, Excel, Power BI, Python, data analysis." The checker likes the keyword count. A recruiter sees a list with no proof and moves on.

**Resume B (lower checker score):** lists 8 skills the candidate really has. One bullet says "Built a Power BI dashboard on 6 months of sales data for a college project and presented it to faculty." The checker gives fewer points. A recruiter sees real work and calls for an interview.

The score did not predict the outcome. The content did.

## A quick self-check instead of a score

- Open your PDF and try to select and copy the text. Paste it into a notes app. Does it come out in the right order?
- Can you find your name, phone and email in the pasted text?
- Are your section headings plain and standard?
- Do the top 5 skills from the job post appear in your resume, if you have them?
- Does each job or project have at least one bullet with a clear result?
- Is your resume one page if you are a fresher?

For more on how the software handles your file, read [how an ATS reads your resume](https://nm7.si/blog/how-ats-reads-your-resume). For other common beliefs, see [10 ATS myths Indian job seekers still believe](https://nm7.si/blog/ats-myths-india).

## Make a clean resume without chasing scores

The [nm7.si resume builder](https://nm7.si/builder) uses clean single-column, ATS-friendly templates with standard headings. It guides you on what to write in each section, so you can spend your time on strong content. Download as PDF or Word, or share a link to your resume.

## Frequently asked questions

### What is a good ATS score?

There is no standard good score because each checker uses its own rules and each employer sets up its own criteria. Use a tool's suggestions to fix real problems, not to hit a target number.

### Is 80% a good ATS score?

It can be a sign that a checker found few problems, but 80 on one tool may be 60 on another. If your text reads cleanly, your headings are standard and the main job skills you have are in your bullets, you do not need to chase a higher number.

### Do companies see my ATS checker score?

No. A score from a third-party website stays on that website. The company's system works separately, with its own criteria.

### Do recruiters reject resumes with a low ATS score?

Not automatically in the systems we checked. Greenhouse, for example, says the recruiter chooses how to prioritise candidates, and candidates needing manual review are rated by a person. Each employer configures its own process, so keep your resume clear and relevant.

### Can a resume be 100% ATS-friendly?

No one can promise that for every system. A simple, single-column resume with standard headings and relevant keywords is the safest choice.

### Why do different checkers give different scores?

Each tool checks different things and weighs them differently. That is why the numbers rarely match.

### Should I add more keywords to raise my score?

Only add keywords for skills you really have, and use them naturally in your bullets. Stuffing keywords makes the resume worse for the human reader.

## Sources

- [Greenhouse Support: Talent Matching](https://support.greenhouse.io/hc/en-us/articles/41396009937307-Talent-Matching)
- [Greenhouse Support: Talent Matching FAQ](https://support.greenhouse.io/hc/en-us/articles/41131886674075-Talent-Matching-FAQ)
<!-- body:end -->

## FAQ entries

For checking only: these are the questions the site reads from the FAQ heading in the body.

<!-- faq:start -->
- Q: What is a good ATS score?
  A: There is no standard good score because each checker uses its own rules and each employer sets up its own criteria. Use a tool's suggestions to fix real problems, not to hit a target number.
- Q: Is 80% a good ATS score?
  A: It can be a sign that a checker found few problems, but 80 on one tool may be 60 on another. If your text reads cleanly, your headings are standard and the main job skills you have are in your bullets, you do not need to chase a higher number.
- Q: Do companies see my ATS checker score?
  A: No. A score from a third-party website stays on that website. The company's system works separately, with its own criteria.
- Q: Do recruiters reject resumes with a low ATS score?
  A: Not automatically in the systems we checked. Greenhouse, for example, says the recruiter chooses how to prioritise candidates, and candidates needing manual review are rated by a person. Each employer configures its own process, so keep your resume clear and relevant.
- Q: Can a resume be 100% ATS-friendly?
  A: No one can promise that for every system. A simple, single-column resume with standard headings and relevant keywords is the safest choice.
- Q: Why do different checkers give different scores?
  A: Each tool checks different things and weighs them differently. That is why the numbers rarely match.
- Q: Should I add more keywords to raise my score?
  A: Only add keywords for skills you really have, and use them naturally in your bullets. Stuffing keywords makes the resume worse for the human reader.
<!-- faq:end -->

## FAQPage JSON-LD

The site adds this to the page itself (frontend/src/lib/blog/seo.js); nothing to paste. Shown so it can be checked.

```json
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is a good ATS score?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "There is no standard good score because each checker uses its own rules and each employer sets up its own criteria. Use a tool's suggestions to fix real problems, not to hit a target number."
      }
    },
    {
      "@type": "Question",
      "name": "Is 80% a good ATS score?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "It can be a sign that a checker found few problems, but 80 on one tool may be 60 on another. If your text reads cleanly, your headings are standard and the main job skills you have are in your bullets, you do not need to chase a higher number."
      }
    },
    {
      "@type": "Question",
      "name": "Do companies see my ATS checker score?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. A score from a third-party website stays on that website. The company's system works separately, with its own criteria."
      }
    },
    {
      "@type": "Question",
      "name": "Do recruiters reject resumes with a low ATS score?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not automatically in the systems we checked. Greenhouse, for example, says the recruiter chooses how to prioritise candidates, and candidates needing manual review are rated by a person. Each employer configures its own process, so keep your resume clear and relevant."
      }
    },
    {
      "@type": "Question",
      "name": "Can a resume be 100% ATS-friendly?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No one can promise that for every system. A simple, single-column resume with standard headings and relevant keywords is the safest choice."
      }
    },
    {
      "@type": "Question",
      "name": "Why do different checkers give different scores?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Each tool checks different things and weighs them differently. That is why the numbers rarely match."
      }
    },
    {
      "@type": "Question",
      "name": "Should I add more keywords to raise my score?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Only add keywords for skills you really have, and use them naturally in your bullets. Stuffing keywords makes the resume worse for the human reader."
      }
    }
  ]
}
```

## Links checked on 1 December 2026

Every outside link in the body, fetched from a CI runner (outside India).

| Link | Result |
|---|---|
| https://support.greenhouse.io/hc/en-us/articles/41131886674075-Talent-Matching-FAQ | 200 OK |
| https://support.greenhouse.io/hc/en-us/articles/41396009937307-Talent-Matching | 200 OK |
