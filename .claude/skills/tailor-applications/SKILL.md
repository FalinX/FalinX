---
name: tailor-applications
description: Write a tailored resume and cover letter for each collected Thai job post. Use when the user asks to prepare, tailor or write applications, CVs, resumes, cover letters or "appointment letters" for jobs in applications/, or says "run the job hunt".
---

# Tailor applications

Goal: for every job folder that still needs it, leave a ready-to-send kit so the
user only has to review and click send.

## Steps

1. If the user asked for fresh jobs (or `applications/tracker.csv` has no rows
   with status `new`), collect them first:
   - `python -m jobhunt search` (JobThai + LinkedIn).
   - **JobsDB** blocks cloud servers, so read the user's JobsDB alert e-mails
     instead. With the Gmail connector, search
     `from:noreply@e.jobsdb.com newer_than:3d` (widen the window if the user
     asks), `get_thread` each result as PLAIN_TEXT, write each body unchanged
     to `<scratchpad>/jobsdb_<threadId>.txt`, then run
     `python -m jobhunt import-email <those files>`. Repeats are skipped.
   - JobsDB alert jobs have no description. Before tailoring one, use
     WebSearch (`"<title>" "<company>" jobsdb`) to find the post's
     duties and requirements, and add them under `## Description (from web
     search)` in its `job.md` with the source URL. If nothing is found, tailor
     from the title only and say so in `notes.md`.
2. Read `profile/base_cv.md` (the single source of truth about the user) and
   `profile/preferences.md` if it exists. If `base_cv.md` still contains
   `REPLACE ME`, stop and ask the user for their CV.
3. Run `python -m jobhunt list` to get folders with status `new`. Skip jobs that
   are a clear mismatch (wrong field, seniority far off, a requirement the CV
   plainly cannot meet such as a licence, or a language the user does not have).
   For a skipped job, run `python -m jobhunt status <folder> skipped` and write
   one line why in `<folder>/notes.md`.
4. For each remaining folder, read `job.md` and write three files in that folder:

   **`resume.md`** — the base CV re-ordered and re-worded for this post:
   - Start with `# Full Name`, then one contact line, then `## Profile` with a
     3–4 line summary aimed at this role.
   - Mirror the post's own keywords (tools, channels, duties) where the CV
     genuinely supports them, so ATS keyword filters match.
   - Put the most relevant experience and bullets first; trim unrelated ones.
   - Keep it to what fits on 1–2 pages.
   - **Never invent** employers, titles, dates, degrees, numbers, skills or
     certificates. Re-phrasing and re-ordering only. If the post asks for
     something the CV lacks, leave it out and note it in `notes.md`.

   **`cover_letter.md`** — the application letter:
   - Same language as the job post (Thai post → Thai letter; English post →
     English letter). If the post mixes both, use English unless it says
     Thai applications only.
   - Date (today), recipient (contact name from `job.md` if listed, else
     "Hiring Manager" / "เรียน ฝ่ายทรัพยากรบุคคล"), company, a subject line
     `Application for <exact job title>`.
   - 3–4 short paragraphs: why this company/role; 2–3 concrete matches between
     the user's real experience and the post's requirements; availability and
     a call to action. Under ~300 words. No clichés, no made-up facts.
   - Sign off with the user's name, phone and e-mail from the CV.

   **`notes.md`** — for the user's review:
   - Fit score 1–5 and one line why.
   - Requirements they meet / gaps.
   - How to apply: the e-mail address(es) or the link from `job.md`.
   - If there is an e-mail: a ready e-mail subject line and a 3–4 line e-mail
     body to paste, with "attach resume.docx" noted.

5. Run `python -m jobhunt render` to produce `resume.docx` and
   `cover_letter.docx` from the drafts, then
   `python -m jobhunt status <folder> drafted` for each folder done.
6. Finish with a short table: company, title, fit score, how to apply
   (email or link). Do not send anything — the user reviews and sends.
