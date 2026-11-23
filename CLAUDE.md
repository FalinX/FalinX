# FalinX

Thai job hunt kit. See README.md.

- `python -m jobhunt search` collects posts into `applications/` (one folder per job + `tracker.csv`).
- The `tailor-applications` skill writes `resume.md`, `cover_letter.md`, `notes.md` per job, then `python -m jobhunt render` makes .docx.
- `profile/base_cv.md` is the only source of facts about the user. Never invent experience, numbers, or qualifications.
- Never send applications or e-mails on the user's behalf; they review and send.
