"""List the places the Overture map knows in an area: businesses and organisations with category, address and website.

The Overture Maps Foundation publishes an open places map every month, built from Meta, Microsoft, Foursquare and
company-register data. It names far more businesses than OpenStreetMap does (821 against 27 in the quarter around
I/D Cologne), most of them with a website, so it is the main source of the map search. Only the parts of the files
that cover the box are read, which takes seconds. Needs `pip install duckdb`.

The source also holds phone numbers, e-mail addresses and social-media accounts. They are never read.
Places © Overture Maps Foundation and its sources (CDLA Permissive 2.0).

  python discovery/overture_places.py --box 50.9640,7.0070,50.9725,7.0200 --place "Köln-Mülheim" --out places.csv
  (the box is south,west,north,east; --release 2026-12-16.0 reads that month instead of the latest)
"""

import argparse
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

from common import USER_AGENT, append_rows

BUCKET = "https://overturemaps-us-west-2.s3.amazonaws.com/"
PLACE_FIELDS = ["place", "name", "category", "group", "address", "postcode", "city", "website", "lat", "lon",
                "confidence", "status", "sources", "id"]
CONTACT_COLUMNS = ("emails", "phones", "socials")  # left in the source
QUERY = """SELECT * EXCLUDE (geometry, {contact}) FROM read_parquet(?)
           WHERE bbox.xmin BETWEEN ? AND ? AND bbox.ymin BETWEEN ? AND ?"""


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8")


def _listing(prefix, tag, get, delimiter=""):
    """Every <tag> value of the bucket's listing under a prefix (the listing comes in pages)."""
    out, token = [], ""
    while True:
        query = {"list-type": "2", "prefix": prefix}
        if delimiter:
            query["delimiter"] = delimiter
        if token:
            query["continuation-token"] = token
        xml = get(BUCKET + "?" + urllib.parse.urlencode(query))
        out += re.findall(rf"<{tag}>([^<]+)</{tag}>", xml)
        more = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", xml)
        if not more:
            return out
        token = more.group(1)


def latest_release(get=_get):
    """The newest release of the map, e.g. "2026-12-16.0"."""
    names = [p.split("/")[1] for p in _listing("release/", "Prefix", get, delimiter="/") if p.count("/") == 2]
    return max(names)


def place_files(release, get=_get):
    """The addresses of the release's place files."""
    keys = _listing(f"release/{release}/theme=places/type=place/", "Key", get)
    return [BUCKET + k for k in keys if k.endswith(".parquet")]


def read_places(files, box):
    """The places inside the box (south, west, north, east) as dicts, without the contact columns."""
    import duckdb  # only this function needs it

    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    ca = os.environ.get("SSL_CERT_FILE", "")
    if ca and Path(ca).is_file():  # behind a proxy that re-signs TLS
        con.execute(f"SET ca_cert_file='{ca}'")
    cur = con.execute(QUERY.format(contact=", ".join(CONTACT_COLUMNS)), [files, box[1], box[3], box[0], box[2]])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def house_last(street):
    """ "11 Am Kabellager" → "Am Kabellager 11": some sources put the house number first."""
    m = re.match(r"^(\d+\s?[a-z]?(?:\s?[-–/]\s?\d+\s?[a-z]?)?)\s+(\D.+)$", (street or "").strip(), re.I)
    return f"{m.group(2)} {m.group(1)}" if m else (street or "").strip()


def place_row(p, place):
    """One output row for a place of the map."""
    address = (p.get("addresses") or [{}])[0] or {}
    taxonomy, box = p.get("taxonomy") or {}, p.get("bbox") or {}
    old = p.get("categories") or {}  # releases before the taxonomy columns
    datasets = sorted({s.get("dataset") for s in p.get("sources") or [] if s.get("dataset") not in (None, "Overture")})
    return {"place": place, "name": ((p.get("names") or {}).get("primary") or "").strip(),
            "category": taxonomy.get("primary") or old.get("primary") or "",
            "group": p.get("basic_category") or "", "address": house_last(address.get("freeform")),
            "postcode": address.get("postcode") or "", "city": address.get("locality") or "",
            "website": ((p.get("websites") or [""])[0] or "").strip(),
            "lat": f"{box.get('ymin') or 0:.5f}", "lon": f"{box.get('xmin') or 0:.5f}",
            "confidence": f"{p.get('confidence') or 0:.2f}", "status": p.get("operating_status") or "",
            "sources": "+".join(datasets), "id": p.get("id") or ""}


def rows(places, place):
    """The named places as rows, sorted by street and house number."""
    out = [place_row(p, place) for p in places]
    return sorted((r for r in out if r["name"]), key=lambda r: (_street(r["address"]), _number(r["address"]), r["name"].lower()))


def _street(address):
    return re.sub(r"\d.*", "", address).strip().lower()


def _number(address):
    m = re.search(r"\d+", address or "")
    return int(m.group()) if m else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--box", required=True, help="south,west,north,east in degrees")
    ap.add_argument("--place", required=True, help="the name of the area, written into every row")
    ap.add_argument("--out", required=True, help="the places are written here (an old file is replaced)")
    ap.add_argument("--release", default="", help="a release of the map, e.g. 2026-12-16.0 (default: the latest)")
    args = ap.parse_args(argv)
    box = tuple(float(x) for x in args.box.split(","))
    release = args.release or latest_release()
    found = rows(read_places(place_files(release), box), args.place)
    Path(args.out).unlink(missing_ok=True)
    append_rows(args.out, found, PLACE_FIELDS)
    print(f"Overture {release}: {len(found)} places -> {args.out} ({sum(bool(r['website']) for r in found)} with a website)")


if __name__ == "__main__":
    main()
