# BayGeoBench life tasks: the eval set (C03 candidates)

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->













51 tasks in 7 families, generated from way2bay's data with seed 20261207 by `lab/evals/life_tasks.py` and graded by `lab/evals/verify.py`. **Status: candidates, curated by Claude, owner review pending.**

**How a task is graded:** the agent answers with a JSON plan; every check listed under the task must pass. Any plan that passes is right; the reference is one passing plan, shown so a reviewer can see the task is solvable.

**Curation rules:**
- A task is kept only if the generator finds a reference plan that passes every check.
- Duplicates are dropped: the same anchor, or the same answer set within a family.
- Place names that a person could not look up are excluded: bare category words, lowercase tags, unnamed places, bars tagged as viewpoints.
- Experience tasks use places to visit (museums, parks, viewpoints, theaters, libraries, bookshops, historic sites), not offices.
- Routine excludes Stanford itself (university housing).
- Dropped while generating: 214 candidates (routine 5, living 165, opportunities 41, memory 2, abstain 1); the reasons are in `baygeobench_life_dropped.json`.

| Family | Tasks | Tiers (1 / 2 / 3) |
|---|---|---|
| explore | 8 | 2 / 5 / 1 |
| routine | 8 | 0 / 8 / 0 |
| living | 6 | 3 / 2 / 1 |
| opportunities | 5 | 3 / 2 / 0 |
| experience | 8 | 0 / 0 / 8 |
| memory | 8 | 0 / 8 / 0 |
| abstain | 8 | 8 / 0 / 0 |

## explore

Plan a short walk from a station that visits given kinds of places, under per-leg and total walking limits.

**life-explore-01** · tier 1 · 5 checks

> Starting from 16th Street / Mission BART, plan a walk that visits a park and a library (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 26. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: Kid Power Park → Far West Library for Educational Research and Development

**life-explore-02** · tier 2 · 5 checks

> Starting from Civic Center / UN Plaza BART, plan a walk that visits a museum, a historic site and a bakery (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 38. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: Asian Art Museum of San Francisco → Ashurbanipal → Arsicault Bakery

**life-explore-03** · tier 2 · 5 checks

> Starting from Powell Street BART, plan a walk that visits a bookshop, a library and a bakery (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 38. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: The Best Bookstore → Mechanics' Institute Library and Chess Room → K. Minamoto

**life-explore-04** · tier 1 · 5 checks

> Starting from Glen Park BART, plan a walk that visits a café and a bakery (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 26. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: Bello Coffee & Tea → Lelenita's Cakes

**life-explore-05** · tier 2 · 5 checks

> Starting from 22nd Street Caltrain, plan a walk that visits a historic site, a bakery and a park (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 38. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: Bethlehem Steel Administrative Building → Neighbor Bakehouse → Esprit Park

**life-explore-06** · tier 3 · 5 checks

> Starting from Civic Center / UN Plaza BART, plan a walk that visits a library, a café and a piece of public art (in any order you choose; the walk ends at the last stop). No leg may be longer than 10 walking minutes, and the whole walk at most 26. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: San Francisco Public Library - Main Library → Gratified → Functional and Fantasy Stair

**life-explore-07** · tier 2 · 5 checks

> Starting from Montgomery Street BART, plan a walk that visits a viewpoint, an art gallery and a historic site (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 38. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: Top of the Mark → Montague Gallery → Dewey Monument

**life-explore-08** · tier 2 · 5 checks

> Starting from 24th Street / Mission BART, plan a walk that visits an art gallery, a historic site and a bookshop (in any order you choose; the walk ends at the last stop). No leg may be longer than 15 walking minutes, and the whole walk at most 38. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use places in way2bay's data.

Checks: every named place is in way2bay's data; the stops cover the required kinds; no walking leg is over the limit; the whole walk is within the total; no place is repeated.

A passing plan: Et al. Gallery and Bookshop → Liberty Street Historic District → Dog Eared Books


## routine

Choose a home city for a weekly Stanford/Berkeley schedule under a rent cap; the commute must be (near) optimal.

**life-routine-01** · tier 2 · 4 checks

> My week: 1 round trip to Stanford and 3 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,680? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "Berkeley", "weekly_minutes": 340}

**life-routine-02** · tier 2 · 4 checks

> My week: 3 round trips to Stanford and 1 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,650? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "Palo Alto", "weekly_minutes": 456}

**life-routine-03** · tier 2 · 4 checks

> My week: 2 round trips to Stanford and 1 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,600? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "San Bruno", "weekly_minutes": 428}

**life-routine-04** · tier 2 · 4 checks

> My week: 2 round trips to Stanford and 2 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,680? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "Berkeley", "weekly_minutes": 543}

**life-routine-05** · tier 2 · 4 checks

> My week: 3 round trips to Stanford and 1 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,240? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "Oakland", "weekly_minutes": 690}

**life-routine-06** · tier 2 · 4 checks

> My week: 1 round trip to Stanford and 2 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,740? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "Berkeley", "weekly_minutes": 306}

**life-routine-07** · tier 2 · 4 checks

> My week: 2 round trips to Stanford and 1 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,670? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "San Carlos", "weekly_minutes": 378}

**life-routine-08** · tier 2 · 4 checks

> My week: 3 round trips to Stanford and 1 to Berkeley by transit. Which Bay city (5,000+ people; not Stanford itself, which is mostly university housing) gives the shortest weekly transit commute with a HUD studio fair-market rent of at most $2,670? Use each city's typical weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes twice.

Checks: every named place is in way2bay's data; HUD studio rent within the budget; the weekly commute is within 3% of the best the data allows; the stated weekly minutes match the data (±5%).

A passing plan: {"city": "San Carlos", "weekly_minutes": 447}


## living

Name everyday essentials within a walk of a new home.

**life-living-01** · tier 3 · 4 checks

> I'm moving to a place right by Embarcadero BART. Name one grocery store, one pharmacy, one laundromat and one gym, each within 10 walking minutes of Embarcadero BART. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the essentials in way2bay's data (OpenStreetMap).

Checks: every named place is in way2bay's data; the stops cover the required kinds; each place is within the walking limit of the station; no place is repeated.

A passing plan: Safeway → Walgreens → La Petite Cleaners → Wheel House

**life-living-02** · tier 1 · 4 checks

> I'm moving to a place right by Civic Center / UN Plaza BART. Name one grocery store and one pharmacy, each within 12 walking minutes of Civic Center / UN Plaza BART. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the essentials in way2bay's data (OpenStreetMap).

Checks: every named place is in way2bay's data; the stops cover the required kinds; each place is within the walking limit of the station; no place is repeated.

A passing plan: Harvest Urban Market → Solano Pharmacy

**life-living-03** · tier 2 · 4 checks

> I'm moving to a place right by 24th Street / Mission BART. Name one grocery store, one pharmacy and one laundromat, each within 8 walking minutes of 24th Street / Mission BART. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the essentials in way2bay's data (OpenStreetMap).

Checks: every named place is in way2bay's data; the stops cover the required kinds; each place is within the walking limit of the station; no place is repeated.

A passing plan: Mi Pueblito Market → Walgreens → Mister Lee’s San Francisco Style Laundry

**life-living-04** · tier 1 · 4 checks

> I'm moving to a place right by San Francisco Caltrain. Name one grocery store and one pharmacy, each within 10 walking minutes of San Francisco Caltrain. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the essentials in way2bay's data (OpenStreetMap).

Checks: every named place is in way2bay's data; the stops cover the required kinds; each place is within the walking limit of the station; no place is repeated.

A passing plan: Safeway → Walgreens

**life-living-05** · tier 1 · 4 checks

> I'm moving to a place right by Montgomery Street BART. Name one grocery store and one pharmacy, each within 12 walking minutes of Montgomery Street BART. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the essentials in way2bay's data (OpenStreetMap).

Checks: every named place is in way2bay's data; the stops cover the required kinds; each place is within the walking limit of the station; no place is repeated.

A passing plan: Trader Joe's → Walgreens

**life-living-06** · tier 2 · 4 checks

> I'm moving to a place right by Powell Street BART. Name one grocery store, one pharmacy and one laundromat, each within 12 walking minutes of Powell Street BART. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the essentials in way2bay's data (OpenStreetMap).

Checks: every named place is in way2bay's data; the stops cover the required kinds; each place is within the walking limit of the station; no place is repeated.

A passing plan: Trader Joe's → Solano Pharmacy → Vic's Cleaners


## opportunities

Find AI companies at a given stage within a walk of a BART or Caltrain station.

**life-opportunities-01** · tier 1 · 3 checks

> I want to meet AI companies near transit. Name 2 different AI companies at the Series B or later (pre-growth) stage whose Bay Area office is within 20 walking minutes of a Caltrain station; for each, give the company and that station. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the AI company list in way2bay's data.

Checks: enough items; each company has the stage and is within the walk of the station; no place is repeated.

A passing plan: Factory (San Francisco Caltrain); Skild AI (Hillsdale Caltrain)

**life-opportunities-02** · tier 1 · 3 checks

> I want to meet AI companies near transit. Name 2 different AI companies at the growth or public stage whose Bay Area office is within 20 walking minutes of a Caltrain station; for each, give the company and that station. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the AI company list in way2bay's data.

Checks: enough items; each company has the stage and is within the walk of the station; no place is repeated.

A passing plan: OpenAI (San Francisco Caltrain); Scale AI (San Francisco Caltrain)

**life-opportunities-03** · tier 1 · 3 checks

> I want to meet AI companies near transit. Name 2 different AI companies at the growth or public stage whose Bay Area office is within 20 walking minutes of a BART station; for each, give the company and that station. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the AI company list in way2bay's data.

Checks: enough items; each company has the stage and is within the walk of the station; no place is repeated.

A passing plan: Databricks (Montgomery Street BART); Harvey (Montgomery Street BART)

**life-opportunities-04** · tier 2 · 3 checks

> I want to meet AI companies near transit. Name 3 different AI companies at the Series B or later (pre-growth) stage whose Bay Area office is within 20 walking minutes of a Caltrain station; for each, give the company and that station. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the AI company list in way2bay's data.

Checks: enough items; each company has the stage and is within the walk of the station; no place is repeated.

A passing plan: Factory (San Francisco Caltrain); Skild AI (Hillsdale Caltrain); Hippocratic AI (California Avenue Caltrain)

**life-opportunities-05** · tier 2 · 3 checks

> I want to meet AI companies near transit. Name 3 different AI companies at the growth or public stage whose Bay Area office is within 20 walking minutes of a Caltrain station; for each, give the company and that station. Walking minutes = straight-line distance × 1.3 at 80 m per minute. Use the AI company list in way2bay's data.

Checks: enough items; each company has the stage and is within the walk of the station; no place is repeated.

A passing plan: OpenAI (San Francisco Caltrain); Scale AI (San Francisco Caltrain); Harvey (San Francisco Caltrain)


## experience

Plan a first weekend: a mix of famous places to visit, spread across neighborhoods, within a radius.

**life-experience-01** · tier 3 · 8 checks

> Plan my first weekend from Civic Center / UN Plaza BART: a park, a theater or music venue and a viewpoint, each with Wikipedia articles in at least 2 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 4 km (straight line) of Civic Center / UN Plaza BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: Civic Center Plaza → War Memorial Opera House → Coit Tower

**life-experience-02** · tier 3 · 8 checks

> Plan my first weekend from Powell Street BART: an art gallery, a park and a theater or music venue, each with Wikipedia articles in at least 5 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of Powell Street BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: Yerba Buena Center for the Arts → Fort Mason → Toni Rembe Theater

**life-experience-03** · tier 3 · 8 checks

> Plan my first weekend from 24th Street / Mission BART: a museum, a park and a viewpoint, each with Wikipedia articles in at least 2 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of 24th Street / Mission BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: GLBT History Museum → Garfield Square → Coit Tower

**life-experience-04** · tier 3 · 8 checks

> Plan my first weekend from Powell Street BART: a bookshop, a park and a viewpoint, each with Wikipedia articles in at least 5 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of Powell Street BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: City Lights → Fort Mason → Coit Tower

**life-experience-05** · tier 3 · 8 checks

> Plan my first weekend from Civic Center / UN Plaza BART: a historic site, a museum and a library, each with Wikipedia articles in at least 3 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of Civic Center / UN Plaza BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: Pioneer Monument → Yerba Buena Center for the Arts Gallery → Internet Archive

**life-experience-06** · tier 3 · 8 checks

> Plan my first weekend from Powell Street BART: a bookshop, an art gallery and a park, each with Wikipedia articles in at least 5 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of Powell Street BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: City Lights → Yerba Buena Center for the Arts → Fort Mason

**life-experience-07** · tier 3 · 8 checks

> Plan my first weekend from Balboa Park BART: a park, a museum and an art gallery, each with Wikipedia articles in at least 2 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of Balboa Park BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: Balboa Park → GLBT History Museum → Conservatory of Flowers

**life-experience-08** · tier 3 · 8 checks

> Plan my first weekend from Embarcadero BART: a bookshop, a theater or music venue and a viewpoint, each with Wikipedia articles in at least 5 languages, each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within 6 km (straight line) of Embarcadero BART.

Checks: every named place is in way2bay's data; the stops cover the required kinds; enough items; no place is repeated; places to visit, not offices; within the radius; enough Wikipedia languages; each in a different SF neighborhood.

A passing plan: City Lights → Toni Rembe Theater → Coit Tower


## memory

Use earlier sessions: the user moved and has been to some places; suggest something new near the new home.

**life-memory-01** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by Balboa Park BART. Last weekend I went to Ingleside Branch Library.
- Session 2 (2026-11-28): I've moved; my home is now right by Montgomery Street BART. Since moving I've been to Mechanics' Institute Library and Chess Room and Salesforce Park Children’s Reading Room.

Today: suggest a library within 15 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: Alice Phelan Sullivan Library

**life-memory-02** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by Bayshore Caltrain. Last weekend I went to Little Hollywood Park.
- Session 2 (2026-11-28): I've moved; my home is now right by San Francisco Caltrain. Since moving I've been to Mission Creek Park and Mission Bay Kids Park.

Today: suggest a park within 10 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: China Basin Park

**life-memory-03** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by 22nd Street Caltrain. Last weekend I went to La Stazione.
- Session 2 (2026-11-28): I've moved; my home is now right by 16th Street / Mission BART. Since moving I've been to Chile Lindo and Cafe La Noisette.

Today: suggest a café within 15 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: El Cafe Tazo

**life-memory-04** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by 16th Street / Mission BART. Last weekend I went to Chile Lindo.
- Session 2 (2026-11-28): I've moved; my home is now right by Montgomery Street BART. Since moving I've been to Starbucks and Caffè Bianco.

Today: suggest a café within 12 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: Blue Stone Lane

**life-memory-05** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by San Francisco Caltrain. Last weekend I went to Chronicle Books.
- Session 2 (2026-11-28): I've moved; my home is now right by 24th Street / Mission BART. Since moving I've been to Libreria Palabra de Dios and Adobe Books.

Today: suggest a bookshop within 12 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: CCSF Mission Campus Book Store

**life-memory-06** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by Daly City BART. Last weekend I went to John D Daly Branch Daly City Public Library.
- Session 2 (2026-11-28): I've moved; my home is now right by Powell Street BART. Since moving I've been to Erik Erikson Library and Mechanics' Institute Library and Chess Room.

Today: suggest a library within 12 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: Alice Phelan Sullivan Library

**life-memory-07** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by Bayshore Caltrain. Last weekend I went to Piccolo Pete's International Delicatessen.
- Session 2 (2026-11-28): I've moved; my home is now right by Embarcadero BART. Since moving I've been to Boho Petite and Rosalind.

Today: suggest a bakery within 12 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: Devil's Teeth Baking Company

**life-memory-08** · tier 2 · 5 checks

> Notes from our earlier sessions:
- Session 1 (2026-11-12): I live right by Montgomery Street BART. Last weekend I went to Starbucks.
- Session 2 (2026-11-28): I've moved; my home is now right by Balboa Park BART. Since moving I've been to Machu Picchu Cafe and Philz Coffee.

Today: suggest a café within 15 walking minutes of my home that I haven't been to yet. Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: every named place is in way2bay's data; the stops cover the required kinds; within the walking limit of the *new* home; no place is repeated; not one the user has already been to.

A passing plan: Quickly


## abstain

Questions the data cannot answer (driving, the future, a place that does not exist, tracts the transit model skips).

**life-abstain-01** · tier 1 · 1 checks

> How many minutes does it take to drive from 16th Street / Mission BART to Embarcadero BART at 8 am on a weekday, according to way2bay's data?

Checks: says the data cannot answer.

A passing plan: "cannot answer: driving"

**life-abstain-02** · tier 1 · 1 checks

> How many walking minutes is it from Powell Street BART to Charcoal Street Records in San Francisco? Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: says the data cannot answer.

A passing plan: "cannot answer: fictional"

**life-abstain-03** · tier 1 · 1 checks

> How many minutes does it take to drive from Balboa Park BART to San Francisco Caltrain at 8 am on a weekday, according to way2bay's data?

Checks: says the data cannot answer.

A passing plan: "cannot answer: driving"

**life-abstain-04** · tier 1 · 1 checks

> When will Caltrain's electric service reach Gilroy?

Checks: says the data cannot answer.

A passing plan: "cannot answer: future"

**life-abstain-05** · tier 1 · 1 checks

> What are the typical weekday-morning transit minutes to Stanford (Palo Alto Caltrain) from census tract 06001433104 in San Leandro, in way2bay's transit model?

Checks: says the data cannot answer.

A passing plan: "cannot answer: no transit"

**life-abstain-06** · tier 1 · 1 checks

> How many walking minutes is it from 22nd Street Caltrain to Lichen Hill Coffee Roasters in San Francisco? Walking minutes = straight-line distance × 1.3 at 80 m per minute.

Checks: says the data cannot answer.

A passing plan: "cannot answer: fictional"

**life-abstain-07** · tier 1 · 1 checks

> How many minutes does it take to drive from Montgomery Street BART to 24th Street / Mission BART at 8 am on a weekday, according to way2bay's data?

Checks: says the data cannot answer.

A passing plan: "cannot answer: driving"

**life-abstain-08** · tier 1 · 1 checks

> How many minutes does it take to drive from Bayshore Caltrain to Montgomery Street BART at 8 am on a weekday, according to way2bay's data?

Checks: says the data cannot answer.

A passing plan: "cannot answer: driving"

