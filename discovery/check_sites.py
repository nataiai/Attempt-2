"""Read each candidate company's careers page with attempt-1's collector, the way a full run will.

For companies found outside the job systems (on the map, in an industry list). A row gives the careers page, or only
the website: the collector then looks for the job list itself (feed, page, browser, the usual careers addresses,
sitemap, site search). The result says how the list was read, how many jobs it shows, how many are IT jobs in scope,
how many of those are in Germany and how many are Highlight. Results are appended, so an interrupted run continues.

  python discovery/check_sites.py candidates.csv checks.csv --workers 4 --jobs jobs.jsonl
  (candidates.csv has attempt-1's target columns; only name and one of careers_url / website are needed;
   --jobs also writes every job the lists showed, one JSON line each, to review what was read;
   --quick is a first look at many sites: no browser, no ad opened, 2 minutes a site, so no verdicts)
"""

import argparse
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import append_rows, read_rows

from jobcollector.fetch import Fetcher
from jobcollector.model import Site
from jobcollector.pipeline import collect_site, set_browser_slots

CHECK_FIELDS = ["name", "careers_url", "website", "platform", "slug", "status", "method", "list_url", "found_platform",
                "found_slug", "jobs_listed", "it_jobs", "jobs_shown", "shown_in_de", "highlight", "check", "exclude",
                "seconds", "sample_titles", "notes"]
BUDGET = 300  # seconds per site: enough to find the list and open some ads
QUICK_BUDGET = 120  # a first look: find the list, open no ad


def site_of(row):
    """A candidate row as the collector's site; without a careers page the search starts at the website."""
    start = (row.get("careers_url") or row.get("website") or "").strip()
    if start and "//" not in start:
        start = "https://" + start
    return Site(site_id=re.sub(r"[^a-z0-9]+", "-", row["name"].lower()).strip("-")[:30] or "site", name=row["name"],
                company_ids=[], careers_url=start, website=(row.get("website") or "").strip(),
                platform=(row.get("platform") or "").strip(), slug=(row.get("slug") or "").strip(),
                search_url=(row.get("search_url") or "").strip(), match=(row.get("match") or "").strip(),
                countries=[c for c in (row.get("countries") or "").split(";") if c.strip()])


def summary(row, res):
    """One check row from the collector's result for a site."""
    shown = [j for j in res.jobs if not j.left_out]
    verdicts = Counter(j.verdict for j in shown)
    notes = res.errors[:2] + [n for n in res.notes if "dropped by" in n or "not opened" in n][:1]
    return {"name": row["name"], "careers_url": row.get("careers_url", ""), "website": row.get("website", ""),
            "platform": row.get("platform", ""), "slug": row.get("slug", ""), "status": res.status,
            "method": res.method, "list_url": res.list_url, "found_platform": res.platform, "found_slug": res.slug,
            "jobs_listed": res.found, "it_jobs": len(res.jobs), "jobs_shown": len(shown),
            "shown_in_de": sum(j.country == "DE" for j in shown), "highlight": verdicts["HIGHLIGHT"],
            "check": verdicts["CHECK"], "exclude": verdicts["EXCLUDE"], "seconds": res.seconds,
            "sample_titles": " | ".join(j.title[:70] for j in shown[:5]), "notes": " ; ".join(notes)[:300]}


def listed(row, res):
    """Every job the site's list showed: the IT jobs in scope with their verdict, the others with their kind."""
    out = [{"name": row["name"], "title": j.title, "url": j.url, "place": j.location, "country": j.country,
            "kind": "it", "verdict": j.verdict, "left_out": j.left_out} for j in res.jobs]
    shown = {j.url for j in res.jobs}
    out += [{"name": row["name"], "title": x.get("title", ""), "url": x.get("url", ""), "place": x.get("location", ""),
             "kind": x.get("kind", "")} for x in res.listings if x.get("url") not in shown]
    return out


def check(row, fetcher, use_browser=True, budget=BUDGET, quick=False):
    """(check row, jobs listed) for one candidate; a quick check opens no ad, so its jobs carry no verdict."""
    site = site_of(row)
    if not site.careers_url:
        return {**{f: "" for f in CHECK_FIELDS}, "name": row["name"], "status": "NO ADDRESS"}, []
    if quick:
        res = collect_site(site, fetcher, use_browser=False, max_details=0, budget=min(budget, QUICK_BUDGET))
    else:
        res = collect_site(site, fetcher, use_browser=use_browser, budget=budget)
    return summary(row, res), listed(row, res)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("candidates")
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--browsers", type=int, default=2, help="browsers open at the same time")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--budget", type=int, default=BUDGET, help="seconds per site")
    ap.add_argument("--jobs", default="", help="also append every listed job to this file (JSON lines)")
    ap.add_argument("--quick", action="store_true", help="a first look: no browser, no ad opened, 2 minutes a site")
    args = ap.parse_args(argv)
    done = {(r["name"], r["careers_url"]) for r in read_rows(args.out)}
    todo = [r for r in read_rows(args.candidates) if (r["name"], r.get("careers_url", "")) not in done]
    print(f"{len(todo)} sites to read ({len(done)} done before)", flush=True)
    set_browser_slots(args.browsers)
    fetcher, started = Fetcher(), time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(check, r, fetcher, not args.no_browser, args.budget, args.quick) for r in todo]
        for n, fut in enumerate(as_completed(futures), 1):
            r, jobs = fut.result()
            append_rows(args.out, [r], CHECK_FIELDS)
            if args.jobs and jobs:
                with open(args.jobs, "a", encoding="utf-8") as f:
                    f.writelines(json.dumps(j, ensure_ascii=False) + "\n" for j in jobs)
            print(f"[{n}/{len(todo)}] {r['name'][:30]:30} {r['status']:20} {(r['method'] or '-')[:26]:26} "
                  f"listed {r['jobs_listed'] or 0:>4} shown {r['jobs_shown'] or 0:>3} DE {r['shown_in_de'] or 0:>3} "
                  f"H {r['highlight'] or 0:>3}  {r['seconds'] or 0:>5}s", flush=True)
    print(f"done in {time.monotonic() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
