"""JobsDB Thailand (th.jobsdb.com, part of SEEK).

JobsDB sits behind Cloudflare and blocks most cloud / data-centre IPs, so this
source usually only works when the tool runs on your own computer or home
network. When it is blocked it prints a warning and returns nothing; the other
sources still run.
"""
from __future__ import annotations

import time

from ..common import Job, find_emails, get, html_to_text

SEARCH = "https://th.jobsdb.com/api/jobsearch/v5/search"
DETAIL_PAGE = "https://th.jobsdb.com/job/{id}"


class Blocked(RuntimeError):
    pass


def search(s, keyword: str, limit: int = 20, location: str = "All Thailand", **_):
    jobs: list[Job] = []
    page = 1
    while len(jobs) < limit:
        r = get(s, SEARCH, params={
            "siteKey": "TH-Main", "sitekey": "TH-Main", "where": location, "keywords": keyword,
            "page": page, "pageSize": 30, "locale": "en-TH", "sortmode": "ListedDate",
        })
        if r.status_code == 403 or "cloudflare" in r.text[:2000].lower():
            raise Blocked("JobsDB blocked this network (Cloudflare). Run the tool from your own computer.")
        if r.status_code != 200:
            break
        items = r.json().get("data", [])
        if not items:
            break
        for it in items:
            locs = it.get("locations") or [{}]
            jobs.append(Job(
                source="jobsdb",
                job_id=str(it.get("id")),
                title=it.get("title", ""),
                company=(it.get("advertiser") or {}).get("description", "") or it.get("companyName", ""),
                url=DETAIL_PAGE.format(id=it.get("id")),
                location=locs[0].get("label", "") if locs else "",
                salary=it.get("salaryLabel", "") or "",
                posted=it.get("listingDate", ""),
                employment_type=", ".join(it.get("workTypes") or []),
                description="\n".join(f"- {b}" for b in it.get("bulletPoints") or []) or it.get("teaser", ""),
            ))
            if len(jobs) >= limit:
                break
        page += 1
        time.sleep(1.5)
    return jobs


def enrich(s, job: Job) -> Job:
    r = get(s, job.url)
    if r.status_code != 200:
        return job
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(r.text, "lxml")
    node = soup.select_one('[data-automation="jobAdDetails"]')
    if node:
        job.description = html_to_text(str(node))
    job.emails = find_emails(job.description)
    return job
