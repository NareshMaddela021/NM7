# Blog update: the-future-of-instant-hiring (and 9 sister articles)

Date: 1 December 2026. Why: Perplexity answered "what is nm7.si?" from these older articles. They said Nm7's hiring
flow was "not live" and that nm7.si offered only "AI job matching, an AI resume reviewer and a jobs page". That is no
longer true.

## What already happens on the site (nothing to do for this)

These articles live in the older Hygraph project ("Team Nm7"), which the site reads through the API with a read-only
token (`backend/app/blog/legacy.py`). Since this change, the API corrects them as it reads them
(`backend/app/blog/corrections.py`, the same way it already rebrands them):

- each outdated sentence about Nm7 is replaced with the true one in the table below;
- a dated note goes at the top of the article: "Updated 1 December 2026: this article first described Nm7's hiring flow only as a plan. Much of it is open now, so the sentences about Nm7 below are corrected. The current list of features is on nm7.si/about.";
- the article's "updated" date becomes 1 December 2026 (page, JSON-LD dateModified, sitemap).

The site picks this up on the next deploy of the API and the next site build (the blog is pre-rendered at build).

## Affected articles (nm7.si/blog/<slug>)

- the-future-of-instant-hiring (the main one: "Is NM7 building Blinkit for hiring? ... The full flow from job
  discovery to hiring is not live. Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page.")
- what-is-instant-hiring
- can-hiring-become-as-fast-as-ordering-online
- what-does-blinkit-for-hiring-mean
- what-is-on-demand-hiring
- from-job-posting-to-hiring-how-ai-automates-recruitment
- how-ai-can-reduce-hiring-time
- why-traditional-hiring-takes-too-long
- what-is-an-ai-interview
- ai-candidate-screening

## Optional: fix the source in Hygraph too (exact paste steps)

The read-time correction is enough. If you also want the source text fixed (so it is right even outside nm7.si):

1. Sign in to Hygraph and open the project **Team Nm7**, then **Content > BlogPost**.
2. Search for the slug (for example `the-future-of-instant-hiring`) and open the entry.
3. In **body** (Markdown) and in **faq** (each answer), use your browser's Find (Ctrl+F) for each sentence in the left
   column below and replace it with the right column, exactly as written. Keep any links around it.
4. Change the first line "*Last updated: ...*" to: `*Last updated: 1 December 2026 · By the Nm7 Team*`
5. Press **Save**, then **Publish**. Repeat for each article in the list above.
6. Within the API's blog cache time (BLOG_CACHE_MINUTES) and the next site build the site shows the new text. Once a
   sentence is fixed in Hygraph the read-time rule for it simply stops matching, so nothing doubles up.

Do not share or paste the Hygraph token anywhere; these steps need only your normal Hygraph sign-in.

## Sentence by sentence

| Old sentence (as on nm7.si on 1 December 2026) | New sentence |
|---|---|
| Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page. | As of 1 December 2026, Nm7 offers job seekers a free job board with a match score on every job, a free resume builder and ATS scan, skill checks and interview practice; companies can hire with Hire in 60 minutes, and colleges run placement drives. The current list of features is on nm7.si/about. |
| Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page , and we do not claim the full flow is live. | As of 1 December 2026, Nm7 offers job seekers a free job board with a match score on every job, a free resume builder and ATS scan, skill checks and interview practice; companies can hire with Hire in 60 minutes, and colleges run placement drives. The current list of features is on nm7.si/about. |
| Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page, and we do not claim the full flow exists. | As of 1 December 2026, Nm7 offers job seekers a free job board with a match score on every job, a free resume builder and ATS scan, skill checks and interview practice; companies can hire with Hire in 60 minutes, and colleges run placement drives. The current list of features is on nm7.si/about. |
| nm7.si offers AI job matching, an AI resume reviewer and a jobs page, while AI Screening and AI Interview are vision steps and not live features. | As of 1 December 2026, Nm7 offers job seekers a free job board with a match score on every job, a free resume builder and ATS scan, skill checks and interview practice; companies can hire with Hire in 60 minutes, and colleges run placement drives. The current list of features is on nm7.si/about. |
| nm7.si offers AI job matching and an AI resume reviewer today. | As of 1 December 2026, Nm7 offers job seekers a free job board with a match score on every job, a free resume builder and ATS scan, skill checks and interview practice; companies can hire with Hire in 60 minutes, and colleges run placement drives. The current list of features is on nm7.si/about. |
| We do not claim this flow is live, or that NM7 has achieved instant hiring. | Since this article was first written, parts of this flow have gone live on Nm7, including AI job matching, skill checks and Hire in 60 minutes for companies; a person still makes every hiring decision. |
| We do not claim this flow is live or that it has delivered instant hiring. | Since this article was first written, parts of this flow have gone live on Nm7, including AI job matching, skill checks and Hire in 60 minutes for companies; a person still makes every hiring decision. |
| Instant hiring is part of NM7's long-term vision, not a live feature, and we claim no hiring speed for the platform. | As of 1 December 2026, companies on Nm7 can use Hire in 60 minutes to get a shortlist of candidates who are ready to join; a person still makes every hiring decision. |
| The full flow from job discovery to hiring is not live. | Parts of the flow from job discovery to hiring are live on Nm7 today; see nm7.si/about. |
| NM7's full flow from Job Discovery to Hiring is a long-term vision and is not live. | Parts of Nm7's flow from Job Discovery to Hiring are live today (see nm7.si/about); the rest is still being built. |
| The flow from Job Discovery to Hiring is NM7's long-term vision, with a human interview before any hire, and it is not live. | The flow from Job Discovery to Hiring keeps a human interview before any hire, and parts of it are live on Nm7 today. |
| NM7's Blinkit for hiring flow is a long-term vision, not a claim that instant hiring exists. | Nm7's Blink-it for hiring flow is partly live: companies can use Hire in 60 minutes, and a person still makes every hiring decision. |
| NM7's Blinkit for hiring flow is a long-term vision and not a live instant hiring feature. | Nm7's Blink-it for hiring flow is partly live: companies can use Hire in 60 minutes, and a person still makes every hiring decision. |
| NM7's AI Screening and AI Interview steps are part of a long-term vision, not live features. | Nm7 now runs skill checks before applying; which screening steps are open to everyone is listed on nm7.si/about. |
| AI Screening and AI Interview are steps in NM7's long-term vision and are not live features. | Nm7 now runs skill checks before applying; which screening steps are open to everyone is listed on nm7.si/about. |
| For NM7 it is a long-term vision, not a finished product. | For Nm7 it is the goal behind Hire in 60 minutes, which is live for companies today. |
| For NM7 it is a long-term vision to make hiring simple, fast and accessible. | For Nm7 it is the goal behind Hire in 60 minutes, which is live for companies today; a person still makes every hiring decision. |
| NM7 describes a flow from job discovery to hiring as a long-term vision, not a shipped feature. | Nm7 describes a flow from job discovery to hiring; parts of it, like Hire in 60 minutes for companies, are live today. |
| nm7.si does not offer an on-demand shift marketplace, and its long-term vision of a faster path from job discovery to hiring is not yet live. | nm7.si does not offer an on-demand shift marketplace. Its faster path from job discovery to hiring is partly live: companies can use Hire in 60 minutes. |
| nm7.si does not offer an on-demand shift marketplace, and the full flow is not live. | nm7.si does not offer an on-demand shift marketplace. Its faster path from job discovery to hiring is partly live: companies can use Hire in 60 minutes. |
| On-demand hiring is not the same as NM7's Blinkit for hiring vision, which is a long-term idea and not a live feature. | On-demand hiring is not the same as Nm7's Blink-it for hiring, which is about hiring for real jobs faster, not filling shifts, and is partly live today. |
| Instant hiring is part of NM7's long-term vision, not a live feature, and we claim no hiring speed. | As of 1 December 2026, companies on Nm7 can use Hire in 60 minutes to get a shortlist of candidates who are ready to join; a person still makes every hiring decision. |
| NM7's long-term vision includes an AI interview step between AI screening and a human interview, but that is a vision and not a shipped feature. | Nm7's flow has AI screening and an AI interview step before a human interview; which of these steps are open to everyone is listed on nm7.si/about. |
| NM7's long-term vision includes AI screening and AI interviews as steps between matching and a human interview, and that is a vision, not a shipped feature. | Nm7's flow has AI screening and an AI interview step before a human interview; which of these steps are open to everyone is listed on nm7.si/about. |
| NM7's Blinkit for hiring flow, from Job Discovery to Hiring, is a long-term vision and not something we claim to have delivered. | Nm7's Blink-it for hiring flow, from Job Discovery to Hiring, is partly live: companies can use Hire in 60 minutes, and a person still makes every hiring decision. |
| These sources are dated or mostly non-Indian, and NM7's Blinkit for hiring idea is a long-term vision, not a solution we claim to have delivered. | These sources are dated or mostly non-Indian. Nm7's Blink-it for hiring is partly live today, with Hire in 60 minutes for companies. |
| NM7's Blinkit for hiring idea is a long-term vision, and fairness checks and human interviews stay in it. | Nm7's Blink-it for hiring is partly live today, and fairness checks and human interviews stay in it. |

The brand line is always spelled "Blink-it for hiring" (with the hyphen) in new text. The old sentences on the left
say "Blinkit" because that is how the articles were written.

Left as written (a goal, not a claim that something is missing): sentences such as "NM7's long-term vision is a flow
from job discovery ... to a human interview" in ai-in-talent-acquisition, what-is-recruitment-automation,
ai-recruiting-vs-traditional-recruiting and how-to-reduce-time-to-hire.
