# FalinX — Thai job hunt kit

Collects job posts from Thai job boards, saves each one with its link and any
contact e-mail/phone, then (with Claude) writes a tailored resume and cover
letter for each. You review and click send.

```
applications/
  tracker.csv                     ← every job: status, company, e-mail, link (opens in Excel)
  20261123_<company>_<title>_<id>/
    job.md        ← full job description, link, e-mail, HR contact
    resume.md / resume.docx              ← tailored CV
    cover_letter.md / cover_letter.docx  ← tailored letter
    notes.md      ← fit score, gaps, how to apply, ready e-mail text
```

## Sources

| Board | Works from cloud session | Notes |
|---|---|---|
| JobThai (jobthai.com) | yes | full description + HR contact name/phone/e-mail when listed |
| LinkedIn (public jobs) | yes | full description; most apply via link |
| Remotive, Remote OK, Himalayas, Jobicy, We Work Remotely | yes | worldwide remote; only jobs open to someone in Thailand (worldwide / APAC / UTC+7) are kept |
| JobsDB (th.jobsdb.com) | via your **JobsDB alert e-mails** | Claude reads them through the Gmail connector and runs `import-email`. The direct search (`-s jobsdb`) works only on your own computer: Cloudflare blocks cloud IPs |

**JobsDB alerts:** on th.jobsdb.com, search for a role, then click *Save search* / *Get job alerts* and choose daily e-mails.
Each saved search (e.g. "Marketing", "Brand Manager") sends up to 20 new jobs a day, and the kit picks up all of them.

## Use

1. Paste your CV into `profile/base_cv.md`; set keywords in `profile/search.toml`.
2. Ask Claude: **"run the job hunt"** — it runs the search, then the
   `tailor-applications` skill writes resume, letter and notes for each job and
   builds the .docx files.
3. Open each folder, review, send. Mark it: `python -m jobhunt status <folder> sent`.

Manual commands:

```bash
pip install requests beautifulsoup4 lxml python-docx
python -m jobhunt search                       # uses profile/search.toml
python -m jobhunt search -k "data analyst" --limit 10 -s jobthai
python -m jobhunt import-email alert1.txt ...  # JobsDB alert e-mails saved as text
python -m jobhunt list                         # jobs still to prepare
python -m jobhunt render                       # .md → .docx
python -m jobhunt status <folder> sent         # new / drafted / sent / skipped / interview
```

Duplicates are skipped automatically (by job link), so you can run the search
daily and only new posts are added.

Please use it gently: it waits between requests and only reads public pages.
Check each site's terms if you run it at large volume.
