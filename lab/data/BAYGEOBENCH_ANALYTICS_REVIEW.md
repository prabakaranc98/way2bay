# BayGeoBench-analytics analytics-0.1-candidates: review

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->

Written by the evaluator agent (openrouter:deepseek/deepseek-v4.1-flash-1017) and curated by `lab/agents/evaluator/curate.py`.
Every gold is the output of the task's query. Status: **candidates**, not frozen; the owner reviews before freeze.

## aggregation · kept 0 of 0 · $0.0003


## comparison · kept 0 of 0 · $0.0005


## correlation · kept 0 of 0 · $0.0006


## constrained_ranking · kept 0 of 5 · $0.0063

- ✗ Which Seattle Public Library branch (by name) lies within 1.5 miles of Green Lake Park, has the highest number of visitors per year, and ranks highest by number of 'holds per item' among those with a 'Weekly Storytimes' events count of at least 6?  
  → query error: error: Catalog Error: Table with name library_stats does not exist!
Did you mean "sqlite_master"?

LINE 1: SELECT branch_name, visitors, holds_per_item FROM lib  
  `SELECT branch_name, visitors, holds_per_item FROM library_stats WHERE annual_events >= 6 AND branch_name IN (SELECT branch_name FROM library_locations WHERE ST_Distance(ST_GeomFromText(ST_AsText(location)), ST_GeomFromText('POINT(-122.3275 47.6798)')) / 1609.34 < 1.5) ORDER BY holds_per_item DESC, v`
- ✗ Which Seattle Public Library branch (by name) has the lowest percentage of its collection in the 'EU-accessible' category while maintaining at least 10,000 annual visits, a visitor rating of 4.0 or higher, and a Storytimes count of no more than 2 per week?  
  → query error: error: Catalog Error: Table with name library_stats does not exist!
Did you mean "sqlite_master"?

LINE 1: SELECT branch_name FROM library_stats WHERE visits_pe  
  `SELECT branch_name FROM library_stats WHERE visits_per_year >= 10000 AND rating >= 4.0 AND storytimes_per_week <= 2 ORDER BY pct_eu_accessible ASC LIMIT 1`
- ✗ Which city (by name) has the highest percentage of its residents using public transit for work-from-home ('WFH' transit mode) and also has a pedestrian walk score above 75 and a population density of at least 5000 residents per square mile?  
  → query error: error: Catalog Error: Table with name city_transit_stats does not exist!
Did you mean "tracts"?

LINE 1: SELECT city FROM city_transit_stats WHERE wfh_transit_p  
  `SELECT city FROM city_transit_stats WHERE wfh_transit_pct = (SELECT MAX(wfh_transit_pct) FROM city_transit_stats WHERE walk_score > 75 AND pop_density_per_sq_mile >= 5000) AND walk_score > 75 AND pop_density_per_sq_mile >= 5000`
- ✗ Among census tracts in Seattle that have at least 2,000 residents and a median household income below $60,000, which tract (by geoid) has the highest share of workers commuting by bicycle?  
  → query error: error: Catalog Error: Table with name tract_data does not exist!
Did you mean "tracts"?

LINE 1: SELECT geoid FROM tract_data WHERE population >= 2000 AND media  
  `SELECT geoid FROM tract_data WHERE population >= 2000 AND median_income < 60000 ORDER BY bike_commute_share DESC LIMIT 1`
- ✗ Which Seattle park (by name) within 2 miles of downtown Seattle has the largest acreage among those that have a play area and a restroom on site, with the tie broken by proximity to downtown (closest first)?  
  → query error: error: Parser Error: syntax error at or near ")"

LINE 1: ...(location)), ST_GeomFromText('POINT(-122.3321 47.6062)'))) ASC LIMIT 1
                              
  `SELECT park_name, acres FROM park_features WHERE has_play_area = 'Yes' AND has_restroom = 'Yes' AND ST_Distance(ST_GeomFromText(ST_AsText(location)), ST_GeomFromText('POINT(-122.3321 47.6062)')) / 1609.34 <= 2 ORDER BY acres DESC, ST_Distance(ST_GeomFromText(ST_AsText(location)), ST_GeomFromText('PO`

## spatial_join · kept 0 of 0 · $0.0001


## change · kept 0 of 0 · $0.0012


# BayGeoBench-analytics analytics-0.1-candidates: review

Written by the evaluator agent (openrouter:deepseek/deepseek-v4.1-flash-1017) and curated by `lab/agents/evaluator/curate.py`.
Every gold is the output of the task's query. Status: **candidates**, not frozen; the owner reviews before freeze.

## comparison · kept 4 of 4 · $0.0066

- **an-comparison-01** I'm starting a research job at Stanford next month and my partner and I are trying to pick a city to rent in. Among Bay Area cities that actually have a weekday-morning transit connection to the Stanford campus, which group has the higher median rent: the cities where that trip takes an hour or less, or the cities where it takes more than an hour? Assume each city's published median gross rent for all renters, the typical weekday-morning transit time to Stanford including waiting (cities with no connection at all are excluded from the comparison), and a 60-minute cutoff.  
  → gold `Cities within an hour of Stanford`  
  `WITH g AS (
  SELECT city, rent_median,
    CASE WHEN min_stanford <= 60 THEN 'Cities within an hour of Stanford' ELSE 'Cities more than an hour from Stanford' END AS grp
  FROM cities WHERE min_stanford IS NOT NULL AND rent_median IS NOT NULL)
SELECT grp, median(rent_median) AS med_rent, count(*) A`
- **an-comparison-02** I run seismic retrofit outreach for the city and I keep hearing that our oldest wooden buildings are concentrated on the filled, liquefaction-prone ground near the bay shore. Among San Francisco Analysis Neighborhoods, which group has the higher median share of its housing built before 1940: the neighborhoods where at least 30% of the land is mapped as high or very-high liquefaction susceptibility, or the neighborhoods below that threshold? Assume the neighborhood-level pre-1940 housing share and mapped high/very-high liquefaction land share, and a 30% liquefaction cutoff.  
  → gold `Neighborhoods with less than 30% high-liquefaction land`  
  `WITH g AS (
  SELECT neighborhood, pct_pre1940,
    CASE WHEN pct_liq_high >= 0.3 THEN 'Neighborhoods with at least 30% of land mapped high-liquefaction' ELSE 'Neighborhoods with less than 30% high-liquefaction land' END AS grp
  FROM neighborhoods WHERE pct_pre1940 IS NOT NULL)
SELECT grp, median(p`
- **an-comparison-03** I'm an economic-development analyst arguing that the Bay's tech employment is pinned to the rail network. Using tract centroids, which group of census tracts has the higher median tech jobs per square kilometre: tracts whose centroid sits within 800 m straight-line of a BART station, or tracts farther than that? Assume BART stations only (no Caltrain), the tract centroid as the tract's location, straight-line distance in metres, and LODES 2023 tech job counts per km².  
  → gold `Tracts within 800 m of a BART station`  
  `WITH b AS (SELECT lon, lat FROM stations WHERE system = 'bart'),
d AS (SELECT t.id, t.tech_per_km2, (SELECT min(dist_m(t.lon, t.lat, b.lon, b.lat)) FROM b) AS m FROM tracts t)
SELECT CASE WHEN m <= 800 THEN 'Tracts within 800 m of a BART station' ELSE 'Tracts more than 800 m from a BART station' END`
- **an-comparison-04** I'm a VC analyst screening Bay Area AI startups and wondering whether being headquartered in a city where Waymo actually drives passengers says anything about how much a company has raised. Among Bay Area AI companies that report a total funding figure, which group has the higher median disclosed funding: those based in a city on Waymo's Bay Area service map, or those based anywhere else? Assume Waymo's 20-city Bay Area service map as the grouping and total disclosed funding in USD as the funding measure.  
  → gold `Companies in cities on Waymo's service map`  
  `WITH g AS (
  SELECT a.name, a.funding_usd,
    CASE WHEN w.city IS NOT NULL THEN 'Companies in cities on Waymo''s service map' ELSE 'Companies in other cities' END AS grp
  FROM ai_companies a LEFT JOIN waymo_cities w ON w.city = a.city
  WHERE a.funding_usd IS NOT NULL)
SELECT grp, median(funding_`

# BayGeoBench-analytics analytics-0.1-candidates: review

Written by the evaluator agent (openrouter:deepseek/deepseek-v4.1-flash-1017) and curated by `lab/agents/evaluator/curate.py`.
Every gold is the output of the task's query. Status: **candidates**, not frozen; the owner reviews before freeze.

## aggregation · kept 0 of 0 · $0.0052


## correlation · kept 0 of 0 · $0.0111


## constrained_ranking · kept 0 of 0 · $0.0139


## spatial_join · kept 0 of 0 · $0.0098


## change · kept 7 of 7 · $0.0178

- **an-change-01** I edit a weekly funding round-up for a Bay Area tech newsletter and I'm describing where the first half of 2026's AI money actually landed. Looking only at Bay Area AI companies whose most recent disclosed funding round closed between January 1 and June 30, 2026, which city's companies together raised the most in those rounds? Assume the dated last round is the company's most recent round, the disclosed last-round amount in USD is that round's size, and each company counts once in the city it is headquartered in.  
  → gold `San Francisco`  
  `SELECT city, sum(last_round_usd) AS tot FROM ai_companies WHERE last_round_date >= '2026-01-01' AND last_round_date <= '2026-06-30' GROUP BY city ORDER BY tot DESC LIMIT 1`
- **an-change-02** I'm a policy researcher studying how concentrated Bay Area AI capital was during the last full calendar year. For AI companies whose most recent disclosed round closed at some point in 2025, what share of the disclosed round dollars raised that year went to companies headquartered in San Francisco? Give the percentage to one decimal place. Assume the dated last round is the company's most recent round, the disclosed last-round amount in USD is the round size, and companies with no disclosed amount drop out of both numerator and denominator.  
  → gold `75.1`  
  `SELECT round(100.0 * sum(CASE WHEN city = 'San Francisco' THEN last_round_usd END) / sum(last_round_usd), 1) AS share_pct, sum(last_round_usd) AS tot FROM ai_companies WHERE last_round_date >= '2025-01-01' AND last_round_date <= '2025-12-31'`
- **an-change-03** I'm a seismology hobbyist in San Jose trying to get a feel for how shaky the 20th century really was here. How many earthquakes of magnitude 6.0 or greater in the historic catalogue were epicentred within 50 km straight-line of downtown San Jose between January 1, 1900 and December 31, 1999? Assume epicentre coordinates exactly as recorded in the quake catalogue, downtown San Jose at 37.3382° N and 121.8863° W, and straight-line distance in metres.  
  → gold `5`  
  `SELECT count(*) AS n FROM quakes WHERE mag >= 6.0 AND time >= '1900-01-01' AND time <= '1999-12-31' AND dist_m(-121.8863, 37.3382, lon, lat) <= 50000`
- **an-change-04** I'm writing about which San Francisco neighborhoods were already densely built before the war and which were filled in later. Using census tracts, which SF Analysis Neighborhood has the lowest population-weighted share of its housing built before 1940? Assume each tract's pre-1940 share of housing and its population, that a neighborhood's value is the population-weighted average across its tracts, and that tracts with no pre-1940 figure are dropped.  
  → gold `Mission Bay`  
  `SELECT neighborhood, round(100.0 * sum(pop * pct_pre1940) / sum(pop), 2) AS wavg_pct FROM tracts WHERE neighborhood IS NOT NULL AND pct_pre1940 IS NOT NULL GROUP BY neighborhood ORDER BY wavg_pct ASC LIMIT 1`
- **an-change-05** I'm mapping where the region's rail infrastructure sits relative to recorded seismicity since the war. Among earthquakes of magnitude 5.5 or greater recorded from January 1, 1950 onward, which BART or Caltrain station is closest to any of their epicentres? Assume epicentre coordinates from the historic quake catalogue, station coordinates from the stations table, and straight-line distance in metres.  
  → gold `San Martin`  
  `SELECT station, round(m/1000.0, 1) AS km FROM (SELECT s.name AS station, min(dist_m(q.lon, q.lat, s.lon, s.lat)) AS m FROM quakes q CROSS JOIN stations s WHERE q.time >= '1950-01-01' AND q.mag >= 5.5 GROUP BY s.name) ORDER BY m ASC LIMIT 1`
- **an-change-06** I'm a transportation reporter covering the robotaxi safety filings, and I want to say which part of the city the reports actually come from. In the CPUC Q3 2026 collision counts by census tract, which San Francisco Analysis Neighborhood accounted for the most reported collisions in that quarter? Assume the tract-level Q3 2026 collision counts, the tract-to-neighborhood assignment from the census tract table, and that only tracts carrying a San Francisco neighborhood count (everything else is excluded).  
  → gold `Mission`  
  `SELECT neighborhood, sum(e.collisions) AS c FROM waymo_evidence e JOIN tracts t ON e.tract = t.id WHERE t.neighborhood IS NOT NULL GROUP BY neighborhood ORDER BY c DESC LIMIT 1`
- **an-change-07** I'm a housing demographer comparing how recently the Bay Area's larger cities were built out. Among Bay Area cities with at least 70,000 residents, how many have a median year of construction of 1980 or later? Assume each city's published median year built for its housing stock and the city population totals in the cities table.  
  → gold `5`  
  `SELECT count(*) AS n FROM cities WHERE pop >= 70000 AND year_built_median >= 1980`

# BayGeoBench-analytics analytics-0.1-candidates: review

Written by the evaluator agent (openrouter:deepseek/deepseek-v4.1-flash-1017) and curated by `lab/agents/evaluator/curate.py`.
Every gold is the output of the task's query. Status: **candidates**, not frozen; the owner reviews before freeze.

## spatial_join · kept 0 of 0 · $0.0059


