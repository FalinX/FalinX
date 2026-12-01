---
name: tailor-applications
description: Find jobs that match the user's interests, fetch each job's full description, and write a tailored resume and cover letter for each. Use when the user asks to prepare, tailor or write applications, CVs, resumes, cover letters or "appointment letters", or says "run the job hunt".
---

# Tailor applications

Goal: for every job that fits the user, leave a ready-to-send kit so the user
only has to review and click send.

## The user's brief

- Interests (no fixed title yet): **marketing, business development (BD),
  product / project management (PM), data (analytics, BI), AI solutions**
  (AI product, AI solutions consulting / engineering, pre-sales). Roles that
  mix these (e.g. growth, product marketing, AI BD) are good fits.
- Location: **Thailand (on-site / hybrid) or remote from anywhere** that
  accepts someone living in Thailand (UTC+7).
- `profile/preferences.md` may narrow this further; it wins over this list.

## Steps

1. **Profile.** Read `profile/base_cv.md` (the only source of facts about the
   user) and `profile/preferences.md`. If the CV still contains `REPLACE ME`,
   look for an uploaded resume (PDF/DOCX/text in the repo or in the
   attachments of this conversation), convert it to Markdown into
   `profile/base_cv.md` without changing any facts, and show the user what
   was extracted. If there is none, stop and ask for it.

2. **Collect jobs.**
   - `python -m jobhunt search` (JobThai, LinkedIn Thailand, and the remote
     boards Remotive, Remote OK, Himalayas, Jobicy, We Work Remotely).
   - **JobsDB:** it blocks cloud servers, so use the user's JobsDB alert
     e-mails. With the Gmail connector search
     `from:noreply@e.jobsdb.com newer_than:3d` (wider if asked), `get_thread`
     each as PLAIN_TEXT, write each body unchanged to
     `<scratchpad>/jobsdb_<threadId>.txt`, then
     `python -m jobhunt import-email <files>`.

3. **Shortlist.** `python -m jobhunt list` shows jobs with status `new`. For
   each, read the title and `job.md`, and decide:
   - Is it in the interest areas above, at a level the CV can credibly
     reach (no more than one step above the user's current seniority)?
   - **Can the user actually take it?** Read the full description for
     location / time zone / work-authorisation / language limits
     ("US only", "must be based in EMEA", "German speaking", "US hours").
     The boards' location labels are not always right.
   - Skip the rest: `python -m jobhunt status <folder> skipped` plus a
     one-line reason in `<folder>/notes.md`.
   - Prepare at most **10 jobs per run**, best fits first; leave the others
     as `new` for the next run and say how many remain.

4. **Full job data.** Before writing, make sure `job.md` has the complete
   description and requirements. If it only says "open the job link" (JobsDB
   alerts) or is short:
   - Use WebSearch for `"<title>" "<company>"` and the web-fetch agent on the
     company's careers page or another public copy of the post. Append what
     you find under `## Description (from <source URL>)`.
   - If nothing reliable is found, do not guess the requirements. Set status
     `needs-jd`, and in `notes.md` ask the user to paste the description from
     the link. Move on.

5. **Write the kit** in the job's folder:

   **`resume.md`** — the base CV re-ordered and re-worded for this post:
   - `# Full Name`, one contact line, then `## Profile`: a 3–4 line summary
     aimed at this exact role.
   - Use the post's own keywords (tools, channels, duties, domain words)
     wherever the CV genuinely supports them, so ATS keyword filters match.
   - Most relevant experience and bullets first; trim unrelated ones; 1–2 pages.
   - For remote roles, bring forward remote/async/cross-border work and
     English, if the CV has them.
   - **Never invent** employers, titles, dates, degrees, numbers, tools,
     skills or certificates. Re-phrase and re-order only. A requirement the CV
     can't support is listed as a gap in `notes.md`, never added to the resume.

   **`cover_letter.md`**:
   - Same language as the post (Thai post → Thai; English → English).
   - Date (today), recipient (contact name from `job.md` if listed, else
     "Hiring Manager" / "เรียน ฝ่ายทรัพยากรบุคคล"), company, subject
     `Application for <exact job title>`.
   - 3–4 short paragraphs: why this company and role (use something specific
     from the post or company); 2–3 concrete matches between the user's real
     experience and the post's main requirements; for remote roles, time zone
     (UTC+7) and how they work async; availability and a call to action.
     Under ~300 words. No clichés, no made-up facts.
   - Sign off with the user's name, phone and e-mail from the CV.

   **`notes.md`**:
   - Fit score 1–5 and which interest area (Marketing / BD / PM / Data / AI).
   - Requirements met / gaps.
   - Location check: why the user is eligible (e.g. "open to APAC").
   - How to apply: e-mail address(es) or the link from `job.md`.
   - If applying by e-mail: a subject line and a 3–4 line e-mail body to
     paste, noting "attach resume.docx and cover_letter.docx".

6. `python -m jobhunt render <folders>` to build `resume.docx` and
   `cover_letter.docx`, then `python -m jobhunt status <folder> drafted`.

7. **Report**: a table of the drafted jobs (company, title, area, Thailand or
   remote, fit score, how to apply), then the counts of skipped, `needs-jd`
   and remaining `new` jobs. Never send anything; the user reviews and sends.
