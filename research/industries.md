# Industries to search

The order follows the owner's rule (17 Dec): sectors that hire global, English-speaking talent come first (games first); sectors that need the local language (manufacturing, public sector) come last. Each industry is searched in Germany first, then the UK and the Netherlands. The companies go to `research/<industry>_de.csv`, their checked job boards to `research/accounts.csv`, and those with a careers page to attempt-1's new-employer list.

Status: `done`, `partly` (with what is left), `next` or blank.

| # | Industry | Why it is here | Status | Found | Careers page | IT jobs (in scope) | Added to attempt-1 | Notes |
|---|---|---|---|---|---|---|---|---|
| 0 | Quantum technology | deep tech, research teams work in English | done (16–17 Dec) | 59 DE + 30 other | 43 DE + 17 other added | 148 shown (52 DE, 126 Highlight) | 60 rows (attempt-1 8ff0c69) | `quantum_de.csv`; 6 more on Workable (no reader yet: Workable answered 429) |
| 1 | Games (studios, publishers, game tech) | studios hire worldwide; English is the working language | done (17 Dec) | 408 DE + 92 UK/NL | 126 DE + 42 UK/NL added | 185 shown (42 DE, 139 Highlight) | 168 rows (attempt-1 43a5378) | `games_de.csv`; 198 have no careers page, 97 sites down or refusing automated visitors; held back: Electronic Arts, Gaijin (no job locations), Miniclip (each job on two hosts); 7 on Workable |
| 2 | AI and machine learning companies | global hiring, English teams | done (17 Dec) | 171 DE + 86 UK/NL (83 already targets) | 66 DE + 52 UK/NL added | 219 shown (67 DE, 194 Highlight) | 118 rows (attempt-1 4748fec) | `ai_de.csv`; held back: SAP (in no list yet, but jobs.sap.com gives only 5 jobs: needs a reader check), Black Forest Labs; 3 on Workable |
| 3 | Developer tools, cloud and SaaS for developers | product teams in English | done (17 Dec) | 194 DE + 72 UK/NL (91 already targets) | 55 DE + 33 UK/NL added | 653 shown (74 DE, 558 Highlight) | 88 rows (attempt-1, 17 Dec) | `devtools_de.csv`; 23 own pages left out because docs and product links read as jobs; several Personio feeds are closed by robots.txt |
| 4 | Fintech, crypto and blockchain | Berlin startups hire internationally | done (17 Dec) | 126 DE + 121 UK/NL (64 already targets) | 45 DE + 49 UK/NL added | 271 shown (55 DE, 199 Highlight) | 94 rows (attempt-1, 17 Dec) | `fintech_de.csv`; held back: Kontist (Shine's board), Klarna (no job locations); 21 pages left out because docs and blog links read as jobs |
| 5 | Space and new space | international engineering teams | done (17 Dec) | 55 DE + 37 UK/NL (18 already targets) | 23 DE + 14 UK/NL added | 184 shown (17 DE, 110 Highlight) | 37 rows (attempt-1, 17 Dec) | `space_de.csv`; held back: OHB (Cornerstone, no reader), AAC Clyde Space; ArianeGroup on Workday to check in the next run |
| 6 | Robotics, drones and autonomous systems | international engineering teams | done (17 Dec) | 104 DE + 46 UK/NL (49 already targets) | 25 DE + 21 UK/NL added | 335 shown (43 DE, 240 Highlight) | 46 rows (attempt-1, 17 Dec) | `robotics_de.csv`; left out: 17 sites whose jobs load by script (Dyson, Vector, Elektrobit, Vanderlande …); held back: HELLA (Cornerstone), HERE (iCIMS), Saab Seaeye (group board) |
| 7 | Biotech and bioinformatics | research teams in English | done (17 Dec) | 155 DE + 125 UK/NL (25 already targets) | 72 DE + 67 UK/NL added | 423 shown (50 DE, 298 Highlight) | 139 rows (attempt-1, 17 Dec) | `biotech_de.csv`; two collector fixes (job-board links and search boxes; `.ac.uk` domains); left out: 17 sites whose jobs load by script, 4 Max Planck institutes; held back: Leica Microsystems, Analytik Jena, Fraunhofer institutes (covered) |
| 8 | Climate tech and energy software | startups hire internationally | done (17 Dec) | 96 DE + 69 UK/NL (29 already targets) | 45 DE + 40 UK/NL added | 125 shown (47 DE, 67 Highlight) | 85 rows (attempt-1, 17 Dec) | `climate_de.csv`; few IT jobs this month; left out: 7 sites whose jobs load by script (Schleupen, Varta, Pionix …) |
| 9 | E-commerce, marketplaces and travel tech | international product teams | done (18 Dec) | 162 DE + 121 UK/NL/other (57 already targets) | 61 DE + 70 UK/NL/other added | 395 shown (101 DE, 287 Highlight) | 131 rows (attempt-1, 18 Dec) | `ecommerce_de.csv`; left out: 12 sites whose jobs load by script (OTTO, bonprix, Tchibo …); held back: dm (store jobs), Emporix |
| 10 | Music, streaming and creative tech | international teams | | | | | | |
| 11 | Cybersecurity | mixed; startups often in English | | | | | | |
| 12 | Semiconductors and photonics | research and design teams often in English | | | | | | |
| 13 | Healthtech and medtech software | mixed; patient-facing roles need German | | | | | | |
| 14 | Research institutes (IT and scientific computing) | research IT often in English | | | | | | |
| 15 | Consulting, banking and insurance IT | mostly German with clients | | | | | | |
| 16 | Manufacturing, automotive suppliers, logistics | local language on the shop floor | | | | | | |
| 17 | Public sector and utilities | German required | | | | | | |
