"""Tests for the map search, without network. The extract reader needs osmium, the site check attempt-1."""

from types import SimpleNamespace

import pytest

import osm_offices
from osm_offices import addresses, offices, workplace

OSM = """<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6">
 <node id="1" lat="50.9681" lon="7.0095" version="1"><tag k="office" v="it"/><tag k="name" v="Siemens"/>
  <tag k="addr:street" v="Am Kabellager"/><tag k="addr:housenumber" v="9"/><tag k="website" v="https://www.siemens.com"/></node>
 <node id="2" lat="50.9688" lon="7.0107" version="1"><tag k="office" v="it"/><tag k="name" v="sysfive.com GmbH"/>
  <tag k="addr:street" v="Am Kabellager"/><tag k="addr:housenumber" v="11"/></node>
 <node id="3" lat="50.9665" lon="7.0092" version="1"><tag k="addr:street" v="Schanzenstraße"/>
  <tag k="addr:housenumber" v="1"/><tag k="operator" v="Cape Cross Studio- und Filmlichtgesellschaft mbH"/></node>
 <node id="4" lat="50.9655" lon="7.0116" version="1"><tag k="amenity" v="parking_entrance"/>
  <tag k="operator" v="Verkehrswacht Parkplatz GmbH"/></node>
 <node id="5" lat="50.9673" lon="7.0032" version="1"><tag k="shop" v="hairdresser"/><tag k="name" v="Salon Müller"/>
  <tag k="addr:street" v="Keupstraße"/><tag k="addr:housenumber" v="2a"/></node>
 <node id="6" lat="50.9400" lon="6.9600" version="1"><tag k="office" v="company"/><tag k="name" v="Far Away AG"/></node>
 <node id="11" lat="50.9710" lon="7.0168" version="1"/>
 <node id="12" lat="50.9712" lon="7.0168" version="1"/>
 <node id="13" lat="50.9712" lon="7.0172" version="1"/>
 <node id="14" lat="50.9710" lon="7.0172" version="1"/>
 <way id="20" version="1"><nd ref="11"/><nd ref="12"/><nd ref="13"/><nd ref="14"/><nd ref="11"/>
  <tag k="building" v="commercial"/><tag k="name" v="tvision GmbH"/><tag k="addr:street" v="Schanzenstraße"/>
  <tag k="addr:housenumber" v="39"/><tag k="website" v="https://www.tvisiongmbh.de/"/></way>
</osm>
"""
BOX = (50.9640, 7.0020, 50.9725, 7.0200)


@pytest.mark.parametrize("tags,kind", [
    ({"office": "it", "name": "Siemens"}, "it"),
    ({"craft": "electrician", "name": "Elektro Schmitz"}, "craft: electrician"),
    ({"amenity": "studio", "name": "Studio 449"}, "studio"),
    ({"building": "commercial", "name": "tvision GmbH"}, "company"),
    ({"shop": "supermarket", "name": "Harput GmbH"}, "supermarket"),
    ({"addr:housenumber": "1", "operator": "Cape Cross Studio- und Filmlichtgesellschaft mbH"}, "company"),
    ({"amenity": "parking", "addr:housenumber": "6-20", "operator": "Verkehrswacht Parkplatz GmbH"}, ""),
    ({"amenity": "charging_station", "operator": "CHARGEUNITY GmbH"}, ""),
    ({"shop": "hairdresser", "name": "Salon Müller"}, ""),
    ({"office": "vacant", "name": "Zu vermieten"}, ""),
    ({"building": "office"}, ""),
])
def test_workplace(tags, kind):
    assert workplace(tags) == kind


@pytest.fixture
def items(tmp_path):
    pytest.importorskip("osmium")
    path = tmp_path / "quarter.osm"
    path.write_text(OSM, encoding="utf-8")
    return osm_offices.read_extract(path, BOX)


def test_offices_lists_the_named_workplaces_inside_the_box(items):
    rows = offices(items, "Köln-Mülheim")
    assert [r["name"] for r in rows] == ["Siemens", "sysfive.com GmbH", "Cape Cross Studio- und Filmlichtgesellschaft mbH",
                                         "tvision GmbH"]
    siemens, tvision = rows[0], rows[3]
    assert (siemens["kind"], siemens["street"], siemens["housenumber"]) == ("it", "Am Kabellager", "9")
    assert siemens["website"] == "https://www.siemens.com" and siemens["osm"] == "node/1"
    assert tvision["osm"] == "way/20" and tvision["lat"] == "50.97108"  # an outline sits at the middle of its corners


def test_addresses_lists_every_house_number_with_what_is_there(items):
    rows = {(r["street"], r["housenumber"]): r for r in addresses(items, "Köln-Mülheim")}
    assert set(rows) == {("Am Kabellager", "9"), ("Am Kabellager", "11"), ("Schanzenstraße", "1"),
                         ("Schanzenstraße", "39"), ("Keupstraße", "2a")}
    assert rows[("Schanzenstraße", "39")]["building"] == "commercial"
    assert rows[("Am Kabellager", "11")]["names"] == "sysfive.com GmbH"


def test_offices_keeps_the_namesake_with_a_website():
    two = [("node/1", 50.0, 7.0, {"office": "company", "name": "Acme GmbH"}),
           ("node/2", 50.0, 7.0, {"office": "company", "name": "ACME GmbH", "website": "https://acme.example"})]
    assert [r["osm"] for r in offices(two, "x")] == ["node/2"]


def test_local_copy_takes_a_file_as_it_is(tmp_path):
    assert osm_offices.local_copy(str(tmp_path / "a.osm.pbf")) == tmp_path / "a.osm.pbf"


# ---- reading a candidate's careers page (attempt-1's collector) -----------------------------------

def test_site_of_starts_at_the_website_when_no_careers_page_is_known():
    pytest.importorskip("jobcollector")
    from check_sites import site_of
    site = site_of({"name": "sunzinet GmbH", "website": "www.sunzinet.com", "countries": "DE;NL"})
    assert (site.site_id, site.careers_url, site.countries) == ("sunzinet-gmbh", "https://www.sunzinet.com", ["DE", "NL"])
    assert site_of({"name": "X", "careers_url": "https://x.example/jobs", "website": "x.example"}).careers_url == \
        "https://x.example/jobs"


def test_summary_counts_the_jobs_shown():
    pytest.importorskip("jobcollector")
    from check_sites import listed, summary

    def job(title, verdict, country, left_out=""):
        return SimpleNamespace(title=title, verdict=verdict, country=country, left_out=left_out,
                               url=f"https://x.example/{title}", location="Köln")

    res = SimpleNamespace(status="OK", method="personio", list_url="https://x.jobs.personio.de/", platform="personio",
                          slug="x.de", found=12, seconds=3.2, errors=[], notes=["2 IT ads not opened (limit per site)"],
                          jobs=[job("Backend Engineer", "HIGHLIGHT", "DE"), job("Data Engineer", "CHECK", "NL"),
                                job("IT Support", "CHECK", "DE", left_out="support")],
                          listings=[{"title": "Backend Engineer", "url": "https://x.example/Backend Engineer", "kind": "it"},
                                    {"title": "Koch (m/w/d)", "url": "https://x.example/koch", "kind": "not_it"}])
    assert [(j["title"], j["kind"]) for j in listed({"name": "X GmbH"}, res)] == [
        ("Backend Engineer", "it"), ("Data Engineer", "it"), ("IT Support", "it"), ("Koch (m/w/d)", "not_it")]
    row = summary({"name": "X GmbH", "website": "https://x.example"}, res)
    assert (row["jobs_listed"], row["it_jobs"], row["jobs_shown"], row["shown_in_de"]) == (12, 3, 2, 1)
    assert (row["highlight"], row["check"], row["exclude"]) == (1, 1, 0)
    assert row["sample_titles"] == "Backend Engineer | Data Engineer" and "not opened" in row["notes"]


def test_a_quick_check_opens_no_ad_and_no_browser(monkeypatch):
    pytest.importorskip("jobcollector")
    import check_sites

    seen = {}

    def fake(site, fetcher, **kw):
        seen.update(kw, url=site.careers_url)
        return SimpleNamespace(status="NO JOBS FOUND", method="", list_url="", platform="", slug="", found=0,
                               seconds=1.0, errors=[], notes=[], jobs=[], listings=[])

    monkeypatch.setattr(check_sites, "collect_site", fake)
    row, jobs = check_sites.check({"name": "X GmbH", "website": "x.example"}, None, quick=True)
    assert seen == {"use_browser": False, "max_details": 0, "budget": 120, "url": "https://x.example"}
    assert (row["status"], jobs) == ("NO JOBS FOUND", [])


# ---- the Overture places map -----------------------------------------------------------------------

import lei_addresses  # noqa: E402
import map_leads  # noqa: E402
import overture_places  # noqa: E402
import select_sites  # noqa: E402

RELEASES = """<ListBucketResult><Prefix>release/</Prefix>
 <CommonPrefixes><Prefix>release/2026-11-18.0/</Prefix></CommonPrefixes>
 <CommonPrefixes><Prefix>release/2026-12-16.0/</Prefix></CommonPrefixes></ListBucketResult>"""
FILES = ["""<ListBucketResult><Contents><Key>release/2026-12-16.0/theme=places/type=place/part-00000.zstd.parquet</Key>
 <Size>816457739</Size></Contents><NextContinuationToken>abc==</NextContinuationToken></ListBucketResult>""",
         """<ListBucketResult><Contents><Key>release/2026-12-16.0/theme=places/type=place/part-00001.zstd.parquet</Key>
 <Size>5</Size></Contents><Contents><Key>release/2026-12-16.0/theme=places/type=place/_SUCCESS</Key></Contents>
 </ListBucketResult>"""]
PLACE = {"id": "p1", "confidence": 0.9312, "websites": ["http://www.ithinx.io/"], "operating_status": "open",
         "names": {"primary": "ithinx GmbH"}, "basic_category": "building_or_construction_service",
         "taxonomy": {"primary": "engineering_service"}, "bbox": {"xmin": 7.00921, "ymin": 50.96801},
         "addresses": [{"freeform": "7 Am Kabellager", "locality": "Köln", "postcode": "51063"}],
         "sources": [{"dataset": "BrightQuery"}, {"dataset": "Microsoft"}, {"dataset": "Overture"}]}


def test_overture_release_and_files_come_from_the_bucket_listing():
    assert overture_places.latest_release(lambda url: RELEASES) == "2026-12-16.0"
    asked = []

    def get(url):
        asked.append(url)
        return FILES[len(asked) - 1]

    files = overture_places.place_files("2026-12-16.0", get)
    assert [f.rsplit("/", 1)[1] for f in files] == ["part-00000.zstd.parquet", "part-00001.zstd.parquet"]
    assert "continuation-token=abc%3D%3D" in asked[1]  # the listing's second page


@pytest.mark.parametrize("street,expected", [
    ("11 Am Kabellager", "Am Kabellager 11"), ("2 Peter-Huppertz-Straße", "Peter-Huppertz-Straße 2"),
    ("6-20 Schanzenstraße", "Schanzenstraße 6-20"), ("Schanzenstraße 39 a/b", "Schanzenstraße 39 a/b"),
    ("Am Kabellager 11–13", "Am Kabellager 11–13"), ("", ""),
])
def test_house_number_goes_last(street, expected):
    assert overture_places.house_last(street) == expected


def test_place_row_keeps_what_the_map_says_about_the_business():
    row = overture_places.place_row(PLACE, "Köln-Mülheim")
    assert (row["name"], row["category"], row["group"]) == ("ithinx GmbH", "engineering_service",
                                                            "building_or_construction_service")
    assert (row["address"], row["postcode"], row["city"]) == ("Am Kabellager 7", "51063", "Köln")
    assert (row["lat"], row["lon"], row["confidence"]) == ("50.96801", "7.00921", "0.93")
    assert (row["website"], row["sources"], row["status"]) == ("http://www.ithinx.io/", "BrightQuery+Microsoft", "open")


def test_contact_data_of_the_map_is_never_read():
    assert all(c in overture_places.QUERY.format(contact=", ".join(overture_places.CONTACT_COLUMNS))
               for c in ("emails", "phones", "socials"))  # they are in the EXCLUDE list of the query
    assert not {"email", "emails", "phone", "phones", "socials"} & set(overture_places.PLACE_FIELDS)
    row = overture_places.place_row({**PLACE, "phones": ["+49 221 000"], "emails": ["a@b.example"]}, "x")
    assert "+49" not in str(row) and "@" not in str(row)


def test_places_are_sorted_by_address_and_the_nameless_dropped():
    older = {"names": {"primary": "Siemens AG"}, "categories": {"primary": "engineering"},  # a release before the taxonomy
             "addresses": [{"freeform": "Am Kabellager 9"}]}
    rows = overture_places.rows([older, {"names": {"primary": ""}}, PLACE], "x")
    assert [(r["name"], r["category"]) for r in rows] == [("ithinx GmbH", "engineering_service"),
                                                          ("Siemens AG", "engineering")]


# ---- the LEI register --------------------------------------------------------------------------------

def lei_record(lei, name, legal, head=None, status="ACTIVE", registration="ISSUED", category="GENERAL"):
    def address(a):
        return {"addressLines": [a[0]], "postalCode": a[1], "city": a[2]}

    return {"id": lei, "attributes": {"registration": {"status": registration},
                                      "entity": {"legalName": {"name": name}, "status": status, "category": category,
                                                 "legalAddress": address(legal),
                                                 "headquartersAddress": address(head or legal)}}}


def test_street_spellings_and_keys():
    assert lei_addresses.spellings("Schanzenstraße") == ["Schanzenstraße", "Schanzenstr."]
    assert lei_addresses.spellings("Am Kabellager") == ["Am Kabellager"]
    key = lei_addresses.street_key
    assert key("Peter-Huppertz-Str. 7") == key("peter huppertz straße 7") == key("Peter-Huppertz-Strasse 7")
    assert key("Schanzenstr 6-20") == key("Schanzenstraße 6-20")


def test_register_search_reads_every_page():
    pages = {1: {"data": [1, 2], "meta": {"pagination": {"lastPage": 2}}},
             2: {"data": [3], "meta": {"pagination": {"lastPage": 2}}}}
    asked = []

    def get(params):
        asked.append(params)
        return pages[params["page[number]"]]

    assert lei_addresses.search("Am Kabellager Köln", get, pause=0) == [1, 2, 3]
    assert asked[0]["filter[fulltext]"] == "Am Kabellager Köln" and len(asked) == 2


def test_register_rows_are_the_entities_on_the_streets():
    records = [
        lei_record("L1", "Snipes SE", ("Schanzenstraße 41", "51063", "Köln")),
        lei_record("L2", "AIREF-GER-Fonds", ("Am Kabellager 11-13", "51063", "Köln"), category="FUND"),
        lei_record("L3", "Hafen GmbH", ("Schanzenstraße 75", "20357", "Hamburg")),  # another Schanzenstraße
        lei_record("L4", "Elsewhere AG", ("Domstraße 1", "50668", "Köln"), head=("Schanzenstr. 30", "51063", "Köln")),
        lei_record("L5", "Old AG", ("Schanzenstr. 28", "51063", "Köln"), status="INACTIVE", registration="RETIRED"),
    ]
    rows = lei_addresses.entities(["Schanzenstraße", "Am Kabellager"], "Köln", "5106", "Köln-Mülheim",
                                  get=lambda params: {"data": records}, pause=0)
    assert [r["name"] for r in rows] == ["AIREF-GER-Fonds", "Elsewhere AG", "Old AG", "Snipes SE"]  # each entity once
    by = {r["name"]: r for r in rows}
    assert (by["Snipes SE"]["seat"], by["Snipes SE"]["address"], by["Snipes SE"]["lei"]) == \
        ("registered", "Schanzenstraße 41", "L1")
    assert by["Elsewhere AG"]["seat"] == "head office" and by["Elsewhere AG"]["address"] == "Schanzenstr. 30"
    assert by["AIREF-GER-Fonds"]["category"] == "fund"
    assert (by["Old AG"]["status"], by["Old AG"]["registration"]) == ("inactive", "retired")


# ---- leads: the three sources as one list ------------------------------------------------------------

def osm_row(name, street, number, website="", kind="company"):
    return {"place": "x", "name": name, "kind": kind, "street": street, "housenumber": number, "website": website}


def overture_row(name, address, group, website="", status="", category=""):
    return {"place": "x", "name": name, "category": category or group, "group": group, "address": address,
            "website": website, "status": status}


def lei_row(name, address, category="general", status="active", registration="issued"):
    return {"place": "x", "name": name, "address": address, "category": category, "status": status,
            "registration": registration}


def test_leads_join_the_rows_of_one_organisation():
    leads = map_leads.merge(
        osm=[osm_row("Bastei Lübbe", "Schanzenstraße", "6-20", "https://bastei-luebbe.de/")],
        overture=[overture_row("Bastei Lübbe AG", "Schanzenstraße 6-20", "media_service"),
                  overture_row("Bbl-gmbh Gesellschaft Der Basketball-bundesliga", "Am Kabellager 11", "sport_league",
                               "http://www.2basketballbundesliga.de/"),
                  overture_row("BARMER 2. Basketball Bundesliga", "Am Kabellager 11", "sport_league",
                               "http://www.2basketballbundesliga.de/")],
        lei=[lei_row("Bastei Lübbe AG", "Schanzenstraße 6-20")])
    assert len(leads) == 2
    luebbe, league = leads
    assert (luebbe["name"], luebbe["sources"], luebbe["website"]) == \
        ("Bastei Lübbe AG", ["osm", "overture", "lei"], "https://bastei-luebbe.de/")  # the legal name, every source
    assert league["names"] == ["Bbl-gmbh Gesellschaft Der Basketball-bundesliga", "BARMER 2. Basketball Bundesliga"]


@pytest.mark.parametrize("lead,reason", [
    (overture_row("L'Osteria Köln Mülheim", "Am Kabellager 5", "restaurant"), "shop, restaurant or other walk-in place"),
    (overture_row("Shi", "Am Kabellager 5", "restaurant", status="permanently_closed"), "closed"),
    (overture_row("Raab TV - Produktion GmbH", "Schanzenstraße 22", "restaurant"), ""),  # a firm, wrongly filed
    (overture_row("CANCOM", "Am Kabellager 5", "electronics_store"), ""),  # shops of goods are judged by a person
    (overture_row("ithinx GmbH", "Am Kabellager 7", "building_or_construction_service"), ""),
])
def test_what_is_left_out_of_the_map_places(lead, reason):
    assert map_leads.left_out(map_leads.merge(overture=[lead])[0]) == reason


@pytest.mark.parametrize("lead,reason", [
    (lei_row("AIREF-GER-Fonds", "Am Kabellager 11-13", category="fund"), "fund or property shell"),
    (lei_row("AIREF URF Objekt Dortmund Nr. 1 GmbH & Co. KG", "Am Kabellager 11-13"), "fund or property shell"),
    (lei_row("Lübbe Beteiligungs-GmbH", "Schanzenstraße 6-20"), "fund or property shell"),
    (lei_row("ASSTEL Lebensversicherung AG", "Schanzenstraße 28", status="inactive", registration="retired"), "closed"),
    (lei_row("Xantaro Deutschland GmbH", "Schanzenstraße 39"), ""),
    (lei_row("Art-Invest Real Estate Funds GmbH", "Am Kabellager 11 - 13"), ""),  # a fund manager employs people
])
def test_what_is_left_out_of_the_register_entities(lead, reason):
    assert map_leads.left_out(map_leads.merge(lei=[lead])[0]) == reason


def test_lead_rows_mark_what_attempt1_reads_and_put_kept_leads_first():
    leads = map_leads.merge(overture=[overture_row("Café Paradies", "Keupstraße 2", "cafe"),
                                      overture_row("inovex GmbH", "Schanzenstraße 6-20", "b2b_service"),
                                      overture_row("Heute Show Studios", "Schanzenstraße 28", "media_service",
                                                   "https://www.zdf.de/comedy/heute-show")],
                            lei=[lei_row("Snipes SE", "Schanzenstraße 41")])
    rows = map_leads.rows(leads, names={"inovex"}, domains={"zdf.de"})
    assert [(r["name"], r["known"], bool(r["left_out"])) for r in rows] == [
        ("inovex GmbH", "name", False), ("Heute Show Studios", "website", False), ("Snipes SE", "", False),
        ("Café Paradies", "", True)]


def test_interest_follows_the_map_category():
    leads = map_leads.merge(osm=[osm_row("sysfive.com GmbH", "Am Kabellager", "11", kind="it")],
                            overture=[overture_row("ithinx GmbH", "Am Kabellager 7", "b2b_service",
                                                   category="software_development"),
                                      overture_row("Drahtwerk Köln GmbH", "Schanzenstraße 40", "manufacturer",
                                                   category="metal_fabricator"),
                                      overture_row("Kanzlei Schmitz", "Schanzenstraße 30", "attorney_or_law_firm")])
    assert [map_leads.interest(x) for x in leads] == ["it", "it", "office", ""]


def test_candidates_are_one_per_website_and_can_be_narrowed_to_it_firms():
    leads = map_leads.merge(overture=[
        overture_row("Acme Software GmbH", "Domstraße 1", "b2b_service", "https://acme.example/", category="software_development"),
        overture_row("Acme Akademie", "Ringstraße 9", "specialty_school", "https://www.acme.example/akademie"),
        overture_row("Blech GmbH", "Hafenstraße 2", "manufacturer", "https://blech.example/"),
        overture_row("Kanzlei Schmitz", "Domstraße 3", "attorney_or_law_firm", "https://schmitz.example/"),
        overture_row("Nur im Branchenbuch GmbH", "Domstraße 5", "b2b_service", "https://www.gelbeseiten.de/gsbiz/1",
                     category="software_development"),
        overture_row("Bekannt AG", "Domstraße 7", "b2b_service", "https://bekannt.example/", category="software_development"),
        overture_row("Ohne Seite GmbH", "Domstraße 9", "b2b_service", category="software_development")])
    rows = map_leads.rows(leads, domains={"bekannt.example"})
    assert [c["name"] for c in map_leads.candidates(rows)] == ["Acme Software GmbH", "Blech GmbH", "Kanzlei Schmitz"]
    assert [c["name"] for c in map_leads.candidates(rows, "office")] == ["Acme Software GmbH", "Blech GmbH"]
    it = map_leads.candidates(rows, "it")
    assert [(c["name"], c["kind"], c["address"]) for c in it] == [("Acme Software GmbH", "software_development", "Domstraße 1")]


# ---- from the sites read to rows for attempt-1 ---------------------------------------------------------

def check_row(name, method="job links on page", list_url="https://acme.example/karriere", website="https://acme.example/",
              status="OK", platform="", slug="", listed=3):
    return {"name": name, "careers_url": "", "website": website, "status": status, "method": method,
            "list_url": list_url, "found_platform": platform, "found_slug": slug, "jobs_listed": listed}


def listed_jobs(*titles):
    return [{"name": "x", "title": t, "kind": "it"} for t in titles]


NOTHING_KNOWN = (set(), set(), set())


@pytest.mark.parametrize("title,ad", [
    ("Fullstack Java Developer (m/f/d)", True), ("Senior Konzeption (m|w|d), hybrid", True),
    ("Python entwickler m w d", True), ("Data Platform Engineer (all genders)", True),
    ("Paid Social Manager (alle Geschlechter)", True), ("Softwareentwickler (gn)", True),
    ("Enterprise Architecture", False), ("Developer Forum", False), ("Data Engineering & Analyse", False),
    ("Wie wir Kund:innen begeistern", False),
])
def test_titles_written_like_job_ads(title, ad):
    assert bool(select_sites.AD_TITLE.search(title)) is ad


@pytest.mark.parametrize("title,it", [
    ("Fullstack C# Developer (m/f/d)", True), ("Data Platform Engineer (all genders)", True),
    ("Service Mitarbeiter (m/w/d)", False),  # only the ad could tell, and a first look opens none
    ("Ladendetektive (m/w/d) in Siegen und Umgebung", False),
    ("Senior Systemadministrator / IT-Architekt (m/w/d)", False),  # IT, but a kind the owner lists apart
])
def test_only_sure_it_titles_count(title, it):
    assert select_sites.sure_it(title) is it


@pytest.mark.parametrize("check,jobs,kind,verdict,reason", [
    (check_row("Acme", status="NO JOBS FOUND"), [], "", "no", "no jobs found"),
    (check_row("Acme", method="ATS feed (personio)", platform="personio", slug="acme.de"),
     listed_jobs("Backend Developer (m/w/d)"), "", "add", "real job list (feed)"),
    (check_row("Acme", method="JSON-LD on page"), listed_jobs("Go Developer"), "", "add",
     "real job list (structured data)"),
    (check_row("Acme"), listed_jobs("Frontend Developer (m/w/d)", "Koch (m/w/d)", "Über uns"), "", "add",
     "real job list (ad titles)"),
    (check_row("Acme"), listed_jobs("Software Engineering", "Developer Forum"), "", "review",
     "links found, but the titles do not look like job ads"),  # menu entries of a software firm
    (check_row("Acme"), listed_jobs("Koch (m/w/d)", "Software Engineering"), "", "no",
     "real job list (ad titles), no IT job in scope now"),  # the IT title is a menu entry, not an ad
    (check_row("Acme"), listed_jobs("Koch (m/w/d)"), "software_development", "add", "real job list (ad titles), IT firm"),
    (check_row("Acme"), listed_jobs("Koch (m/w/d)"), "telecommunications_company", "no",
     "real job list (ad titles), no IT job in scope now"),  # not an IT firm for sure: it needs an IT job listed
    (check_row("Acme"), listed_jobs("Java Developer (m/w/d)"), "employment_agency", "review",
     "public body, school, care, staffing firm or job board by its name or the map's category"),
    (check_row("Stadtwerke Musterstadt"), listed_jobs("Java Developer (m/w/d)"), "", "review",
     "public body, school, care, staffing firm or job board by its name or the map's category"),
    (check_row("Exact-jobs.de"), listed_jobs("Java Developer (m/w/d)"), "internet_service_provider", "review",
     "public body, school, care, staffing firm or job board by its name or the map's category"),
])
def test_what_is_added_from_a_site_read(check, jobs, kind, verdict, reason):
    assert select_sites.judge(check, jobs, NOTHING_KNOWN, kind) == (verdict, reason)


def test_an_employer_attempt1_reads_already_is_known():
    feed = check_row("Acme", method="ATS feed (personio)", platform="personio", slug="acme.com")
    jobs = listed_jobs("Backend Developer (m/w/d)")
    assert select_sites.judge(feed, jobs, ({("personio", "acme")}, set(), set())) == \
        ("known", "attempt-1 reads it already (same account)")
    assert select_sites.judge(check_row("Acme"), jobs, (set(), {"acme.example"}, set()))[0] == "known"
    assert select_sites.judge(check_row("Acme GmbH"), jobs, (set(), set(), {"acme"}))[1].endswith("(same name)")
    # a job system's host is no employer's own website: another firm on it is no match
    on_hrworks = check_row("Acme", list_url="https://jobapplication.hrworks.de/de?companyId=abc", website="https://acme.example/")
    assert select_sites.judge(on_hrworks, jobs, (set(), {"hrworks.de"}, set()))[0] == "add"


def test_rows_for_attempt1_from_the_sites_read():
    checks = [check_row("Acme Software Gmbh", method="ATS feed (personio)", platform="personio", slug="acme.de",
                        list_url="https://acme.example/karriere"),
              check_row("Acme Akademie", method="ATS feed (personio)", platform="personio", slug="acme.de",
                        website="https://akademie.example/", list_url="https://akademie.example/jobs"),
              check_row("Blech GmbH", method="sitemap", list_url="https://blech.example", website="https://blech.example/kontakt"),
              check_row("Suche AG", method="site search", list_url="https://suche.example/?s={kw}", website="https://suche.example/"),
              check_row("Leer GmbH", status="NO JOBS FOUND", website="https://leer.example/")]
    jobs = {"Acme Software Gmbh": listed_jobs("Backend Developer (m/w/d)", "Data Engineer (m/w/d)"),
            "Acme Akademie": listed_jobs("Backend Developer (m/w/d)"),
            "Blech GmbH": listed_jobs("Sps programmierer m w d", "Schlosser m w d"),
            "Suche AG": listed_jobs("Java Developer (m/w/d)")}
    leads = {"Acme Software Gmbh": {"kind": "software_development", "address": "Domstraße 1", "place": "Köln"}}
    rows, review, stats = select_sites.select(checks, jobs, leads, NOTHING_KNOWN, {"blech-gmbh"}, "map-18dec",
                                              "Map search 18dec")
    assert [(r["site_id"], r["name"], r["careers_url"], r["platform"], r["slug"]) for r in rows] == [
        ("acme-software-gmbh", "Acme Software GmbH", "https://acme.example/karriere", "personio", "acme.de"),
        ("blech-gmbh-2", "Blech GmbH", "https://blech.example", "", ""),  # the id is taken in attempt-1
        ("suche-ag", "Suche AG", "https://suche.example/", "", "")]  # a search address is no place to start
    assert rows[0]["company_ids"] == "map:acme-software-gmbh" and rows[0]["source"] == "map-18dec"
    assert rows[0]["notes"] == "Map search 18dec: software development, Domstraße 1, Köln; 2 IT jobs listed"
    assert [(r["name"], r["verdict"]) for r in review] == [
        ("Acme Software Gmbh", "add"), ("Acme Akademie", "no"), ("Blech GmbH", "add"), ("Suche AG", "add"),
        ("Leer GmbH", "no")]
    assert review[1]["reason"] == "same job list as another site of this run"
    assert stats["add"] == 3


def test_tracking_parameters_are_dropped_from_the_start_address():
    assert select_sites.clean_url("https://acme.example/karriere/?utm_source=x&utm_medium=y") == "https://acme.example/karriere/"
    assert select_sites.clean_url("https://acme.example/jobs?location=K%C3%B6ln&gclid=1") == "https://acme.example/jobs?location=K%C3%B6ln"
    assert select_sites.clean_url("https://acme.example/jobs") == "https://acme.example/jobs"
    row = select_sites.target_row(check_row("Acme", list_url="https://acme.example/karriere/?utm_source=x"), {}, set(),
                                  "map-18dec", "Map search 18dec", 1)
    assert row["careers_url"] == "https://acme.example/karriere/"


def test_a_job_list_on_another_site_is_flagged_for_a_second_look():
    checks = [check_row("Alt GmbH", list_url="https://www.neu.example/karriere/jobs", website="https://alt.example/"),
              check_row("Acme", list_url="https://acme.softgarden.io/de/vacancies", website="https://acme.example/"),
              check_row("Blech GmbH", list_url="https://karriere.blech.example/", website="https://blech.example/")]
    jobs = {c["name"]: listed_jobs("Java Developer (m/w/d)") for c in checks}
    _, review, _ = select_sites.select(checks, jobs, {}, NOTHING_KNOWN, set(), "map-18dec", "Map search 18dec")
    assert [r["flag"] for r in review] == ["list on neu.example", "", ""]  # bought or renamed? a job system and a subdomain are fine


def test_tidy_name_puts_the_legal_form_right():
    assert select_sites.tidy_name("Glasfaserplus Gmbh") == "Glasfaserplus GmbH"
    assert select_sites.tidy_name("Humance Ag") == "Humance AG"
    assert select_sites.tidy_name("Serie A Gmbh (serie-a.example)") == "Serie A GmbH"
    assert select_sites.tidy_name("eg solutions") == "eg solutions"
