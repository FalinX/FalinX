"""Parse JobsDB job-alert e-mails ("งานใหม่ 20 ตำแหน่งจาก ...", from noreply@e.jobsdb.com).

JobsDB blocks automated access from cloud servers, but it e-mails your saved
searches to you every day. Claude reads those e-mails through the Gmail
connector, saves each plain-text body to a file, and this module turns them
into Job records. The links are JobsDB's own redirect links: they open the
real job page in your browser.
"""
from __future__ import annotations

import hashlib
import re

from ..common import Job

LINK = re.compile(r"\[(https://url\.jobsdb\.com/[^\]\s]+)\]")
# Chunks that are e-mail chrome, not a job card
NOT_A_JOB = ("สวัสดี", "ดูเลย", "ดาวน์โหลด", "ดูตำแหน่ง", "เรามีคำแนะนำ", "มีตำแหน่งงานใหม่",
             "%%", "©", "แก้ไขการแจ้งเตือน", "ยกเลิกรับ", "ความเป็นส่วนตัว", "ติดต่อเรา",
             "งานที่คุณอาจจะพลาดไป", "apple store", "google play")
SALARY = re.compile(r"฿|per month|ต่อเดือน|THB", re.I)
POSTED = re.compile(r"^(ลงประกาศเมื่อ|Posted)\s*(.*)$")


def job_key(title: str, company: str) -> str:
    return hashlib.sha1(f"{title.strip().lower()}|{company.strip().lower()}".encode()).hexdigest()[:10]


def parse(body: str, received: str = "") -> list[Job]:
    parts = LINK.split(body)
    # parts = [text, url, text, url, ...]; a job card is the text right before its job link
    jobs: list[Job] = []
    for i in range(0, len(parts) - 1, 2):
        text, url = parts[i], parts[i + 1]
        lines = [l.strip() for l in text.splitlines() if l.strip() and l.strip().lower() != "logo"]
        if not 3 <= len(lines) <= 5 or any(m in text for m in NOT_A_JOB):
            continue
        title, company, *rest = lines
        posted = location = salary = ""
        for l in rest:
            if m := POSTED.match(l):
                posted = m.group(2)
            elif SALARY.search(l):
                salary = l
            elif not location:
                location = l
        if not location:
            continue
        jobs.append(Job(source="jobsdb", job_id=job_key(title, company), title=title, company=company,
                        url=url, location=location, salary=salary, posted=posted or received[:10],
                        description="_From a JobsDB alert e-mail. Open the job link for the full description._"))
    return jobs
