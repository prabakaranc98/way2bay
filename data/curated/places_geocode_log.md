# places.csv geocode log (2026-12-03)

No coordinate here was typed from memory. A script copied each lat/lon from a saved tool response
(Overpass JSON or Photon JSON), keyed by the OSM element id that `source_id` records.

## Sources used
- **Overpass**, 5 batched queries (`out center meta`, so ways and relations give a center point):
  - A: SF names (bbox 37.70,-122.52,37.83,-122.35). Answered by maps.mail.ru.
  - B: SF `place=*` nodes, plus street-intersection nodes. An intersection node is one node shared
    by two named `highway` ways. Answered by overpass-api.de; maps.mail.ru gave a 504 first.
  - C: names outside SF, in four boxes: Peninsula/South Bay, Berkeley, Fremont and Hillsborough.
    Answered by overpass-api.de after a 504.
  - D: address lookups (`addr:housenumber` + `addr:street`). Answered by maps.mail.ru.
  - E: central landmarks on the UC Berkeley campus. Answered by maps.mail.ru.
- **Photon**, 12 requests, 1.2 s apart. Used only for street addresses taken from an
  organization's own website.
- **Nominatim**, 2 requests. One returned 503. The other returned an interpolated point, which
  was not used (see Hacker Dojo).
- **Official websites** (fetched with curl, plus a scraper for pages that need JavaScript):
  openai.com, databricks.com, scale.com, together.ai, cerebras.ai, arcinstitute.org, meta
  (facebook.com/privacy/policy), nvidia.com, simons.berkeley.edu, hackerdojo.org,
  thesfcommons.com, agihouse.org, anthropic.com, perplexity.ai, groq.com, ssi.inc, pi.website,
  thinkingmachines.ai, deepmind.google, x.ai, biohub.org, hai.stanford.edu, bair.berkeley.edu.

## Conventions
- `verified=yes`: the OSM element's name or address, or the Photon result's house number and
  street, clearly matches the place.
- `verified=no` with coordinates (2 rows): the point is real for the candidate named in
  `verify_note`, but the owner must confirm it is the place meant. These are **The Commons**
  (ambiguous) and **AGI House** (Hillsborough; the site says no SF location exists).
- `verified=no` with blank lat/lon (12 rows): no usable address was found, or an address was found
  but could not be geocoded to a house.
- Streets (`food_street`): the point is the intersection node closest to the midpoint of the
  stretch's two end intersections.
- Neighborhoods: the OSM `place=suburb/quarter` node.
- Parks, preserves and campuses: the element's center. UC Berkeley is the exception and uses
  Memorial Glade, because the campus relation's center falls in the hills.

## Quality check
- 71 rows: 57 verified, 14 unverified. 59 rows have coordinates.
- Every verified row is inside lat 36.9–38.6, lon −123.2 to −121.2.
- One pair is under 20 m apart: `dog-eared-books` and `valencia-street`, 17.2 m. This is expected,
  because the shop is at Valencia & 20th, the street's midpoint.

## Doubtful OSM results (coordinates kept, flagged)
- OpenAI, 1455 3rd St: OSM names the building "Uber Headquarters Building 1". The old OSM "OpenAI"
  node at 575 Florida St (last edited 2024) was not used.
- Scale AI, 650 Townsend St: OSM names the building "Zynga" (last edited 2018).
- Together AI, 251 Rhode Island St: the point is a tenant node ("Eyes on You") at that address.
- Databricks: the OSM office node at 160 Spear St (last edited 2025-12) disagrees with the company
  site, which gives 1 Sansome St. The site's address was used.
- Hacker Dojo: the OSM node is still at the old 855 Maude Ave. The site says it moved to
  3200 Patrick Henry Dr, Santa Clara. That address is not geocoded.
- BAIR: the point is the Berkeley Way West building, as the owner named it. BAIR's own pages
  give no address.
