"""Shared data model and helpers."""
from __future__ import annotations

import html
import re
import time
from dataclasses import asdict, dataclass, field

import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Addresses that belong to the job board itself, image names, etc.
EMAIL_IGNORE = re.compile(
    r"@(jobthai\.com|jobsdb\.com|seek\.com|linkedin\.com|example\.com|sentry)|\.(png|jpe?g|gif|svg|webp)$",
    re.I,
)


@dataclass
class Job:
    source: str
    job_id: str
    title: str
    company: str
    url: str
    location: str = ""
    salary: str = ""
    posted: str = ""
    employment_type: str = ""
    description: str = ""
    emails: list[str] = field(default_factory=list)
    contact: str = ""  # HR name / phone / address when the board shows it
    apply_url: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9,th;q=0.8"})
    return s


def get(s: requests.Session, url: str, retries: int = 3, **kw) -> requests.Response:
    last = None
    for i in range(retries):
        try:
            r = s.get(url, timeout=30, **kw)
            if r.status_code == 429:
                time.sleep(5 * (i + 1))
                continue
            return r
        except requests.RequestException as e:  # network hiccup
            last = e
            time.sleep(2 * (i + 1))
    if last:
        raise last
    return r


def find_emails(*texts: str) -> list[str]:
    seen: list[str] = []
    for t in texts:
        for e in EMAIL_RE.findall(t or ""):
            e = e.strip(".").lower()
            if not EMAIL_IGNORE.search(e) and e not in seen:
                seen.append(e)
    return seen


def html_to_text(fragment: str) -> str:
    """Turn an HTML job description into readable plain text."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(fragment or "", "lxml")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for li in soup.find_all("li"):
        li.insert_before("\n- ")
    for p in soup.find_all(["p", "div", "h1", "h2", "h3", "h4", "ul", "ol"]):
        p.insert_after("\n")
    text = html.unescape(soup.get_text())
    # Boards often glue list items together: "...งาน• next" or "...target.2. Next"
    text = re.sub(r"\s*[•●▪]\s*", "\n- ", text)
    text = re.sub(r"(?<=[^\d\s\n])\s*(?=\d{1,2}\.\s?[^\d\s])", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def slugify(s: str, maxlen: int = 40) -> str:
    s = re.sub(r"[^\w\s\u0E00-\u0E7F-]", "", s).strip()
    s = re.sub(r"[\s_]+", "-", s)
    return s[:maxlen].strip("-") or "job"
