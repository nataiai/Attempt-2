"""List the companies the LEI register has on some streets: every legal entity whose registered or head-office
address is there.

A map shows the names on the doors. The register of legal entity identifiers (GLEIF, open data, CC0) shows who is
registered at an address, sign or no sign: on the streets of I/D Cologne and the quarter around it, it lists 106
entities, among them Snipes, ESL FACEIT Group, Xantaro and GlasfaserPlus, which OpenStreetMap does not name there.
It also marks funds, so property shells can be told from companies. Only firms that hold an LEI are in it (those
that trade securities, take loans or report to a regulator), so it adds to the map and does not replace it.

  python discovery/lei_addresses.py "Schanzenstraße" "Am Kabellager" "Peter-Huppertz-Straße" --city Köln \
      --postcode 5106 --place "Köln-Mülheim" --out lei.csv
  (--postcode keeps addresses whose postcode starts with it; the register is asked once per spelling of a street)
"""

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from common import USER_AGENT, append_rows

API = "https://api.gleif.org/api/v1/lei-records"
LEI_FIELDS = ["place", "name", "address", "postcode", "city", "seat", "status", "registration", "category", "lei"]
PAGE = 200
PAUSE = 1.5  # seconds between requests


def _get(params):
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params),
                                 headers={"Accept": "application/vnd.api+json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def spellings(street):
    """The ways a register writes a street: "Schanzenstraße" and "Schanzenstr." (ß and ss are one to the search)."""
    short = re.sub(r"(?i)stra(ß|ss)e\b", "str.", street)
    return list(dict.fromkeys([street, short]))


def street_key(text):
    """A street name reduced for comparing: "Peter-Huppertz-Str." and "peter huppertz straße" are one."""
    t = (text or "").lower().replace("ß", "ss")
    t = re.sub(r"str(asse|\.)?(?=[\s,\d]|$)", "str", t)
    return re.sub(r"[^a-z0-9äöü]+", "", t)


def search(text, get=_get, pause=PAUSE):
    """Every record the register's full-text search gives for a text."""
    out, page = [], 1
    while True:
        data = get({"filter[fulltext]": text, "page[size]": PAGE, "page[number]": page})
        out += data.get("data") or []
        if page >= ((data.get("meta") or {}).get("pagination") or {}).get("lastPage", 1):
            return out
        page += 1
        time.sleep(pause)


def entity_row(record, streets, postcode, place):
    """A row for a record with an address on one of the streets, or None. The registered address comes first."""
    entity = record["attributes"]["entity"]
    keys = [street_key(s) for s in streets]
    for seat, field in (("registered", "legalAddress"), ("head office", "headquartersAddress")):
        address = entity.get(field) or {}
        line = " ".join(address.get("addressLines") or [])
        if any(k in street_key(line) for k in keys) and (address.get("postalCode") or "").startswith(postcode):
            return {"place": place, "name": entity["legalName"]["name"], "address": line,
                    "postcode": address.get("postalCode") or "", "city": address.get("city") or "", "seat": seat,
                    "status": (entity.get("status") or "").lower(),
                    "registration": (record["attributes"]["registration"].get("status") or "").lower(),
                    "category": (entity.get("category") or "").lower(), "lei": record["id"]}
    return None


def entities(streets, city="", postcode="", place="", get=_get, pause=PAUSE):
    """One row per entity on the streets, sorted by address."""
    found = {}
    for street in streets:
        for text in spellings(street):
            for record in search(f"{text} {city}".strip(), get, pause):
                row = entity_row(record, streets, postcode, place)
                if row:
                    found.setdefault(record["id"], row)
            time.sleep(pause)
    return sorted(found.values(), key=lambda r: (street_key(re.sub(r"\d.*", "", r["address"])), r["name"].lower()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("streets", nargs="+", help="street names, e.g. \"Am Kabellager\"")
    ap.add_argument("--city", default="", help="added to each search to narrow it, e.g. Köln")
    ap.add_argument("--postcode", default="", help="keep addresses whose postcode starts with this")
    ap.add_argument("--place", required=True, help="the name of the area, written into every row")
    ap.add_argument("--out", required=True, help="the entities are written here (an old file is replaced)")
    args = ap.parse_args(argv)
    rows = entities(args.streets, args.city, args.postcode, args.place)
    Path(args.out).unlink(missing_ok=True)
    append_rows(args.out, rows, LEI_FIELDS)
    funds = sum(r["category"] == "fund" for r in rows)
    print(f"{len(rows)} registered entities on {len(args.streets)} streets -> {args.out} ({funds} funds)")


if __name__ == "__main__":
    main()
