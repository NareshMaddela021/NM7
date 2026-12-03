---
slug: projects-on-resume
url: https://nm7.si/blog/projects-on-resume
queries: ["projects on resume"]
cms: own
author: Nm7 Team
published: 2026-10-16
updated: 2026-12-01
merged_from: ["how-to-list-projects-on-a-resume"]
title_and_meta: unchanged (the Search Console fixes PR owns them)
---
# How to List Projects on a Resume (B.Tech, MCA, BCA)

Live page: https://nm7.si/blog/projects-on-resume  
Search Console queries this page owns: "projects on resume"

## What changed and why

Adds a 40-60 word quick answer block, a placement table, a numbered how-to heading, the 'no numbers' section from the duplicate older article, 2 more FAQs and a GitHub Docs source. The older article how-to-list-projects-on-a-resume now redirects here (backend/app/blog/rebrand.py), so one page owns this query.

## Paste steps

1. Open Hygraph, project **nm7-blog**, model **Post**, and open the entry with slug `projects-on-resume`.
2. Leave **title**, **seoTitle** and **seoDescription** as they are. The Search Console fixes PR owns those; if it has landed a new title or description for this page, keep that one.
3. **excerpt**: replace it with the text under "Excerpt" below.
4. **content** is Rich Text. Open this file on GitHub (the normal rendered view, not Raw), select the rendered text between the "Body" heading and the "FAQ entries" heading, copy it and paste it over the whole content. Check that headings stay headings (H2 for "##", H3 for "###"), the quick answer stays a quote block, and the tables and links came through.
5. Keep the FAQ as the "Frequently asked questions" heading with each question as an H3 and its answer under it: the site now builds the FAQPage JSON-LD from that heading (frontend/src/lib/blog/faq.js), so there is no separate FAQ field to fill.
6. Author stays **Nm7 Team** (the site's only author entry).
7. Click **Save**, then **Publish**. The site rebuilds the blog on the next deploy.
8. After the next deploy, open https://nm7.si/blog/projects-on-resume and check: the quick answer box is first, the byline says "By Nm7 Team · Published ... · Updated ..." and the page source has an FAQPage JSON-LD block.

## Excerpt

How to list academic and personal projects on a resume, step by step, with copy-ready templates and example bullets for B.Tech, MCA and BCA students in India.

## Body

<!-- body:start -->
> **Quick answer:** Put 2 to 4 projects in their own Projects section, most relevant first. For each one, give a clear title, the tools used, your role, the team size and the dates, then 2 or 3 bullets on what you built, how you built it and the result. Add a working GitHub or demo link if you have one.

## Why do projects matter so much on a fresher resume?

For B.Tech, MCA and BCA students, projects are often the only real proof of skill. Your CGPA shows you studied. Your projects show you can build something. Interviewers in campus placements and off-campus drives often spend a large part of the technical round asking about your projects.

That is also why you must understand every project you list. If you cannot explain the database design or why you chose a library, it can hurt more than it helps.

## Where should the Projects section go?

It depends on how much work experience you have:

| Your situation | Where to put Projects | Why |
|---|---|---|
| Fresher | After Education and Skills, before Internships (or after, if the internship is stronger) | Projects are your main proof of skill |
| Final-year student, no internship | Near the top; it can be your biggest section | It is the strongest evidence you have |
| 1 to 3 years of experience | After Experience, with only 1 or 2 strong projects | Work bullets now carry most of the weight |

See the full section order in our [resume format for freshers in India](https://nm7.si/blog/resume-format-for-freshers-india).

## How do you list a project on a resume, step by step?

1. **Project title:** a clear name that says what it is, such as "Hostel Mess Feedback App", not "Project 1".
2. **Tech stack or tools:** Java, Spring Boot, MySQL, React, Python, Arduino, MATLAB, and so on.
3. **Type and role:** final-year project, mini project, personal project or hackathon; solo or team of 4.
4. **Dates:** month and year, for example "Jan 2026 – Apr 2026".
5. **2–3 bullet points:** what you built, your part, and the result.
6. **Link:** GitHub repo, live demo or a short video, if it exists and works.

## Project write-up templates you can copy

Use this simple formula for each bullet: **Action verb + what you built + tools + result or scale**. Need more verbs? Use our list of [150 action verbs for resumes](https://nm7.si/blog/action-verbs-for-resume).

All names, numbers and links below are examples. Replace them with your own true details.

### Template 1: B.Tech CSE / IT final-year project

**Smart Attendance System using Face Recognition** | Python, OpenCV, Flask, MySQL | Final-year project, team of 4 | Aug 2025 – Mar 2026 | github.com/yourname/smart-attendance

- Built a web app that marks classroom attendance from a camera feed using OpenCV face recognition.
- Designed the MySQL database and REST APIs in Flask for student, class and attendance records (my main role).
- Tested with 60 students across 2 sections; reduced roll-call time from about 10 minutes to under 2 minutes per class.

### Template 2: B.Tech ECE / EEE hardware project

**IoT-based Water Tank Level Monitor** | Arduino Uno, ESP8266, ultrasonic sensor, Blynk | Mini project, team of 3 | Jan 2025 – Apr 2025

- Designed a circuit that measures tank water level with an ultrasonic sensor and sends readings over Wi-Fi.
- Programmed the ESP8266 to send mobile alerts when the level drops below 20% and switch the pump automatically.
- Installed and tested the setup in my apartment building in Hyderabad for 3 weeks.

### Template 3: B.Tech Mechanical / Civil project

**Design and Analysis of a Lightweight Bicycle Frame** | SolidWorks, ANSYS | Final-year project, team of 4 | Jul 2025 – Feb 2026

- Modelled a bicycle frame in SolidWorks and compared steel and aluminium designs.
- Ran static stress analysis in ANSYS under rider load and identified the weakest joint.
- Proposed a modified design that lowered frame weight in simulation while staying within safe stress limits.

### Template 4: MCA project

**Online Library Management System** | Java, Spring Boot, React, PostgreSQL | MCA major project, solo | Jan 2026 – May 2026 | Live demo link

- Developed a full-stack app for book search, issue, return and fine calculation with role-based login for students and librarians.
- Wrote REST APIs in Spring Boot and built the front end in React with form validation.
- Deployed on a free cloud tier; used by my college library staff for a 2-week trial with 150+ book records.

### Template 5: BCA project

**Billing and Inventory App for a Kirana Store** | PHP, MySQL, HTML, CSS, JavaScript | BCA final project, team of 2 | Nov 2025 – Mar 2026

- Built a billing app that prints GST invoices and updates stock automatically after each sale.
- Created a low-stock report so the shop owner knows what to reorder each week.
- Collected feedback from a local shop owner in Jaipur and added barcode search based on that feedback.

### Template 6: Data analysis project (any branch)

**Restaurant Ratings Data Analysis** | Python (Pandas, Matplotlib), Power BI | Personal project | Jun 2025 | github.com/yourname/restaurant-analysis

- Cleaned a public Kaggle dataset of 9,000+ restaurant listings and removed duplicates and missing values.
- Analysed ratings, cost for two and cuisine type by city, and built a 2-page Power BI dashboard.
- Found that the highest-rated restaurants in the sample were not the most expensive, and shared the findings on LinkedIn.

## Before and after: fixing a weak project entry

**Before:**

- Project: E-commerce website. Worked on front end and back end. Used many technologies.

**After:**

- **ShopEasy – E-commerce Web App** | MERN stack (MongoDB, Express, React, Node.js) | Team of 3 | Sep–Dec 2025
- Built product listing, cart and checkout pages in React with a Node.js and Express back end.
- Added JWT login and Razorpay test-mode payments; handled the cart and payment modules myself.

The second version tells the recruiter the exact skills, your own part and what the app does. It also gives the interviewer good questions to ask you.

## How do you write project bullets when you have no numbers?

Describe the scope, the action and the result you can honestly state. Many student projects have no metrics, and that is fine.

When you have no numbers, use one of these instead:

- **Scale:** the size of the data, the number of users or the number of features.
- **Outcome:** what the project let someone do, such as "lets students compare bus routes".
- **Recognition:** a hackathon placement, a faculty review or a committee that used the output.
- **Proof:** a link to code or a demo that a recruiter can open.

Never invent figures. Interviewers often ask follow-up questions about the numbers on a resume, so use only ones you can explain.

## Common mistakes when listing projects

- **Listing 6–8 small projects.** Pick the best 2–4. Quality beats quantity.
- **Copying a tutorial project as your own.** If you followed a course, say so, or add your own features first.
- **No tools mentioned.** Recruiters search for skill names like "React" or "SQL". Put them in the project line too, not only in Skills.
- **Hiding team work.** Say "team of 4" and explain your part. It is honest and shows teamwork.
- **Broken GitHub links** or empty repositories. Check every link before you apply.
- **Long paragraphs.** Keep 2–3 bullets, one or two lines each.

Software roles need extra care here. See our [software engineer fresher resume guide](https://nm7.si/blog/software-engineer-fresher-resume) for a full sample.

## Add your projects faster with nm7.si

The [nm7.si resume builder](https://nm7.si/builder) has a projects section with guidance on what to write. You can keep all your projects saved and use the show/hide switch to pick the 2–4 that fit each job. Templates are clean, single-column and ATS-friendly, and you can download as PDF or Word or share a link.

## Frequently asked questions

### Should a fresher put projects on a resume?

Yes. For most freshers, projects are the clearest proof of skill, and interviewers often ask about them in technical rounds. List only projects you can explain in depth.

### How many projects should a fresher put on a resume?

Two to four is a good number. Choose the ones most related to the job and the ones you can explain in depth.

### Where do I put projects on a resume?

For freshers, put a Projects section after Education and Skills. With one to three years of experience, move it after Experience and keep only one or two strong projects.

### Can I add a mini project or a college assignment?

Yes, if it shows a skill the job needs. Label it clearly as a mini project and keep it short.

### Should I add a project I did by following a YouTube tutorial?

Only if you changed or added something yourself and you understand how it works. Mention what you added in the bullets.

### Do I need a GitHub link for every project?

It is not required, but it helps for software roles. GitHub's own documentation says a README tells visitors what the project does, why it is useful and how to get started, so add one with working code.

### What if my project was a team project?

Write the team size and clearly describe your own part, such as "Designed the database and login module".

## Sources

- [GitHub Docs: About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
<!-- body:end -->

## FAQ entries

For checking only: these are the questions the site reads from the FAQ heading in the body.

<!-- faq:start -->
- Q: Should a fresher put projects on a resume?
  A: Yes. For most freshers, projects are the clearest proof of skill, and interviewers often ask about them in technical rounds. List only projects you can explain in depth.
- Q: How many projects should a fresher put on a resume?
  A: Two to four is a good number. Choose the ones most related to the job and the ones you can explain in depth.
- Q: Where do I put projects on a resume?
  A: For freshers, put a Projects section after Education and Skills. With one to three years of experience, move it after Experience and keep only one or two strong projects.
- Q: Can I add a mini project or a college assignment?
  A: Yes, if it shows a skill the job needs. Label it clearly as a mini project and keep it short.
- Q: Should I add a project I did by following a YouTube tutorial?
  A: Only if you changed or added something yourself and you understand how it works. Mention what you added in the bullets.
- Q: Do I need a GitHub link for every project?
  A: It is not required, but it helps for software roles. GitHub's own documentation says a README tells visitors what the project does, why it is useful and how to get started, so add one with working code.
- Q: What if my project was a team project?
  A: Write the team size and clearly describe your own part, such as "Designed the database and login module".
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
      "name": "Should a fresher put projects on a resume?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. For most freshers, projects are the clearest proof of skill, and interviewers often ask about them in technical rounds. List only projects you can explain in depth."
      }
    },
    {
      "@type": "Question",
      "name": "How many projects should a fresher put on a resume?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Two to four is a good number. Choose the ones most related to the job and the ones you can explain in depth."
      }
    },
    {
      "@type": "Question",
      "name": "Where do I put projects on a resume?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "For freshers, put a Projects section after Education and Skills. With one to three years of experience, move it after Experience and keep only one or two strong projects."
      }
    },
    {
      "@type": "Question",
      "name": "Can I add a mini project or a college assignment?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, if it shows a skill the job needs. Label it clearly as a mini project and keep it short."
      }
    },
    {
      "@type": "Question",
      "name": "Should I add a project I did by following a YouTube tutorial?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Only if you changed or added something yourself and you understand how it works. Mention what you added in the bullets."
      }
    },
    {
      "@type": "Question",
      "name": "Do I need a GitHub link for every project?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "It is not required, but it helps for software roles. GitHub's own documentation says a README tells visitors what the project does, why it is useful and how to get started, so add one with working code."
      }
    },
    {
      "@type": "Question",
      "name": "What if my project was a team project?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Write the team size and clearly describe your own part, such as \"Designed the database and login module\"."
      }
    }
  ]
}
```

## Links checked on 1 December 2026

Every outside link in the body, fetched from a CI runner (outside India).

| Link | Result |
|---|---|
| https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes | 200 OK |
