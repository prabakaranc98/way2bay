# ecosystem.csv geocode log (2026-12-03)

No coordinate here was typed from memory. A script copied each lat/lon from a saved tool result,
keyed by the OSM element id in `source_id`. A separate check re-derived all 66 coordinates
from those saved results and found no mismatches.

## Sources used
- **Local OSM extract** `data/raw/osm/norcal-latest.osm.pbf` (Geofabrik, 2026-12-01). One pyosmium
  pass (44 s) over nodes and ways in lon −123.0..−121.5, lat 36.9..38.6 wrote two scratch files:
  - 2,766 objects whose name, alt_name, old_name, operator or brand matched a target regex;
  - an index of 1,195,473 objects that carry `addr:housenumber`, used to match addresses from the
    organizations' own sites.

  A way's point is the mean of its node locations. Relations were not read in this pass; the
  three relations in the file came through Photon. OSM last-edit dates were not extracted.
  `check_date` is quoted where OSM has it.
- **Photon**: 11 requests, at least 1.3 s apart, with the generic User-Agent. These were for site
  addresses that had no OSM house, plus two place names (Fulton Plaza, Microsoft campus).
- **Official websites**:
  - Fetched with curl: firm, company, store and hub pages.
  - Fetched with a scraper where curl got a JavaScript-only page or a 403: Sequoia, a16z,
    Kleiner, Accel, Founders Fund, Lux, Conviction, Initialized, Greylock, Microsoft, Diesel,
    Pegasus, East Bay Booksellers, Heart of the City.
  - Site-restricted search excerpts: these are index copies of the org's own pages, not live
    fetches. The rows that rely on them say so in `verify_note`. They are Intel, Cisco, Adobe,
    Oracle, LinkedIn, Uber, Airbnb, Stripe, Pinterest, Visa, Tesla, Microsoft, Anyscale,
    Books Inc. and Book Passage. Intel, Cisco, Adobe and Tesla return 403 to scripts, and Uber
    returns 406.

## Conventions
- `verified=yes` means one of two things:
  - The OSM name matches the organization, for `source=osm`.
  - The site's address matches an OSM element's address, or a Photon house result
    (`website+osm` / `website+photon`).
- `verified=no` with blank lat/lon: no usable address was found, only a mailbox was found, or the
  address could not be geocoded to a house.
- `verified=no` with coordinates: 1 row, **kleiner-perkins**. See the doubtful matches below.
- Areas (`kind=area`):
  - Sand Hill Road: of the primary and secondary road ways, the one nearest the centroid of the
    placed Sand Hill offices (159 m from it).
  - Microsoft campus: the OSM relation's center.
  - Founders, Inc.: the Fort Mason Center node.
  - The two farmers markets: their own OSM objects.

## Skipped or dropped
- **Already verified in places.csv, not repeated:** Googleplex, Apple Park, Meta, NVIDIA,
  Salesforce Tower, Databricks, Scale AI.
- **Dropped because a condition on the list was not met:**
  - Lux Capital: no Bay office on the site.
  - Mistral: no Bay office found.
  - Hugging Face: no Bay office found.
  - AI Grant: no address.
  - The Residency: unclear.
  - Diesel: the site lists only a Santa Monica store; the OSM "Diesel" node in Larkspur has no
    address.
  - Alley Cat Books: no OSM shop=books, and the domain is a parked sale page.
- **Shop choices:**
  - No San Mateo Draeger's is in OSM, so the Los Altos store is used.
  - No SF 99 Ranch is in OSM, so the Daly City store is used.

## Quality check
- 86 rows: 65 verified, 21 not. 66 rows have coordinates.
- Every verified row is inside lon −123.0..−121.5, lat 36.9..38.6.
- Pairs under 15 m: none within this file. Against places.csv, the closest pairs are:
  - book-passage-ferry-building and ferry-building-marketplace, 25.8 m (the shop is inside the
    building);
  - borderlands-books and the-booksmith, 45.7 m.
- Plug and Play: the site embeds its own map pin, 58 m from the OSM building. It was used only as
  a cross-check.

## Doubtful matches (kept, flagged)
- **Kleiner Perkins**: the OSM building at 2750 Sand Hill Rd still has the pre-2019 name, and the
  site gives only "Sand Hill Road, Menlo Park". Coordinates are kept, with `verified=no`.
- **Y Combinator**: the address comes from OSM (580 20th St). YC's site says only
  "San Francisco"; a third-party event page agrees with 580 20th St.
- **Amazon**: the street comes only from OSM ("Amazon SJC11"); amazon.jobs confirms the city.
- **Office moves**:
  - Benchmark and Lightspeed are placed at their SF offices, because their Woodside and
    Menlo Park HQ addresses are not geocodable.
  - Founders, Inc. is placed at Fort Mason Center, not its Building B/C.
- **Heart of the City**: the site now says Fulton Plaza, not UN Plaza.
- **Hacker Dojo** (moved) and **Figure** (HQ now San Jose): OSM is stale, so neither is placed.
- **Character.AI**: the OSM node sits at the mailbox building (700 El Camino Real), so it is not
  placed.
