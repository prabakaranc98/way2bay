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


# BayGeoBench-analytics analytics-0.1-candidates: review

Written by the evaluator agent (openrouter:openai/gpt-6-luna) and curated by `lab/agents/evaluator/curate.py`.
Every gold is the output of the task's query. Status: **candidates**, not frozen; the owner reviews before freeze.

## aggregation · kept 6 of 6 · $0.0068

- **an-aggregation-01** I’m a neighborhood parks advocate preparing a comparison for a district meeting. Which San Francisco Analysis Neighborhood has the highest number of parks per square kilometre? Assume the park count and land area published for each SF Analysis Neighborhood, and calculate parks divided by area.  
  → gold `Chinatown`  
  `SELECT neighborhood, ROUND(n_park / area_km2, 2) AS parks_per_km2 FROM neighborhoods WHERE area_km2 > 0 ORDER BY parks_per_km2 DESC LIMIT 1`
- **an-aggregation-02** I’m a demographer writing about where younger adults are concentrated across the Bay Area. Which county has the highest median tract-level share of residents aged 25–34, considering only tracts with at least 1,000 residents? Assume the tract share is stored as a fraction, report the median as a percentage to one decimal place, and give every qualifying tract equal weight.  
  → gold `San Francisco`  
  `SELECT county, ROUND(MEDIAN(pct_25_34) * 100, 1) AS median_pct_25_34 FROM tracts WHERE pop >= 1000 AND pct_25_34 IS NOT NULL GROUP BY county ORDER BY median_pct_25_34 DESC LIMIT 1`
- **an-aggregation-03** I’m a local economic-development reporter comparing county contributions to tech employment. Which county accounts for the largest share of tech jobs summed across Bay Area cities? Assume the city-level jobs_tech counts are summed by county, use the sum across all listed cities as the denominator, and report each county’s share as a percentage to two decimal places.  
  → gold `Santa Clara`  
  `SELECT county, ROUND(100.0 * SUM(jobs_tech) / (SELECT SUM(jobs_tech) FROM cities), 2) AS share_pct FROM cities GROUP BY county ORDER BY share_pct DESC LIMIT 1`
- **an-aggregation-04** I’m a regional land-use planner trying to quantify how much of the Bay Area’s census-tract land is in especially dense places. What percentage of the combined tract land area is in tracts with population density of at least 10,000 residents per square kilometre? Assume all listed Bay Area tracts with positive land area are included, and report the area share as a percentage to one decimal place.  
  → gold `0.2`  
  `SELECT ROUND(100.0 * SUM(CASE WHEN pop_density >= 10000 THEN land_km2 ELSE 0 END) / SUM(land_km2), 1) AS pct_land FROM tracts WHERE land_km2 > 0 AND land_km2 IS NOT NULL`
- **an-aggregation-05** I’m an SF pedestrian-safety organizer looking for neighborhoods where walking is a major commute mode. Which San Francisco Analysis Neighborhood has the largest population-weighted share of residents living in tracts where at least 30% commute by walking? Assume pct_walk is stored as a fraction, weight tracts by population, and compare only neighborhoods with at least 5,000 residents.  
  → gold `Chinatown`  
  `WITH shares AS (SELECT t.neighborhood, SUM(CASE WHEN t.pct_walk >= 0.30 THEN t.pop ELSE 0 END) AS target_pop, SUM(t.pop) AS total_pop FROM tracts t JOIN neighborhoods n USING (neighborhood) WHERE n.pop >= 5000 AND t.pop > 0 AND t.pct_walk IS NOT NULL GROUP BY t.neighborhood) SELECT neighborhood, ROU`
- **an-aggregation-06** I’m a renter comparing density across Santa Clara County cities before choosing where to look. What is the median population density across the county’s listed Bay Area cities? Assume each city receives equal weight, use the published city population density in residents per square kilometre, and report the median to one decimal place.  
  → gold `3166.9`  
  `SELECT ROUND(MEDIAN(pop_density), 1) AS median_city_density FROM cities WHERE county = 'Santa Clara' AND pop_density IS NOT NULL`

## correlation · kept 6 of 6 · $0.0029

- **an-correlation-01** I’m a housing researcher checking whether neighborhood-level education patterns track housing costs across the region. Across Bay Area census tracts, is the Pearson correlation between median gross rent for all renters and the share of adults with a bachelor’s degree or higher positive or negative? Assume one observation per tract, use rent_median and pct_bachelors_plus as published, and include only tracts with both measures available.  
  → gold `positive`  
  `SELECT CASE WHEN corr(rent_median,pct_bachelors_plus)>0 THEN 'positive' ELSE 'negative' END AS answer FROM tracts WHERE rent_median IS NOT NULL AND pct_bachelors_plus IS NOT NULL`
- **an-correlation-02** I’m an urban forestry advocate trying to understand whether greener census tracts tend to be more or less densely populated. Across Bay Area census tracts, is the Pearson correlation between tree-cover share and population density positive or negative? Assume one observation per tract, use pct_tree and residents per square kilometre (pop_density), and include only tracts with both measures available.  
  → gold `negative`  
  `SELECT CASE WHEN corr(pct_tree,pop_density)>0 THEN 'positive' ELSE 'negative' END AS answer FROM tracts WHERE pct_tree IS NOT NULL AND pop_density IS NOT NULL`
- **an-correlation-03** I’m helping a neighborhood retail group decide where to study the links between density and local food activity. Across San Francisco Analysis Neighborhoods, is the Pearson correlation between population density and liveliness positive or negative? Assume one observation per SF Analysis Neighborhood, use the published pop_density and lively measures, and include only neighborhoods with both values available.  
  → gold `positive`  
  `SELECT CASE WHEN corr(pop_density,lively)>0 THEN 'positive' ELSE 'negative' END AS answer FROM neighborhoods WHERE pop_density IS NOT NULL AND lively IS NOT NULL`
- **an-correlation-04** I’m a regional climate analyst comparing the built-up character of Bay Area cities with their urban canopy. Across the listed Bay Area cities, is the Pearson correlation between tree-cover share and population density positive or negative? Assume one observation per city, use cities.pct_tree and cities.pop_density, and include only cities for which both measures are available.  
  → gold `negative`  
  `SELECT CASE WHEN corr(pct_tree,pop_density)>0 THEN 'positive' ELSE 'negative' END AS answer FROM cities WHERE pct_tree IS NOT NULL AND pop_density IS NOT NULL`
- **an-correlation-05** I’m a geomorphology student looking at how average terrain steepness relates to the extent of steep ground in Bay Area communities. Across Bay Area census tracts, is the Pearson correlation between mean slope and the share of land classified as steep positive or negative? Assume one observation per tract, use slope_mean_pct and pct_steep as published, and include only tracts with both measures available.  
  → gold `positive`  
  `SELECT CASE WHEN corr(slope_mean_pct,pct_steep)>0 THEN 'positive' ELSE 'negative' END AS answer FROM tracts WHERE slope_mean_pct IS NOT NULL AND pct_steep IS NOT NULL`
- **an-correlation-06** I’m a demographer studying how immigration and population diversity vary across San Francisco neighborhoods. Across SF Analysis Neighborhoods, is the Pearson correlation between the foreign-born population share and the Simpson diversity measure positive or negative? Assume one observation per SF Analysis Neighborhood, use pct_foreign_born and diversity as published, and include only neighborhoods with both measures available.  
  → gold `negative`  
  `SELECT CASE WHEN corr(pct_foreign_born,diversity)>0 THEN 'positive' ELSE 'negative' END AS answer FROM neighborhoods WHERE pct_foreign_born IS NOT NULL AND diversity IS NOT NULL`

## constrained_ranking · kept 6 of 6 · $0.0058

- **an-constrained_ranking-01** I’m a Bay Area tree-canopy advocate choosing a city for a pilot program. Which city has the greatest tree-cover share among cities with at least 50,000 residents, a weekday-morning transit trip to Berkeley of no more than 60 minutes, and no more than 25% of land in the high-liquefaction category? If tied, choose the city whose name comes first alphabetically. Assume the city-level tree-cover share, population, typical weekday-morning transit minutes to Berkeley, and high/very-high liquefaction share are the published values.  
  → gold `Walnut Creek`  
  `SELECT city, pct_tree FROM cities WHERE pop >= 50000 AND min_berkeley <= 60 AND pct_liq_high <= 0.25 ORDER BY pct_tree DESC, city ASC LIMIT 1`
- **an-constrained_ranking-02** I’m a regional jobs reporter looking for a place with a substantial population and manageable housing costs where Stanford is reachable by morning transit. Which Bay Area city has the most tech jobs among those with at least 30,000 residents, median gross rent of $3,500 or less, and a weekday-morning transit trip to Stanford of no more than 100 minutes? If tied, choose the city whose name comes first alphabetically. Assume the published city population, median gross rent, typical weekday-morning transit time to Stanford, and LODES tech-job count.  
  → gold `San Francisco`  
  `SELECT city, jobs_tech FROM cities WHERE pop >= 30000 AND rent_median <= 3500 AND min_stanford <= 100 ORDER BY jobs_tech DESC, city ASC LIMIT 1`
- **an-constrained_ranking-03** I’m a community organizer deciding where to host a food-and-drink small-business workshop. Among San Francisco Analysis Neighborhoods with at least 5,000 residents, at least 10% transit commute share, and a typical morning trip to the Financial District of at most 25 minutes, which has the highest liveliness score? If tied, choose the neighborhood whose name comes first alphabetically. Assume the published neighborhood population, transit commute share, min_fidi transit minutes, and liveliness measure.  
  → gold `Chinatown`  
  `SELECT neighborhood, lively FROM neighborhoods WHERE pop >= 5000 AND pct_transit >= 0.10 AND min_fidi <= 25 ORDER BY lively DESC, neighborhood ASC LIMIT 1`
- **an-constrained_ranking-04** I’m a neighborhood bookseller researching where a small independent bookstore might find both a transit-using and internationally diverse customer base. Among San Francisco Analysis Neighborhoods with at least 5,000 residents, at least 15% foreign-born residents, and at least 10% transit commute share, which has the most bookstores per 10,000 residents? If tied, choose the neighborhood whose name comes first alphabetically. Assume n_books is the bookstore count, pop is neighborhood population, and the rate is rounded to two decimal places.  
  → gold `Chinatown`  
  `SELECT neighborhood, ROUND(10000.0 * n_books / pop, 2) AS books_per_10k FROM neighborhoods WHERE pop >= 5000 AND pct_foreign_born >= 0.15 AND pct_transit >= 0.10 ORDER BY n_books / pop DESC, neighborhood ASC LIMIT 1`
- **an-constrained_ranking-05** I’m a new East Bay renter who wants frequent rail service and a quick trip to the Financial District, while keeping Berkeley especially easy to reach. Which BART station has the shortest typical weekday-morning transit time to Berkeley among stations with at least 12 trains per hour and a trip to the Financial District of no more than 45 minutes? If tied, choose the station whose name comes first alphabetically. Assume station transit times include waiting and tph_am is the published morning trains-per-hour measure.  
  → gold `Downtown Berkeley`  
  `SELECT name, min_berkeley FROM stations WHERE system = 'bart' AND tph_am >= 12 AND min_fidi <= 45 ORDER BY min_berkeley ASC, name ASC LIMIT 1`
- **an-constrained_ranking-06** I’m coordinating a Stanford commute plan for a team that needs frequent BART service and also wants reasonable rail trips to both Berkeley and the Financial District. Which BART station gives the shortest typical weekday-morning transit trip to Stanford among stations with at least 12 trains per hour, a Berkeley trip of no more than 45 minutes, and a Financial District trip of no more than 45 minutes? If tied, choose the station whose name comes first alphabetically. Assume the published station transit times include waiting and tph_am is the morning trains-per-hour measure.  
  → gold `Powell Street`  
  `SELECT name, min_stanford FROM stations WHERE system = 'bart' AND tph_am >= 12 AND min_berkeley <= 45 AND min_fidi <= 45 ORDER BY min_stanford ASC, name ASC LIMIT 1`

## spatial_join · kept 6 of 6 · $0.0042

- **an-spatial_join-01** I'm coordinating a last-mile audit for a Peninsula transit-access nonprofit and want to know how many everyday food shops are close enough to rail stops to be useful on foot: how many grocery features lie within a 10-minute walk of at least one Caltrain station? Assume grocery features are living rows with cat='grocery', walking minutes equal straight-line distance in metres times 1.3 divided by 80, and each distinct shop is counted once if it qualifies for any Caltrain station.  
  → gold `37`  
  `SELECT COUNT(DISTINCT l.id) FROM living l JOIN stations s ON s.system='caltrain' AND walk_min(l.lon,l.lat,s.lon,s.lat) <= 10 WHERE l.cat='grocery'`
- **an-spatial_join-02** I'm helping a workforce-development group assess whether colleges are near commuter rail, so how many university places are within 1 km straight-line of at least one Caltrain station? Assume university places are rows with cat='university', use the published point coordinates and dist_m for straight-line distance, and count each distinct place once.  
  → gold `11`  
  `SELECT COUNT(DISTINCT p.id) FROM places p JOIN stations s ON s.system='caltrain' AND dist_m(p.lon,p.lat,s.lon,s.lat) <= 1000 WHERE p.cat='university'`
- **an-spatial_join-03** I'm a library volunteer preparing a gallery-hop handout for San Francisco visitors; how many San Francisco gallery places are within an 8-minute walk of at least one San Francisco library place? Assume both layers are places rows with their respective cat values and in_sf=true, walking minutes equal straight-line distance in metres times 1.3 divided by 80, and each gallery is counted once.  
  → gold `69`  
  `SELECT COUNT(DISTINCT p.id) FROM places p WHERE p.cat='gallery' AND p.in_sf AND EXISTS (SELECT 1 FROM places lib WHERE lib.cat='library' AND lib.in_sf AND walk_min(p.lon,p.lat,lib.lon,lib.lat) <= 8)`
- **an-spatial_join-04** I'm a BART-area grocery access planner deciding where to investigate station-area shopping gaps; which BART station has the most distinct grocery features within 800 m straight-line? Assume grocery features are living rows with cat='grocery', use the published station and shop coordinates with dist_m, and break any tie by station name alphabetically.  
  → gold `Lake Merritt`  
  `SELECT s.name, COUNT(DISTINCT l.id) AS grocery_count FROM stations s LEFT JOIN living l ON l.cat='grocery' AND dist_m(s.lon,s.lat,l.lon,l.lat) <= 800 WHERE s.system='bart' GROUP BY s.name ORDER BY grocery_count DESC, s.name ASC LIMIT 1`
- **an-spatial_join-05** I'm a regional rail-access researcher looking for census areas served by both systems; how many Bay Area tract centroids are within 2 km straight-line of at least one BART station and at least one Caltrain station? Assume each tract's published lon/lat is its representative point, use dist_m in metres, and count a tract once only when it meets both proximity tests.  
  → gold `49`  
  `SELECT COUNT(DISTINCT t.id) FROM tracts t WHERE EXISTS (SELECT 1 FROM stations s WHERE s.system='bart' AND dist_m(t.lon,t.lat,s.lon,s.lat) <= 2000) AND EXISTS (SELECT 1 FROM stations s WHERE s.system='caltrain' AND dist_m(t.lon,t.lat,s.lon,s.lat) <= 2000)`
- **an-spatial_join-06** I'm an SF neighborhood planner checking which areas have a nearby cafe for a community walk; how many San Francisco Analysis Neighborhoods have at least one cafe within 800 m straight-line of their published neighborhood point? Assume neighborhood and cafe locations are their published lon/lat coordinates, cafes are places rows with cat='cafe', and each neighborhood is counted once if any cafe qualifies.  
  → gold `37`  
  `SELECT COUNT(*) FROM neighborhoods n WHERE EXISTS (SELECT 1 FROM places p WHERE p.cat='cafe' AND dist_m(n.lon,n.lat,p.lon,p.lat) <= 800)`

