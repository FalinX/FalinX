"""Worldwide remote-job boards with open public feeds (full descriptions included).

Each board asks that listings link back to the original post, which job.md
always does. Only jobs that can be done from Thailand are kept (see
`location_ok`).
"""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from ..common import Job, find_emails, get, html_to_text

# Words that mean "you can apply from Thailand". Overridable in search.toml
# (remote_regions_ok).
DEFAULT_OK = ["anywhere", "worldwide", "global", "world", "asia", "apac", "asia-pacific",
              "asia pacific", "southeast asia", "south east asia", "sea", "thailand", "bangkok",
              "utc+7", "gmt+7", "ict"]


def location_ok(loc: str, regions_ok: list[str] | None = None) -> bool:
    loc = (loc or "").strip().lower()
    if not loc:
        return True  # boards leave it empty for "anywhere"
    ok = regions_ok or DEFAULT_OK
    return any(re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", loc) for w in ok)


def _kw_match(keyword: str, *texts: str) -> bool:
    hay = " ".join(t or "" for t in texts).lower()
    return all(re.search(rf"\b{re.escape(w)}", hay) for w in keyword.lower().split())


# A title naming another region ("... (EMEA)", "US Remote") means it is not open to Thailand.
OTHER_REGION = re.compile(r"\b(US|USA|U\.S\.|NA|EU|UK|EMEA|LATAM|DACH|ANZ|AMER|Americas?|United States|"
                          r"North America|Europe|European|Canada|Germany|France|Spain|Brazil|Mexico|India|"
                          r"Australia|Ireland|Netherlands|Poland|Japan|Korea|Southeast(?! Asia))\b")


def _finish(j: Job) -> Job | None:
    if OTHER_REGION.search(j.title) and not re.search(r"asia|apac|thai|global|worldwide", j.title, re.I):
        return None
    j.emails = find_emails(j.description)
    return j


def _add(out: list, job: Job | None) -> None:
    if job is not None:
        out.append(job)


# --- Remotive -----------------------------------------------------------------
class remotive:
    @staticmethod
    def search(s, keyword, limit=20, regions_ok=None, **_):
        r = get(s, "https://remotive.com/api/remote-jobs", params={"search": keyword, "limit": 100})
        out = []
        for it in r.json().get("jobs", []) if r.status_code == 200 else []:
            if not _kw_match(keyword, it.get("title"), it.get("category")):
                continue
            if not location_ok(it.get("candidate_required_location", ""), regions_ok):
                continue
            _add(out, _finish(Job(source="remotive", job_id=str(it["id"]), title=it["title"],
                                   company=(it.get("company_name") or "").strip(), url=it["url"],
                                   location="Remote - " + (it.get("candidate_required_location") or "Anywhere"),
                                   salary=it.get("salary") or "", posted=it.get("publication_date", ""),
                                   employment_type=it.get("job_type", ""),
                                   description=html_to_text(it.get("description", "")))))
            if len(out) >= limit:
                break
        return out

    @staticmethod
    def enrich(s, job):
        return job


# --- Remote OK ----------------------------------------------------------------
class remoteok:
    _cache = None

    @classmethod
    def search(cls, s, keyword, limit=20, regions_ok=None, **_):
        if cls._cache is None:  # one feed of all recent jobs; filtered locally
            r = get(s, "https://remoteok.com/api")
            cls._cache = [x for x in (r.json() if r.status_code == 200 else []) if "id" in x]
        out = []
        for it in cls._cache:
            if not _kw_match(keyword, it.get("position"), " ".join(it.get("tags") or [])):
                continue
            if not location_ok(it.get("location", ""), regions_ok):
                continue
            sal = ""
            if it.get("salary_min"):
                sal = f"USD {it['salary_min']:,}–{it.get('salary_max', 0):,} / year"
            _add(out, _finish(Job(source="remoteok", job_id=str(it["id"]), title=it.get("position", ""),
                                   company=it.get("company", ""), url=it.get("url", ""),
                                   location="Remote - " + (it.get("location") or "Anywhere"), salary=sal,
                                   posted=it.get("date", ""), apply_url=it.get("apply_url", ""),
                                   description=html_to_text(it.get("description", "")))))
            if len(out) >= limit:
                break
        return out

    @staticmethod
    def enrich(s, job):
        return job


# --- Himalayas ----------------------------------------------------------------
class himalayas:
    @staticmethod
    def search(s, keyword, limit=20, regions_ok=None, **_):
        out, page = [], 1
        while len(out) < limit and page <= 3:
            r = get(s, "https://himalayas.app/jobs/api/search", params={"q": keyword, "country": "TH", "page": page})
            jobs = r.json().get("jobs", []) if r.status_code == 200 else []
            if not jobs:
                break
            for it in jobs:
                locs = it.get("locationRestrictions") or []
                if not _kw_match(keyword, it.get("title"), " ".join(it.get("categories") or [])):
                    continue
                sal = ""
                if it.get("minSalary"):
                    sal = f"{it.get('currency', 'USD')} {it['minSalary']:,}–{it.get('maxSalary') or 0:,} / {it.get('salaryPeriod', 'year')}"
                posted = it.get("pubDate")
                if isinstance(posted, (int, float)):
                    posted = datetime.fromtimestamp(posted, timezone.utc).isoformat()
                url = it.get("applicationLink") or it.get("guid", "")
                _add(out, _finish(Job(source="himalayas", job_id=url.split("?")[0].rstrip("/").split("/")[-1][:40],
                                       title=it.get("title", ""), company=it.get("companyName", ""), url=url,
                                       location="Remote - " + ("Anywhere" if not locs else f"{len(locs)} countries incl. Thailand" if len(locs) > 3 else ", ".join(locs)), salary=sal,
                                       posted=posted or "", employment_type=it.get("employmentType", ""),
                                       description=html_to_text(it.get("description", "")))))
                if len(out) >= limit:
                    break
            page += 1
        return out

    @staticmethod
    def enrich(s, job):
        return job


# --- Jobicy -------------------------------------------------------------------
class jobicy:
    @staticmethod
    def search(s, keyword, limit=20, regions_ok=None, **_):
        r = get(s, "https://jobicy.com/api/v2/remote-jobs", params={"count": 50, "tag": keyword})
        out = []
        for it in r.json().get("jobs", []) if r.status_code == 200 else []:
            if not _kw_match(keyword, it.get("jobTitle"), " ".join(it.get("jobIndustry") or [])):
                continue
            if not location_ok(it.get("jobGeo", ""), regions_ok):
                continue
            sal = ""
            if it.get("salaryMin"):
                sal = f"{it.get('salaryCurrency', 'USD')} {it['salaryMin']:,}–{it.get('salaryMax') or 0:,} / {it.get('salaryPeriod', 'year')}"
            _add(out, _finish(Job(source="jobicy", job_id=str(it["id"]), title=html.unescape(it.get("jobTitle", "")),
                                   company=it.get("companyName", ""), url=it.get("url", ""),
                                   location="Remote - " + (it.get("jobGeo") or "Anywhere"), salary=sal,
                                   posted=it.get("pubDate", ""), employment_type=", ".join(it.get("jobType") or []),
                                   description=html_to_text(it.get("jobDescription", "")))))
            if len(out) >= limit:
                break
        return out

    @staticmethod
    def enrich(s, job):
        return job


# --- We Work Remotely (RSS) ---------------------------------------------------
class weworkremotely:
    FEEDS = ["remote-sales-and-marketing-jobs", "remote-product-jobs",
             "remote-management-and-finance-jobs", "remote-full-stack-programming-jobs",
             "all-other-remote-jobs"]
    _cache = None

    @classmethod
    def search(cls, s, keyword, limit=20, regions_ok=None, **_):
        if cls._cache is None:
            cls._cache = []
            for f in cls.FEEDS:
                r = get(s, f"https://weworkremotely.com/categories/{f}.rss")
                if r.status_code != 200:
                    continue
                for item in ET.fromstring(r.content).iter("item"):
                    cls._cache.append({c.tag: (c.text or "") for c in item})
        out = []
        for it in cls._cache:
            company, _, title = it.get("title", "").partition(": ")
            if not title:
                company, title = "", it.get("title", "")
            if not _kw_match(keyword, title):
                continue
            region = it.get("region", "")
            if not location_ok(region, regions_ok):
                continue
            url = it.get("link") or it.get("guid", "")
            _add(out, _finish(Job(source="weworkremotely", job_id=url.split("?")[0].rstrip("/").split("/")[-1][:40],
                                   title=title, company=company, url=url, location="Remote - " + (region or "Anywhere"),
                                   posted=it.get("pubDate", ""), employment_type=it.get("type", ""),
                                   description=html_to_text(html.unescape(it.get("description", ""))))))
            if len(out) >= limit:
                break
        return out

    @staticmethod
    def enrich(s, job):
        return job
