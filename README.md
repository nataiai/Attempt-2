# More companies for the job collector (attempt 2)

Attempt 1 (the private repo `attempt-1`) reads IT job ads from company careers sites. Its 893 sites come from the exploration chat's company list (`config/targets.csv`, built mainly from job-fair exhibitors), plus 409 employers found on arbeitnow (`config/new_employers.csv`, 604 on an open branch). This repo finds companies that are in **neither** list, **mostly German Mittelstand and startups**, and checks that each one has IT jobs open right now.

**Result (17 Nov 2026): 1,389 new companies** that attempt-1 does not target yet, matched against `targets.csv`, `new_employers.csv` and the open branches as of 17 Nov. Every row has open IT jobs in Germany, the UK or the Netherlands. In short: about 735 Mittelstand firms, 245 startups, 407 other small or mid-sized firms (type unknown, or UK/NL) and 2 large ones.

**Plus 171 famous Germany-based companies** that both repos were missing, in [`famous_targets.csv`](famous_targets.csv), e.g. SAP, Zalando, BMW, Deutsche Bank, Delivery Hero, Porsche, N26, Trade Republic, GetYourGuide, Check24 and DATEV. Flix was already in attempt-1. See [Famous Germany-based companies](#famous-germany-based-companies).

| Segment | Companies | Tier 1 |
|---|---|---|
| `startup` | 26 | 19 |
| `startup?` | 219 | 87 |
| `Mittelstand` | 58 | 20 |
| `Mittelstand?` | 677 | 258 |
| `SME` | 15 | 0 |
| `SME?` | 392 | 16 |
| `large` | 1 | 1 |
| `large?` | 1 | 1 |
| **all** | **1389** | **402** |

- **Tier 1** (402): 3+ IT jobs in Germany, or IT jobs in Germany plus a Highlight job or a startup. **Tier 2** (987): the rest, mostly 1–2 IT jobs or jobs only in the UK/NL.
- **Segment** comes from Wikidata (staff and founding year) where the company has an entry. Otherwise it is a guess, marked with `?`:
  - `startup?`: a Greenhouse/Lever/Ashby board, or ads written mainly in English
  - `Mittelstand?`: a German company whose ads are written mainly in German
  - `large?`: 300+ open jobs
  - `SME?`: either a small-company job system (Personio, softgarden …) with no ad text to judge, or a firm with jobs only in the UK/NL. Mittelstand is kept for German companies.
- **Verdicts** (Highlight / Check / Exclude) come from attempt-1's own language rule, run on the ads of the checked boards: 1,094 Highlight, 1,955 Check and 560 Exclude among the IT jobs in scope.

| Job system | Companies |
|---|---|
| Personio | 833 |
| Recruitee | 253 |
| softgarden | 228 |
| Teamtailor | 30 |
| d.vinci | 18 |
| Greenhouse | 16 |
| Lever | 11 |

## Famous Germany-based companies

**Are the well-known companies in?** A list of 317 famous companies with headquarters in Germany was matched against attempt-1 and this repo. The list covers:
- DAX, MDAX and TecDAX members
- unicorns and well-known startups
- big family firms and hidden champions
- media groups and public-owned IT employers

Research agents built the list from three angles (listed groups, startups, family firms and others), then ran a completeness pass. They also looked up the job board of each missing company. Every board was then read with attempt-1's own collector (`collect_site`, with the browser when the page needed it), so "added" means the collector really found IT jobs there on 17 Nov.

| Result | Companies |
|---|---|
| already covered: attempt-1 (your list) | 56 |
| already covered: attempt-1 (new employers) | 14 |
| already covered: attempt-1 (open branch) | 5 |
| already covered: Attempt-2 (new_targets.csv) | 15 |
| already covered: same job board as an existing row | 5 |
| **added now, IT jobs read by the collector** | 166 |
| added now, Workday board not verified here (HTTP 429) | 5 |
| still missing | 51 |
| **all** | **317** |

- **Added now** (171): in [`famous_targets.csv`](famous_targets.csv), same format as `new_targets.csv`, e.g. adesso (207 IT jobs), Porsche (145 IT jobs), Neura Robotics (75 IT jobs), Delivery Hero (63 IT jobs), Boehringer Ingelheim (61 IT jobs), Schaeffler (58 IT jobs), SAP, Zalando, Deutsche Bank, BMW, Siemens Healthineers, N26, Trade Republic, GetYourGuide, Check24, DATEV, Rohde & Schwarz.
- **Already covered** includes Flix (attempt-1 new employers, Greenhouse, 37 IT jobs in run 31), Celonis, DeepL, Isar Aerospace, Enpal, Siemens Energy, Lufthansa, Volkswagen and HENSOLDT.
- **Still missing** (51). Each row of [`research/famous_coverage.csv`](research/famous_coverage.csv) gives the reason:
  - the board refuses automated visitors (firewall or bot challenge): Freudenberg, Dräger, Knauf, mobile.de, Blinkist, Ecosia
  - robots.txt forbids it: Axel Springer
  - rate limits, or a Workable board that attempt-1 has no reader for: Personio, Pitch, Mondu
  - the page could be read but showed no IT job: Mercedes-Benz, Audi, Otto Group, Hugo Boss, Traton

Gaps in attempt-1 that this check found:
- **JavaScript job searches.** Mercedes-Benz, Audi, Otto Group and Traton show only a handful of jobs to the collector, even with the browser. Their search APIs would need their own reader.
- **Workday rate limits.** Workday tenants answered HTTP 429 to this machine; attempt-1 now waits and retries (run #31 saw the same on wd103).
- **SuccessFactors places.** Many SuccessFactors boards give no place, so most of their IT jobs have no country. The open branch `ccr-79d02115-7ul3eb` reads the place columns.
- **Workable.** Pitch and Mondu have no reader.
- **Firewalls.** Some boards are behind firewalls. Leave them, as attempt-1's rules say.

## Files

| File | What it is |
|---|---|
| [`new_targets.csv`](new_targets.csv) | The new companies in the format of attempt-1's `config/new_employers.csv` (`source` = `attempt-2`). `notes` says the tier, segment, evidence and job counts, e.g. `new tier 1 (startup – founded 2018, 400 staff (Wikidata)): 24 IT jobs (DE 24), 22 Highlight / 2 Check / 0 Exclude on greenhouse`. `company_ids` is the company's id in attempt-1's `data/companies.csv` if it is listed there; otherwise it is a new `N…` id. |
| [`famous_targets.csv`](famous_targets.csv) | 171 famous Germany-based companies that were missing, same format (see [Famous Germany-based companies](#famous-germany-based-companies)). |
| [`research/famous_coverage.csv`](research/famous_coverage.csv) | The 317 famous companies checked, where each one is covered or why it is still missing. |
| [`research/accounts.csv`](research/accounts.csv) | Every job-board account that was checked (12,438), with jobs, IT jobs per country, verdict counts and status. Use it to avoid checking an account twice. |
| [`research/map_koeln_muelheim.csv`](research/map_koeln_muelheim.csv) | 307 organisations in and around I/D Cologne (Köln-Mülheim) from the map, the LEI register and the landlords' tenant lists, with careers page, job system, jobs listed and whether each was added (see [Offices on the map](#offices-on-the-map-köln-18-dec)). |
| [`research/map_koeln.csv`](research/map_koeln.csv) | 141 Köln employers from the city-wide map search whose rows were checked against the live site, with the verdict and the reason. |
| [`research/industries.md`](research/industries.md) | The industries to search, in order (global-talent sectors first, games first), with the status and counts of each. |
| [`research/space_de.csv`](research/space_de.csv) | 92 space companies and organisations (55 in Germany, 26 UK, 11 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/robotics_de.csv`](research/robotics_de.csv) | 150 robotics, drone and autonomous-systems companies (104 in Germany, 32 UK, 14 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/climate_de.csv`](research/climate_de.csv) | 165 climate-tech and energy-software companies (96 in Germany, 49 UK, 20 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/biotech_de.csv`](research/biotech_de.csv) | 280 biotech, bioinformatics and life-science companies and institutes (155 in Germany, 86 UK, 39 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/ecommerce_de.csv`](research/ecommerce_de.csv) | 283 e-commerce, marketplace and travel-tech companies (162 in Germany, 87 UK, 31 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/music_de.csv`](research/music_de.csv) | 262 music, streaming, media-tech and creative-software companies (139 in Germany, 93 UK, 30 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/fintech_de.csv`](research/fintech_de.csv) | 247 fintech, insurtech and crypto companies (126 in Germany, 102 UK, 19 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether the company was added. |
| [`research/devtools_de.csv`](research/devtools_de.csv) | 266 developer-tool, cloud and B2B SaaS companies (194 in Germany, 46 UK, 26 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether the company was added. |
| [`research/ai_de.csv`](research/ai_de.csv) | 257 AI and machine-learning companies (171 in Germany, 70 UK, 16 NL; Dec 2026 search: AI landscape lists, research hubs, investor portfolios), with careers page, job system, the IT jobs attempt-1's collector read, and whether the company was added. |
| [`research/games_de.csv`](research/games_de.csv) | 500 game companies (408 in Germany, 66 UK, 26 NL; Dec 2026 search: game.de members, gamedevmap city maps, games.nrw, gamecity Hamburg, Dutch Games Association, Computerspielpreis winners), with careers page, job system, the IT jobs attempt-1's collector read, and whether the company was added. |
| [`research/quantum_de.csv`](research/quantum_de.csv) | 59 quantum-technology companies in Germany (Dec 2026 search: ecosystem lists, startup news, company imprints), with careers page, job system and the IT jobs attempt-1's collector read. Large corporations with quantum teams are left out. |
| [`research/cyber_de.csv`](research/cyber_de.csv) | 205 cybersecurity companies: security vendors, consultancies, pentest firms and research labs (116 in Germany, 51 UK, 17 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/semis_de.csv`](research/semis_de.csv) | 361 semiconductor, photonics and electronics-design companies: chip design and EDA, equipment makers, lasers and optics, sensors, embedded design houses (258 in Germany, 63 UK, 40 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/health_de.csv`](research/health_de.csv) | 184 healthtech and medtech-software companies: digital health and DiGA makers, hospital and practice software, health data, medtech makers with software teams (125 in Germany, 43 UK, 16 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/research_de.csv`](research/research_de.csv) | 343 research institutes: Helmholtz, Max Planck and Leibniz institutes, federal research institutes, computing centres and European research organisations (252 in Germany, 48 UK, 43 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/consult_de.csv`](research/consult_de.csv) | 326 IT consultancies, banks' and insurers' tech hubs, asset managers, exchanges and trading firms (202 in Germany, 86 UK, 38 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/public_de.csv`](research/public_de.csv) | 381 public-sector IT employers and utilities: federal and state IT service providers, government digital services, grid operators, utilities, public transport and broadcasters (222 in Germany, 103 UK, 56 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/mfg_de.csv`](research/mfg_de.csv) | 466 manufacturers, automotive suppliers and logistics companies with their own IT and digital teams (335 in Germany, 80 UK, 51 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/martech_de.csv`](research/martech_de.csv) | 161 marketing-tech, adtech, customer-data and analytics software companies (97 in Germany, 51 UK, 13 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/hredu_de.csv`](research/hredu_de.csv) | 203 HR, payroll and recruiting software, learning platforms, language apps and legal-tech companies (93 in Germany, 77 UK, 31 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/proptech_de.csv`](research/proptech_de.csv) | 168 proptech, construction-software, building-automation and smart-home companies (106 in Germany, 35 UK, 26 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/telecom_de.csv`](research/telecom_de.csv) | 163 telecom operators and their tech units, fibre companies, network-equipment and telephony makers, IoT-connectivity and CPaaS companies (97 in Germany, 54 UK, 12 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/mobility_de.csv`](research/mobility_de.csv) | 109 mobility-tech companies: car sharing and ride pooling, micromobility, EV charging, fleet telematics, rail software and maps (62 in Germany, 27 UK, 20 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/foodtech_de.csv`](research/foodtech_de.csv) | 122 foodtech, agritech and delivery companies: delivery platforms, restaurant and hotel software, alternative proteins, farm software and agri groups (75 in Germany, 22 NL, 22 UK; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/media_de.csv`](research/media_de.csv) | 243 media, publishing and news-tech employers: publishers and their digital units, broadcasters, news agencies, scientific and educational publishers and media-software makers (148 in Germany, 76 UK, 19 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/retail_de.csv`](research/retail_de.csv) | 152 retailers' and consumer-goods makers' IT, e-commerce and digital units (82 in Germany, 46 UK, 23 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/pharma_de.csv`](research/pharma_de.csv) | 269 pharma, chemicals and life-science companies (156 in Germany, 81 UK, 32 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/defence_de.csv`](research/defence_de.csv) | 114 defence and security-technology companies (64 in Germany, 42 UK, 8 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/intl_de.csv`](research/intl_de.csv) | 234 international organisations, EU agencies and NGOs (92 in Germany, 83 UK, 59 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/saas_de.csv`](research/saas_de.csv) | 213 B2B and enterprise software companies (115 in Germany, 61 UK, 35 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/consumer_de.csv`](research/consumer_de.csv) | 74 consumer-app companies (32 UK, 31 in Germany, 6 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/logistics_de.csv`](research/logistics_de.csv) | 96 logistics, freight and supply-chain tech companies (49 in Germany, 28 UK, 17 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/hubs_de.csv`](research/hubs_de.csv) | 113 R&D centres and software offices of foreign companies (64 in Germany, 42 UK, 7 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/insur_de.csv`](research/insur_de.csv) | 179 insurtech, insurance-software and insurer IT companies (92 in Germany, 68 UK, 19 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/autosw_de.csv`](research/autosw_de.csv) | 106 automotive-software companies (80 in Germany, 22 UK, 4 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/agency_de.csv`](research/agency_de.csv) | 163 digital agencies and software studios (95 in Germany, 43 UK, 25 NL; Dec 2026 search), with careers page, job system, the IT jobs attempt-1's collector read, and whether it was added. |
| [`research/cc_accounts.json`](research/cc_accounts.json) | The job-board accounts found in Common Crawl, per job system. |
| [`discovery/`](discovery) | The scripts that produced the files. See [How to rerun](#how-to-rerun). |

## Add them to attempt-1

Attempt-1 keeps employers from outside the company data in `config/new_employers.csv`, with their own workbook, so append the rows there:

```bash
cd attempt-1
tail -n +2 ../Attempt-2/new_targets.csv >> config/new_employers.csv                    # all rows
tail -n +2 ../Attempt-2/famous_targets.csv >> config/new_employers.csv                 # the famous companies
# or only tier 1:
grep -E ',"?new tier 1' ../Attempt-2/new_targets.csv >> config/new_employers.csv
```

Their jobs then show in the new-employers workbook, with "attempt-2" in its *From* column.

- **Personio, Recruitee, d.vinci, Greenhouse, Lever and Ashby rows** carry `platform` and `slug`, so the collector reads the job system's feed directly. Each one costs one or two requests per run.
- **softgarden, Teamtailor and coveto rows** point at the public job list, which attempt-1 reads as a careers page. These cost more, because each ad page is opened.
- **Run time.** Adding everything roughly doubles the number of sites (1,302 → 2,691). Two options:
  - raise the shard count in `.github/workflows/collect.yml`, e.g. 20 → 40 runners
  - add tier 1 only (402 rows)

## How they were found

Attempt-1's `discover` step only scans companies that are already in its fair data. This repo starts from the **job systems** instead. Most Mittelstand firms and startups publish their jobs on a hosted board, such as `acme.jobs.personio.de`, `acme.softgarden.io` or `job-boards.greenhouse.io/acme`. Each board is one company.

1. **List the boards.** [Common Crawl](https://commoncrawl.org) publishes an index of every URL it crawled. `cc_accounts.py` reads only the parts of that index that cover the job-system hosts (a few MB per snapshot, five snapshots from June to October 2026). It found 7,065 Greenhouse, 6,859 Workable, 5,162 JOIN, 4,388 Ashby, 4,378 Personio, 2,283 Teamtailor, 1,695 Recruitee, 1,463 softgarden, 1,297 SmartRecruiters, 285 Lever, 97 coveto, 53 d.vinci, 41 d.vinci easy accounts.
2. **Read each board the way the collector will.** `check_boards.py` imports attempt-1's own code:
   - the ATS readers for feeds (Personio, Recruitee, d.vinci, Greenhouse, Lever, Ashby)
   - the page readers for job lists (softgarden, Teamtailor, coveto)
   - the IT title filter, the country detection and `language.judge()`
   
   It counts IT jobs per country and the verdicts, and reads the company's name and website from the board page. It obeys robots.txt and waits 2–4 s between requests to the same host, as the collector does.
3. **Startup names.** `name_guesses.py` takes employers with IT jobs in Germany from the arbeitnow job API (names only) and active Y Combinator companies with a German or Dutch office. It turns each name into likely Greenhouse/Lever/Ashby accounts, which are then checked like the rest.
4. **Choose.** `select_new.py` keeps companies that:
   - have at least one IT job in DE/GB/NL. Places the collector does not recognise are looked up in GeoNames, e.g. "Oberkochen".
   - have at least one in-profile IT job, i.e. not only support/admin, sales or network jobs
   - are not public bodies, non-profits, schools, hospitals, care providers, churches, research institutes or staffing agencies
   - are not already in attempt-1, matched by board account, website domain or name against `targets.csv`, `new_employers.csv`, the open branches and the job systems of the last run

   It then merges several boards of one company into one row, and looks up staff numbers and founding years on Wikidata.

Funnel of this run:

| Step | Count |
|---|---|
| Job-board accounts in Common Crawl (5 snapshots) | 35,066 |
| Accounts checked: all Personio, Recruitee, d.vinci, softgarden, Teamtailor, coveto and Lever; part of Ashby and Greenhouse; plus the startup-name guesses | 12,425 |
| … board online with jobs | 6,547 |
| … with IT jobs in Europe | 2,736 |
| – no IT job in DE/GB/NL | 965 |
| – already in attempt-1 (list, new employers, open branches) | 142 |
| – public body, non-profit, school, care or agency | 44 |
| – only IT support/admin, sales or network jobs | 157 |
| – duplicate boards merged | 29 |
| – large firm with fewer than 3 IT jobs in Germany | 10 |
| **= new targets** | **1,389** |

## Offices on the map (Köln, 18 Dec)

A third way in, next to the job systems and the industry lists: by **where the offices are**. An office district holds employers of every sector and every job system, including the ones no list names. The search started at I/D Cologne, the new office district in Köln-Mülheim (Am Kabellager, Peter-Huppertz-Straße, the Carlswerk on Schanzenstraße and the Schanzenviertel), and then went on to the whole city.

1. **Who sits there.** Three open sources, merged by `map_leads.py`:
   - `osm_offices.py`: the offices OpenStreetMap names, read from a published extract, never from OpenStreetMap's own servers (27 in the district)
   - `overture_places.py`: the Overture Maps places, with category and website (821 in the district, 128,395 in the Köln box). Phone numbers, e-mail addresses and social-media accounts are never read.
   - `lei_addresses.py`: the legal entities the LEI register has at those streets (106), which also finds firms without a sign on the door (ESL FACEIT Group, Xantaro, GlasfaserPlus)

   In the district, agents also went through the landlords' tenant lists (Carlswerk, Schanzenviertel), the house numbers and press reports, and found 65 more.
2. **Read each careers page the way the collector will.** `check_sites.py` imports attempt-1's collector: feed, page, browser, usual careers addresses, sitemap and site search. `--quick` is a first look without the browser.
3. **Choose.** `select_sites.py` keeps an employer when its job list is real (a job-system feed, job ads as structured data, or titles written like ads), it shows an IT job in the collector's scope or is an IT firm by the map's category, and attempt-1 does not read it already. Job boards, staffing firms and public bodies go to review.
4. **Check before adding.** An agent per batch of about ten rows checks each row against the live site: whose jobs they are (renamed firms, group boards, staffing firms), whether the list is real, and the best address to read. Then the rows get a local read with the collector.

| | I/D Cologne and around it | Rest of Köln (so far) |
|---|---|---|
| Organisations listed | 470 (405 from the map, 65 from tenant lists and house numbers) | 1,600 IT-type and 7,045 office-type places from the map |
| … already in attempt-1 | 33 | 71 (64 by the selection, 7 more found by the agents) |
| … careers pages read | 79 researched by agents, all read with the collector | 1,259 IT-type and 2,448 office-type read so far |
| … rows proposed and checked | 39 | 123 |
| **Added to attempt-1** (source `map-18dec`) | **24** (with Sparkasse KölnBonn) | **82** (4 of them group boards: adesso, NEXUS, Medialine, ISGUS) |
| Held back or left out | 16 (big non-IT employers with no IT job now, whole worldwide boards, lists drawn by script) | 44 |

What it found that the other searches missed: small Köln IT firms and system houses with their own job page and no job system (netzorange, Mahr EDV, DOM I.T., Trevedi), firms with a hosted board under another name (talentsconnect, Perbility, NX3), and larger IT employers whose Köln office is not their head office (q.beyond, Sopra Steria Germany, HRS, NTT DATA Business Solutions). The yield is low per address: most places on a map are shops, practices and one-person businesses, and most office tenants are not IT employers. A district gives about one new IT employer per 20 organisations, and the rest of the city about one per 40 places read.

What the deep look at the district added (19 Dec): tenant lists and press name employers the map does not (Renault Deutschland's HQ, Sparkasse KölnBonn, JTI, BBL — found via Art-Invest letting releases and imprints). I/D Cologne is only about half built: all seven finished buildings are fully let, and the SCALA tower and STELLWERK (about 33,000 m²) are still to come, so new tenants will be announced with their pre-lets. Small Mülheim IT firms (under ~20 staff) usually run no job board at all: hiring is "write to us", so they can only be research-list entries, not collector rows.

The lists are [`research/map_koeln_muelheim.csv`](research/map_koeln_muelheim.csv) (the district) and [`research/map_koeln.csv`](research/map_koeln.csv) (the checked Köln rows). One-person businesses, people's names and contact data are left out.

## Other ways in (Köln, 19 Dec)

The map finds offices, but not every firm has a sign on the door, and a Common Crawl list only finds what is already on a job board. So the Köln search also went in through evidence of other kinds. Each angle sees firms the others miss:

| Angle | What it read | Found |
|---|---|---|
| GitHub organisations | organisations whose profile gives Köln as the location (`search/users`, then their public repos) | 560 orgs, 159 active since mid-2025 |
| EU research funding | CORDIS bulk data (Horizon Europe, H2020): Köln-area companies in software, AI or robotics projects | 139 firms |
| Federal Employment Agency | the public job search API, for **employer names only** (like arbeitnow) | 696 IT ads within 25 km, 278 employers |
| Scientific papers | OpenAlex: companies in Köln and nearby whose staff publish in computer science or engineering | mostly big firms |
| AI maps | appliedAI, KI.NRW's KI.Landkarte, Plattform Lernende Systeme, KölnBusiness's "KI in Köln" | about 90 firms |
| Robotics and spin-offs | DLR Startup Factory, Uni Bonn PhenoRob, RWTH and Fraunhofer spin-off lists | about 40 firms |
| Meetups | who hosts, sponsors and speaks at PyCologne, the Cologne AI & ML meetup, AI Tinkerers, CologneJS | 14 teams |
| Start-ups | accelerator, university and VC portfolios (STARTPLATZ, Gateway, Capnamic), funding news, Hacker News "Who is hiring"; each HQ checked in the imprint | 29 Köln HQs new to attempt-1 |
| Research and international | GESIS, the UN in Bonn, Bonn NGO headquarters, Max Planck institutes | 30+ boards |

Each firm's careers page was then read with `check_sites.py` and chosen with `select_sites.py`, as for the map. **44 were added to attempt-1** (source `koeln-19dec`): all 44 boards read, 1,773 jobs listed, 378 in IT scope. Eight were left out with a reason (boards on Workable or HiBob, which the collector cannot read; empty boards; no IT jobs). Most young Köln firms run no job board at all: hiring is an e-mail or a contact form, so they stay research entries. The list is [`research/koeln_angles.csv`](research/koeln_angles.csv).

Where the 44 came from: Employment Agency names 13, AI maps 7, robotics and spin-off lists 7, the Common Crawl-based board list of the EU job search 7, start-ups 5, GitHub and CORDIS 4, research bodies 1. The Employment Agency names reach established Köln employers that no start-up list has; the start-up, AI-map and meetup angles find the small HQs, most of which have no board yet. GitHub and CORDIS found many real tech firms, but few with a readable job board.

## How to rerun

You need a local checkout of attempt-1 next to this repo, or `ATTEMPT1=/path/to/attempt-1`, with its dependencies installed (`pip install -e ../attempt-1`). The scripts reuse its code, so the checks match what the collector does.

```bash
python discovery/cc_accounts.py CC-MAIN-2026-43 CC-MAIN-2026-39 --out research/cc_accounts.json
python discovery/cc_accounts.py --todo todo.txt
python discovery/name_guesses.py --out todo-names.txt
python discovery/check_boards.py todo.txt research/accounts.csv --workers 12        # resumable
python discovery/check_boards.py todo-names.txt research/accounts.csv --workers 4
python discovery/select_new.py research/accounts.csv --out new_targets.csv
pytest -q
```

Map search (needs `pip install osmium duckdb`; the box is south,west,north,east):

```bash
python discovery/osm_offices.py https://download.bbbike.org/osm/bbbike/Koeln/Koeln.osm.pbf --box 50.9640,7.0070,50.9725,7.0200 --place "Köln-Mülheim" --out offices.csv
python discovery/overture_places.py --box 50.9640,7.0070,50.9725,7.0200 --place "Köln-Mülheim" --out places.csv
python discovery/lei_addresses.py "Schanzenstraße" "Am Kabellager" "Peter-Huppertz-Straße" --city Köln --postcode 5106 --place "Köln-Mülheim" --out lei.csv
python discovery/map_leads.py --osm offices.csv --overture places.csv --lei lei.csv --out leads.csv --candidates candidates.csv
python discovery/check_sites.py candidates.csv checks.csv --quick --workers 12 --jobs jobs.jsonl     # resumable
python discovery/select_sites.py checks.csv --jobs jobs.jsonl --candidates candidates.csv \
    --source map-18dec --label "Map search 18dec" --out new_rows.csv --review review.csv
```


## Not done yet

- **The rest of Köln on the map.** The quick read of the city's office-type places stopped at 2,448 of 7,045 (the 1,600 IT-type places are done); `check_sites.py` continues where it stopped. Other cities' office districts (Düsseldorf Medienhafen, Frankfurt Europaviertel, Munich Werksviertel, Berlin Mediaspree) would work the same way.
- **Most Ashby and Greenhouse boards.** Common Crawl lists about 4,388 Ashby and 7,065 Greenhouse accounts, mostly US companies. Their APIs sit on one host each, so at 2–4 s per request a full pass takes hours. So far only these were checked:
  - the startup-name guesses
  - the Greenhouse boards with German-language pages
  - the first Ashby accounts (348 Ashby and 414 Greenhouse boards checked in all)

  Run `check_boards.py` again to continue. It skips accounts already in `research/accounts.csv`.
- **JOIN** (5,162 accounts in Common Crawl; 14,000+ company pages in JOIN's sitemap). JOIN is the job system of many small German firms and startups. Attempt-1 has no JOIN reader:
  - it reads only the 5 jobs embedded in a company page, without the ad text
  - when those 5 jobs include no IT job, the sitemap fallback picks up JOIN's own "Stellenbeschreibungen" template pages as if they were jobs

  A JOIN reader would page through the embedded Next.js data and open each ad. JOIN's job sitemap is behind a Cloudflare challenge, so it was left alone.
- **Workable** (6,859 accounts) and **SmartRecruiters** (1,297). Attempt-1 has no Workable reader. The SmartRecruiters reader sends 8 keyword searches per company, so a full pass is too slow.
- **Federal Employment Agency (BA) employers.** The job search API lists 4,134 employers with IT ads in Germany. It gives no company websites: the links point to job boards. Guessing their Personio accounts from the names found 1 board in 300 tries, so they were not added. Website discovery per name (as in attempt-1's `discover`) would be the next step.
- **Segments are guesses** unless Wikidata knows the company (`?` marks a guess). JOIN pages state the staff band ("11-50"), and a JOIN reader would give that for free.

## Notes

- **This repo is public; attempt-1 is private.** No attempt-1 code, data or docs are copied here. The scripts import attempt-1 from a local checkout.
- Only company job boards are read. Aggregators are not scraped. arbeitnow and Y Combinator are used for company names only, which is the use attempt-1's handoff (§5.3–5.4) allows. No contact data is stored.
- Place names: [GeoNames](https://www.geonames.org) (CC BY 4.0). Company facts: [Wikidata](https://www.wikidata.org) (CC0). Board lists: [Common Crawl](https://commoncrawl.org) index.
