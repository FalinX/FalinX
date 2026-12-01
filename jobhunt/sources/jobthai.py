"""JobThai (jobthai.com) — the largest Thai-language job board."""
from __future__ import annotations

import json
import re
import time
from urllib.parse import quote_plus

from ..common import Job, find_emails, get, html_to_text

SEARCH = "https://www.jobthai.com/{lang}/jobs?keyword={kw}&page={page}"
DETAIL = "https://www.jobthai.com/{lang}/company/job/{id}"


def _next_data(html: str) -> dict:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    return json.loads(m.group(1)) if m else {}


def search(s, keyword: str, limit: int = 20, lang: str = "en", **_):
    jobs: list[Job] = []
    page = 1
    while len(jobs) < limit:
        r = get(s, SEARCH.format(lang=lang, kw=quote_plus(keyword), page=page))
        if r.status_code != 200:
            break
        data = _next_data(r.text)
        rq = data.get("props", {}).get("apolloState", {}).get("ROOT_QUERY", {})
        key = next((k for k in rq if k.startswith("searchJobs")), None)
        items = (rq.get(key) or {}).get("data", {}).get("data", []) if key else []
        if not items:
            break
        for it in items:
            loc = ", ".join(
                x for x in [it.get("workLocation"), (it.get("district") or {}).get("name"), (it.get("province") or {}).get("name")] if x
            )
            jobs.append(
                Job(
                    source="jobthai",
                    job_id=str(it["id"]),
                    title=it.get("jobTitle", ""),
                    company=it.get("companyName", ""),
                    url=DETAIL.format(lang=lang, id=it["id"]),
                    location=loc,
                    salary=it.get("salary") or "",
                    posted=it.get("updatedAt", ""),
                )
            )
            if len(jobs) >= limit:
                break
        page += 1
        time.sleep(1.5)
    return jobs


def _ld_json(html: str) -> dict:
    """JobThai ships schema.org JobPosting JSON-LD inside a Next.js script push."""
    m = re.search(r'"type":"application/ld\+json","children":("(?:[^"\\]|\\.)*")', html)
    if m:
        try:
            return json.loads(json.loads(m.group(1)))
        except json.JSONDecodeError:
            pass
    for raw in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(raw)
            if d.get("@type") == "JobPosting":
                return d
        except json.JSONDecodeError:
            continue
    return {}


def enrich(s, job: Job) -> Job:
    r = get(s, job.url)
    if r.status_code != 200:
        return job
    ld = _ld_json(r.text)
    parts = []
    if ld.get("description"):
        parts.append("## Responsibilities\n" + html_to_text(ld["description"]))
    for key, label in [("qualifications", "Qualifications"), ("experienceRequirements", "Experience"),
                       ("educationRequirements", "Education"), ("jobBenefits", "Benefits")]:
        v = ld.get(key)
        if isinstance(v, dict):
            v = v.get("description") or v.get("credentialCategory") or ""
        if v:
            parts.append(f"## {label}\n" + html_to_text(str(v)))
    job.description = "\n\n".join(parts)
    job.employment_type = ld.get("employmentType", "") or job.employment_type
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(r.text, "lxml")
    bits = []
    for el in soup.select('[id^="contact-"]'):
        if el.get("id", "").startswith("contact-website-"):
            continue
        txt = " ".join(el.get_text(" ", strip=True).split())
        if txt and txt not in bits:
            bits.append(txt)
    job.contact = " | ".join(bits)
    job.emails = []
    for a in soup.select('a[href^="mailto:"]'):
        job.emails.append(a["href"][7:].split("?")[0])
    # Contact e-mails appear in the page payload; the description text is checked first.
    job.emails = find_emails(job.description, job.contact, " ".join(job.emails))
    return job
