"""Command line entry point.

    python -m jobhunt search              # use profile/search.toml
    python -m jobhunt search -k "data analyst" -k "BI" --limit 15
    python -m jobhunt list                # jobs waiting for a tailored CV / letter
    python -m jobhunt render              # build .docx files from the .md drafts
    python -m jobhunt status <folder> sent
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import tomllib
from datetime import date
from pathlib import Path

from .common import session, slugify
from .sources import SOURCES
from .sources.jobsdb import Blocked

ROOT = Path(__file__).resolve().parent.parent
APPS = ROOT / "applications"
TRACKER = APPS / "tracker.csv"
CONFIG = ROOT / "profile" / "search.toml"
FIELDS = ["folder", "status", "source", "title", "company", "location", "salary",
          "posted", "emails", "contact", "apply_url", "url", "found_on"]


def load_tracker() -> list[dict]:
    if not TRACKER.exists():
        return []
    with TRACKER.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_tracker(rows: list[dict]) -> None:
    APPS.mkdir(exist_ok=True)
    # utf-8-sig so Thai text opens correctly in Excel
    with TRACKER.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def job_markdown(j) -> str:
    lines = [f"# {j.title}", "", f"**Company:** {j.company}  ",
             f"**Location:** {j.location or '-'}  ", f"**Salary:** {j.salary or '-'}  ",
             f"**Type:** {j.employment_type or '-'}  ", f"**Posted:** {j.posted or '-'}  ",
             f"**Source:** {j.source}  ", f"**Job link:** {j.url}  "]
    if j.apply_url:
        lines.append(f"**Apply link:** {j.apply_url}  ")
    lines.append(f"**E-mail:** {', '.join(j.emails) if j.emails else 'none listed - apply via the link'}  ")
    if j.contact:
        lines.append(f"**Contact:** {j.contact}")
    lines += ["", "---", "", j.description or "_No description could be fetched; open the link._", ""]
    return "\n".join(lines)


def _has(hay: str, term: str) -> bool:
    term = term.lower()
    if term.isascii():  # whole words only, so "intern" doesn't match "International"
        return re.search(rf"\b{re.escape(term)}\b", hay) is not None
    return term in hay  # Thai has no word spaces


def matches(job, include: list[str], exclude: list[str]) -> bool:
    hay = f"{job.title} {job.company}".lower()
    if any(_has(hay, x) for x in exclude):
        return False
    return not include or any(_has(hay, x) for x in include)


def cmd_search(a) -> None:
    cfg = tomllib.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    keywords = a.keyword or cfg.get("keywords", [])
    if not keywords:
        sys.exit("No keywords. Add some to profile/search.toml or pass -k.")
    sources = a.source or cfg.get("sources", list(SOURCES))
    limit = a.limit or cfg.get("limit_per_keyword", 15)
    include = cfg.get("title_must_contain_any", [])
    exclude = cfg.get("exclude_if_contains", [])

    rows = load_tracker()
    known = {r["url"] for r in rows}
    s = session()
    added = 0
    for src in sources:
        mod = SOURCES[src]
        for kw in keywords:
            try:
                loc = {"linkedin": cfg.get("linkedin_location", "Thailand"),
                       "jobsdb": cfg.get("jobsdb_location", "All Thailand")}
                kwargs = {"posted_days": cfg.get("posted_within_days"),
                          "regions_ok": cfg.get("remote_regions_ok")}
                if src in loc:
                    kwargs["location"] = loc[src]
                found = mod.search(s, kw, limit=limit, **kwargs)
            except Blocked as e:
                print(f"[{src}] {e}")
                break
            except Exception as e:  # keep other sources running
                print(f"[{src}] '{kw}' failed: {e}")
                continue
            new = [j for j in found if j.url not in known and matches(j, include, exclude)]
            print(f"[{src}] '{kw}': {len(found)} found, {len(new)} new")
            for j in new:
                try:
                    mod.enrich(s, j)
                except Exception as e:
                    print(f"   could not load details for {j.url}: {e}")
                save_job(rows, j)
                known.add(j.url)
                added += 1
    save_tracker(rows)
    print(f"\n{added} new jobs saved under applications/. Tracker: {TRACKER.relative_to(ROOT)}")


def save_job(rows: list[dict], j) -> None:
    folder = f"{date.today():%Y%m%d}_{slugify(j.company, 25)}_{slugify(j.title, 35)}_{slugify(j.job_id, 40)}"
    d = APPS / folder
    d.mkdir(parents=True, exist_ok=True)
    (d / "job.md").write_text(job_markdown(j), encoding="utf-8")
    (d / "job.json").write_text(json.dumps(j.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    rows.append({"folder": folder, "status": "new", "source": j.source, "title": j.title,
                 "company": j.company, "location": j.location, "salary": j.salary,
                 "posted": j.posted[:10], "emails": "; ".join(j.emails), "contact": j.contact,
                 "apply_url": j.apply_url, "url": j.url, "found_on": date.today().isoformat()})
    print(f"   + {j.title} @ {j.company}" + (f"  [{', '.join(j.emails)}]" if j.emails else ""))


def cmd_import_email(a) -> None:
    """Import JobsDB alert e-mails saved as plain-text files."""
    from .sources.jobsdb_email import job_key, parse

    cfg = tomllib.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    include = cfg.get("title_must_contain_any", [])
    exclude = cfg.get("exclude_if_contains", [])
    rows = load_tracker()
    seen = {job_key(r["title"], r["company"]) for r in rows if r["source"] == "jobsdb"}
    added = 0
    for path in a.files:
        jobs = parse(Path(path).read_text(encoding="utf-8"))
        new = [j for j in jobs if j.job_id not in seen and matches(j, include, exclude)]
        print(f"[jobsdb e-mail] {Path(path).name}: {len(jobs)} jobs, {len(new)} new")
        for j in new:
            save_job(rows, j)
            seen.add(j.job_id)
            added += 1
    save_tracker(rows)
    print(f"\n{added} new JobsDB jobs saved under applications/.")


def cmd_list(a) -> None:
    for r in load_tracker():
        if a.all or r["status"] in ("new", "drafted"):
            print(f"{r['status']:8} {r['folder']}")


def cmd_status(a) -> None:
    rows = load_tracker()
    hit = [r for r in rows if r["folder"] == a.folder.rstrip("/").split("/")[-1]]
    if not hit:
        sys.exit("Folder not in tracker.")
    hit[0]["status"] = a.status
    save_tracker(rows)
    print(f"{hit[0]['folder']} -> {a.status}")


def cmd_render(a) -> None:
    from .render import render_folder

    targets = [APPS / f for f in a.folder] if a.folder else sorted(p for p in APPS.iterdir() if p.is_dir())
    for d in targets:
        out = render_folder(d)
        for o in out:
            print(f"wrote {o.relative_to(ROOT)}")


def main() -> None:
    p = argparse.ArgumentParser(prog="jobhunt")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="collect new job posts")
    s.add_argument("-k", "--keyword", action="append")
    s.add_argument("-s", "--source", action="append", choices=list(SOURCES))
    s.add_argument("--limit", type=int)
    s.set_defaults(fn=cmd_search)
    l = sub.add_parser("list", help="show jobs still to prepare")
    l.add_argument("--all", action="store_true")
    l.set_defaults(fn=cmd_list)
    r = sub.add_parser("render", help="convert resume.md / cover_letter.md to .docx")
    r.add_argument("folder", nargs="*")
    r.set_defaults(fn=cmd_render)
    ie = sub.add_parser("import-email", help="import JobsDB alert e-mails saved as text files")
    ie.add_argument("files", nargs="+")
    ie.set_defaults(fn=cmd_import_email)
    st = sub.add_parser("status", help="set a job's status (new, drafted, sent, skipped, interview...)")
    st.add_argument("folder")
    st.add_argument("status")
    st.set_defaults(fn=cmd_status)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
