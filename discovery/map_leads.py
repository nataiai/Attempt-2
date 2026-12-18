"""Merge what the map sources say about an area into leads: one row per organisation, with what to leave out.

The three sources overlap and each has its own noise. OpenStreetMap (osm_offices.py) names few offices but places
them well. Overture (overture_places.py) names nearly every business, shops and restaurants included, and files
some firms under the wrong category. The LEI register (lei_addresses.py) lists legal entities, many of them funds
and property shells. This script joins the rows that mean the same organisation (same name without its legal form,
or same website on the same street), says which leads are not worth a look and why, and marks the ones attempt-1
reads already. The leads that are left go to check_sites.py.

  python discovery/map_leads.py --osm offices.csv --overture places.csv --lei lei.csv --out leads.csv \
      --candidates candidates.csv
  (each source is optional; --candidates writes the kept leads with a website that attempt-1 does not read, one per
   website; for a whole city add --interest it or --interest office: only the firms the map files as IT firms, or
   those and the other offices and makers)
"""

import argparse
import re
from pathlib import Path

from common import append_rows, norm_name, read_rows, reg_domain

LEAD_FIELDS = ["place", "name", "address", "kind", "interest", "website", "sources", "also_named", "left_out", "known"]
CANDIDATE_FIELDS = ["name", "website", "careers_url", "platform", "slug", "kind", "address", "place"]

LEGAL_FORM = re.compile(r"\b(GmbH|gGmbH|mbH|AG|SE|KG|KGaA|UG|eG|e\.\s?V\.|Ltd\.?|Inc\.?|B\.V\.)(?=[\s,)]|$)", re.I)
# A fund, a property or project company, a holding shell: registered at the address, but nobody works for it.
SHELL = re.compile(r"\bFonds\b|geschlossene Invest|\bObjekt\b.*\b(GmbH|KG)\b|\bVerwaltungs[- ]?(GmbH|gesellschaft)\b|"
                   r"\bBeteiligungs[- ]?(GmbH|gesellschaft|KG)\b|\bBidCo\b|\bGrundstücks|\bProjekt GmbH & Co\b|"
                   r"\bVermögensverwaltung", re.I)
# Overture groups of places that serve walk-in customers: no office, no careers page of their own.
WALK_IN = {
    "restaurant", "casual_eatery", "cafe", "bar", "fast_food_restaurant", "coffee_shop", "food_truck_stand",
    "non_alcoholic_beverage_venue", "food_and_drink", "fashion_and_apparel_store", "food_and_beverage_store",
    "flowers_and_gifts_store", "convenience_store", "discount_store", "market", "kiosk", "specialty_store",
    "second_hand_store", "arts_crafts_and_hobby_store", "hardware_home_and_garden_store",
    "pharmacy_and_drug_store", "personal_care_and_beauty_store", "musical_instrument_and_pro_audio_store",
    "vehicle_parts_store", "personal_or_beauty_service", "wellness_service", "travel_service",
    "shipping_or_delivery_service", "tutoring_service", "ticket_office_or_booth", "gaming_venue", "casino", "atm",
    "parking_garage", "ev_charging_station", "storage_facility", "lodging", "dental_clinic",
    "physical_medicine_and_rehabilitation", "outpatient_care_facility", "primary_care_or_general_clinic",
    "complementary_and_alternative_medicine", "christian_place_of_worship", "preschool", "elementary_school",
    "high_school", "family_service", "sport_or_recreation_club", "sport_court", "sports_complex",
    "sport_or_fitness_facility", "fitness_studio", "gym", "dance_club", "nightlife_venue", "music_venue",
    "comedy_club", "festival_venue", "theatre_venue", "event_venue", "amusement_attraction", "art_gallery",
    "arts_and_crafts_space", "arts_and_entertainment", "social_club", "community_center", "cultural_center",
    "youth_organization", "train_station", "rail_facility_or_service", "taxi_or_ride_share_service",
}
# A business directory, a social network or a site builder's shared address: not the firm's own website.
NOT_A_WEBSITE = {"facebook.com", "instagram.com", "linkedin.com", "xing.com", "google.com", "youtube.com", "linktr.ee",
                 "wixsite.com", "jimdofree.com", "jimdo.com", "wordpress.com", "business.site", "gelbeseiten.de",
                 "11880.com", "dasoertliche.de", "golocal.de", "yelp.de", "yelp.com", "cylex.de", "meinestadt.de",
                 "placestars.com", "eatbu.com", "twitter.com", "x.com", "t.me", "tiktok.com"}
# What the map files as an IT firm (Overture categories, OpenStreetMap office kinds) ...
IT_KINDS = {"information_technology_company", "software_development", "it_consultant", "web_hosting_service",
            "internet_service_provider", "telecommunications_company", "computer_hardware_company",
            "b2b_science_and_technology_service", "biotechnology_company", "research_institute",
            "medical_research_institute", "educational_research_institute", "game_publisher", "social_media_company",
            "computer_wholesaler", "media_news_website", "it"}
# ... and as another office or maker likely to employ IT people.
OFFICE_KINDS = {"corporate_or_business_office", "engineering_service", "mechanical_engineer", "civil_engineer",
                "structural_engineer", "publisher", "media_news_company", "broadcasting_media_production",
                "telecommunications_service", "internet_marketing_service", "web_designer", "marketing_agency",
                "media_agency", "b2b_marketing_consultant", "it_service_and_computer_repair",
                "manufacturing_and_industrial_consultant", "company", "telecommunication", "research", "engineer"}
OFFICE_GROUPS = {"manufacturer", "b2b_service", "supplier_or_distributor", "wholesaler", "technical_service",
                 "b2b_office_and_professional_service", "b2b_transportation_and_storage_service"}


def _street(address):
    return re.sub(r"\d.*", "", address or "").strip().lower()


def _lead(row, source):
    """A source row in the shape of a lead; `source` is "osm", "overture" or "lei"."""
    if source == "osm":
        address, kind = f"{row['street']} {row['housenumber']}".strip(), row["kind"]
        closed = False
    elif source == "overture":
        address, kind = row["address"], row["category"] or row["group"]
        closed = row["status"] == "permanently_closed"
    else:
        address, kind = row["address"], "fund" if row["category"] == "fund" else ""
        closed = row["status"] == "inactive" or row["registration"] == "retired"
    return {"place": row["place"], "name": row["name"].strip(), "address": address, "kind": kind,
            "website": row.get("website", ""), "sources": [source], "names": [row["name"].strip()],
            "group": row.get("group", "") if source == "overture" else "", "closed": closed,
            "fund": source == "lei" and row["category"] == "fund"}


def merge(osm=(), overture=(), lei=()):
    """One lead per organisation from the rows of the three sources."""
    leads, by_site = {}, {}
    for source, rows in (("osm", osm), ("overture", overture), ("lei", lei)):
        for row in rows:
            new = _lead(row, source)
            if not new["name"]:
                continue
            key = norm_name(new["name"]) or new["name"].lower()
            domain = reg_domain(new["website"]) if new["website"] else ""
            site = (domain, _street(new["address"])) if domain and domain not in NOT_A_WEBSITE else None
            old = leads.get(key) or by_site.get(site)  # the same name, or another name with the website on the street
            if old is None:
                leads[key] = new
                if site:
                    by_site[site] = new
                continue
            if LEGAL_FORM.search(new["name"]) and not LEGAL_FORM.search(old["name"]):
                old["name"] = new["name"]  # the name with the legal form is the firm's own
            for f in ("address", "kind", "website", "group"):
                old[f] = old[f] or new[f]
            if site:
                by_site.setdefault(site, old)
            old["sources"] += [s for s in new["sources"] if s not in old["sources"]]
            old["names"] += [n for n in new["names"] if n not in old["names"]]
            old["closed"] = old["closed"] or new["closed"]
            old["fund"] = old["fund"] or new["fund"]
    return list(leads.values())


def left_out(lead):
    """Why a lead is not worth a look, or ""."""
    names = " ".join(lead["names"])
    if lead["closed"]:
        return "closed"
    if lead["fund"] or (SHELL.search(names) and "osm" not in lead["sources"]):
        return "fund or property shell"
    if lead["sources"] == ["overture"] and lead["group"] in WALK_IN and not LEGAL_FORM.search(names):
        return "shop, restaurant or other walk-in place"
    return ""


def interest(lead):
    """How likely the map's category makes IT jobs: "it" for an IT firm, "office" for another office or maker, ""."""
    if lead["kind"] in IT_KINDS:
        return "it"
    return "office" if lead["kind"] in OFFICE_KINDS or lead["group"] in OFFICE_GROUPS else ""


def known_in(lead, names, domains):
    """How attempt-1 knows a lead already: by "name", by "website", or ""."""
    if any(norm_name(n) in names for n in lead["names"]):
        return "name"
    domain = reg_domain(lead["website"]) if lead["website"] else ""
    return "website" if domain and domain in domains else ""


def rows(leads, names=frozenset(), domains=frozenset()):
    """The leads as output rows, kept ones first, sorted by street and house number."""
    out = [{"place": x["place"], "name": x["name"], "address": x["address"], "kind": x["kind"], "interest": interest(x),
            "website": x["website"], "sources": "+".join(x["sources"]),
            "also_named": "; ".join(n for n in x["names"] if n != x["name"]),
            "left_out": left_out(x), "known": known_in(x, names, domains)} for x in leads]
    return sorted(out, key=lambda r: (bool(r["left_out"]), _street(r["address"]), _number(r["address"]), r["name"].lower()))


def _number(address):
    m = re.search(r"\d+", address or "")
    return int(m.group()) if m else 0


def candidates(rows, wanted=""):
    """The kept, unknown leads with a website of their own, one per website; `wanted` narrows them to "it" firms or
    to "office" (IT firms and the other offices and makers)."""
    levels = {"": ("it", "office", ""), "office": ("it", "office"), "it": ("it",)}[wanted]
    out, seen = [], set()
    for r in sorted(rows, key=lambda r: levels.index(r["interest"]) if r["interest"] in levels else 9):
        domain = reg_domain(r["website"]) if r["website"] else ""
        if r["left_out"] or r["known"] or r["interest"] not in levels or "." not in domain or domain in NOT_A_WEBSITE \
                or domain in seen:
            continue
        seen.add(domain)
        out.append({"name": r["name"], "website": r["website"], "kind": r["kind"], "address": r["address"],
                    "place": r["place"]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--osm", default="", help="offices from osm_offices.py")
    ap.add_argument("--overture", default="", help="places from overture_places.py")
    ap.add_argument("--lei", default="", help="entities from lei_addresses.py")
    ap.add_argument("--out", required=True, help="the leads are written here (an old file is replaced)")
    ap.add_argument("--candidates", default="", help="also write the kept, unknown leads with a website here")
    ap.add_argument("--interest", default="", choices=["", "it", "office"],
                    help="candidates only of this interest: it (IT firms) or office (those and other offices and makers)")
    args = ap.parse_args(argv)
    from select_new import covered  # needs attempt-1

    _, domains, names, _ = covered()
    leads = merge(read_rows(args.osm), read_rows(args.overture), read_rows(args.lei))
    out = rows(leads, names, domains)
    Path(args.out).unlink(missing_ok=True)
    append_rows(args.out, out, LEAD_FIELDS)
    kept = [r for r in out if not r["left_out"]]
    new = [r for r in kept if not r["known"]]
    print(f"{len(out)} organisations -> {args.out}: {len(kept)} kept ({len(kept) - len(new)} already in attempt-1), "
          f"{len(out) - len(kept)} left out")
    if args.candidates:
        todo = candidates(out, args.interest)
        Path(args.candidates).unlink(missing_ok=True)
        append_rows(args.candidates, todo, CANDIDATE_FIELDS)
        print(f"{len(todo)} candidates with a website of their own -> {args.candidates}")


if __name__ == "__main__":
    main()
