"""Choose, from the sites check_sites.py read, the employers worth a row in attempt-1 (config/new_employers.csv).

A website read from its front page shows many things that are not jobs: menu entries, blog posts, product pages. So
a site is kept only when its job list is real: a job-system feed, job ads as structured data, or titles written like
ads ("(m/w/d)", "all genders"). It must show an IT job in the collector's scope, or be an IT firm by the map's
category, and attempt-1 must not read the employer already (the same job-system account, website or name). Every
site read gets a line in the review file with the verdict, so a person or an agent can look at the ones left out.

  python discovery/select_sites.py checks.csv --jobs jobs.jsonl --candidates candidates.csv \
      --source map-18dec --label "Map search 18dec" --out new_rows.csv --review review.csv
  (checks.csv and jobs.jsonl come from check_sites.py; candidates.csv from map_leads.py gives the map's category
   and address for the notes; several checks files may be given)
"""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from common import ATTEMPT1, append_rows, norm_name, num, read_rows, reg_domain
from select_new import ATS_DOMAINS, NOT_A_COMPANY, TARGET_FILES, covered, ref_key, site_id

from jobcollector.detect import detect
from jobcollector.registry import TARGET_FIELDS
from jobcollector.scope import title_call

REVIEW_FIELDS = ["name", "website", "verdict", "reason", "method", "list_url", "platform", "slug", "jobs_listed",
                 "it_in_scope", "it_titles", "flag"]
# A title written like a job ad: "(m/w/d)", "m|w|x", "m w d" (from a link's address), "(all genders)", "(gn)".
AD_TITLE = re.compile(r"\b[dfmwx][ /|]+[dfmwx][ /|]+[dfmwx]\b|\b[mw] ?/ ?[mw] ?/ ?div(ers)?\b|\ball genders\b|"
                      r"\balle geschlechter\b|\(gn\)|\(m ?/ ?[wf]\)|\([wf] ?/ ?m\)", re.I)
# Hosts of job systems that many employers share and select_new's list does not name.
JOB_SYSTEM_HOSTS = {"hrworks.de", "rexx-systems.com", "successfactors.eu", "successfactors.com", "sapsf.eu", "icims.com",
                    "taleo.net", "concludis.de", "talentsconnect.com", "heyrecruit.de", "hr4you.org", "jobbase.io",
                    "onapply.de", "bewerberportal.de", "mein-check-in.de", "jobs.net", "workwise.io", "connectoor.com"}
# The map's categories of firms that place people in other firms' jobs.
STAFFING_KINDS = {"employment_agency", "temp_agency", "b2b_human_resource_service", "b2b_executive_search_consultants",
                  "talent_agency"}
# A job board or a staffing firm by its name: its list holds other firms' jobs.
JOB_BOARD_NAME = re.compile(r"jobs?\.(de|com|net)\b|jobbörse|jobboerse|stellenmarkt|stellenbörse|personaldienst|"
                            r"personalvermittlung|personalberatung|personalservice|zeitarbeit|recruit|headhunt", re.I)
# The map's categories that make a firm an IT firm for sure: its real job list is enough, with no IT job listed today.
IT_FIRM_KINDS = {"information_technology_company", "software_development", "it_consultant", "web_hosting_service", "it"}
TRACKING = re.compile(r"^(utm_|mtm_|pk_)|^(gclid|fbclid|msclkid|ref|source)$", re.I)
# Map names come in odd cases ("Glasfaserplus Gmbh"); the legal form is put right, the rest is left alone.
LEGAL_CASE = {"gmbh": "GmbH", "ggmbh": "gGmbH", "mbh": "mbH", "ag": "AG", "se": "SE", "kg": "KG", "ug": "UG",
              "kgaa": "KGaA", "eg": "eG", "ohg": "OHG", "gbr": "GbR"}


def tidy_name(name):
    words = [LEGAL_CASE.get(w.lower(), w) if w[:1].isupper() else w for w in (name or "").split()]
    return re.sub(r"\s+\((?:[a-z0-9-]+\.)+[a-z]{2,}\)$", "", " ".join(words))  # "(acme.de)" added to tell namesakes apart


def clean_url(url):
    """The address without tracking parameters ("?utm_source=...")."""
    parts = urlsplit(url or "")
    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not TRACKING.search(k)]
    return urlunsplit(parts._replace(query=urlencode(kept))) if parts.query else url or ""


def elsewhere(check, shared):
    """The domain of the job list when it is neither the firm's website nor a job system: the firm may have been
    renamed or bought, or the list is its group's."""
    site, where = reg_domain(check["website"] or ""), reg_domain(check["list_url"] or "")
    return where if site and where and where != site and where not in shared else ""


def real_list(check, jobs):
    """Why the list a site showed is a real job list ("feed", "structured data", "ad titles"), or ""."""
    if check["method"].startswith("ATS feed"):
        return "feed"
    if check["method"].startswith("JSON-LD"):
        return "structured data"
    marked = sum(bool(AD_TITLE.search(j.get("title", ""))) for j in jobs)
    return "ad titles" if marked and marked * 3 >= len(jobs) else ""


def sure_it(title):
    """An IT job in the owner's scope by its title alone. The collector also keeps titles only the ad can decide
    ("Service Mitarbeiter"); a first look opens no ad, so those do not count here."""
    kind, how = title_call(title)
    return kind == "it" and how != "ad" and not how.startswith(("kind:no:", "kind:mine:"))


def it_titles(jobs, ads_only=False):
    """Titles of the listed jobs that are surely IT; with ads_only just those written like ads."""
    return [j["title"] for j in jobs if sure_it(j.get("title", "")) and (not ads_only or AD_TITLE.search(j["title"]))]


def shared_hosts(attempt1=ATTEMPT1):
    """Domains that carry the job lists of several of attempt-1's employers: job systems, not an employer's own site."""
    by_domain = defaultdict(set)
    for f in TARGET_FILES:
        for r in read_rows(Path(attempt1) / f):
            by_domain[reg_domain(r["careers_url"])].add(norm_name(r["name"]))
    return {d for d, names in by_domain.items() if len(names) > 1} | ATS_DOMAINS | JOB_SYSTEM_HOSTS


def already(check, refs, domains, names, shared=ATS_DOMAINS | JOB_SYSTEM_HOSTS):
    """How attempt-1 reads this employer already: by "account", "website" or "name"; "" if it does not."""
    accounts = {ref_key(x.platform, x.slug) for x in detect(check["list_url"] or "") if x.slug}
    if check["found_platform"] and check["found_slug"]:
        accounts.add(ref_key(check["found_platform"], check["found_slug"]))
    if accounts & refs:
        return "account"
    for url in (check["list_url"], check["website"], check["careers_url"]):
        domain = reg_domain(url) if url else ""
        if domain and domain not in shared and domain in domains:
            return "website"
    return "name" if norm_name(check["name"]) in names else ""


def judge(check, jobs, known, kind=""):
    """(verdict, reason) for one site read: "add", "known", "no" (nothing to add) or "review" (a person should look).
    `kind` is the map's category: an IT firm is added for its real job list alone, with no IT job listed today."""
    it_firm = kind in IT_FIRM_KINDS
    if check["status"] != "OK":
        return "no", check["status"].lower()
    how = already(check, *known)
    if how:
        return "known", f"attempt-1 reads it already (same {how})"
    real = real_list(check, jobs)
    if not real:
        return "review", "links found, but the titles do not look like job ads"
    if NOT_A_COMPANY.search(check["name"]) or kind in STAFFING_KINDS or JOB_BOARD_NAME.search(check["name"]):
        return "review", "public body, school, care, staffing firm or job board by its name or the map's category"
    if it_titles(jobs, ads_only=real == "ad titles"):
        return "add", f"real job list ({real})"
    return ("add", f"real job list ({real}), IT firm") if it_firm else ("no", f"real job list ({real}), no IT job in scope now")


def target_row(check, lead, taken, source, label, n_it):
    """The site as a row of attempt-1's config/new_employers.csv."""
    name = tidy_name(check["name"])
    page = check["method"].startswith(("ATS feed", "JSON-LD", "job links", "sitemap")) and "{kw}" not in check["list_url"]
    start = clean_url(check["list_url"] if page and check["list_url"] else check["careers_url"] or check["website"])
    sid = site_id(name, taken)
    where = ", ".join(x for x in (lead.get("kind", "").replace("_", " "), lead.get("address", ""), lead.get("place", "")) if x)
    return {"site_id": sid, "name": name, "company_ids": f"{source.split('-')[0]}:{sid}", "careers_url": start,
            "website": check["website"], "platform": check["found_platform"], "slug": check["found_slug"],
            "search_url": "", "countries": "", "keywords": "", "match": "", "size": "", "area": "",
            "notes": f"{label}: {where or 'found on the map'}; {n_it} IT job{'s' if n_it != 1 else ''} listed",
            "source": source}


def select(checks, jobs, leads, known, taken, source, label):
    """(rows for attempt-1, review lines, counts) from the check rows, the jobs each list showed and the map leads."""
    rows, review, stats, seen = [], [], Counter(), set()
    shared = known[3] if len(known) > 3 else ATS_DOMAINS | JOB_SYSTEM_HOSTS
    for c in checks:
        mine, lead = jobs.get(c["name"], []), leads.get(c["name"], {})
        verdict, reason = judge(c, mine, known, lead.get("kind", ""))
        key = (c["found_platform"], c["found_slug"]) if c["found_slug"] else reg_domain(c["list_url"] or c["website"])
        if verdict == "add" and key in seen:
            verdict, reason = "no", "same job list as another site of this run"
        titles = it_titles(mine)
        if verdict == "add":
            seen.add(key)
            rows.append(target_row(c, lead, taken, source, label, len(titles)))
        stats[verdict if verdict in ("add", "known", "review") else reason.split(" (")[0]] += 1
        review.append({"name": c["name"], "website": c["website"], "verdict": verdict, "reason": reason,
                       "method": c["method"], "list_url": c["list_url"], "platform": c["found_platform"],
                       "slug": c["found_slug"], "jobs_listed": num(c["jobs_listed"]), "it_in_scope": len(titles),
                       "it_titles": " | ".join(t[:70] for t in titles[:5]),
                       "flag": f"list on {elsewhere(c, shared)}" if elsewhere(c, shared) else ""})
    return rows, review, stats


def read_jobs(paths):
    jobs = defaultdict(list)
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                j = json.loads(line)
                jobs[j["name"]].append(j)
    return jobs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checks", nargs="+", help="check rows written by check_sites.py")
    ap.add_argument("--jobs", nargs="+", required=True, help="the jobs files of the same runs (check_sites.py --jobs)")
    ap.add_argument("--candidates", nargs="*", default=[], help="candidates from map_leads.py (category and address)")
    ap.add_argument("--source", required=True, help='value of the source column, e.g. "map-18dec"')
    ap.add_argument("--label", required=True, help='start of the notes, e.g. "Map search 18dec"')
    ap.add_argument("--out", required=True, help="the new rows are written here (an old file is replaced)")
    ap.add_argument("--review", default="", help="one line per site read, with the verdict and the reason")
    ap.add_argument("--covered", nargs="*", default=[], help="more target files whose employers count as covered")
    args = ap.parse_args(argv)
    refs, domains, names, taken = covered(extra=args.covered)
    checks = [r for path in args.checks for r in read_rows(path)]
    leads = {r["name"]: r for path in args.candidates for r in read_rows(path)}
    rows, review, stats = select(checks, read_jobs(args.jobs), leads, (refs, domains, names, shared_hosts()), taken,
                                 args.source, args.label)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    if args.review:
        Path(args.review).unlink(missing_ok=True)
        append_rows(args.review, review, REVIEW_FIELDS)
    for k, v in stats.most_common():
        print(f"{v:6}  {k}")


if __name__ == "__main__":
    main()
