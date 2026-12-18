"""List the offices on the map in an area: the companies OpenStreetMap knows there, and the area's house numbers.

A third way to find companies, next to the job systems and the industry lists: by where their offices are. An office
district holds employers of every sector and job system. The map gives the ones it knows by name (often with their
website) and every street and house number of the district, so the rest can be found by looking each address up in
company imprints.

The map is read from a published extract of a city or region (a .osm.pbf file or its address), not from
OpenStreetMap's own servers, which are for editing and refuse bulk reads. An address is downloaded once into
discovery/.cache/osm. Needs `pip install osmium`. Map data © OpenStreetMap contributors (ODbL).

  python discovery/osm_offices.py https://download.bbbike.org/osm/bbbike/Koeln/Koeln.osm.pbf \
      --box 50.9640,7.0070,50.9725,7.0200 --place "Köln-Mülheim" --out research/map_offices.csv --addresses addresses.csv
  (the box is south,west,north,east; without it the whole extract is listed)
"""

import argparse
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

from common import HERE, USER_AGENT, append_rows, norm_name, read_rows

CACHE = HERE / ".cache" / "osm"
OFFICE_FIELDS = ["place", "name", "kind", "street", "housenumber", "postcode", "city", "website", "lat", "lon", "osm"]
ADDRESS_FIELDS = ["place", "street", "housenumber", "building", "names"]

WORK_KEYS = ("office", "craft", "industrial")  # tags that mark a workplace
WORK_AMENITIES = {"studio", "coworking_space", "research_institute"}
LEGAL_FORM = re.compile(r"\b(GmbH|gGmbH|mbH|AG|SE|KG|KGaA|UG|eG|e\.K\.|Ltd\.?|Inc\.?|B\.V\.)(?=[\s,)]|$)")
NOT_A_WORKPLACE = {"no", "vacant", "disused"}
READ_KEYS = WORK_KEYS + ("amenity", "name", "addr:housenumber")  # objects without any of these are skipped


def local_copy(extract, cache=CACHE):
    """The extract as a file: an address is downloaded once and kept."""
    if not re.match(r"https?://", extract):
        return Path(extract)
    path = Path(cache) / extract.rstrip("/").rsplit("/", 1)[-1]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(extract, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=600) as r, open(path, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    return path


def read_extract(path, box=None):
    """Every tagged point and outline of the extract as (osm id, lat, lon, tags); an outline sits at its middle."""
    import osmium  # only this function needs it

    out = []
    reader = osmium.FileProcessor(str(path)).with_locations().with_filter(osmium.filter.KeyFilter(*READ_KEYS))
    for obj in reader:
        if obj.is_node():
            at = (obj.lat, obj.lon)
        elif obj.is_way():
            at = _middle([(n.lat, n.lon) for n in obj.nodes if n.location.valid()])
        else:
            continue
        if at and (not box or _inside(at[0], at[1], box)):
            out.append((f"{'node' if obj.is_node() else 'way'}/{obj.id}", at[0], at[1], {t.k: t.v for t in obj.tags}))
    return out


def _middle(points):
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)) if points else None


def workplace(tags):
    """What kind of workplace a map object is ("it", "company", "craft: electrician", "studio"), or ""."""
    for key in WORK_KEYS:
        value = tags.get(key, "")
        if value and value not in NOT_A_WORKPLACE:
            return value if key == "office" else f"{key}: {value}"
    if tags.get("amenity") in WORK_AMENITIES:
        return tags["amenity"]
    if LEGAL_FORM.search(tags.get("name", "")):  # "tvision GmbH" drawn as a plain building
        return tags.get("shop") or tags.get("amenity") or "company"
    plain_address = tags.get("addr:housenumber") and not any(tags.get(k) for k in ("name", "amenity", "leisure", "shop"))
    if plain_address and LEGAL_FORM.search(tags.get("operator", "")):  # a house number with only the firm that sits there
        return "company"  # (the operator of a car park or a charging point is not an office)
    return ""


def offices(items, place):
    """One row per named workplace, the one with a website first among namesakes at one address."""
    rows = {}
    for osm, lat, lon, tags in items:
        kind, name = workplace(tags), tags.get("name") or tags.get("operator") or tags.get("brand") or ""
        if not kind or not name:
            continue
        row = {"place": place, "name": name, "kind": kind, "street": tags.get("addr:street", ""),
               "housenumber": tags.get("addr:housenumber", ""), "postcode": tags.get("addr:postcode", ""),
               "city": tags.get("addr:city", ""), "lat": f"{lat:.5f}", "lon": f"{lon:.5f}", "osm": osm,
               "website": tags.get("website") or tags.get("contact:website") or tags.get("url") or ""}
        key = (norm_name(name) or name.lower(), row["street"], row["housenumber"])
        if key not in rows or (row["website"] and not rows[key]["website"]):
            rows[key] = row
    return sorted(rows.values(), key=lambda r: (r["street"], _number(r["housenumber"]), r["name"].lower()))


def addresses(items, place):
    """One row per street and house number, with the kind of building and the names the map shows there."""
    seen = defaultdict(lambda: {"building": "", "names": []})
    for _, _, _, tags in items:
        street, number = tags.get("addr:street"), tags.get("addr:housenumber")
        if not street or not number:
            continue
        entry = seen[(street, number)]
        if tags.get("building") not in (None, "yes"):
            entry["building"] = entry["building"] or tags["building"]
        if tags.get("name") and tags["name"] not in entry["names"]:
            entry["names"].append(tags["name"])
    return [{"place": place, "street": street, "housenumber": number, "building": e["building"],
             "names": "; ".join(e["names"])}
            for (street, number), e in sorted(seen.items(), key=lambda kv: (kv[0][0], _number(kv[0][1]), kv[0][1]))]


def _inside(lat, lon, box):
    return box[0] <= lat <= box[2] and box[1] <= lon <= box[3]


def _number(housenumber):
    m = re.match(r"\d+", housenumber or "")
    return int(m.group()) if m else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("extract", help="a .osm.pbf file, or the address of one")
    ap.add_argument("--box", default="", help="south,west,north,east in degrees")
    ap.add_argument("--place", required=True, help="the name of the area, written into every row")
    ap.add_argument("--out", required=True, help="offices are appended here (rows already there are kept)")
    ap.add_argument("--addresses", default="", help="also write the area's house numbers to this file")
    args = ap.parse_args(argv)
    box = tuple(float(x) for x in args.box.split(",")) if args.box else None
    items = read_extract(local_copy(args.extract), box)
    have = {r["osm"] for r in read_rows(args.out)}
    rows = [r for r in offices(items, args.place) if r["osm"] not in have]
    append_rows(args.out, rows, OFFICE_FIELDS)
    print(f"{len(items)} map objects, {len(rows)} new offices -> {args.out} "
          f"({sum(bool(r['website']) for r in rows)} with a website)")
    if args.addresses:
        found = addresses(items, args.place)
        Path(args.addresses).unlink(missing_ok=True)
        append_rows(args.addresses, found, ADDRESS_FIELDS)
        print(f"{len(found)} house numbers -> {args.addresses}")


if __name__ == "__main__":
    main()
