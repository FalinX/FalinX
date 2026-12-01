"""LinkedIn public (logged-out) job search for Thailand."""
from __future__ import annotations

import re
import time
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..common import Job, find_emails, get, html_to_text

SEARCH = (
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
    "?keywords={kw}&location={loc}&start={start}&sortBy=DD"
)
DETAIL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"


def search(s, keyword: str, location: str = "Thailand", limit: int = 20, posted_days: int | None = None, **_):
    jobs: list[Job] = []
    start = 0
    while len(jobs) < limit:
        url = SEARCH.format(kw=quote_plus(keyword), loc=quote_plus(location), start=start)
        if posted_days:
            url += f"&f_TPR=r{posted_days * 86400}"
        r = get(s, url)
        if r.status_code != 200 or not r.text.strip():
            break
        soup = BeautifulSoup(r.text, "lxml")
        cards = soup.select("div.base-card")
        if not cards:
            break
        for c in cards:
            urn = c.get("data-entity-urn", "")
            m = re.search(r"(\d+)$", urn)
            if not m:
                continue
            jid = m.group(1)
            title = c.select_one(".base-search-card__title")
            comp = c.select_one(".base-search-card__subtitle")
            loc = c.select_one(".job-search-card__location")
            when = c.select_one("time")
            jobs.append(
                Job(
                    source="linkedin",
                    job_id=jid,
                    title=title.get_text(strip=True) if title else "",
                    company=comp.get_text(strip=True) if comp else "",
                    url=f"https://www.linkedin.com/jobs/view/{jid}",
                    location=loc.get_text(strip=True) if loc else "",
                    posted=when.get("datetime", "") if when else "",
                )
            )
            if len(jobs) >= limit:
                break
        start += len(cards)
        time.sleep(1.5)
    return jobs


def enrich(s, job: Job) -> Job:
    r = get(s, DETAIL.format(id=job.job_id))
    if r.status_code != 200:
        return job
    soup = BeautifulSoup(r.text, "lxml")
    desc = soup.select_one(".show-more-less-html__markup") or soup.select_one(".description__text")
    if desc:
        job.description = html_to_text(str(desc))
    for li in soup.select(".description__job-criteria-item"):
        h = li.select_one("h3")
        v = li.select_one("span")
        if h and v and "Employment type" in h.get_text():
            job.employment_type = v.get_text(strip=True)
    ext = soup.select_one("a.apply-button, code#applyUrl")
    if ext is not None:
        href = ext.get("href") or ext.get_text()
        m = re.search(r"url=([^&\"]+)", href or "")
        job.apply_url = (m.group(1) if m else href or "").strip()
    job.emails = find_emails(job.description)
    return job
