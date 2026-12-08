# C08 discovery: the programs the agents wrote

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->












Every `discover` call, as written, from the traces (`lab/evals/programs_discovery.py`; no model calls). Notation: route(A → B) · reach(A + B; ≤ ride min) · near(kinds; ≤ walk min) · exclude(near S) · long_tail · diversify(by, per) · limit(n). ✗ = the engine returned an error. Picks: the checker's status.

## nvidia/nemotron-3.5-lightning · discover-loop

25 tasks · 87 programs · passed 19 · 88/96 picks were returned by one of the task's programs · errors: {'near starts from stations': 3} · first → last program: {'+limit': 2, '+near': 6, '-near': 1, '-long_tail': 1, '+reach': 1, '-route': 1}

**disc-p0-meet** · meet · ✓ passed · 6 programs · 4/4 picks returned by a program
> We need to parse user constraints.  User: arrives SF for postdoc, week schedule: Tuesdays Stanford, Thursdays Berkeley, other three days at home desk. Lives down by 24th Street (likely 24th Street Mission BART). Preference: bakery, produce stall, shelf of used books within few blocks. Keeps notebook of street names, old water lines, creek references, reads local history.  Wondering: which creeks still show above grou…
```
1. route(24th St Mission → Glen Park)  →  2 places
2. route(24th St Mission → Glen Park) | near(books, community_garden, bakery; ≤12)  →  18 places
3. route(Rockridge → Glen Park)  →  12 places
4. route(24th St Mission → Glen Park) | near(books, community_garden, bakery; ≤12)  →  18 places
5. route(Rockridge → Glen Park) | near(books, community_garden, bakery; ≤12)  →  105 places
6. route(24th St Mission → MacArthur)  →  10 places
```
Picks: Pegasus Books *(lookup)*; 43rd and 44th Street Community Garden *(discovered)*; Market Hall Bakery *(lookup)*; La Dolce Vita Bakery & Deli *(discovered)*

**disc-p0-outing** · outing · ✓ passed · 3 programs · 4/4 picks returned by a program
> We need to produce 3-5 picks, each with name, station, why. Use discover tool.  First, parse constraints.  User lives near 24th Street/Mission BART. They want free Friday, ride maybe half hour in direction not tried yet, spend afternoon where older layer shows: community gardens, old storefronts, a bakery to sit in with a book. They don't know which line or end.  Limits: They live near 24th Street/Mission BART. Tuesd…
```
1. reach(24th Street Mission; ≤35 min)  →  34 places
2. reach(24th Street Mission; ≤35 min) | near(community_garden, public_bookcase, historic, bakery; ≤12)  →  324 places
3. reach(24th Street Mission; ≤35 min) | near(bakery; ≤12) | limit(20)  →  20 places
```
Picks: Kid Power Park Community Garden *(discovered)*; Orpheum Building *(discovered)*; Arsicault Bakery *(discovered)*; Paris Baguette *(discovered)*

**disc-p0-way_home** · way_home · ✓ passed · 2 programs · 3/4 picks returned by a program
> We need to discover places along the way from Stanford (Palo Alto Caltrain) to 24th Street Mission BART, on Tuesdays returning from Stanford. The user wants somewhere within about ten minutes' walk (they say max 12 minutes from a station, but limit says within about ten minutes' walk). They want something that shows what this part of the Bay was before it was paved: a garden, old marker, shelf of local history. Kinds…
```
1. route(Palo Alto → 24th Street Mission) | near(historic, community_garden, books; ≤12)  →  45 places
2. route(Palo Alto → 24th Street Mission) | near(community_garden; ≤12)  →  4 places
```
Picks: Fireside Books & More *(discovered)*; First Train *(discovered)*; Eureka Corner *(discovered)*; Cardinal French Laundry (1931‑1989) *(lookup)*

**disc-p1-meet** · meet · ✓ passed · 4 programs · 4/4 picks returned by a program
> We need to parse the user's request.  User location: lives between Rockridge and Ashby platforms. Actually says "I live between the Rockridge and Ashby platforms". Probably lives near Rockridge BART? Also says "I live near Rockridge BART". Mondays, Wednesdays, Fridays nights at hospital ward in Oakland (Fruitvale BART). Saturdays at shared print shop's Saturday open studio (Ashby BART). Friend lives near Embarcadero …
```
1. near(art_shop, gallery, artwork, cafe; ≤10)  →  ✗ near starts from stations
2. route(Rockridge → Lake Merritt)  →  5 places
3. route(Embarcadero → Lake Merritt)  →  3 places
4. route(Rockridge → Lake Merritt) | near(art_shop, gallery, artwork, cafe; ≤10)  →  137 places
```
Picks: Burlap Coffee *(discovered)*; John B. Williams *(discovered)*; Wolfe Pack Studios *(discovered)*; Lulu Cafe *(discovered)*

**disc-p1-outing** · outing · ✗ answer · 1 program · 4/4 picks returned by a program
> We need to find places within 30 min ride from Rockridge BART, max 10 min walk from station, include art shop, gallery, artwork, cafe. The user wants a free afternoon within half hour of home (Rockridge) where they can end up somewhere to see how a show or a wall was really put together—the room, the paint, the order things are hung. They like art shop, gallery, artwork, cafe. They want to see how a mural or exhibiti…
```
1. route(Rockridge → Lake Merritt) | near(artwork, gallery, art_shop, cafe; ≤10)  →  137 places
```
Picks: Firestorm Community Mural *(off_request)*; Thelma Harris Art Gallery *(off_request)*; Bosko's Gallery *(off_request)*; Art shop *(off_request)*

**disc-p1-way_home** · way_home · ✓ passed · 2 programs · 4/4 picks returned by a program
> We need to parse user constraints and produce picks. Let's list constraints:  User lives between Rockridge and Ashby platforms (so likely near Rockridge BART). Work nights at hospital in Oakland (Fruitvale BART) three nights a week (Mon, Wed, Fri nights). Rest of week printmaking and looking at walls, sketchbook of murals, go to openings.  They want, after night shift, ride back up line at dawn; want one stop between…
```
1. route(Fruitvale → Ashby) | near(art_shop, gallery, artwork, cafe; ≤10)  →  148 places
2. route(Fruitvale → MacArthur) | near(art_shop, gallery, artwork, cafe; ≤10)  →  131 places
```
Picks: Norton Factory Studios *(lookup)*; Wolfe Pack Studios *(discovered)*; Highwire Coffee Roasters *(discovered)*; Lanee Kefa Coffee *(discovered)*

**disc-p2-meet** · meet · ✓ passed · 6 programs · 3/3 picks returned by a program
> We need to parse the user scenario.  User: runs box office at small repertory cinema in Mission four evenings a week, usher at downtown theatre on Saturdays. Days are own, outside before city awake, knows which park bench good at which hour. Keeps notebook of when places fill up/empty out.  Wonder: places near them have mood belonging to an hour; wonders what places near them are like in hours they never get to see. …
```
1. reach(Glen Park; ≤35 min)  →  35 places
2. reach(MacArthur; ≤35 min)  →  39 places
3. reach(Glen Park; ≤35 min) | reach(MacArthur; ≤35 min) | near(park, viewpoint; ≤12)  →  124 places
4. reach(Glen Park; ≤35 min) | reach(MacArthur; ≤35 min) | near(cinema; ≤12)  →  11 places
5. reach(Glen Park; ≤35 min) | reach(MacArthur; ≤35 min) | near(viewpoint; ≤12)  →  1 places
6. reach(Glen Park; ≤35 min) | reach(MacArthur; ≤35 min) | near(cinema; ≤12)  →  11 places
```
Picks: Wilma Chan Park *(discovered)*; Bay Bridge and Treasure Island Viewpoint *(discovered)*; Frank H. Ogawa Plaza *(discovered)*

**disc-p2-outing** · outing · ✓ passed · 5 programs · 3/4 picks returned by a program
> We need to discover places near Glen Park BART, but also near the other stations they frequent: 16th Street/Mission BART (Mission box office) and Powell Street BART (Saturday usher). They want an afternoon out within usual ride somewhere only interesting because of the hour – e.g., courtyard at closing, park before anyone else is up, stage before curtain. Within 35 minutes ride from Glen Park BART. Walk at most 12 mi…
```
1. reach(Glen Park; ≤35 min)  →  35 places
2. reach(Glen Park; ≤35 min) | near(stage; ≤12) | limit(10)  →  10 places
3. reach(Glen Park; ≤35 min) | near(park; ≤12) | limit(10)  →  10 places
4. reach(Glen Park; ≤35 min) | near(viewpoint; ≤12) | limit(10)  →  2 places
5. reach(Glen Park; ≤35 min) | near(cinema; ≤12) | limit(10)  →  10 places
```
Picks: Victoria Theatre *(discovered)*; Tara Street Park *(discovered)*; Bay Bridge and Treasure Island Viewpoint *(discovered)*; Roxie Theater *(invented)*

**disc-p2-way_home** · way_home · ✓ passed · 3 programs · 4/4 picks returned by a program
> We need to understand user: they are box office at small repertory cinema in Mission, evenings 4 evenings a week (likely Tue-Fri). They usher at downtown theatre on Saturdays (Powell St BART). Days are own, outside before city awake, know park bench times. They have notebook of when places fill/empty. They love places that have mood belonging to an hour.  They want: after locking up box office and ride two stops home…
```
1. route(16th Street Mission → Glen Park) | near(park, viewpoint; ≤12)  →  16 places
2. route(16th Street Mission → Glen Park) | near(viewpoint; ≤12)  →  0 places
3. route(16th Street Mission → Glen Park) | near(stage; ≤12)  →  7 places
```
Picks: In Chan Kaajal Park *(lookup)*; Juri Commons *(discovered)*; Treat Plaza *(lookup)*; Parque Niños Unidos *(discovered)*

**disc-p3-meet** · meet · ✗ answer · 4 programs · 3/3 picks returned by a program
> We need to produce 3-5 picks. The user has constraints:  - Lives near San Mateo Caltrain (home station?). Tuesdays and Thursdays at lab bench on campus (Palo Alto Caltrain). Saturdays at a Saturday shift at the neighbourhood library (Burlingame Caltrain). Friend lives near Daly City BART.  - Each rides at most 25 minutes. So from each person's start station, they can travel at most 25 minutes riding time (weekday tim…
```
1. route(Daly City → Daly City) | near(cafe, market, artwork; ≤10)  →  4 places
2. route(San Mateo → San Mateo) | near(cafe, market, artwork; ≤10)  →  17 places
3. route(Daly City → Daly City) | near(cafe, market; ≤10)  →  4 places
4. route(San Mateo → Daly City)  →  8 places
```
Picks: Westlake Coffee Shop *(lookup)*; 7 Leaves *(lookup)*; Boulevard Cafe *(lookup)*

**disc-p3-outing** · outing · ✓ passed · 1 program · 2/5 picks returned by a program
> We need to understand the user's location and constraints.  User: at a lab bench in Palo Alto three days a week, rides same stretch of track, can tell which fences new. Nights quiet: reads on train, returns library books late, keeps list of what closed/built. Market and a wall someone painted are favorite excuses to get off early.  They keep wondering: two years on same line and each month new chain-link fence and on…
```
1. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(20)  →  20 places
```
Picks: The Juggler *(discovered)*; Ha Tea Handmade *(discovered)*; Tong Sui *(discovered)*; Prometheus Gives Fire To Man *(discovered)*; Verve Coffe Roasters *(discovered)*

**disc-p3-way_home** · way_home · ✓ passed · 3 programs · 3/3 picks returned by a program
> We need to parse user description. They are at lab bench in Palo Alto three days a week (so Palo Alto Caltrain). They ride same stretch, can tell new fences. They have quiet nights: read on train, return library books late, list closed/built. Market and a wall painted are favorite excuses to get off early.  They want: Two years on same line, each month new chain-link fence and one fewer shop; want to know what is act…
```
1. near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  ✗ near starts from stations
2. route(Palo Alto → San Mateo) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  3 places
3. route(Palo Alto → San Mateo) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  3 places
```
Picks: Verve Coffe Roasters *(lookup)*; Tong Sui *(discovered)*; The Juggler *(discovered)*

**disc-p4-meet** · meet · ✓ passed · 4 programs · 3/4 picks returned by a program
> We need to parse the user request. They want: find a spot both can get to where they can eat something, then sit where the neighbourhood actually gathers. They give limits: live near San Jose Diridon Caltrain; Tuesdays at workshop at Mountain View Caltrain; Sundays at Sunday morning market near home (San Jose Diridon Caltrain). Friend lives near California Avenue Caltrain. Each rides at most 40 minutes. They like mar…
```
1. route(San Jose Diridon → Mountain View) | near(market, cafe, park, bike_shop; ≤12)  →  33 places
2. route(San Jose Diridon → Mountain View) | near(market; ≤12)  →  1 places
3. route(San Jose Diridon → Mountain View) | near(park; ≤12)  →  8 places
4. route(San Jose Diridon → Mountain View) | near(bike_shop; ≤12)  →  3 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Olympus Café & Bakery *(invented)*; Jackson Park *(discovered)*; Walt's Cycle *(discovered)*

**disc-p4-outing** · outing · ✓ passed · 5 programs · 3/4 picks returned by a program
> We need to parse user description. They work at a bike shop near Diridon Caltrain platforms. They spend Tuesdays at a workshop up the line rebuilding donated bikes (Mountain View Caltrain). Sundays at the Sunday market near home (San Jose Diridon Caltrain). They ride most weekends, hill or ten flat miles fine.  They want: On a free Sunday within their ride, want a long path or a bit of a climb, and at the end somewhe…
```
1. route(San Jose Diridon → Palo Alto) | near(park, cafe, viewpoint; ≤12) | long_tail | diversify(station, 1) | limit(10)  →  4 places
2. route(San Jose Diridon → Palo Alto) | near(park, cafe, viewpoint; ≤12) | diversify(station, 1) | limit(10)  →  4 places
3. route(San Jose Diridon → Sunnyvale) | near(market, cafe, park; ≤12) | diversify(station, 1) | limit(10)  →  2 places
4. route(San Jose Diridon → Palo Alto) | near(historic, viewpoint, park; ≤12) | diversify(station, 1) | limit(10)  →  4 places
5. route(San Jose Diridon → Millbrae) | near(park, cafe, viewpoint; ≤12) | diversify(station, 1) | limit(10)  →  8 places
```
Picks: Olympus Café & Bakery *(invented)*; Redwood Square *(discovered)*; Blue Bottle Coffee *(discovered)*; Tong Sui *(discovered)*

**disc-p4-way_home** · way_home · ✗ answer · 4 programs · 3/3 picks returned by a program
> We need to parse the user's request. They want 3-5 picks (places) in the SF Bay Area that fit their situation: They work at a bike shop a few blocks from Diridon platforms (San Jose Diridon Caltrain). They spend Tuesdays at a workshop up the line rebuilding donated bikes (Mountain View Caltrain). Sundays at the Sunday morning market near home (San Jose Diridon Caltrain). The way home is from Mountain View Caltrain to…
```
1. route(Mountain View → Palo Alto) | near(cafe; ≤12)  →  35 places
2. route(Mountain View → Santa Clara) | near(market; ≤12)  →  1 places
3. route(Mountain View → Palo Alto) | near(park; ≤12)  →  10 places
4. route(Mountain View → Santa Clara) | near(cafe; ≤12)  →  27 places
```
Picks: Lytton Plaza *(off_request)*; Mountain View Farmer's Market *(lookup)*; Philz Coffee *(discovered)*

**disc-p5-meet** · meet · ✓ passed · 1 program · 4/4 picks returned by a program
> We need to parse user requirements.  User lives near Balboa Park BART (San Francisco). Runs early counter at bakery in North Beach (Montgomery Street BART) mornings Tue-Thu Fri. Saturdays volunteers at bike-repair co-op near 16th and Mission (16th St Mission BART). Friend lives near Lake Merritt BART in Oakland.  They have an hour to spare on something? They want to find something in between where they can browse a c…
```
1. reach(Balboa Park; ≤30 min) | near(library, books, art_shop; ≤10)  →  74 places
```
Picks: Glen Park Branch Library *(discovered)*; Friends Bookstore *(discovered)*; Native Hand By Hand *(discovered)*; The Plastic Pancake *(discovered)*

**disc-p5-outing** · outing · ✓ passed · 4 programs · 4/4 picks returned by a program
> We need to understand the user's constraints and desires.  User lives a few blocks from Balboa Park BART stop. Runs early counter at bakery up in North Beach four mornings a week, ride home is slow unhurried. Saturdays volunteer at bike-repair co-op near 16th and Mission (16th Street/Mission BART). Idea of good afternoon: shelf of used books and a bench, ideally in that order.  They keep wondering about two branch li…
```
1. route(Balboa Park → Millbrae) | near(library; ≤10)  →  0 places
2. reach(Balboa Park; ≤30 min) | near(library; ≤10)  →  18 places
3. reach(Balboa Park; ≤30 min) | near(viewpoint; ≤10)  →  1 places
4. reach(Balboa Park; ≤30 min) | near(art_shop; ≤10)  →  27 places
```
Picks: Glen Park Branch Library *(discovered)*; Asian Branch Oakland Public Library *(discovered)*; Outdoor Terrace *(discovered)*; Native Hand By Hand *(discovered)*

**disc-p5-way_home** · way_home · ✓ passed · 4 programs · 4/4 picks returned by a program
> We need to parse user constraints.  User lives near Balboa Park BART. They work at bakery in North Beach, Montgomery St BART, early counter, early mornings Tue, Wed, Thu, Fri. Saturday volunteer at bike-repair co-op near 16th & Mission, 16th Street/Mission BART.  They travel home: from bakery counter in North Beach (Montgomery St BART) to Balboa Park BART. That's the ride home on weekdays? Actually they say "the way …
```
1. route(Montgomery St → Balboa Park)  →  7 places
2. route(Montgomery St → Balboa Park) | near(books, library, public_bookcase, art_shop, viewpoint; ≤10)  →  46 places
3. route(Montgomery St → 16th Street / Mission) | near(books, library, public_bookcase, art_shop, viewpoint; ≤10)  →  27 places
4. route(Montgomery St → Glen Park) | near(books, library, public_bookcase, art_shop, viewpoint; ≤10)  →  46 places
```
Picks: Mechanics' Institute Library and Chess Room *(lookup)*; San Francisco Public Library - Main Library *(discovered)*; Salesforce Park Children’s Reading Room *(lookup)*; The Best Bookstore *(discovered)*

**disc-p6-meet** · meet · ✗ answer · 3 programs · 5/5 picks returned by a program
> We need to parse user's constraints.  User location details:  - Lives near Downtown Berkeley BART. - Works hardware store in Temescal, commute via BART two stops (presumably from Downtown Berkeley to MacArthur BART?). Actually they take BART two stops to get there: from Downtown Berkeley to MacArthur is two stops? Let's check: BART stations: Berkeley (maybe North Berkeley? Actually Downtown Berkeley is a station). Ne…
```
1. route(Downtown Berkeley → Lake Merritt) | near(park, community_garden, trailhead, viewpoint, historic; ≤12)  →  90 places
2. route(Downtown Berkeley → Montgomery St) | near(park, community_garden, trailhead, viewpoint, historic; ≤12)  →  153 places
3. route(Montgomery St → Lake Merritt) | near(park, community_garden, trailhead, viewpoint, historic; ≤12)  →  80 places
```
Picks: Lotta's Fountain *(lookup)*; 50 Beale Street Plaza *(lookup)*; Annie St Plaza *(lookup)*; Ecker Square *(lookup)*; Urban Park *(lookup)*

**disc-p6-outing** · outing · ✓ passed · 1 program · 5/5 picks returned by a program
> We need to parse user's request: They work at hardware store in Temescal, take BART two stops to get there. They live near Downtown Berkeley BART. Thursday evenings at community-garden plot near Ashby BART. Saturday mornings at edge of marina with binoculars.  They keep wondering about green wedges behind warehouses, weed-choked lots, trees. Want to ride a long way in some direction and find the least-kept green plac…
```
1. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(total) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Short Street Park *(discovered)*; Ohlone Greenway *(discovered)*; Webb Block *(discovered)*; Fox Oakland *(discovered)*; Normandy Village *(off_request)*

**disc-p6-way_home** · way_home · ✗ answer · 3 programs · 3/3 picks returned by a program
> We need to parse user's location constraints:  - User works counter at hardware store up in Temescal, takes BART two stops to get there. So hardware store is near MacArthur BART? They say "weekday mornings at the hardware store in Temescal (MacArthur BART)". So hardware store near MacArthur BART.  - After shift, they want to be on a path than a sidewalk, know every scrap of green between stop and home.  - Thursday ev…
```
1. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(5)  →  3 places
2. route(MacArthur → Downtown Berkeley) | near(trailhead, viewpoint; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(5)  →  0 places
3. route(MacArthur → Downtown Berkeley) | near(community_garden; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(5)  →  2 places
```
Picks: Grove Shafter Park *(lookup)*; Webb Block *(discovered)*; 43rd and 44th Street Community Garden *(lookup)*

**disc-p7-meet** · meet · ✗ answer · 6 programs · 2/3 picks returned by a program
> We need to parse user's request. They have constraints:  - They live near Redwood City Caltrain. - Weekday mornings at bakery counter in Menlo Park (Menlo Park Caltrain). - Saturdays at farm stall at market near California Avenue Caltrain. - Friend lives near Sunnyvale Caltrain. - Each rides at most 35 minutes. - Middle ground: market or old storefront + good cup coffee. - Limits: each of us rides at most 35 minutes.…
```
1. reach(Redwood City; ≤35 min)  →  30 places
2. reach(Sunnyvale; ≤35 min)  →  21 places
3. reach(Menlo Park; ≤35 min)  →  27 places
4. reach(California Avenue; ≤35 min)  →  25 places
5. near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  ✗ near starts from stations
6. reach(Mountain View; ≤5 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  33 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Olympus Café & Bakery *(invented)*; Historic Adobe Building *(discovered)*

**disc-p7-outing** · outing · ✓ passed · 3 programs · 4/4 picks returned by a program
> We need to parse user description.  User is a person who opens bakery counter in Menlo Park weekday mornings, up at four, on train just after five, and Saturdays works a farm stall at market near California Avenue. They like coffee standing up, warm loaf, buildings with old signs.  They wonder about market that appears in parking lot, trucks, etc.  Request: "Give me a free morning to follow one of these markets from …
```
1. reach(Redwood City; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  290 places
2. reach(Redwood City; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  290 places
3. reach(Redwood City; ≤35 min) | near(market; ≤10)  →  7 places
```
Picks: Belmont Farmer's Market *(discovered)*; Palo Alto Farmer's Market *(discovered)*; Burlingame Fresh Market *(discovered)*; Mountain View Farmer's Market *(discovered)*

**disc-p8-meet** · meet · ✓ passed · 3 programs · 4/4 picks returned by a program
> We need to parse user's constraints.  User: fixes small electronics at bench in repair shop in Palo Alto, most evenings bike last stretch to train. Saturday mornings help out at a bike shop in Sunnyvale. Other free hour out on flat paths at edge of bay, keeps list of what's seen there. Wonders what water edge looks like in winter, and what a place they think they already know looks like in a season they've never stoo…
```
1. route(Mountain View → Redwood City) | near(park, library, bike_shop, books; ≤12) | long_tail | diversify(station, 1) | limit(5)  →  3 places
2. route(Palo Alto → Redwood City) | near(park, library, historic, books; ≤12) | long_tail | diversify(station, 1) | limit(5)  →  2 places
3. route(Sunnyvale → Redwood City) | near(park, library; ≤12) | long_tail | diversify(station, 1) | limit(5)  →  4 places
```
Picks: Fireside Books & More *(lookup)*; Little River Park *(lookup)*; Redwood Square *(discovered)*; Palo Alto Bicycles *(discovered)*

**disc-p8-outing** · outing · ✓ passed · 6 programs · 3/3 picks returned by a program
> We need to parse the user's request. The user wants a free afternoon, a train ride, and a walk out to water's edge somewhere they haven't been, at a place that looks different depending on season. They want to know where water actually sits in winter, and what a place they think they already know looks like in a season they've never stood in.  Constraints:  - They live near Mountain View Caltrain (home station). Week…
```
1. route(Mountain View → San Jose Diridon) | near(park, viewpoint; ≤12)  →  8 places
2. route(Mountain View → Millbrae) | near(park, viewpoint, historic; ≤12)  →  38 places
3. route(Mountain View → Embarcadero) | near(park, viewpoint, historic; ≤12)  →  160 places
4. route(Mountain View → Millbrae) | near(viewpoint; ≤12)  →  0 places
5. route(Mountain View → San Jose Diridon) | near(park, historic; ≤12) | long_tail | diversify(station, 1) | limit(5)  →  3 places
6. route(Mountain View → Sunnyvale) | near(trailhead; ≤12)  →  0 places
```
Picks: Redwood Square *(discovered)*; Sons of San José *(discovered)*; Lytton Plaza *(discovered)*

## nvidia/nemotron-3.5-lightning · discover-program

25 tasks · 67 programs · passed 20 · 98/102 picks were returned by one of the task's programs · errors: {'near starts from stations': 2} · first → last program: {'-exclude': 2, '-diversify': 2, '-limit': 1, '+exclude': 5, '+diversify': 3, '+limit': 5, '+near': 4, '+long_tail': 3, '-long_tail': 1, '+rank': 1}

**disc-p0-meet** · meet · ✓ passed · 2 programs · 4/4 picks returned by a program
```
1. reach(24th St Mission; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
2. reach(Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  10 places
```
Picks: Paris Baguette *(discovered)*; Little free library *(discovered)*; Market Hall Bakery *(lookup)*; Marcus Books *(discovered)*

**disc-p0-outing** · outing · ✓ passed · 1 program · 5/5 picks returned by a program
```
1. reach(24th Street Mission; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th Street Mission, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Kid Power Park Community Garden *(discovered)*; Orpheum Building *(discovered)*; Little free library *(discovered)*; Paris Baguette *(discovered)*; San Francisco Deli & Wine *(discovered)*

**disc-p0-way_home** · way_home · ✓ passed · 1 program · 4/5 picks returned by a program
```
1. route(Palo Alto → 24th St Mission) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤12) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Palo Alto’s First Community House *(lookup)*; Fireside Books & More *(discovered)*; Morse’s Corners *(discovered)*; Andersen Bakery *(discovered)*; Suzanne’s Cake and Pastry *(discovered)*

**disc-p1-meet** · meet · ✓ passed · 1 program · 5/5 picks returned by a program
```
1. reach(Rockridge + Embarcadero; ≤30 min) | near(artwork, art_shop, gallery, cafe; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: John B. Williams *(discovered)*; Lanee Kefa Coffee *(discovered)*; Deegs Money Mural *(discovered)*; Lulu Cafe *(discovered)*; Powderface *(discovered)*

**disc-p1-outing** · outing · ✓ passed · 2 programs · 5/5 picks returned by a program
```
1. reach(Rockridge; ≤30 min) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Rockridge; ≤30 min) | near(gallery, art_shop, artwork, community_garden; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: John B. Williams *(discovered)*; Shifting Topographies *(discovered)*; Imagine *(discovered)*; Home *(discovered)*; 43rd and 44th Street Community Garden *(wrong_kind)*

**disc-p1-way_home** · way_home · ✓ passed · 3 programs · 3/3 picks returned by a program
```
1. route(Fruitvale → Lake Merritt) | near(artwork, art_shop, gallery, cafe; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 1) | limit(5)  →  2 places
2. route(Fruitvale → Lake Merritt) | near(artwork, art_shop, gallery, cafe; ≤10)  →  32 places
3. route(Fruitvale → Lake Merritt) | near(art_shop; ≤10)  →  0 places
```
Picks: Lanee Kefa Coffee *(discovered)*; Henry J. Kaiser Center for the Arts *(discovered)*; Anansi *(discovered)*

**disc-p2-meet** · meet · ✓ passed · 2 programs · 5/5 picks returned by a program
```
1. reach(Glen Park + MacArthur; ≤35 min)  →  25 places
2. reach(Glen Park + MacArthur; ≤35 min) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: 50 Beale Street Plaza *(discovered)*; Annie St Plaza *(discovered)*; Orpheum Theatre *(discovered)*; Victoria Theatre *(discovered)*; South Prescott Park *(discovered)*

**disc-p2-outing** · outing · ✓ passed · 1 program · 4/4 picks returned by a program
```
1. reach(Glen Park; ≤35 min) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Tara Street Park *(discovered)*; Kid Power Park *(discovered)*; Endgames Improv *(discovered)*; Strand Theatre *(discovered)*

**disc-p2-way_home** · way_home · ✗ answer · 7 programs · 3/3 picks returned by a program
```
1. route(16th Street Mission → Glen Park)  →  3 places
2. route(16th Street Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12)  →  24 places
3. route(16th Street Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  3 places
4. route(16th Street Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | limit(5)  →  3 places
5. route(16th Street Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | diversify(station, 1) | limit(5)  →  3 places
6. route(16th Street Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | limit(5)  →  3 places
7. route(16th Street Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(kind, 1) | limit(5)  →  3 places
```
Picks: Victoria Theatre *(lookup)*; Kid Power Park *(lookup)*; Roxie *(lookup)*

**disc-p3-meet** · meet · ✗ format · 1 program · 0/0 picks returned by a program
```
1. reach(San Mateo; ≤25 min) | near(cafe, market, library, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```

**disc-p3-outing** · outing · ✓ passed · 1 program · 5/5 picks returned by a program
```
1. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Big Boba *(discovered)*; The Juggler *(discovered)*; Beach Hut Deli *(discovered)*; Ha Tea Handmade *(discovered)*; Starbucks *(discovered)*

**disc-p3-way_home** · way_home · ✗ answer · 8 programs · 4/4 picks returned by a program
```
1. route(Palo Alto → San Mateo)  →  4 places
2. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10)  →  67 places
3. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  3 places
4. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | diversify(station, 1) | limit(5)  →  4 places
5. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  3 places
6. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | limit(5)  →  5 places
7. route(Palo Alto → San Mateo) | near(market; ≤10) | long_tail | exclude(near San Mateo, ≤10) | limit(5)  →  1 places
8. route(Palo Alto → San Mateo) | near(library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | limit(5)  →  3 places
```
Picks: Verve Coffe Roasters *(lookup)*; Palo Alto Farmer's Market *(lookup)*; Palo Alto Downtown Library *(lookup)*; The Juggler *(discovered)*

**disc-p4-meet** · meet · ✓ passed · 4 programs · 4/4 picks returned by a program
```
1. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, park; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, park; ≤12)  →  197 places
3. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, park; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 1) | limit(5)  →  5 places
4. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, park; ≤12) | limit(20)  →  20 places
```
Picks: Redwood Square *(discovered)*; Philz Coffee *(discovered)*; Coffeebar Sunnyvale *(discovered)*; Hong Kong Bakery and Cafe *(discovered)*

**disc-p4-outing** · outing · ✓ passed · 1 program · 5/5 picks returned by a program
```
1. reach(San Jose Diridon; ≤40 min) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Starbucks *(discovered)*; Tamien Park *(discovered)*; Coffeebar Sunnyvale *(discovered)*; Lucas Quad *(discovered)*; Philz Coffee *(discovered)*

**disc-p4-way_home** · way_home · ✗ answer · 2 programs · 3/4 picks returned by a program
```
1. reach(Mountain View; ≤60 min) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
2. reach(Mountain View; ≤60 min) | near(market, park, bike_shop, cafe; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(kind, 1) | limit(5)  →  4 places
```
Picks: Mountain View Farmer's Market *(lookup)*; Jackson Park *(lookup)*; Olympus Café & Bakery *(invented)*; Palo Alto Bicycles *(off_request)*

**disc-p5-meet** · meet · ✓ passed · 4 programs · 4/5 picks returned by a program
```
1. reach(Balboa Park + Lake Merritt; ≤30 min)  →  18 places
2. reach(Balboa Park + Lake Merritt; ≤30 min) | near(books, library, public_bookcase, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10)  →  108 places
3. reach(Balboa Park + Lake Merritt; ≤30 min) | near(books, library, public_bookcase, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 1) | limit(5)  →  5 places
4. reach(Balboa Park + Lake Merritt; ≤30 min) | near(books, library, public_bookcase, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10) | diversify(kind, 1) | limit(5)  →  4 places
```
Picks: Mechanics' Institute Library and Chess Room *(discovered)*; 34 Trinity Arts & News *(discovered)*; Michael Fine Art and Antiques *(discovered)*; Yerba Buena Gardens Conservatory (public bookcase) *(discovered)*; Friends Bookstore *(discovered)*

**disc-p5-outing** · outing · ✓ passed · 1 program · 4/4 picks returned by a program
```
1. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Glen Park Branch Library *(discovered)*; Mission Temporary Branch, San Francisco Public Library *(discovered)*; San Francisco Public Library - Main Library *(discovered)*; Far West Library for Educational Research and Development *(discovered)*

**disc-p5-way_home** · way_home · ✓ passed · 4 programs · 3/4 picks returned by a program
```
1. route(Montgomery St → Balboa Park) | near(library, books, public_bookcase, art_shop, viewpoint; ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
2. route(Montgomery St → Balboa Park) | near(library, books, public_bookcase, art_shop, viewpoint; ≤10) | diversify(kind, 1) | limit(5)  →  4 places
3. near(library; ≤10)  →  ✗ near starts from stations
4. route(Montgomery St → Balboa Park) | near(library; ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Salesforce Park Children’s Reading Room *(lookup)*; Erik Erikson Library *(discovered)*; Mission Temporary Branch, San Francisco Public Library *(discovered)*; Glen Park Branch Library *(discovered)*

**disc-p6-meet** · meet · ✓ passed · 2 programs · 5/5 picks returned by a program
```
1. reach(Montgomery St + Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Montgomery St + Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(walk) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Short Street Park *(discovered)*; Kid Power Park Community Garden *(discovered)*; Buddhist Association of America *(discovered)*; Orpheum Building *(discovered)*; Fox Oakland *(discovered)*

**disc-p6-outing** · outing · ✓ passed · 1 program · 4/4 picks returned by a program
```
1. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | exclude(near Downtown Berkeley, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Short Street Park *(discovered)*; Ohlone Greenway *(discovered)*; Fox Oakland *(discovered)*; Webb Block *(discovered)*

**disc-p6-way_home** · way_home · ✗ answer · 4 programs · 3/3 picks returned by a program
```
1. near(park, community_garden, trailhead, viewpoint, historic; ≤12)  →  ✗ near starts from stations
2. route(MacArthur → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12)  →  5 places
3. route(MacArthur → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(5)  →  1 places
4. route(MacArthur → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | limit(5)  →  5 places
```
Picks: Grove Shafter Park *(lookup)*; 43rd and 44th Street Community Garden *(lookup)*; Mosswood Community Garden *(lookup)*

**disc-p7-meet** · meet · ✓ passed · 3 programs · 4/4 picks returned by a program
```
1. reach(Redwood City; ≤35 min) | near(market, cafe, bakery, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Palo Alto; ≤30 min) | near(market, cafe, bakery, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | exclude(near Sunnyvale, ≤10) | diversify(station, 1) | limit(5)  →  5 places
3. reach(Mountain View; ≤35 min) | near(market, cafe, bakery, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | exclude(near Sunnyvale, ≤10) | exclude(near California Avenue, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Historic Adobe Building *(discovered)*; Coffeebar Sunnyvale *(discovered)*; Kona Island Coffee *(discovered)*; Palo Alto’s First Community House *(discovered)*

**disc-p7-outing** · outing · ✓ passed · 2 programs · 3/3 picks returned by a program
```
1. reach(Redwood City; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Redwood City; ≤35 min) | near(market; ≤10) | exclude(near Redwood City, ≤10) | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Belmont Farmer's Market *(discovered)*; Burlingame Fresh Market *(discovered)*; Palo Alto Farmer's Market *(discovered)*

**disc-p8-meet** · meet · ✓ passed · 4 programs · 5/5 picks returned by a program
```
1. reach(Mountain View + Redwood City; ≤35 min) | near(park, historic, library, bike_shop, books; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
2. reach(Mountain View + Redwood City; ≤35 min) | near(park, historic, library, bike_shop, books; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
3. reach(Mountain View + Redwood City; ≤35 min) | near(park, historic, library, bike_shop, books; ≤12) | exclude(near Mountain View, ≤10) | rank(walk) | diversify(station, 1) | limit(5)  →  5 places
4. reach(Mountain View + Redwood City; ≤35 min) | near(library; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
```
Picks: Menlo Park Central Library *(discovered)*; Fireside Books & More *(lookup)*; Jerry Bowden Park *(discovered)*; Palo Alto’s First Community House *(discovered)*; Summit Bicycles *(discovered)*

**disc-p8-outing** · outing · ✓ passed · 5 programs · 4/4 picks returned by a program
```
1. reach(Mountain View; ≤35 min) | near(park, historic; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Mountain View; ≤35 min) | near(park, historic, books, bike_shop; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
3. reach(Mountain View; ≤35 min) | near(park, historic, viewpoint; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
4. reach(Mountain View; ≤35 min)  →  23 places
5. reach(Mountain View; ≤35 min) | near(park, historic; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  10 places
```
Picks: Redwood Square *(discovered)*; First Train *(discovered)*; Lawrence Station Community *(discovered)*; Uncle Jim’s Cabin *(discovered)*

## qwen/qwen4-35b-a3b · discover-loop

25 tasks · 152 programs · passed 21 · 119/120 picks were returned by one of the task's programs · errors: {'exclude needs names or near_station': 1, 'near starts from stations': 3, 'a program is a non-empty list of steps': 2, 'unknown kind(s)': 1, 'no rail path from San Jose Diridon Caltrain to Gilroy Caltra': 1, 'station not found': 1} · first → last program: {'+from': 2, '-exclude': 5, '-diversify': 5, '-route': 5, '-limit': 1, '+rank': 6, '+exclude': 2, '+diversify': 1, '+near': 1, '+route': 4, '+limit': 3, '-from': 1, '+reach': 3, '-long_tail': 1, '+long_tail': 1, '-rank': 3, '-reach': 2}

**disc-p0-meet** · meet · ✓ passed · 9 programs · 5/5 picks returned by a program
> Let me organize the problem. The user lives near the 24th St/Mission BART station. Friend lives near Rockridge BART. Each travels up to 35 minutes by rail. They're looking for a Saturday meeting spot roughly midway between Rockridge and 24th St (both on BART: Rockridge, then through MacArthur, Oakdale... and down to 12th St/Oakland, 19th St, 24th St Mission). Actually, the BART line goes: Rockridge – MacArthur – Oakd…
```
1. route(Rockridge → 24th St Mission) | near(books, community_garden, bakery, public_bookcase, historic; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | limit(25)  →  22 places
2. from(Downtown Berkeley) | near(historic, community_garden, viewpoint, museum; ≤12) | rank(walk)  →  22 places
3. reach(Rockridge + 24th St Mission; ≤35 min)  →  26 places
4. from(19th Street Oakland) | near(books, public_bookcase, community_garden, bakery; ≤12)  →  11 places
5. from(12th Street / Oakland City Center) | near(books, public_bookcase, community_garden, bakery; ≤12)  →  21 places
6. from(Lake Merritt) | near(park, viewpoint, historic, community_garden, bakery, books; ≤12)  →  24 places
7. route(Rockridge → 24th Street / Mission) | near(community_garden; ≤12) | exclude(near 24th Street / Mission, ≤10) | limit(12)  →  10 places
8. from(West Oakland) | near(books, bakery, historic, community_garden, viewpoint; ≤12)  →  3 places
9. from(Lake Merritt) | near(viewpoint, artwork, trailhead, market; ≤12)  →  17 places
```
Picks: Lake Merritt Channel Park *(wrong_kind)*; Marcus Books *(discovered)*; Bibliomania *(discovered)*; 7th Street Historic District *(discovered)*; Berkeley Historical Society *(wrong_kind)*

**disc-p0-outing** · outing · ✓ passed · 5 programs · 5/5 picks returned by a program
> Let me think. User lives near Mission BART (24th St). Up to 35 min by ride. Likes: books, public bookcases, community gardens, historic places, bakeries. Walk within 12 min of station. Hasn't tried some direction yet. Friday: 30 min ride in unexplored directions — directions tried: Palo Alto (south), Berkeley (east, through the tube). Untested directions: East Bay from Mission (Daly City, West Oakland, MacArthur?), o…
```
1. reach(24th St Mission; ≤35 min) | near(community_garden, bakery, historic; ≤12) | diversify(station, 2) | limit(25)  →  25 places
2. reach(24th St Mission; ≤35 min) | near(books, public_bookcase, historic; ≤12) | diversify(station, 2) | limit(25)  →  25 places
3. route(24th St Mission → Daly City) | near(community_garden, bakery, historic, books; ≤12) | exclude(near 24th Street / Mission, ≤10) | diversify(station, 2) | limit(15)  →  6 places
4. reach(West Oakland + 12th St Oakland + Fruitvale + MacArthur; ≤10 min) | near(community_garden, bakery, historic, books; ≤12) | diversify(station, 2) | limit(20)  →  12 places
5. reach(19th Street Oakland + Fruitvale + Lake Merritt; ≤8 min) | near(park, trailhead, community_garden, viewpoint; ≤12) | diversify(station, 2) | limit(15)  →  8 places
```
Picks: Marcus Books *(discovered)*; Samm/Dalton/Cooper Mansion and Cooper Brothers Grocery *(discovered)*; Fox Oakland *(discovered)*; Delicias Bakery *(discovered)*; Buddhist Association of America *(discovered)*

**disc-p0-way_home** · way_home · ✓ passed · 4 programs · 5/5 picks returned by a program
> Let me try making a hypothesis. The user lives near 24th St Mission BART, and comes home from Palo Alto Caltrain on Tuesday. They want to get off at a station along the way and find a historic site, community garden, books, bakery, etc. within a 12-minute walk. They like creeks and buried waterways.  Caltrain stations between Palo Alto andSF: California Ave, San Antonio, Menlo Park, Athletic Club? (not a station), Be…
```
1. route(Palo Alto → 24th St Mission)  →  14 places
2. route(Palo Alto → 24th St Mission) | near(historic, library, community_garden; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | rank(walk)  →  16 places
3. route(Palo Alto → 24th St Mission) | near(bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | rank(walk)  →  17 places
4. route(Palo Alto → 24th St Mission) | near(park, trailhead, viewpoint, community_garden; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | rank(walk)  →  24 places
```
Picks: Little River Park *(wrong_kind)*; Geneva Community Garden *(discovered)*; Historic El Camino Real *(discovered)*; Tanforan Memorial *(discovered)*; Glen Park Branch Library *(wrong_kind)*

**disc-p1-meet** · meet · ✓ passed · 8 programs · 5/5 picks returned by a program
> Let me think. The user wants a midpoint between Rockridge (Rockridge BART) and Embarcadero BART, both within 30 min of ride. Candidates: 12th St Oakland City Center, 19th St Oak Oakland Estuary, Lake Merritt, MacArthur, Coliseum? No — midpoint between Rockridge and Embarcadero: 12th St, 19th St, Lake Merritt are all on that line. Also Balboa Park? That's further south.  Constraints: ≤10 min walk from station, exclude…
```
1. from(Lake Merritt) | near(gallery, artwork, art_shop, cafe; ≤10)  →  27 places
2. from(12th St Oakland City Center) | near(gallery, artwork, art_shop, cafe; ≤10)  →  83 places
3. from(19th St Oakland Estuary) | near(gallery, artwork, art_shop, cafe; ≤10)  →  73 places
4. from(MacArthur) | near(gallery, artwork, art_shop, cafe; ≤10)  →  6 places
5. route(Rockridge → 12th St Oakland City Center) | near(gallery; ≤10) | limit(4)  →  4 places
6. route(Embarcadero → 12th St Oakland City Center) | near(art_shop, gallery; ≤10) | limit(4)  →  4 places
7. route(Rockridge → 19th St Oakland Estuary) | near(artwork; ≤10) | rank(walk) | limit(5)  →  5 places
8. route(Embarcadero → 19th St Oakland Estuary) | near(gallery; ≤10) | limit(4)  →  4 places
```
Picks: Pro Arts Gallery *(discovered)*; Wolfe Pack Studios *(discovered)*; Oakstop Gallery *(discovered)*; Our Liberation *(discovered)*; Henry J. Kaiser Center for the Arts *(discovered)*

**disc-p1-outing** · outing · ✓ passed · 5 programs · 5/5 picks returned by a program
> Hypotheses: 1. Murals/artworks along the BART lines reachable from Rockridge — artworks near Fruitvale/12th St Oakland (their daily commute) could reveal mural production... but they want to see how shows and walls are made — print shops, artist-run spaces. 2. Print shops/art shops within 30 minutes of Rockridge near galleries. 3. Museums with conservation/production spaces (e.g., printmaking studios), near BART line…
```
1. reach(Rockridge; ≤30 min) | near(gallery, artwork, art_shop; ≤10) | exclude(near Rockridge, ≤10) | long_tail | rank(total) | diversify(station, 2) | limit(15)  →  15 places
2. reach(Rockridge; ≤30 min) | near(museum, gallery; ≤10) | exclude(near Rockridge, ≤10) | rank(total) | diversify(station, 2) | limit(15)  →  15 places
3. reach(Rockridge; ≤30 min) | near(gallery, art_shop, museum, community_garden; ≤10) | exclude(near Rockridge, ≤10) | rank(fame) | diversify(station, 1) | limit(15)  →  15 places
4. reach(12th Street / Oakland City Center + West Oakland + Fruitvale; ≤8 min) | near(gallery, art_shop, cafe, museum; ≤10) | exclude(near Rockridge, ≤10) | long_tail | rank(total) | diversify(station, 2) | limit(12)  →  8 places
5. reach(Rockridge; ≤30 min) | near(gallery; ≤7) | exclude(4 names) | long_tail | rank(ride) | limit(8)  →  8 places
```
Picks: The Crucible *(discovered)*; Wolfe Pack Studios *(discovered)*; Oakstop Gallery *(discovered)*; Et al. Gallery and Bookshop *(discovered)*; Underpainting Collective *(discovered)*

**disc-p1-way_home** · way_home · ✓ passed · 8 programs · 5/5 picks returned by a program
> Let me think. The user lives near Rockridge BART, works at Fruitvale BART (hospital ward in Oakland), rides Mon/Wed/Fri nights, Saturday print shop open studio at Ashby BART. They want to watch someone making something (printmaking, painting, framing) — a studio, art shop, print shop, makerspace near a station between Fruitvale and Rockridge, within a 10 min walk.  Hypotheses: 1. Near Fruitvale or 12th St Oakland / M…
```
1. route(Fruitvale → Rockridge) | near(art_shop, hackerspace, gallery, cafe; ≤10) | exclude(0 names)  →  ✗ exclude needs names or near_station
2. route(Fruitvale → Rockridge) | near(artwork, historic, community_garden, public_bookcase; ≤10) | long_tail  →  104 places
3. reach(Fruitvale; ≤10 min) | near(art_shop, gallery, museum, stage, cinema; ≤10) | exclude(near Rockridge, ≤10)  →  48 places
4. reach(Fruitvale; ≤8 min) | near(art_shop, hackerspace, coworking, library, market; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 1) | limit(12)  →  4 places
5. route(Fruitvale → Rockridge) | near(artwork, gallery; ≤10) | exclude(near Rockridge, ≤10) | rank(walk) | diversify(kind, 4) | limit(14)  →  8 places
6. reach(Fruitvale; ≤8 min) | near(cafe, bakery; ≤8) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  5 places
7. reach(Rockridge; ≤6 min) | near(art_shop, gallery, artwork, museum, trailhead; ≤10) | exclude(near Rockridge, ≤10) | rank(walk) | limit(14)  →  14 places
8. near(gallery, art_shop, artwork, historic, cafe; ≤10)  →  ✗ near starts from stations
```
Picks: Oakstop Gallery *(discovered)*; Pro Arts Gallery *(discovered)*; John B. Williams *(discovered)*; United Nations Mural *(discovered)*; Adeline Gallery *(off_request)*

**disc-p2-meet** · meet · ✓ passed · 7 programs · 4/4 picks returned by a program
> Let me think. The person: Glen Park BART is home, likes cinema, stage, parks, viewpoints, dawn/dusk. Friend is at MacArthur BART. Meet somewhere equidistant, outdoors at dusk, then indoors to watch something (cinema/theater). Max 35-min ride each. Walk max 12 min.  Geography: Glen Park is in the south, MacArthur in the north (Oakland). Midpoint... BART lines: MacArthur is on the Richmond–Millbrae line. Glen Park is a…
```
1. route(Glen Park → Powell Street) | near(park, viewpoint, cinema, stage; ≤12)  →  67 places
2. route(Glen Park → 16th Street Mission) | near(park, viewpoint, cinema; ≤12)  →  17 places
3. route(MacArthur → Powell Street) | route(MacArthur → 16th Street Mission)  →  9 places
4. route(Glen Park → Powell Street) | near(viewpoint, park; ≤12) | rank(walk) | diversify(kind, 2)  →  2 places
5. route(Glen Park → Powell Street) | near(cinema, stage; ≤12) | rank(walk) | diversify(kind, 3)  →  6 places
6. route(Glen Park → Powell Street) | near(viewpoint; ≤12) | rank(walk) | limit(10)  →  0 places
7. route(Glen Park → Civic Center / UN Plaza) | near(park, viewpoint; ≤12) | rank(walk) | limit(10)  →  10 places
```
Picks: Civic Center Plaza *(discovered)*; Turk-Hyde Mini Park *(discovered)*; Orpheum Theatre *(discovered)*; Victoria Theatre *(discovered)*

**disc-p2-outing** · outing · ✓ passed · 6 programs · 5/5 picks returned by a program
> Let me think about this person: cinema usher in the Mission, downtown on Saturdays. Early mornings, quiet hours. Lives near Glen Park BART. Can ride up to 35 minutes from Glen Park BART. Likes cinema, stage, park, viewpoint. Walk from station ≤12 min. Already knows places within 10-min walk of Glen Park (e.g., BART plaza park? Glen Canyon Park? Glen Park has Glen Canyon). Exclusions: places near Glen Park within 10-m…
```
1. [ | { | " | o | p | " | : |   | " | r | e | a | c | h | " | , |   | " | f | r | o | m | " | : |   | [ | " | G | l | e | n |   | P | a | r | k |   | B | A | R | T | " | ] | , |   | " | m | a | x | _ | m | i | n | u | t | e | s | " | : |   | 3 | 5 | } | , |   | { | " | o | p | " | : |   | " | n | e | a | r | " | , |   | " | k | i | n | d | s | " | : |   | [ | " | v | i | e | w | p | o | i | n | t | " | , |   | " | p | a | r | k | " | ] | , |   | " | m | a | x | _ | w | a | l | k | " | : |   | 1 | 2 | } | , |   | { | " | o | p | " | : |   | " | e | x | c | l | u | d | e | " | , |   | " | n | e | a | r | _ | s | t | a | t | i | o | n | " | : |   | " | G | l | e | n |   | P | a | r | k |   | B | A | R | T | " | , |   | " | m | a | x | _ | w | a | l | k | " | : |   | 1 | 0 | } | , |   | { | " | o | p | " | : |   | " | d | i | v | e | r | s | i | f | y | " | , |   | " | b | y | " | : |   | " | s | t | a | t | i | o | n | " | , |   | " | p | e | r | " | : |   | 1 | } | , |   | { | " | o | p | " | : |   | " | r | a | n | k | " | , |   | " | b | y | " | : |   | " | r | i | d | e | " | } | , |   | { | " | o | p | " | : |   | " | l | i | m | i | t | " | : |   | 8 | } | ]  →  ✗ a program is a non-empty list of steps
2. [ | { | " | o | p | " | : |   | " | r | e | a | c | h | " | , |   | " | f | r | o | m | " | : |   | [ | " | G | l | e | n |   | P | a | r | k |   | B | A | R | T | " | ] | , |   | " | m | a | x | _ | m | i | n | u | t | e | s | " | : |   | 3 | 5 | } | , |   | { | " | o | p | " | : |   | " | n | e | a | r | " | , |   | " | k | i | n | d | s | " | : |   | [ | " | s | t | a | g | e | " | , |   | " | c | i | n | e | m | a | " | , |   | " | h | i | s | t | o | r | i | c | " | ] | , |   | " | m | a | x | _ | w | a | l | k | " | : |   | 1 | 2 | } | , |   | { | " | o | p | " | : |   | " | e | x | c | l | u | d | e | " | , |   | " | n | e | a | r | _ | s | t | a | t | i | o | n | " | : |   | " | G | l | e | n |   | P | a | r | k |   | B | A | R | T | " | , |   | " | m | a | x | _ | w | a | l | k | " | : |   | 1 | 0 | } | , |   | { | " | o | p | " | : |   | " | l | o | n | g | _ | t | a | i | l | " | } | , |   | { | " | o | p | " | : |   | " | d | i | v | e | r | s | i | f | y | " | , |   | " | b | y | " | : |   | " | s | t | a | t | i | o | n | " | , |   | " | p | e | r | " | : |   | 1 | } | , |   | { | " | o | p | " | : |   | " | l | i | m | i | t | " | : |   | 8 | } | ]  →  ✗ a program is a non-empty list of steps
3. from(Glen Park) | reach(Glen Park; ≤35 min) | near(viewpoint, park; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | rank(ride) | limit(None)  →  10 places
4. from(Glen Park) | reach(Glen Park; ≤35 min) | near(stage, cinema, historic; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  8 places
5. from(Glen Park) | reach(Glen Park; ≤35 min) | near(viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | rank(total) | limit(8)  →  2 places
6. from(Glen Park) | reach(Glen Park; ≤35 min) | near(cinema; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  8 places
```
Picks: Pacific Film Archive Theater *(discovered)*; Orinda Theatre *(discovered)*; Diego Rivera Theatre *(discovered)*; Orpheum Building *(wrong_kind)*; Bay Bridge and Treasure Island Viewpoint *(discovered)*

**disc-p2-way_home** · way_home · ✓ passed · 8 programs · 5/5 picks returned by a program
> Let me understand the request. The user lives near Glen Park BART and works at the Mission (16th Street / Mission BART) Tuesday–Friday nights, and downtown (Powell Street BART) on Saturdays. The way home is from 16th Street / Mission to Glen Park. They want a place where, after locking up, they can step off somewhere and watch a single block shift from the dinner-crowd crowd to the late-night crowd. Outdoors if weath…
```
1. route(16th Street Mission → Glen Park) | near(park, viewpoint, bench; ≤12) | exclude(near Glen Park, ≤10) | rank(walk) | diversify(station, 2)  →  ✗ unknown kind(s): ['bench']
2. near(park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | rank(walk)  →  ✗ near starts from stations
3. near(park, viewpoint; ≤12) | rank(walk)  →  ✗ near starts from stations
4. route(16th Street Mission → Glen Park) | near(park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | rank(walk) | diversify(station, 2)  →  6 places
5. from(16th Street Mission) | near(park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | rank(walk)  →  5 places
6. from(Powell Street) | near(park, viewpoint; ≤12) | rank(walk)  →  7 places
7. route(16th Street Mission → Glen Park) | near(viewpoint, outdoors, stage, cinema, market; ≤12) | exclude(near Glen Park, ≤10) | rank(walk)  →  13 places
8. from(24th Street Mission) | near(park, viewpoint, outdoors, cafe; ≤12) | exclude(near Glen Park, ≤10) | rank(walk)  →  33 places
```
Picks: Kid Power Park *(lookup)*; In Chan Kaajal Park *(lookup)*; Juri Commons *(discovered)*; Parque Niños Unidos *(discovered)*; Boeddeker Park *(off_request)*

**disc-p3-meet** · meet · ✗ answer · 4 programs · 5/5 picks returned by a program
> Let me think. The user lives near San Mateo Caltrain, works at Palo Alto Caltrain, library at Burlingame. Friend lives near Daly City BART. Each travels up to 25 minutes. BART and Caltrain only, connect at Millbrae. Likes libraries, cafés, markets, artwork. Within 10-minute walk from a station. Places within a 10-minute walk of San Mateo already known.  Request: meeting place easy for both to reach, with coffee and a…
```
1. reach(Millbrae + Millbrae; ≤0 min) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(kind, 2) | limit(10)  →  0 places
2. reach(Millbrae; ≤15 min) | near(artwork, market, cafe, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(12)  →  12 places
3. reach(Millbrae; ≤20 min) | near(market, library, public_bookcase, gallery, historic; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(10)  →  10 places
4. reach(Daly City; ≤25 min) | near(cafe, artwork, market, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(10)  →  10 places
```
Picks: Prometheus Gives Fire To Man *(off_request)*; Peet's Coffee *(off_request)*; Starbucks *(discovered)*; Tanforan Memorial *(wrong_kind)*; Peninsula Art Studio *(wrong_kind)*

**disc-p3-outing** · outing · ✓ passed · 4 programs · 5/5 picks returned by a program
> Let's think. User: lives near San Mateo Caltrain, works at Palo Alto Caltrain, works at Burlingame Caltrain on Saturdays. Up to 25 min ride from San Mateo. Likes libraries, cafes, markets, artwork. Walks up to 10 min from a station. Wants to know what's being built behind the fence and who decided — so development, construction, murals, markets, places to read up. Free afternoon within usual commute range.  Hypothese…
```
1. reach(San Mateo; ≤25 min) | near(library, market; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | rank(ride) | limit(8)  →  8 places
2. reach(San Mateo; ≤25 min) | near(artwork, gallery; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | rank(ride) | limit(8)  →  8 places
3. reach(San Mateo; ≤25 min) | near(historic, cafe; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | rank(ride) | limit(8)  →  8 places
4. route(San Mateo → Redwood City) | near(library, market, artwork, cafe, historic; ≤10) | diversify(kind, 1) | rank(walk) | limit(8)  →  4 places
```
Picks: San Mateo County Law Library *(discovered)*; Belmont Farmer's Market *(discovered)*; Laurel Street Arts *(wrong_kind)*; The Juggler *(discovered)*; Potrero Branch Library *(discovered)*

**disc-p3-way_home** · way_home · ✗ answer · 4 programs · 5/5 picks returned by a program
> Let me think. The person wants to know about construction, redevelopment, what's being built behind fences. They like markets, murals/artwork, libraries, cafés. Walk ≤10 min from station. Commute Palo Alto → San Mateo, plus Burlingame on Saturdays. Excludes places within 10-min walk of San Mateo Caltrain (home).  Hypotheses: 1. Mural/artwork along the Peninsula corridor (Menlo Park, Redwood City, San Carlos, Burlinga…
```
1. reach(Palo Alto; ≤30 min) | near(artwork, market; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(15)  →  15 places
2. reach(Palo Alto; ≤30 min) | near(historic; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(12)  →  12 places
3. reach(Palo Alto; ≤30 min) | near(library, books, cafe; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(12)  →  12 places
4. reach(Palo Alto; ≤20 min) | near(library, public_bookcase, gallery, market, books; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(15)  →  15 places
```
Picks: Bloom *(off_request)*; First Train *(wrong_kind)*; Fireside Books & More *(wrong_kind)*; Laurel Street Arts *(wrong_kind)*; The Juggler *(discovered)*

**disc-p4-meet** · meet · ✓ passed · 3 programs · 5/5 picks returned by a program
> Let me think. This person is near Diridon (San Jose Diridon Caltrain), friend near California Avenue Caltrain. They want a place they can both reach (each up to 40 min by rail), where they can eat (cafe/market), and sit in a neighbourhood gathering spot (park/plaza). Walking max 12 min from station. They like market, cafe, bike shop, park.  They already know places within a 10-minute walk of Diridon station.  They wa…
```
1. reach(San Jose Diridon + California Ave; ≤40 min) | near(cafe, market, bakery; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(total) | diversify(station, 1) | limit(8)  →  8 places
2. reach(San Jose Diridon + California Ave; ≤40 min) | near(park, historic, viewpoint, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(walk) | diversify(station, 1) | limit(8)  →  8 places
3. reach(San Jose Diridon + California Ave; ≤40 min) | near(park, market; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(total) | diversify(station, 1) | limit(8)  →  8 places
```
Picks: Lytton Plaza *(discovered)*; Philz Coffee *(discovered)*; Mountain View Farmer's Market *(discovered)*; Merrill Street Plaza *(discovered)*; Jerry Bowden Park *(lookup)*

**disc-p4-outing** · outing · ✓ passed · 10 programs · 5/5 picks returned by a program
> Let me think. Person lives near Diridon, rides up to 40 min from Diridon, walks at most 12 min from station. Wants Sunday morning: long path/climb, and a place people clearly spend whole morning (market, park corner). Curiosity: who decides where people gather.  Hypotheses: 1. Markets/cafe near stations up the peninsula line (e.g., Sunnyvale, Mountain View, Santa Clara) — places people gather Sunday morning. 2. Parks…
```
1. route(San Jose Diridon → Redwood City) | near(market, park; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(ride)  →  18 places
2. route(San Jose Diridon → Millbrae) | reach(Millbrae; ≤20 min) | near(market, park, viewpoint; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(total)  →  49 places
3. route(San Jose Diridon → Gilroy) | near(park, trailhead, peak; ≤12) | exclude(near San Jose Diridon, ≤10)  →  ✗ no rail path from San Jose Diridon Caltrain to Gilroy Caltrain in the 07-10 weekday timeta
4. reach(San Jose Diridon; ≤40 min) | near(trailhead, peak, viewpoint, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 1) | rank(fame)  →  18 places
5. reach(San Jose Diridon; ≤40 min) | near(market, cafe; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | rank(fame)  →  32 places
6. reach(San Jose Diridon; ≤40 min) | near(trailhead, peak, viewpoint; ≤12) | rank(walk)  →  0 places
7. reach(San Jose Diridon; ≤40 min) | near(market; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(ride)  →  7 places
8. reach(San Jose Diridon; ≤40 min) | near(park, viewpoint; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | rank(ride)  →  17 places
9. reach(San Jose Diridon; ≤40 min) | near(cafe, market, bike_shop; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(kind, 2) | rank(ride)  →  6 places
10. route(San Jose Diridon → Redwood City) | near(cafe, park, market; ≤12) | rank(fame)  →  81 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Lytton Plaza *(discovered)*; Tower Well park *(discovered)*; Little River Park *(discovered)*; Philz Coffee *(discovered)*

**disc-p4-way_home** · way_home · ✗ answer · 4 programs · 4/5 picks returned by a program
> Let me think. The person lives near San Jose Diridon, works on Tuesday at Mountain View (bike workshop), and comes home from Mountain View to Diridon. They want places within a 12-minute walk from a station, on the route (Mountain View → Diridon, possibly via BART/Caltrain), with crowd-formation themes: markets, cafés, parks, viewpoints, trails. They already know places within a 10-minute walk of Diridon.  Plan: sear…
```
1. reach(Mountain View; ≤30 min) | near(market, cafe, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(10)  →  10 places
2. reach(Mountain View; ≤30 min) | near(community_garden, public_bookcase, viewpoint, bike_shop; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(10)  →  10 places
3. reach(Mountain View; ≤25 min) | near(market; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(10)  →  6 places
4. reach(Mountain View; ≤25 min) | near(park, historic; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 1) | limit(10)  →  10 places
```
Picks: California Avenue Farmer's Market *(off_request)*; Red Square *(invented)*; Coffeebar Sunnyvale *(off_request)*; Forge Garden *(wrong_kind)*; Kona Island Coffee *(off_request)*

**disc-p5-meet** · meet · ✓ passed · 5 programs · 5/5 picks returned by a program
> Let me think. The user lives near Balboa Park BART (SF). Friend near Lake Merritt BART (Oakland). They want places "in between" — but BART from SF to Oakland crosses via transbay tube. They can ride BART up to 30 min each. So midpoint is roughly... Balboa Park to Lake Merritt is a few stops. In between: 12th St Oaklan, MacArthur? Actually "in between" places they can meet: mid-points between Balboa Park and Lake Merr…
```
1. from(12th St Oakland) | from(19th St Oakland) | near(books, art_shop, gallery, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | rank(walk) | diversify(kind, 2) | limit(10)  →  7 places
2. from(Civic Center) | from(16th St Mission) | from(Glen Park) | near(library, books; ≤10) | exclude(near Balboa Park, ≤10) | rank(walk) | limit(8)  →  1 places
3. from(12th St Oakland) | from(19th St Oakland) | near(viewpoint, park, historic; ≤10) | rank(walk) | limit(6)  →  6 places
4. from(Lake Merritt) | from(12th St Oakland) | near(viewpoint, park, viewpoint; ≤10) | rank(walk) | diversify(station, 2) | limit(6)  →  2 places
5. from(12th St Oakland) | near(library, books; ≤10) | rank(walk) | limit(6)  →  6 places
```
Picks: Bibliomania *(discovered)*; Oakstop Gallery *(wrong_kind)*; First Amendment (1AM Gallery) *(discovered)*; Fox Square *(wrong_kind)*; Glen Park Branch Library *(discovered)*

**disc-p5-outing** · outing · ✓ passed · 2 programs · 4/4 picks returned by a program
> Let me think about this. User lives near Balboa Park BART. Wants two (3–5) places of the same type, far enough apart that they "feel like different towns," where they can walk in and see what each holds and who uses it — i.e., libraries, especially branch libraries. Curiosity: comparing two branch libraries — are the books the same, or are they different conceptions of what a library is for?  Plan: Hypotheses: 1. Two…
```
1. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | rank(ride) | diversify(station, 1) | limit(20)  →  13 places
2. route(Balboa Park → Richmond) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 1) | limit(10)  →  10 places
```
Picks: Mission Temporary Branch, San Francisco Public Library *(discovered)*; César E. Chávez Branch Oakland Public Library *(discovered)*; Burlingame Public Library *(discovered)*; Mechanics' Institute Library and Chess Room *(discovered)*

**disc-p5-way_home** · way_home · ✓ passed · 2 programs · 5/5 picks returned by a program
> The person is asking for places along the Montgomery St → Balboa Park BART route that they can stop by on their way home from the bakery — libraries, public bookcases, reading rooms, bulletin boards — so they can compare with the branch libraries near Balboa Park. Let's explore.  Hypotheses: 1. Libraries / bookcases near stations on the downtown side (Montgomery, Powells St?, 12th St, Civic Center, Glen Park). 2. Lib…
```
1. route(Montgomery Street → Balboa Park) | near(library, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | rank(ride) | diversify(station, 2)  →  12 places
2. route(Montgomery Street → Balboa Park) | near(books, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10) | rank(total) | diversify(station, 2)  →  10 places
```
Picks: Glen Park Branch Library *(discovered)*; Mission Temporary Branch, San Francisco Public Library *(discovered)*; Prelinger Library *(discovered)*; Mechanics' Institute Library and Chess Room *(lookup)*; Little free library *(discovered)*

**disc-p6-meet** · meet · ✓ passed · 6 programs · 4/4 picks returned by a program
> Let's understand the situation. User: lives near Downtown Berkeley BART. Works at MacArthur BART (Temescal), community garden near Ashby. Birdwatching at the Marina... actually the marina is in Sausalito? "Edge of the Marina" — might be the Embarcadero. Friend: Montgomery St BART. Both ride at most 30 minutes. Wants a midpoint where they can walk somewhere green and then sit and take in the view. Also curious about "…
```
1. reach(Downtown Berkeley; ≤16 min) | near(park, viewpoint, trailhead; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(6)  →  6 places
2. reach(Montgomery Street; ≤16 min) | near(park, viewpoint, trailhead; ≤12) | diversify(station, 1) | limit(6)  →  6 places
3. route(Downtown Berkeley → Montgomery Street) | near(park, viewpoint, trailhead, historic; ≤12) | diversify(station, 2) | limit(8)  →  8 places
4. route(Downtown Berkeley → MacArthur) | near(park, community_garden, historic, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(6)  →  3 places
5. route(19th Street Oakland → 12th Street / Oakland City Center) | near(park, viewpoint, historic, trailhead; ≤12) | diversify(station, 2) | limit(8)  →  4 places
6. reach(Downtown Berkeley; ≤10 min) | near(park, trailhead, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | rank(walk) | limit(8)  →  8 places
```
Picks: Henry J. Kaiser Memorial Park *(discovered)*; Ohlone Greenway *(discovered)*; Grove Shafter Park *(discovered)*; West Street Pathway *(discovered)*

**disc-p6-outing** · outing · ✓ passed · 6 programs · 5/5 picks returned by a program
> The person lives near Downtown Berkeley BART, works at Temescal (MacArthur), has a garden at Ashby, and birdwatching at the Marina. They're curious about remnants of green space between stations (weird — that's their everyday observation). Main requests: on a free afternoon, take a long ride in some direction, find the least-maintained green spots near stations with paths long enough to feel like they've left the cit…
```
1. reach(Downtown Berkeley; ≤30 min) | near(park, trailhead, viewpoint, peak, historic; ≤12) | exclude(near Downtown Berkeley, ≤10) | long_tail | diversify(station, 2) | rank(total) | limit(25)  →  25 places
2. reach(Downtown Berkeley; ≤30 min) | near(park, trailhead, viewpoint, peak; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | rank(ride) | limit(20)  →  20 places
3. reach(Downtown Berkeley; ≤30 min) | near(trailhead, peak, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(25)  →  3 places
4. reach(Downtown Berkeley; ≤30 min) | near(park, historic, community_garden; ≤12) | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(30)  →  30 places
5. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden; ≤12) | exclude(near Downtown Berkeley, ≤10) | long_tail | diversify(station, 1) | limit(30)  →  26 places
6. reach(Downtown Berkeley; ≤30 min) | near(historic; ≤12) | exclude(near Downtown Berkeley, ≤10) | long_tail | diversify(station, 1) | limit(30)  →  18 places
```
Picks: De La Veaga Trailhead *(discovered)*; Bay Bridge and Treasure Island Viewpoint *(discovered)*; Horner's Hill *(wrong_kind)*; Fox Creek Park *(discovered)*; Ohlone Greenway *(discovered)*

**disc-p6-way_home** · way_home · ✗ answer · 9 programs · 4/4 picks returned by a program
> Let me think. This person lives near Downtown Berkeley BART, works at MacArthur BART (Temescal), and is active at Ashby BART. They want to see green patches along the return route from MacArthur to Downtown Berkeley — MacArthur, Rockridge, Piedmont, North Berkeley, Downtown Berkeley. But they already know places within a 10-minute walk of their home station (Downtown Berkeley). So we should focus on stations between …
```
1. route(MacArthur → Downtown Berkeley) | near(park, trailhead, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(10)  →  4 places
2. route(MacArthur → Downtown Berkeley) | near(park, trailhead, viewpoint, historic; ≤12) | long_tail | diversify(station, 2) | limit(10)  →  6 places
3. route(MacArthur → Downtown Berkeley) | near(park, trailhead, viewpoint, peak, community_garden; ≤12) | exclude(near Downtown Berkeley, ≤10) | limit(15)  →  10 places
4. route(MacArthur → Downtown Berkeley) | near(park, trailhead, viewpoint, peak; ≤12) | exclude(near Downtown Berkeley, ≤10) | exclude(3 names) | rank(walk) | limit(12)  →  2 places
5. reach(MacArthur; ≤6 min) | near(park, trailhead, viewpoint, peak, historic, community_garden; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(12)  →  12 places
6. from(Rockridge) | near(park, trailhead, viewpoint, peak, historic; ≤12) | limit(10)  →  5 places
7. from(19th Street Oakland) | near(park, trailhead, viewpoint, peak, historic, community_garden; ≤12) | limit(10)  →  10 places
8. reach(MacArthur; ≤6 min) | near(trailhead, viewpoint, peak; ≤12) | limit(10)  →  0 places
9. reach(MacArthur; ≤6 min) | near(park, community_garden, trailhead, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | exclude(5 names) | diversify(station, 2) | rank(total) | limit(8)  →  8 places
```
Picks: Grove Shafter Park *(lookup)*; Hardy Park & Dog Park *(off_request)*; Greg Brown Mini-Park *(discovered)*; Mosswood Community Garden *(lookup)*

**disc-p7-meet** · meet · ✓ passed · 7 programs · 5/5 picks returned by a program
> The user wants a midpoint between the Redwood City area (north) and Sunnyvale (south), within a 35-minute ride by train. Candidates: Bayview, Hillsdale, Colma? Rides on the Caltrain line from Redwood City: San Carlos ~10 min, Belmont ~13, Ralston ~16, Hillsdale ~20, Bayview ~22, North San Jose ~30, San Jose Diridon ~35. Sunnyvale ~13 min from San Jose Diridon. Midpoint: the friend is near Sunnyvale (13 min from San J…
```
1. reach(Redwood City + Sunnyvale; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | diversify(kind, 2) | limit(12)  →  10 places
2. reach(Santa Clara + San Jose Diridon + Bayview; ≤5 min) | near(historic, market, bakery; ≤10) | rank(walk) | limit(10)  →  ✗ station not found: 'Bayview Caltrain'; closest names: ['Blossom Hill Caltrain', 'Balboa Pa
3. reach(Santa Clara + San Jose Diridon; ≤10 min) | near(historic, market, bakery, cafe, public_bookcase; ≤10) | diversify(kind, 2) | rank(total) | limit(14)  →  6 places
4. reach(Blossom Hill; ≤45 min) | near(historic, bakery, cafe; ≤10) | diversify(station, 2) | limit(8)  →  8 places
5. route(Redwood City → San Jose Diridon) | near(historic, market, bakery, cafe, public_bookcase; ≤10) | rank(walk) | limit(10)  →  10 places
6. reach(San Jose Diridon + College Park + Mountain View; ≤35 min) | near(historic, market, public_bookcase; ≤10) | diversify(station, 2) | limit(12)  →  12 places
7. reach(Redwood City; ≤40 min) | near(cafe, bakery, market, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | diversify(station, 2) | rank(ride) | limit(14)  →  14 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Historic Adobe Building *(discovered)*; Olympus Caffè & Bakery *(discovered)*; Sultan Bakery *(discovered)*; 1 Oz Coffee *(discovered)*

**disc-p7-outing** · outing · ✓ passed · 9 programs · 4/4 picks returned by a program
> Let me think about this. The person lives near Redwood City Caltrain, and works at a bakery in Menlo Park on weekdays and at a farmers market near California Ave (Palo Alto) on Saturdays. They want a free morning to follow the market from before opening to after cleanup, at a town on the line they've never gotten off at, and they want to see what the streets are like at both ends.  Constraints: max 35 min ride from R…
```
1. from(Sunnyvale) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  10 places
2. from(San Bruno) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  2 places
3. from(Santa Clara) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  7 places
4. from(Millbrae) | near(market, bakery, cafe, historic, public_bookcase; ≤10)  →  7 places
5. reach(Redwood City; ≤35 min) | near(market, historic, bakery; ≤10) | diversify(station, 3) | limit(20)  →  20 places
6. from(San Jose Diridon) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | diversify(kind, 3)  →  2 places
7. from(Mountain View) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | diversify(kind, 3)  →  9 places
8. reach(Redwood City; ≤35 min) | near(market; ≤10) | diversify(station, 2)  →  7 places
9. from(Belmont) | near(bakery, cafe, historic, public_bookcase, market; ≤10)  →  6 places
```
Picks: Belmont Farmer's Market *(discovered)*; El Camino Real *(discovered)*; Two Cousins Deli *(discovered)*; Peet's Coffee *(discovered)*

**disc-p8-meet** · meet · ✓ passed · 5 programs · 5/5 picks returned by a program
> Let me think. User: lives near Mountain View Caltrain, works in Palo Alto, bike shop in Sunnyvale, friend in Redwood City. Wants places "between our two stops" — Palo Alto (his weekday station) and Redwood City (friend's station) presumably. 3-5 picks: a park to walk through, a shelf of used books, plus something related to the winter-water curiosity: places at the bay edge — seasonal wetlands? Kind options don't inc…
```
1. route(Palo Alto → Redwood City) | near(park, books, library; ≤12) | exclude(near Mountain View, ≤10) | diversify(kind, 3) | limit(15)  →  8 places
2. route(Palo Alto → Redwood City) | near(park, trailhead, viewpoint, historic; ≤12) | exclude(near Mountain View, ≤10) | limit(15)  →  15 places
3. reach(Palo Alto; ≤25 min) | near(park, trailhead, community_garden; ≤12) | long_tail | exclude(near Mountain View, ≤10) | limit(15)  →  15 places
4. reach(Palo Alto; ≤12 min) | near(books, library; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(12)  →  11 places
5. reach(Palo Alto; ≤30 min) | near(park, trailhead, viewpoint, community_garden; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(15)  →  15 places
```
Picks: Little River Park *(lookup)*; Feldman's Books *(discovered)*; Merrill Street Plaza *(discovered)*; Laureola Park *(discovered)*; Electronics Research Laboratory *(discovered)*

**disc-p8-outing** · outing · ✓ passed · 12 programs · 5/5 picks returned by a program
> Let me think. Person: repair tech in Palo Alto, bike shop volunteer in Sunnyvale, rides flat bayshore paths, has scribbled list of what they've seen there (so they know some bay-edge places). They want winter-flooded places — places that look different by season: tidal sloughs, seasonal wetlands, salt ponds that flood in winter, ephemeral pools, mudflats. Kinds: park, historic, viewpoint, trailhead, community_garden?…
```
1. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(25)  →  25 places
2. reach(Mountain View; ≤35 min) | near(historic, museum; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(25)  →  25 places
3. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead, peak; ≤12) | exclude(near Mountain View, ≤10) | rank(ride) | limit(20)  →  20 places
4. route(Mountain View → Millbrae) | reach(Millbrae; ≤25 min) | near(park, viewpoint; ≤12) | diversify(station, 2) | limit(20)  →  20 places
5. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead; ≤12) | exclude(near Mountain View, ≤10) | rank(fame) | limit(20)  →  20 places
6. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead, historic, community_garden; ≤12) | long_tail | diversify(station, 1) | limit(20)  →  20 places
7. reach(Mountain View; ≤35 min) | near(viewpoint, trailhead, peak; ≤12) | exclude(near Mountain View, ≤10) | limit(20)  →  1 places
8. route(Mountain View → Fremont) | near(park, viewpoint; ≤12) | limit(10)  →  10 places
9. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead; ≤12) | exclude(18 names) | diversify(station, 1) | limit(15)  →  15 places
10. route(Mountain View → San Mateo) | near(park, historic, viewpoint, community_garden; ≤12) | limit(15)  →  15 places
11. route(Mountain View → Redwood City) | near(park, historic, library, books, bike_shop; ≤12) | exclude(3 names) | limit(15)  →  15 places
12. route(Mountain View → Millbrae) | reach(Millbrae; ≤12 min) | near(park, viewpoint, trailhead, historic; ≤12) | diversify(station, 1) | limit(15)  →  10 places
```
Picks: Little River Park *(discovered)*; Cahill Park *(discovered)*; Secundino Robles Adobe Site *(discovered)*; Gateway Park *(discovered)*; Bayside Park *(discovered)*

## qwen/qwen4-35b-a3b · discover-program

25 tasks · 132 programs · passed 22 · 119/120 picks were returned by one of the task's programs · errors: {"rank by 'station'?": 2, 'station not found': 1} · first → last program: {'-exclude': 7, '-diversify': 8, '+route': 3, '-limit': 1, '-reach': 3, '-long_tail': 4, '+rank': 6, '+limit': 3, '+reach': 2, '+long_tail': 2, '+exclude': 2, '+diversify': 1, '-route': 3, '+near': 1, '-rank': 3}

**disc-p0-meet** · meet · ✓ passed · 8 programs · 4/4 picks returned by a program
```
1. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, bakery, historic; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | limit(12)  →  12 places
2. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, bakery, historic; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | limit(12)  →  12 places
3. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | rank(station) | limit(30)  →  ✗ rank by 'station'?
4. reach(24th St Mission + Rockridge; ≤35 min) | near(historic, park, trailhead; ≤12) | exclude(near 24th St Mission, ≤10) | rank(walk) | limit(20)  →  20 places
5. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, bakery, community_garden; ≤12) | exclude(near 24th St Mission, ≤10) | rank(total) | limit(30)  →  30 places
6. reach(West Oakland; ≤0 min) | near(books, public_bookcase, community_garden, bakery, historic; ≤12) | limit(10)  →  3 places
7. reach(Embarcadero; ≤0 min) | near(books, public_bookcase, community_garden, bakery, historic; ≤12) | limit(10)  →  10 places
8. reach(19th Street Oakland; ≤0 min) | near(books, public_bookcase, community_garden, bakery, historic; ≤12) | limit(10)  →  10 places
```
Picks: Green Apple Books *(discovered)*; Original 1848 shoreline *(discovered)*; Community garden *(discovered)*; Bibliomania *(discovered)*

**disc-p0-outing** · outing · ✓ passed · 6 programs · 5/5 picks returned by a program
```
1. reach(24th St Mission; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  10 places
2. reach(Palo Alto; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | long_tail | diversify(station, 1) | limit(10)  →  10 places
3. reach(Downtown Berkeley; ≤20 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | long_tail | diversify(station, 1) | limit(10)  →  10 places
4. reach(24th St Mission; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(25)  →  25 places
5. route(24th St Mission → Rockridge) | near(bakery, books; ≤12)  →  93 places
6. route(24th St Mission → Ashby) | near(historic; ≤12)  →  98 places
```
Picks: Samm/Dalton/Cooper Mansion and Cooper Brothers Grocery *(discovered)*; Key System Building *(discovered)*; Bibliomania *(discovered)*; Buddhist Association of America *(discovered)*; Geneva Community Garden *(discovered)*

**disc-p0-way_home** · way_home · ✓ passed · 3 programs · 5/5 picks returned by a program
```
1. route(Palo Alto → 24th St Mission) | near(community_garden, historic, books, public_bookcase, bakery, library; ≤12) | long_tail | exclude(near 24th St Mission, ≤10)  →  62 places
2. route(Palo Alto → 24th St Mission) | near(community_garden, historic, books, public_bookcase, library; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | limit(30)  →  18 places
3. route(Palo Alto → 24th St Mission) | near(community_garden, historic; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | rank(total) | limit(15)  →  15 places
```
Picks: Morse's Corners *(discovered)*; Historic El Camino Real *(discovered)*; Tanforan Memorial *(discovered)*; Geneva Community Garden *(discovered)*; Glen Park Branch Library *(wrong_kind)*

**disc-p1-meet** · meet · ✓ passed · 7 programs · 5/5 picks returned by a program
```
1. route(Rockridge → West Oakland) | near(artwork, gallery, art_shop, cafe; ≤10)  →  134 places
2. route(Embarcadero → 12th St Oakland) | near(artwork, gallery, cafe; ≤10) | exclude(1 names) | limit(15)  →  15 places
3. reach(Rockridge + Embarcadero; ≤30 min) | near(artwork, gallery, art_shop, cafe; ≤10) | exclude(near Rockridge, ≤10) | rank(total) | limit(40)  →  40 places
4. reach(Rockridge + Embarcadero; ≤30 min) | near(artwork, gallery, art_shop, cafe; ≤10) | long_tail | exclude(near Rockridge, ≤10) | diversify(station, 3) | limit(30)  →  30 places
5. route(Embarcadero → West Oakland) | near(artwork, gallery, art_shop; ≤10) | exclude(near Rockridge, ≤10) | limit(20)  →  20 places
6. reach(Rockridge + Embarcadero; ≤30 min) | near(art_shop, gallery; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 2) | limit(25)  →  25 places
7. reach(Rockridge + Embarcadero; ≤30 min) | near(artwork; ≤10) | long_tail | exclude(near Rockridge, ≤10) | diversify(station, 2) | limit(25)  →  25 places
```
Picks: Joyce Gordon Gallery *(discovered)*; Lost & Foundry Oakland *(discovered)*; Back Flip Mural *(discovered)*; Oakstop Gallery *(discovered)*; Homage to Charlie Parker *(discovered)*

**disc-p1-outing** · outing · ✓ passed · 3 programs · 5/5 picks returned by a program
```
1. reach(Rockridge; ≤30 min) | near(gallery, art_shop, museum, cafe, public_bookcase; ≤10) | long_tail | exclude(near Rockridge, ≤10) | rank(walk) | diversify(station, 2) | limit(12)  →  12 places
2. reach(Rockridge; ≤30 min) | near(gallery, art_shop, artwork; ≤10) | long_tail | exclude(near Rockridge, ≤10) | rank(total) | diversify(station, 2) | limit(15)  →  15 places
3. reach(Rockridge; ≤30 min) | near(gallery, art_shop, museum; ≤10) | long_tail | exclude(near Rockridge, ≤10) | rank(ride) | diversify(kind, 3) | limit(15)  →  9 places
```
Picks: Oakstop Gallery *(discovered)*; Wolfe Pack Studios *(discovered)*; Wyldflowr Arts *(discovered)*; Adeline Gallery *(discovered)*; Deegs Money Mural *(discovered)*

**disc-p1-way_home** · way_home · ✓ passed · 8 programs · 5/5 picks returned by a program
```
1. route(Fruitvale → Rockridge)  →  6 places
2. route(Rockridge → Ashby)  →  3 places
3. reach(Fruitvale; ≤10 min) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 2) | rank(walk) | limit(10)  →  10 places
4. reach(Fruitvale; ≤10 min) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  10 places
5. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | exclude(1 names) | diversify(station, 2) | limit(12)  →  10 places
6. route(Fruitvale → Rockridge) | near(art_shop, gallery, museum; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  5 places
7. route(Fruitvale → Rockridge) | near(art_shop; ≤10) | exclude(near Rockridge, ≤10) | limit(15)  →  3 places
8. route(Fruitvale → Rockridge) | near(artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | rank(walk) | limit(15)  →  15 places
```
Picks: Wolfe Pack Studios *(discovered)*; Broken Dreams *(discovered)*; Oakstop Gallery *(discovered)*; Beacon Frequency Reader Mural *(discovered)*; Wyldflowr Arts *(discovered)*

**disc-p2-meet** · meet · ✓ passed · 5 programs · 4/4 picks returned by a program
```
1. reach(Glen Park + MacArthur; ≤35 min) | near(park, viewpoint, cinema, stage; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(kind, 2) | limit(10)  →  7 places
2. route(MacArthur → 12th St Oakland) | route(MacArthur → Embarcadero) | route(Glen Park → 12th St Oakland)  →  9 places
3. reach(MacArthur; ≤35 min) | near(park, viewpoint, cinema, stage; ≤12) | long_tail | exclude(near Glen Park, ≤10) | rank(ride) | limit(12)  →  12 places
4. reach(Glen Park + MacArthur; ≤35 min) | near(park, viewpoint, cinema, stage; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(20)  →  20 places
5. route(MacArthur → 12th St Oakland) | near(park, viewpoint, cinema, stage; ≤12) | long_tail | limit(15)  →  15 places
```
Picks: Fox Oakland Theater *(discovered)*; Henry J. Kaiser Memorial Park *(discovered)*; Odell Johnson Performing Arts Center *(discovered)*; Sweet's Ballroom *(discovered)*

**disc-p2-outing** · outing · ✓ passed · 2 programs · 5/5 picks returned by a program
```
1. reach(Glen Park; ≤35 min) | near(park, viewpoint, stage, cinema; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(20)  →  20 places
2. reach(Glen Park; ≤35 min) | near(viewpoint, park, peak, trailhead; ≤12) | long_tail | exclude(near Glen Park, ≤10) | rank(total) | diversify(station, 2) | limit(15)  →  15 places
```
Picks: Strand Theatre *(discovered)*; City College Hill *(wrong_kind)*; The Marsh *(discovered)*; Annie St Plaza *(discovered)*; In Chan Kaajal Park *(discovered)*

**disc-p2-way_home** · way_home · ✓ passed · 4 programs · 5/5 picks returned by a program
```
1. route(16th St Mission → Glen Park) | near(park, viewpoint, stage, cinema; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(5)  →  5 places
2. route(16th St Mission → Glen Park) | near(park, viewpoint, stage, cinema; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(5)  →  5 places
3. route(16th St Mission → Glen Park) | near(park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(6)  →  6 places
4. route(16th St Mission → Glen Park) | near(park, viewpoint, stage, cinema; ≤12) | exclude(near Glen Park, ≤12) | long_tail | diversify(kind, 2) | limit(6)  →  4 places
```
Picks: Kid Power Park *(lookup)*; Parque Niños Unidos *(discovered)*; Endgames Improv *(discovered)*; The Marsh *(discovered)*; ODC Theater *(lookup)*

**disc-p3-meet** · meet · ✗ answer · 9 programs · 4/4 picks returned by a program
```
1. reach(San Mateo; ≤25 min) | near(cafe, market, artwork, library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 1) | limit(8)  →  4 places
2. reach(Daly City; ≤25 min) | near(cafe, market, artwork, library; ≤10) | limit(10)  →  10 places
3. reach(San Mateo; ≤25 min) | near(cafe, market, artwork, library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(total) | limit(25)  →  25 places
4. reach(Daly City; ≤25 min) | near(cafe, market, artwork, library; ≤10) | long_tail | rank(total) | limit(25)  →  25 places
5. route(San Mateo → Millbrae) | near(cafe, market, artwork, library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(walk) | limit(12)  →  6 places
6. route(San Mateo → South San Francisco) | near(cafe, market, artwork, library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(walk) | limit(12)  →  12 places
7. route(Daly City → Millbrae) | near(cafe; ≤10) | limit(3)  →  3 places
8. route(Daly City → San Francisco International Airport) | near(cafe; ≤10) | limit(3)  →  3 places
9. reach(South San Francisco; ≤25 min) | near(cafe, market, artwork, library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 3) | limit(15)  →  12 places
```
Picks: Ha Tea Handmade *(discovered)*; Burlingame Fresh Market *(off_request)*; Burlingame Public Library *(off_request)*; The Juggler *(off_request)*

**disc-p3-outing** · outing · ✓ passed · 6 programs · 5/5 picks returned by a program
```
1. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | rank(walk) | limit(20)  →  20 places
2. reach(San Mateo; ≤25 min) | near(market, artwork, public_bookcase; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | rank(ride) | limit(30)  →  23 places
3. reach(San Mateo; ≤25 min) | near(library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(20)  →  8 places
4. route(San Mateo → Redwood City) | near(market, artwork, library, cafe; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(walk) | limit(20)  →  20 places
5. route(San Mateo → Menlo Park) | near(market, artwork, library, cafe; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(walk) | limit(20)  →  20 places
6. route(San Mateo → Burlingame) | near(market, artwork, library, cafe, historic, gallery; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(walk) | limit(20)  →  19 places
```
Picks: San Mateo County Law Library *(discovered)*; Soledad O. De Argüello *(discovered)*; Tong Sui *(discovered)*; Burlingame Fresh Market *(discovered)*; Little free library *(wrong_kind)*

**disc-p3-way_home** · way_home · ✗ answer · 4 programs · 4/4 picks returned by a program
```
1. reach(Palo Alto; ≤15 min) | near(market, artwork, library, cafe, community_garden, historic, gallery, park, viewpoint; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(16)  →  16 places
2. reach(Palo Alto; ≤15 min) | near(market, artwork, library, cafe, community_garden, historic, gallery, park, viewpoint; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(16)  →  16 places
3. reach(Palo Alto; ≤15 min) | near(market, library, community_garden; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(16)  →  10 places
4. reach(Palo Alto; ≤15 min) | near(artwork, gallery, museum; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | rank(walk) | limit(16)  →  16 places
```
Picks: The Baggage Cart *(off_request)*; Bloom *(off_request)*; Museum of San Carlos History *(wrong_kind)*; West Bay Model Railroad Association *(wrong_kind)*

**disc-p4-meet** · meet · ✓ passed · 2 programs · 5/5 picks returned by a program
```
1. reach(San Jose Diridon + California Ave; ≤40 min) | near(market, cafe, bike_shop, park; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(San Jose Diridon + California Ave; ≤40 min) | near(market, cafe, bike_shop, park; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(kind, 2) | limit(8)  →  8 places
```
Picks: Coffee-n-More *(discovered)*; Redwood Square *(discovered)*; Jackson Park *(discovered)*; Mountain View Farmer's Market *(discovered)*; California Avenue Farmer's Market *(lookup)*

**disc-p4-outing** · outing · ✓ passed · 3 programs · 5/5 picks returned by a program
```
1. reach(San Jose Diridon; ≤40 min) | near(park, market, cafe, bakery, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | rank(total) | limit(8)  →  8 places
2. reach(San Jose Diridon; ≤40 min) | near(park, market, community_garden, trailhead, peak, viewpoint; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | rank(ride) | limit(12)  →  12 places
3. reach(San Jose Diridon; ≤40 min) | near(peak, trailhead, viewpoint, climbing; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | rank(ride) | limit(10)  →  0 places
```
Picks: California Avenue Farmer's Market *(discovered)*; Forge Garden *(wrong_kind)*; Laureola Park *(discovered)*; Mora Park *(discovered)*; Lucas Quad *(discovered)*

**disc-p4-way_home** · way_home · ✗ answer · 8 programs · 5/5 picks returned by a program
```
1. route(Mountain View → San Jose Diridon) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | rank(total) | limit(15)  →  5 places
2. route(Mountain View → San Jose Diridon) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 2) | limit(15)  →  4 places
3. reach(Mountain View; ≤16 min) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 3) | rank(total) | limit(20)  →  20 places
4. reach(Mountain View; ≤16 min) | near(market, cafe, bike_shop, park, viewpoint, historic, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 2) | limit(20)  →  20 places
5. route(Mountain View → San Jose Diridon) | near(market, cafe, bike_shop, park, viewpoint, historic, community_garden, peak, trailhead, climbing; ≤12) | diversify(station, 5) | limit(40)  →  15 places
6. reach(Mountain View; ≤16 min) | near(market, cafe, bike_shop, park, viewpoint, historic, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | exclude(near Palo Alto, ≤12) | exclude(near Menlo Park, ≤12) | diversify(station, 4) | limit(30)  →  30 places
7. reach(Mountain View; ≤16 min) | near(market, cafe, bike_shop, park, viewpoint, historic, community_garden, artwork; ≤12) | exclude(near San Jose Diridon, ≤10) | exclude(near Palo Alto, ≤12) | exclude(near Menlo Park, ≤12) | long_tail | diversify(station, 3) | limit(30)  →  27 places
8. reach(Mountain View; ≤16 min) | near(park, market, viewpoint, community_garden, bike_shop; ≤12) | exclude(near San Jose Diridon, ≤10) | exclude(near Palo Alto, ≤12) | exclude(near Menlo Park, ≤12) | diversify(station, 3) | limit(30)  →  22 places
```
Picks: Jerry Bowden Park *(off_request)*; Redwood Square *(discovered)*; Forge Garden *(wrong_kind)*; Kona Island Coffee *(off_request)*; Coffeebar Sunnyvale *(off_request)*

**disc-p5-meet** · meet · ✓ passed · 4 programs · 5/5 picks returned by a program
```
1. route(Montgomery Street → 16th Street / Mission) | reach(Montgomery Street + 16th Street / Mission + Lake Merritt; ≤30 min) | near(books, public_bookcase, library, art_shop, viewpoint; ≤10) | long_tail | exclude(near Balboa Park, ≤10) | diversify(station, 2) | limit(12)  →  12 places
2. reach(Lake Merritt + 16th Street / Mission; ≤30 min) | near(books, public_bookcase, library, art_shop, viewpoint; ≤10) | long_tail | exclude(near Balboa Park, ≤10) | exclude(12 names) | diversify(station, 2) | limit(12)  →  12 places
3. reach(Montgomery Street + 16th Street / Mission + Lake Merritt; ≤30 min) | near(public_bookcase, viewpoint; ≤10) | long_tail | exclude(near Balboa Park, ≤10) | diversify(station, 2) | limit(10)  →  10 places
4. reach(Lake Merritt; ≤30 min) | near(art_shop, gallery; ≤10) | long_tail | diversify(station, 2) | limit(10)  →  10 places
```
Picks: Bolerium Books *(discovered)*; Bergeron's Books *(discovered)*; Oakstop Gallery *(wrong_kind)*; Yerba Buena Gardens Conservatory *(discovered)*; Kinokuniya *(discovered)*

**disc-p5-outing** · outing · ✓ passed · 5 programs · 5/5 picks returned by a program
```
1. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 2) | rank(ride) | limit(10)  →  10 places
2. reach(Balboa Park; ≤30 min) | near(books, public_bookcase, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10) | diversify(kind, 2) | limit(12)  →  7 places
3. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | rank(ride) | limit(20)  →  18 places
4. reach(Balboa Park; ≤30 min) | near(books, art_shop, viewpoint, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | rank(total) | limit(20)  →  20 places
5. reach(Balboa Park; ≤30 min) | near(viewpoint, books, art_shop; ≤10) | exclude(near Balboa Park, ≤10) | rank(ride) | diversify(station, 1) | limit(15)  →  15 places
```
Picks: Glen Park Branch Library *(discovered)*; Main Branch Oakland Public Library *(discovered)*; Prelinger Library *(discovered)*; Adobe Books *(discovered)*; Marcus Books *(discovered)*

**disc-p5-way_home** · way_home · ✓ passed · 2 programs · 5/5 picks returned by a program
```
1. route(Montgomery Street → Balboa Park) | near(library, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 2) | rank(walk)  →  12 places
2. route(Montgomery Street → Balboa Park) | near(books, art_shop, viewpoint, public_bookcase; ≤10) | long_tail | exclude(near Balboa Park, ≤10) | diversify(station, 1)  →  6 places
```
Picks: Glen Park Branch Library *(discovered)*; Little free library *(discovered)*; Mechanics' Institute Library and Chess Room *(lookup)*; Prelinger Library *(discovered)*; Bolerium Books *(discovered)*

**disc-p6-meet** · meet · ✓ passed · 8 programs · 5/5 picks returned by a program
```
1. route(Downtown Berkeley → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(8)  →  3 places
2. reach(Downtown Berkeley; ≤20 min) | near(park, viewpoint; ≤12) | long_tail | exclude(near Montgomery St, ≤10) | diversify(station, 1) | limit(6)  →  6 places
3. route(Downtown Berkeley → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(10)  →  6 places
4. reach(Downtown Berkeley; ≤25 min) | near(viewpoint, trailhead; ≤12) | long_tail | exclude(near Montgomery St, ≤10) | diversify(station, 1) | limit(6)  →  2 places
5. reach(Downtown Berkeley; ≤20 min) | near(park, viewpoint, community_garden; ≤12) | long_tail | exclude(near Montgomery St, ≤10) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(12)  →  12 places
6. route(Montgomery St → El Cerrito Plaza) | near(park; ≤6)  →  21 places
7. route(Montgomery St → 19th Street Oakland) | near(park; ≤6)  →  11 places
8. route(Montgomery St → El Cerrito Plaza) | near(park; ≤6) | limit(25)  →  21 places
```
Picks: Grove Shafter Park *(discovered)*; 43rd and 44th Street Community Garden *(discovered)*; Webb Block *(discovered)*; Ohlone Greenway *(discovered)*; Fox Square *(discovered)*

**disc-p6-outing** · outing · ✓ passed · 5 programs · 4/5 picks returned by a program
```
1. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | diversify(station, 1) | limit(8)  →  8 places
2. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | diversify(station, 1) | limit(40)  →  28 places
3. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(walk) | limit(40)  →  40 places
4. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | diversify(station, 1) | limit(15)  →  15 places
5. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(walk) | diversify(station, 1) | limit(15)  →  15 places
```
Picks: Fox Creek Park *(discovered)*; Cayuga & Lamartine mini park *(discovered)*; Kid Power Park Community Garden *(discovered)*; Tenderloin People's Garden *(discovered)*; Ohlone Greenway *(discovered)*

**disc-p6-way_home** · way_home · ✓ passed · 4 programs · 5/5 picks returned by a program
```
1. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(12)  →  6 places
2. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, climbing, peak; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(walk) | diversify(station, 3) | limit(15)  →  6 places
3. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Ashby, ≤10) | diversify(station, 3) | limit(15)  →  6 places
4. route(MacArthur → Downtown Berkeley) | near(park, trailhead, viewpoint, community_garden; ≤12) | exclude(near Downtown Berkeley, ≤10) | rank(total) | diversify(station, 4) | limit(15)  →  8 places
```
Picks: Greg Brown Mini-Park *(discovered)*; Prince Street Mini Park *(discovered)*; Grove Park *(discovered)*; Webb Block *(discovered)*; Grove Shafter Park *(lookup)*

**disc-p7-meet** · meet · ✓ passed · 4 programs · 5/5 picks returned by a program
```
1. reach(Sunnyvale; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | long_tail | exclude(near Redwood City, ≤10) | diversify(station, 2) | limit(15)  →  15 places
2. reach(Sunnyvale; ≤12 min) | near(market, historic; ≤10) | exclude(near Redwood City, ≤10) | diversify(kind, 4) | limit(12)  →  7 places
3. reach(Sunnyvale; ≤12 min) | near(cafe; ≤10) | long_tail | diversify(station, 2) | limit(10)  →  10 places
4. reach(Sunnyvale; ≤12 min) | near(public_bookcase, bakery; ≤10) | long_tail | diversify(station, 2) | limit(10)  →  9 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Olympus Caffè & Bakery *(discovered)*; Historic Adobe Building *(discovered)*; Birthplace of Silicon Valley, 1956 *(discovered)*; 1 Oz Coffee *(discovered)*

**disc-p7-outing** · outing · ✓ passed · 3 programs · 5/5 picks returned by a program
```
1. reach(Redwood City; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | exclude(near Menlo Park, ≤10) | exclude(near California Avenue, ≤10) | diversify(station, 1) | limit(10)  →  10 places
2. reach(Redwood City; ≤35 min) | near(market; ≤10) | exclude(near Redwood City, ≤10) | exclude(near Menlo Park, ≤10) | exclude(near California Avenue, ≤10) | rank(ride) | limit(10)  →  5 places
3. reach(Redwood City; ≤35 min) | near(bakery, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | exclude(near Menlo Park, ≤10) | exclude(near California Avenue, ≤10) | rank(ride) | limit(10)  →  10 places
```
Picks: Belmont Farmer's Market *(discovered)*; El Camino Real *(discovered)*; Mountain View Farmer's Market *(discovered)*; Philz Coffee *(discovered)*; Burlingame Train Station *(discovered)*

**disc-p8-meet** · meet · ✓ passed · 5 programs · 5/5 picks returned by a program
```
1. reach(Mountain View + Redwood City; ≤35 min) | near(park, historic, library, books, public_bookcase, bike_shop; ≤12) | long_tail | exclude(near Mountain View, ≤10) | rank(total) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Mountain View + Redwood City; ≤35 min) | near(park, books, public_bookcase, library, historic; ≤12) | exclude(near Mountain View, ≤10) | rank(station)  →  ✗ rank by 'station'?
3. reach(Mountain View + Redwood City; ≤35 min) | near(park, books, public_bookcase, library, historic; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(14)  →  14 places
4. reach(Mountain View + Redwood City; ≤35 min) | near(park; ≤12) | exclude(near Mountain View, ≤10) | rank(walk) | limit(20)  →  20 places
5. reach(Mountain View + Redwood City; ≤35 min) | near(books, public_bookcase, library; ≤12) | exclude(near Mountain View, ≤10) | rank(walk) | limit(20)  →  20 places
```
Picks: Little River Park *(lookup)*; Fireside Books & More *(lookup)*; Feldman's Books *(discovered)*; Merrill Street Plaza *(discovered)*; Menlo Park Train Station *(discovered)*

**disc-p8-outing** · outing · ✓ passed · 14 programs · 4/4 picks returned by a program
```
1. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead, historic; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | rank(walk)  →  42 places
2. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 3) | rank(fame)  →  55 places
3. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 3) | limit(20)  →  20 places
4. reach(Mountain View; ≤35 min) | near(park, viewpoint, trailhead; ≤12) | exclude(near Mountain View, ≤10) | limit(60)  →  60 places
5. reach(Mountain View; ≤35 min)  →  23 places
6. route(Mountain View → East Palo Alto) | route(Mountain View → San Bruno) | route(Mountain View → Millbrae) | route(Mountain View → Brisbane)  →  ✗ station not found: 'Brisbane Caltrain'; closest names: ['Blossom Hill Caltrain', 'Balboa P
7. route(Mountain View → East Palo Alto) | route(Mountain View → San Bruno) | route(Mountain View → Millbrae)  →  6 places
8. reach(Menlo Park + Redwood City + San Mateo + Millbrae + San Bruno; ≤1 min) | near(park, viewpoint, trailhead, community_garden; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 3) | limit(40)  →  0 places
9. reach(Menlo Park; ≤0 min) | near(park, viewpoint, trailhead, community_garden; ≤12)  →  4 places
10. reach(Redwood City; ≤0 min) | near(park, viewpoint, trailhead, community_garden; ≤12)  →  3 places
11. reach(Millbrae; ≤0 min) | near(park, viewpoint, trailhead, community_garden; ≤12)  →  2 places
12. reach(San Bruno; ≤0 min) | near(park, viewpoint, trailhead, community_garden; ≤12)  →  4 places
13. reach(Burlingame; ≤0 min) | near(park, viewpoint, trailhead, community_garden; ≤12)  →  2 places
14. reach(San Mateo; ≤0 min) | near(park, viewpoint, trailhead, community_garden; ≤12)  →  2 places
```
Picks: Burgess Park *(discovered)*; Camp Fremont Park *(discovered)*; Little River Park *(discovered)*; Bayside Park *(discovered)*

## thinkingmachines/inkling-2-mini · discover-loop

29 tasks · 264 programs · passed 13 · 76/79 picks were returned by one of the task's programs · errors: {'near starts from stations': 5, 'match filters places': 3, 'station not found': 1} · first → last program: {'+match': 11, '+exclude': 7, '+diversify': 5, '+route': 1, '-reach': 1, '-diversify': 11, '+long_tail': 5, '+from': 1, '+limit': 4, '+near': 1, '-route': 6, '+reach': 4, '+rank': 2, '-long_tail': 4, '-exclude': 3, '-near': 1, '-rank': 1, '-limit': 1}

**disc-p0-meet** · meet · ✗ turn_limit · 14 programs · 0/0 picks returned by a program
> We need answer to user's request. Need use discover tool. Need loop with hypotheses, run programs, compare/expand/prune, choose. We need be careful. Let's parse.  User: arriving San Francisco January for research postdoc splits week: Tuesdays at Stanford (Palo Alto Caltrain), Thursdays at Berkeley (Downtown Berkeley BART), other days at home. Chose live down by 24th Street because prefer bakery, produce stall, shelf …
```
1. reach(24th St Mission + Rockridge; ≤35 min) | near(public_bookcase, community_garden, bakery, books, historic; ≤12) | long_tail | diversify(station, 1) | limit(10)  →  10 places
2. reach(24th St Mission + Rockridge; ≤35 min) | near(community_garden, public_bookcase, books, bakery, historic; ≤12) | match | exclude(near 24th Street / Mission, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  1 places
3. reach(24th St Mission + Rockridge; ≤35 min) | near(community_garden, public_bookcase, books, bakery, historic, park, viewpoint, trailhead, trail, peak; ≤12) | exclude(near 24th Street / Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
4. route(24th Street / Mission → Palo Alto) | limit(5)  →  5 places
5. route(Rockridge → Palo Alto) | limit(10)  →  10 places
6. route(Rockridge → Palo Alto) | limit(20)  →  20 places
7. route(24th Street / Mission → Rockridge) | limit(10)  →  10 places
8. reach(24th Street / Mission + Rockridge; ≤35 min) | near(public_bookcase, community_garden, books, bakery, historic, park, viewpoint; ≤12) | exclude(near 24th Street / Mission, ≤10) | match | long_tail | diversify(station, 1) | limit(10)  →  6 places
9. reach(24th Street / Mission + Rockridge; ≤35 min) | near(public_bookcase, community_garden, books, bakery, historic, park, viewpoint; ≤12) | exclude(near 24th Street / Mission, ≤10) | exclude(near Rockridge, ≤3) | long_tail | diversify(station, 1) | limit(14)  →  14 places
10. near(public_bookcase, community_garden, books, bakery, historic, park, viewpoint, trailhead; ≤12) | match | exclude(near 24th Street / Mission, ≤10) | long_tail | diversify(station, 1) | limit(20)  →  ✗ near starts from stations
11. reach(24th Street / Mission + Rockridge; ≤35 min) | near(public_bookcase, community_garden, books, bakery, historic, park, viewpoint, trailhead; ≤12) | exclude(near 24th Street / Mission, ≤10) | match | long_tail | rank(total) | limit(12)  →  3 places
12. route(24th Street / Mission → Rockridge) | near(public_bookcase, community_garden, books, bakery, historic, park; ≤12) | exclude(near 24th Street / Mission, ≤10) | long_tail | diversify(station, 1) | limit(15)  →  11 places
13. route(24th Street / Mission → North Berkeley) | near(public_bookcase, community_garden, books, bakery, historic, park, viewpoint; ≤12) | exclude(near 24th Street / Mission, ≤10) | long_tail | diversify(kind, 1) | limit(12)  →  7 places
14. reach(24th Street / Mission + Rockridge; ≤35 min) | near(public_bookcase, community_garden, books, bakery, historic, park, viewpoint; ≤12) | exclude(near 24th Street / Mission, ≤10) | match | long_tail | diversify(station, 1) | limit(12)  →  12 places
```

**disc-p0-outing** · outing · ✗ answer · 13 programs · 2/4 picks returned by a program
> Let me hypothesize.  Person: lives near 24th Street / Mission BART (SF). Frame: city buried creeks; which ones show above ground — gardens' damp corner, dip of a street, name over a shop door. Wants a free Friday: ride ~half hour in a direction not tried, afternoon where older layer of neighborhood shows: community gardens, old storefronts, bakery to sit in with a book. Limits: walk ≤12 min from station, ≤35 min ride…
```
1. route(24th St Mission → Bay Fair) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | limit(15)  →  15 places
2. reach(24th St Mission; ≤35 min) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | limit(25)  →  25 places
3. route(24th St Mission → Palo Alto) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | limit(15)  →  15 places
4. reach(24th St Mission; ≤35 min) | match | limit(15)  →  ✗ match filters places
5. reach(24th St Mission; ≤35 min) | near(any; ≤12) | match | limit(15)  →  3 places
6. reach(24th St Mission; ≤35 min) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | limit(40)  →  40 places
7. route(24th St Mission → Palo Alto) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 2) | limit(20)  →  20 places
8. reach(24th St Mission; ≤35 min) | near(any; ≤12) | match | limit(15)  →  7 places
9. route(24th St Mission → North Berkeley) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | diversify(station, 3) | limit(25)  →  25 places
10. route(24th St Mission → North Berkeley) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | rank(ride) | limit(20)  →  20 places
11. route(24th St Mission → North Berkeley) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤14) | diversify(station, 1) | limit(13)  →  12 places
12. route(24th St Mission → El Cerrito Plaza) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤14) | diversify(station, 2) | limit(30)  →  26 places
13. route(24th St Mission → El Cerrito Plaza) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤14) | diversify(station, 1) | limit(13)  →  13 places
```
Picks: Schoolhouse Creek Commons *(wrong_kind)*; Creekside Park *(wrong_kind)*; Ohlone Community Garden *(discovered)*; AMS Garden *(discovered)*

**disc-p0-outing** · outing · ✗ answer · 13 programs · 4/4 picks returned by a program
> Let me parse the request. The person lives near 24th Street / Mission BART. Free Friday, wants to ride ~35 min max and spend afternoon where older layer of neighborhood still shows: community gardens, old storefronts, a bakery. Loves history, creeks. They know places within 10-min walk of home station. Use BART and Caltrain only. Likes: books, public bookcase, community garden, historic, bakery. Walk ≤12 min from a s…
```
1. reach(24th St Mission; ≤35 min) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  10 places
2. route(24th St Mission → Redwood City) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  10 places
3. reach(24th St Mission; ≤35 min) | match | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  ✗ match filters places
4. reach(24th St Mission; ≤35 min) | near(community_garden, historic, park, trailhead, viewpoint, library, public_bookcase, bakery; ≤12) | match | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  3 places
5. reach(24th St Mission; ≤35 min) | near(community_garden, historic, park; ≤12) | match | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  2 places
6. reach(24th St Mission; ≤35 min) | near(community_garden; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  10 places
7. reach(24th St Mission; ≤35 min) | near(books, public_bookcase, library; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
8. route(24th St Mission → San Rafael) | near(community_garden, historic, bakery, books, public_bookcase, park; ≤12) | long_tail | diversify(station, 1) | limit(12)  →  ✗ station not found: 'San Rafael BART'; closest names: ['San Francisco International Airport
9. reach(Daly City; ≤35 min) | near(community_garden, historic, bakery, books, public_bookcase, park; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(14)  →  14 places
10. route(24th St Mission → Downtown Berkeley) | near(historic, park, community_garden, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  8 places
11. route(24th St Mission → El Cerrito Plaza) | near(historic, bakery, books, public_bookcase, library; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  8 places
12. route(24th St Mission → North Berkeley) | near(historic, bakery, books, public_bookcase, library; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  8 places
13. route(24th St Mission → Downtown Berkeley) | near(any; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
```
Picks: Schoolhouse Creek Commons *(wrong_kind)*; Creekside Park *(wrong_kind)*; Ohlone Community Garden *(discovered)*; AMS Garden *(discovered)*

**disc-p0-way_home** · way_home · ✓ passed · 7 programs · 5/5 picks returned by a program
> Let me parse the request carefully.  Person: moving to SF in January for a research postdoc. Splits week: Tuesdays at Stanford (Palo Alto Caltrain), Thursdays at Berkeley (Downtown Berkeley BART), other days home. He lives near 24th Street / Mission BART. Tuesdays: ride back from Stanford to 24th Street/Mission BART. He wonders which creeks still show above ground — gardens' damp corners, dips in streets, names over …
```
1. route(Palo Alto → 24th St Mission) | near(community_garden, historic, public_bookcase, books, bakery; ≤10) | exclude(near 24th St Mission, ≤10) | diversify(station, 1) | limit(12)  →  11 places
2. route(Palo Alto → 24th St Mission) | near(any; ≤10) | match | exclude(near 24th St Mission, ≤10) | diversify(station, 1) | limit(10)  →  1 places
3. route(Palo Alto → 24th St Mission) | near(historic, community_garden; ≤10) | exclude(near 24th St Mission, ≤10) | diversify(station, 1) | limit(12)  →  7 places
4. route(Palo Alto → 24th St Mission) | near(public_bookcase, books; ≤10) | exclude(near 24th St Mission, ≤10) | diversify(station, 1) | limit(12)  →  6 places
5. route(Palo Alto → 24th St Mission) | near(community_garden; ≤10) | exclude(near 24th St Mission, ≤10) | diversify(station, 1) | limit(12)  →  1 places
6. route(Palo Alto → 24th St Mission) | near(any; ≤10) | match | exclude(near 24th St Mission, ≤10) | limit(12)  →  1 places
7. route(Palo Alto → 24th St Mission) | near(historic, community_garden, books, public_bookcase; ≤10) | match | exclude(near 24th St Mission, ≤10) | limit(12)  →  0 places
```
Picks: First Train *(discovered)*; Morse's Corners *(discovered)*; Compass Books *(discovered)*; Historic El Camino Real *(discovered)*; Geneva Community Garden *(discovered)*

**disc-p1-meet** · meet · ✗ length · 0 programs · 0/0 picks returned by a program
> Let me parse the request.  Person: lives between Rockridge and Ashby platforms (Rockridge BART). Works nights at hospital in Oakland (Fruitvale BART) Mon/Wed/Fri nights. Saturdays at shared print shop's Saturday open studio (Ashby BART). Friend lives near Embarcadero BART. They want somewhere in between where both can step off the train and spend an hour looking at things on walls and working out how they got there. …
```
```

**disc-p1-outing** · outing · ✓ passed · 8 programs · 5/5 picks returned by a program
> Let me parse the request carefully.  Person: - Lives between Rockridge and Ashby platforms (Rockridge BART, near home). - Works 3 nights/week as radiology tech at hospital down the line (Fruitvale BART - Oakland). - Rest of week: printmaking, looking at walls. Sketchbook of murals passed, goes to art openings. - Curiosity: How a wall gets chosen, who pays for it, how long it takes from first sketch to last coat of va…
```
1. reach(Rockridge; ≤30 min) | near(art_shop, gallery, cafe; ≤10) | exclude(near Rockridge, ≤10) | limit(12)  →  12 places
2. reach(Rockridge; ≤30 min) | near(art_shop, gallery, artwork; ≤10) | exclude(near Rockridge, ≤10) | match | limit(10)  →  10 places
3. reach(Rockridge; ≤30 min) | near(cafe; ≤10) | exclude(near Rockridge, ≤10) | long_tail | limit(10)  →  10 places
4. reach(Rockridge; ≤30 min) | near(art_shop; ≤10) | exclude(near Rockridge, ≤10) | limit(12)  →  12 places
5. reach(Rockridge; ≤30 min) | near(gallery, artwork; ≤10) | exclude(near Rockridge, ≤10) | match | limit(15)  →  15 places
6. reach(Rockridge; ≤30 min) | near(gallery, art_shop; ≤10) | exclude(near Rockridge, ≤10) | diversify(station, 2) | limit(14)  →  14 places
7. reach(Rockridge; ≤30 min) | near(cafe; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  10 places
8. reach(Rockridge; ≤30 min) | near(any; ≤10) | exclude(near Rockridge, ≤10) | match | diversify(station, 3) | limit(16)  →  16 places
```
Picks: Wolfe Pack Studios *(discovered)*; State of Play Embassy and Pop-Up *(discovered)*; Lost & Foundry Oakland *(discovered)*; South Berkeley SHINES! *(discovered)*; Burlap Coffee *(discovered)*

**disc-p1-way_home** · way_home · ✓ passed · 12 programs · 5/5 picks returned by a program
> Let me understand the request carefully.  The person lives between Rockridge and Ashby platforms (so near Rockridge BART). They work nights at a hospital in Oakland (Fruitvale BART), Mondays/Wednesdays/Fridays. They like printmaking and galleries. They want to get off the train somewhere between the hospital and home to watch someone making something — printing, painting, framing — for half an hour before going to be…
```
1. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10)  →  142 places
2. route(Fruitvale → Rockridge)  →  6 places
3. route(Fruitvale → Rockridge) | near(art_shop, gallery; ≤10) | long_tail | exclude(near Rockridge, ≤10)  →  22 places
4. route(Fruitvale → Rockridge) | near(any; ≤10) | long_tail | match | exclude(near Rockridge, ≤10)  →  0 places
5. route(Fruitvale → Rockridge) | near(any; ≤10) | long_tail | match | exclude(near Rockridge, ≤10)  →  4 places
6. route(Fruitvale → Rockridge) | near(gallery, art_shop, artwork; ≤10) | long_tail | exclude(near Rockridge, ≤10) | diversify(kind, 4)  →  11 places
7. route(Fruitvale → Rockridge) | near(any; ≤10) | long_tail | exclude(near Rockridge, ≤10) | match | diversify(station, 2)  →  7 places
8. route(Fruitvale → Rockridge) | near(art_shop; ≤10) | long_tail | exclude(near Rockridge, ≤10) | limit(20)  →  3 places
9. route(Fruitvale → Rockridge) | near(books, public_bookcase, library; ≤10) | long_tail | exclude(near Rockridge, ≤10)  →  33 places
10. route(Fruitvale → Rockridge) | near(any; ≤10) | long_tail | exclude(near Rockridge, ≤10) | rank(walk) | limit(20)  →  20 places
11. route(Fruitvale → Rockridge) | near(artwork; ≤10) | long_tail | exclude(near Rockridge, ≤10)  →  45 places
12. route(Fruitvale → Rockridge) | near(gallery, art_shop; ≤10) | long_tail | exclude(near Rockridge, ≤10) | diversify(station, 2)  →  9 places
```
Picks: Oakland Photo Workshop *(discovered)*; Laney College Art Center *(discovered)*; Wolfe Pack Studios *(discovered)*; Mighty Mighty Studio *(discovered)*; Wyldflowr Arts *(discovered)*

**disc-p2-meet** · meet · ✗ length · 10 programs · 0/0 picks returned by a program
> Let me parse this request.  The user runs the box office at a repertory cinema in the Mission (16th Street / Mission BART) Tuesdays-Fridays evenings. Ushers at a downtown theatre (Powell Street BART) on Saturdays. Days are their own — they're outside before the city is awake, know park benches. They keep a notebook of when places fill up and empty out; times are half the character of a place.  Curiosity: Every place …
```
1. route(Glen Park → MacArthur)  →  11 places
2. near(park, viewpoint, cinema, stage; ≤12)  →  ✗ near starts from stations
3. reach(Glen Park + MacArthur; ≤35 min) | near(park, viewpoint, cinema, stage; ≤12)  →  192 places
4. from(Montgomery Street) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  20 places
5. from(Powell Street) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  20 places
6. from(Embarcadero) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  17 places
7. from(West Oakland) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  4 places
8. from(12th Street / Oakland City Center) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  19 places
9. from(19th Street Oakland) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  20 places
10. from(Civic Center / UN Plaza) | near(park, viewpoint, cinema, stage; ≤12) | limit(20)  →  20 places
```

**disc-p2-outing** · outing · ✗ length · 12 programs · 0/0 picks returned by a program
> Let me understand the person. They live near Glen Park BART. They work at the repertory cinema in the Mission (16th Street / Mission BART) Tuesdays-Fridays evenings. Saturdays at a downtown theatre (Powell Street BART). Days are their own — they're outside before the city is awake, know which park bench is good at which hour. Notebook of when places fill up and empty out; times are half the character of a place.  Cur…
```
1. route(Glen Park → 16th St Mission) | near(stage, cinema; ≤12) | limit(8)  →  8 places
2. reach(Glen Park; ≤35 min) | near(stage, cinema, park, viewpoint; ≤12) | limit(12)  →  12 places
3. reach(Glen Park; ≤35 min) | near(viewpoint; ≤12) | limit(10)  →  2 places
4. reach(Glen Park; ≤35 min) | match | limit(10)  →  ✗ match filters places
5. reach(Glen Park; ≤35 min) | near(any; ≤12) | match | limit(12)  →  2 places
6. reach(Glen Park; ≤35 min) | near(any; ≤12) | match | limit(14)  →  14 places
7. reach(Glen Park; ≤35 min) | near(stage, cinema, park, viewpoint, historic, museum; ≤12) | match | limit(12)  →  0 places
8. reach(Glen Park; ≤35 min) | near(park; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | limit(10)  →  10 places
9. reach(Glen Park; ≤35 min) | near(stage, cinema; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | limit(12)  →  12 places
10. reach(Glen Park; ≤35 min) | near(viewpoint, historic, observatory; ≤12) | exclude(near Glen Park, ≤10) | limit(12)  →  12 places
11. reach(Glen Park; ≤35 min) | near(museum, gallery, observatory; ≤12) | exclude(near Glen Park, ≤10) | limit(12)  →  12 places
12. reach(Glen Park; ≤35 min) | near(stage, cinema, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(kind, 1) | limit(6)  →  4 places
```

**disc-p2-way_home** · way_home · ✗ answer · 7 programs · 4/4 picks returned by a program
> Let me understand the request. The person runs a box office at a repertory cinema in the Mission (16th Street/Mission BART), Tuesdays-Fridays evenings, and ushers at a downtown theatre Saturdays. Days are their own. They keep a notebook of when places fill up and empty out. They wonder about places near them in the hours they never get to see them. When locking up the box office and riding two stops home, they want a…
```
1. route(16th Street/Mission → Glen Park) | near(cinema, stage, park, viewpoint; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 1) | limit(6)  →  3 places
2. near(cinema, stage, park, viewpoint, cafe, market, bakery; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 2) | limit(8)  →  ✗ near starts from stations
3. route(16th Street/Mission → Glen Park) | near(cinema, stage, park, viewpoint, cafe, market, bakery, hackerspace; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  6 places
4. route(16th Street/Mission → Glen Park) | near(viewpoint, observatory, peak, stage, cinema, park, community_garden, gallery; ≤12) | exclude(near Glen Park, ≤10) | rank(walk) | limit(10)  →  10 places
5. route(16th Street/Mission → Glen Park) | near(park, viewpoint, cafe, market, bakery, community_garden, trailhead, stage, cinema; ≤12) | exclude(near Glen Park, ≤10) | diversify(station, 3) | limit(12)  →  9 places
6. route(16th Street/Mission → Glen Park) | near(any; ≤12) | match | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(10)  →  4 places
7. route(16th Street/Mission → Glen Park) | reach(24th Street / Mission; ≤10 min) | near(any; ≤12) | exclude(near Glen Park, ≤10) | long_tail | rank(walk) | limit(10)  →  10 places
```
Picks: Cafe La Boheme *(wrong_kind)*; Endgames Improv *(discovered)*; Treat Commons Community Garden *(wrong_kind)*; Baden-Joost Mini Park *(lookup)*

**disc-p3-meet** · meet · ✗ turn_limit · 9 programs · 0/0 picks returned by a program
> Let me parse the request.  Person: lives near San Mateo Caltrain; works Tue/Thu at Palo Alto Caltrain; Saturdays at Burlingame Caltrain (neighbourhood library). Friend lives near Daly City BART. They want a place both can reach easily where they can get a coffee and then walk past parts of the neighbourhood being knocked down or put up.  Limits: each rides at most 25 minutes. Likes library, cafe, market, artwork. Wal…
```
1. reach(San Mateo + Daly City; ≤25 min) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(6)  →  6 places
2. reach(San Mateo + Daly City; ≤25 min) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(8)  →  6 places
3. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(12)  →  12 places
4. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | exclude(near San Mateo, ≤10) | match | diversify(station, 2) | limit(10)  →  5 places
5. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | exclude(near San Mateo, ≤10) | match | diversify(station, 2) | limit(10)  →  2 places
6. reach(San Mateo + Daly City; ≤25 min) | near(library, market, artwork, gallery, museum; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  3 places
7. reach(Daly City; ≤25 min) | near(any; ≤6) | match | limit(15)  →  15 places
8. reach(Daly City; ≤25 min) | near(any; ≤6) | match | limit(12)  →  12 places
9. reach(San Mateo; ≤25 min) | near(any; ≤6) | match | limit(14)  →  14 places
```

**disc-p3-meet** · meet · ✗ turn_limit · 14 programs · 0/0 picks returned by a program
> Let me understand the request. The user lives near San Mateo Caltrain, works at Palo Alto Caltrain (Tue/Thu), Saturdays at Burlingame Caltrain (library). Friend lives near Daly City BART. They want a place both can reach easily where they can get a coffee and then walk past parts of the neighbourhood being knocked down or put up.  Limits: each rides at most 25 minutes. User likes library, cafe, market, artwork. Walk …
```
1. reach(San Mateo + Daly City; ≤25 min) | near(cafe, market, library, artwork; ≤10) | long_tail | diversify(station, 1) | limit(8)  →  6 places
2. reach(San Mateo + Daly City; ≤25 min) | near(cafe, market, library, artwork, gallery, park, historic; ≤10) | match | diversify(station, 2) | limit(10)  →  0 places
3. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  8 places
4. reach(San Mateo + Daly City; ≤25 min) | near(artwork, gallery, art_shop, museum; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  2 places
5. reach(San Mateo + Daly City; ≤25 min) | near(market, library; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  0 places
6. reach(San Mateo + Daly City; ≤25 min) | near(market, library, cafe; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(12)  →  10 places
7. reach(San Mateo + Daly City; ≤25 min)  →  8 places
8. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | exclude(near SF International Airport, ≤0) | diversify(station, 1) | limit(5)  →  5 places
9. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | match | diversify(station, 2) | limit(12)  →  2 places
10. reach(San Mateo + Daly City; ≤25 min) | near(market; ≤10) | diversify(station, 2) | limit(12)  →  0 places
11. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | match | diversify(station, 1) | limit(10)  →  3 places
12. reach(San Mateo + Daly City; ≤25 min) | near(library; ≤10) | diversify(station, 1) | limit(10)  →  0 places
13. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 4) | limit(30)  →  29 places
14. reach(San Mateo + Daly City; ≤25 min) | near(any; ≤10) | match | diversify(station, 1) | limit(10)  →  0 places
```

**disc-p3-outing** · outing · ✓ passed · 10 programs · 5/5 picks returned by a program
> Let me think about this. The person lives near San Mateo Caltrain, rides to Palo Alto (campus) and Burlingame (Saturday shift at library). They want a free afternoon inside their usual ride where they can walk a mile or two of one street and come home actually understanding what has changed on it lately. Their curiosity: fences and new construction — what's going up behind those fences and who decided it.  So they wa…
```
1. route(San Mateo → Palo Alto) | near(library, books, public_bookcase; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  2 places
2. route(San Mateo → Palo Alto) | near(market, cafe; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  3 places
3. route(San Mateo → Palo Alto) | near(artwork, gallery, art_shop; ≤10) | exclude(near San Mateo, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  3 places
4. route(San Mateo → Palo Alto) | near(library, books, public_bookcase; ≤10) | exclude(near San Mateo, ≤10) | match | diversify(station, 1) | limit(5)  →  0 places
5. route(San Mateo → Palo Alto) | near(market, cafe; ≤10) | exclude(near San Mateo, ≤10) | match | diversify(station, 1) | limit(5)  →  2 places
6. route(San Mateo → Palo Alto) | near(artwork, gallery, art_shop; ≤10) | exclude(near San Mateo, ≤10) | match | diversify(station, 1) | limit(5)  →  2 places
7. route(San Mateo → Burlingame) | near(library, books, market, cafe, artwork; ≤10) | exclude(near San Mateo, ≤10) | limit(8)  →  8 places
8. route(San Mateo → Palo Alto) | near(market, cafe, books, library; ≤10) | exclude(near San Mateo, ≤10) | match | limit(8)  →  2 places
9. route(San Mateo → Palo Alto) | near(artwork, gallery, cafe, market, books, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(kind, 2) | limit(12)  →  10 places
10. route(San Mateo → Palo Alto) | near(library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(4)  →  2 places
```
Picks: Palo Alto Downtown Library *(discovered)*; Palo Alto Farmer's Market *(discovered)*; Fireside Books & More *(wrong_kind)*; Blue Bottle Coffee *(discovered)*; The Juggler *(discovered)*

**disc-p3-way_home** · way_home · ✓ passed · 14 programs · 4/5 picks returned by a program
> Let me understand the request. The person lives near San Mateo Caltrain, works at Palo Alto Caltrain (Tue/Thu), Saturdays at Burlingame Caltrain. The way home is from Palo Alto Caltrain to San Mateo Caltrain. They want one stop where they can get off and see what's going into a spot that used to be something else — a fence, a bare lot, a whole corner — and then read up on it afterwards.  They like library, cafe, mark…
```
1. route(Palo Alto → San Mateo) | reach(Palo Alto; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(6)  →  6 places
2. route(Palo Alto → San Mateo) | reach(Palo Alto + San Mateo; ≤22 min) | near(library, cafe, market, artwork, museum, historic; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(8)  →  8 places
3. route(Palo Alto → San Mateo) | limit(15)  →  4 places
4. route(Palo Alto → San Mateo) | reach(Palo Alto + San Mateo; ≤15 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(8)  →  8 places
5. route(Palo Alto → San Mateo) | reach(Redwood City + Hillsdale; ≤10 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(8)  →  8 places
6. route(Palo Alto → San Mateo) | reach(Redwood City; ≤0 min) | near(library, market, cafe, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 2) | limit(6)  →  6 places
7. route(Palo Alto → San Mateo) | reach(Hillsdale; ≤0 min) | near(library, market, cafe, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 2) | limit(6)  →  4 places
8. route(Palo Alto → San Mateo) | reach(Redwood City; ≤0 min) | near(any; ≤10) | match | long_tail | limit(6)  →  4 places
9. route(Palo Alto → San Mateo) | reach(Hillsdale; ≤0 min) | near(any; ≤10) | match | long_tail | limit(6)  →  0 places
10. route(Palo Alto → San Mateo) | reach(Redwood City; ≤0 min) | near(historic, museum, park; ≤10) | long_tail(≤1) | exclude(near San Mateo, ≤10) | limit(6)  →  6 places
11. route(Palo Alto → San Mateo) | reach(Hillsdale; ≤0 min) | near(historic, museum, park; ≤10) | long_tail(≤1) | exclude(near San Mateo, ≤10) | limit(6)  →  2 places
12. route(Palo Alto → San Mateo) | reach(Redwood City; ≤0 min) | near(any; ≤10) | match | long_tail | limit(5)  →  5 places
13. route(Palo Alto → San Mateo) | reach(Hillsdale; ≤0 min) | near(any; ≤10) | match | long_tail | limit(5)  →  0 places
14. route(Palo Alto → San Mateo) | reach(Redwood City; ≤0 min) | near(any; ≤10) | match | long_tail | limit(8)  →  6 places
```
Picks: First Train *(wrong_kind)*; Crisantemos *(discovered)*; Broadway Sandwich Market *(discovered)*; Broadway@Main Coworking Space *(wrong_kind)*; Mirror Labyrinth NY - for California *(discovered)*

**disc-p3-way_home** · way_home · ✓ passed · 11 programs · 5/5 picks returned by a program
> Let me hypothesize. The person wants places related to development, construction, change — "what is actually going up behind those fences and who decided it". So maybe places like community gardens, artwork, viewpoints, libraries... Actually their favorite excuses: a market and a wall someone painted. So market + artwork. But the curiosity is about development — maybe galleries, murals, historic sites.  Way home: Pal…
```
1. route(Palo Alto → San Mateo) | near(artwork, gallery; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(8)  →  6 places
2. route(Palo Alto → San Mateo) | near(market, cafe, bakery; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(8)  →  3 places
3. route(Palo Alto → San Mateo) | near(community_garden, historic, park; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(8)  →  6 places
4. route(Palo Alto → San Mateo) | near(any; ≤10) | match | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(8)  →  4 places
5. route(Palo Alto → San Mateo)  →  4 places
6. route(Palo Alto → San Mateo) | near(library, books, public_bookcase; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(8)  →  4 places
7. route(Palo Alto → San Mateo) | near(any; ≤10) | match | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(10)  →  5 places
8. route(Palo Alto → San Mateo) | near(any; ≤10) | match | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(6)  →  4 places
9. reach(Hillsdale; ≤10 min) | near(any; ≤10) | match | long_tail | exclude(near San Mateo, ≤10) | limit(6)  →  6 places
10. route(Palo Alto → San Mateo) | near(artwork, market, cafe, coworking, historic, books; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 3) | limit(5)  →  5 places
11. route(Palo Alto → San Mateo) | near(artwork, cafe, coworking, historic; ≤10) | match | long_tail | exclude(near San Mateo, ≤10) | limit(8)  →  5 places
```
Picks: First Train *(wrong_kind)*; Crisantemos *(discovered)*; Broadway Sandwich Market *(discovered)*; Broadway@Main Coworking Space *(wrong_kind)*; Mirror Labyrinth NY - for California *(discovered)*

**disc-p4-meet** · meet · ✓ passed · 11 programs · 5/5 picks returned by a program
> Let me think through this carefully.  The person: works at a bike shop near Diridon (San Jose Diridon Caltrain). Tuesdays at workshop in Mountain View Caltrain. Sundays at market near home (Diridon). Friend lives near California Avenue Caltrain (Daly City? California Avenue Caltrain in Daly City). Find a spot both can get to: eat something, then sit where the neighbourhood actually gathers. They ride at most 40 minut…
```
1. reach(San Jose Diridon + California Avenue; ≤40 min) | near(cafe, market, bike_shop, park; ≤12) | long_tail | diversify(station, 1) | limit(10)  →  10 places
2. reach(San Jose Diridon + California Avenue; ≤40 min) | near(cafe, market, bike_shop, park, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
3. reach(California Avenue; ≤40 min) | near(park, community_garden, market, cafe; ≤10) | long_tail | limit(15)  →  15 places
4. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, community_garden, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 2) | limit(20)  →  20 places
5. reach(California Avenue; ≤40 min) | near(market, community_garden, park, cafe; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
6. reach(California Avenue; ≤40 min) | near(market, community_garden, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | limit(20)  →  20 places
7. reach(San Jose Diridon + California Avenue; ≤40 min) | near(bike_shop, market, park, community_garden, cafe; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | limit(30)  →  30 places
8. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, park, community_garden, bike_shop; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | rank(ride) | limit(20)  →  20 places
9. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 3) | limit(20)  →  20 places
10. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  7 places
11. reach(California Avenue; ≤40 min) | near(community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | limit(15)  →  3 places
```
Picks: Merrill Street Plaza *(discovered)*; Palo Alto Farmer's Market *(discovered)*; Olympus Caffè & Bakery *(discovered)*; Forge Garden *(wrong_kind)*; Walt's Cycle *(discovered)*

**disc-p4-outing** · outing · ✗ turn_limit · 14 programs · 0/0 picks returned by a program
> Let me parse the request.  Person: works at bike shop near Diridon platforms (San Jose Diridon Caltrain). Tuesdays at workshop at Mountain View Caltrain. Sunday mornings market near home (San Jose Diridon Caltrain). Lives near San Jose Diridon Caltrain. Ride ≤40 min from San Jose Diridon Caltrain. Likes market, cafe, bike shop, park. Walk ≤12 min from station. Already knows places within 10-min walk of home station. …
```
1. route(San Jose Diridon → Mountain View) | reach({'San Jose Diridon': ['Mountain View', 'Palo Alto', 'Redwood City', 'Millbrae', 'Milpitas']}; ≤40 min) | near(trailhead, peak, viewpoint; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(8)  →  0 places
2. reach(San Jose Diridon; ≤40 min) | near(trailhead, peak; ≤12) | limit(12)  →  0 places
3. reach(San Jose Diridon; ≤40 min) | near(trailhead, peak; ≤12) | limit(12)  →  0 places
4. near(any; ≤12) | limit(5)  →  ✗ near starts from stations
5. route(San Jose Diridon → Mountain View) | near(trailhead, peak; ≤12) | limit(12)  →  0 places
6. route(Mountain View → Palo Alto) | near(cafe; ≤12) | limit(12)  →  12 places
7. route(San Jose Diridon → Mountain View) | near(cafe; ≤12) | limit(8)  →  8 places
8. route(San Jose Diridon → Millbrae) | near(trailhead, peak, viewpoint; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(8)  →  0 places
9. route(San Jose Diridon → Palo Alto) | near(trailhead, peak, viewpoint; ≤12) | limit(8)  →  0 places
10. route(San Jose Diridon → Mountain View) | near(trailhead, peak, viewpoint, park; ≤12) | limit(10)  →  8 places
11. route(San Jose Diridon → Redwood City) | near(trailhead, peak, viewpoint, park; ≤12) | limit(12)  →  12 places
12. route(San Jose Diridon → Millbrae) | near(park, trailhead, peak, viewpoint, gallery; ≤12) | limit(12)  →  12 places
13. route(Mountain View → Redwood City) | near(trailhead, peak, viewpoint; ≤12) | limit(8)  →  0 places
14. reach(San Jose Diridon; ≤40 min) | limit(20)  →  18 places
```

**disc-p4-way_home** · way_home · ✗ answer · 8 programs · 5/5 picks returned by a program
> Let me parse the request. The person: - Works at a bike shop near Diridon platforms - Tuesdays at workshop (Mountain View Caltrain) rebuilding donated bikes - Sundays at Sunday morning market near home (San Jose Diridon Caltrain) - Curiosity: why some spots work vs sit — who decides where people gather; want to watch a crowd form for a reason they haven't figured out yet coming home from workshop (Mountain View Caltr…
```
1. route(Mountain View → San Jose Diridon) | near(park, community_garden, market, cafe, bike_shop; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 1) | limit(10)  →  3 places
2. route(Mountain View → San Jose Diridon)  →  3 places
3. route(Mountain View → San Jose Diridon) | near(market; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(10)  →  1 places
4. route(Mountain View → San Jose Diridon) | near(any; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 3) | limit(15)  →  9 places
5. route(Mountain View → San Jose Diridon) | near(park, trailhead, peak, bike_shop, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 3) | limit(15)  →  7 places
6. route(Mountain View → San Jose Diridon) | near(market, cafe, park, bike_shop, attraction; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 3) | limit(15)  →  6 places
7. route(Mountain View → San Jose Diridon) | near(market, bike_shop; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | limit(10)  →  2 places
8. route(Mountain View → San Jose Diridon) | near(park, community_garden; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  3 places
```
Picks: Mountain View Farmer's Market *(lookup)*; Plaza del Sol *(wrong_kind)*; Olympus Caffè & Bakery *(lookup)*; Jackson Park *(lookup)*; Walt's Cycle *(discovered)*

**disc-p5-meet** · meet · ✗ length · 3 programs · 0/0 picks returned by a program
> Let me parse the request. The user lives near Balboa Park BART (San Diego, CA — actually Balboa Park is in San Diego... wait, BART doesn't go to San Diego. Balboa Park BART is in... hmm, actually there's a Balboa Park station? Let me think. There's "Balboa Park" stations in San Diego? Actually the engine knows the network. Balboa Park BART... Hmm, actually I recall there's no Balboa Park BART in SF Bay Area. But the …
```
1. reach(Balboa Park + Lake Merritt; ≤30 min) | near(books, public_bookcase, library, art_shop; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 2) | limit(12)  →  12 places
2. route(Montgomery Street → Balboa Park) | near(library; ≤10) | limit(10)  →  8 places
3. reach(Balboa Park + Lake Merritt; ≤30 min) | near(books, public_bookcase, art_shop; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 2) | limit(15)  →  15 places
```

**disc-p5-outing** · outing · ✓ passed · 3 programs · 4/4 picks returned by a program
> Let me parse the request.  Lives near Balboa Park BART. Bakery in North Beach (Montgomery Street BART) Tue-Fri mornings. Saturdays at bike-repair co-op near 16th and Mission (16th Street / Mission BART). Free weekday afternoon (e.g., Tuesday-Friday afternoon). Wants two places of the same kind, far enough apart that they feel like different towns, where they can walk in and see what each keeps and who is using it. In…
```
1. route(Montgomery St → Balboa Park) | near(library; ≤10)  →  8 places
2. reach(Balboa Park; ≤30 min) | near(library; ≤10)  →  18 places
3. reach(Balboa Park; ≤30 min) | near(library; ≤10) | diversify(station, 1) | limit(10)  →  10 places
```
Picks: Mission Temporary Branch, San Francisco Public Library *(discovered)*; Main Branch Oakland Public Library *(discovered)*; Glen Park Branch Library *(discovered)*; César E. Chávez Branch Oakland Public Library *(discovered)*

**disc-p5-outing** · outing · ✓ passed · 4 programs · 4/4 picks returned by a program
> Let me parse the request carefully.  Person: - Lives near Balboa Park BART - Works early counter at a bakery in North Beach (Montgomery Street BART), Tue-Fri mornings - Saturdays at bike-repair co-op near 16th and Mission (16th Street / Mission BART) - Idea of good afternoon: shelf of used books and a bench - Curiosity: ride home passes two branch libraries that look built from same drawing, but one is packed and the…
```
1. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 1) | limit(10)  →  10 places
2. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | match | diversify(station, 1) | limit(10)  →  6 places
3. reach(Balboa Park; ≤30 min) | near(art_shop, books, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | diversify(kind, 2) | limit(10)  →  6 places
4. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | match | rank(ride) | limit(8)  →  6 places
```
Picks: Mission Temporary Branch, San Francisco Public Library *(discovered)*; Main Branch Oakland Public Library *(discovered)*; Glen Park Branch Library *(discovered)*; César E. Chávez Branch Oakland Public Library *(discovered)*

**disc-p5-way_home** · way_home · ✓ passed · 8 programs · 5/5 picks returned by a program
> Let me hypothesize and run discover programs.  Request: way_home type, stations Montgomery Street BART -> Balboa Park BART. Curiosity: comparing two branch libraries along the way home, one packed one half-empty; riding minutes. Likely two libraries: along route from Montgomery Street BART to Balboa Park — BART line: Montgomery Street -> Embarcadero -> Montgomery... actually BART line through city: Montgomery Street,…
```
1. route(Montgomery Street → Balboa Park) | near(library, public_bookcase, books; ≤10) | exclude(near Balboa Park, ≤10)  →  29 places
2. route(Montgomery Street → Balboa Park) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | limit(20)  →  8 places
3. route(Montgomery Street → Balboa Park) | near(library; ≤10) | match  →  2 places
4. route(Montgomery Street → Balboa Park) | near(library; ≤10) | match  →  2 places
5. route(Montgomery Street → Balboa Park)  →  7 places
6. route(Montgomery Street → Balboa Park) | near(art_shop, gallery, viewpoint, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | limit(20)  →  20 places
7. route(Montgomery Street → Balboa Park) | near(viewpoint, park; ≤10) | exclude(near Balboa Park, ≤10)  →  25 places
8. route(Montgomery Street → Balboa Park) | near(books; ≤10) | exclude(near Balboa Park, ≤10) | long_tail | limit(15)  →  13 places
```
Picks: Mission Temporary Branch, San Francisco Public Library *(discovered)*; Glen Park Branch Library *(discovered)*; Far West Library for Educational Research and Development *(discovered)*; Yerba Buena Gardens Conservatory *(lookup)*; Friends Bookstore *(discovered)*

**disc-p6-meet** · meet · ✗ format · 11 programs · 0/0 picks returned by a program
> Let me parse the request.  Person: works counter at hardware store in Temescal (MacArthur BART), takes BART two stops to get there (from Downtown Berkeley: Downtown Berkeley → Ashby? Actually Temescal is on the Richmond line: Downtown Berkeley → Ashby → Fruitvale → MacArthur? No wait. Let me think.  BART stations on Richmond/Daly lines: Downtown Berkeley? Actually the person says "Up in Temescal... take BART two stop…
```
1. route(Downtown Berkeley → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | diversify(station, 1) | limit(10)  →  3 places
2. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | diversify(station, 2) | limit(12)  →  12 places
3. route(Downtown Berkeley → Montgomery Street) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | diversify(kind, 1) | limit(10)  →  4 places
4. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(any; ≤12) | long_tail | diversify(kind, 1) | limit(20)  →  20 places
5. route(Downtown Berkeley → MacArthur) | near(park, community_garden, trailhead, viewpoint, historic, library; ≤12) | long_tail | diversify(station, 2) | limit(12)  →  6 places
6. route(Downtown Berkeley → MacArthur) | near(any; ≤12) | match | long_tail | diversify(kind, 1) | limit(12)  →  5 places
7. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(park, community_garden, trailhead, viewpoint; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 3) | limit(12)  →  12 places
8. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(viewpoint; ≤12) | long_tail | limit(12)  →  1 places
9. route(Downtown Berkeley → Montgomery Street) | near(any; ≤12) | long_tail | match | diversify(kind, 1) | limit(12)  →  11 places
10. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(trailhead; ≤12) | long_tail | limit(10)  →  1 places
11. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(park, community_garden, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | limit(30)  →  30 places
```

**disc-p6-outing** · outing · ✗ turn_limit · 14 programs · 0/0 picks returned by a program
> Let me parse the person: lives near Downtown Berkeley BART (home station). Works at hardware store in Temescal (MacArthur BART) - BART two stops. Thursday evenings community-garden plot near Ashby (Ashby BART). Saturday mornings at edge of marina with binoculars - presumably Berkeley Marina? He wants: from the train between his two stops (MacArthur and Ashby? Actually two stops from Temescal... "take BART two stops t…
```
1. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(10)  →  10 places
2. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic, peak; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(20)  →  20 places
3. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic, peak; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(total) | limit(12)  →  12 places
4. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(any; ≤12) | long_tail | match | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(25)  →  8 places
5. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(trailhead, viewpoint, peak, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(25)  →  25 places
6. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(trailhead, viewpoint, peak; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | limit(20)  →  3 places
7. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, community_garden; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(25)  →  25 places
8. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(community_garden, trailhead; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(25)  →  15 places
9. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(any; ≤12) | long_tail | match | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(20)  →  11 places
10. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(any; ≤12) | long_tail | exclude(13 names) | diversify(station, 1) | limit(30)  →  30 places
11. from(Millbrae) | reach(Millbrae; ≤20 min) | near(trailhead, viewpoint, peak, park, historic, community_garden; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | limit(20)  →  20 places
12. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, trailhead, peak, viewpoint, historic; ≤12) | long_tail | match | exclude(near Downtown Berkeley, ≤10) | limit(20)  →  18 places
13. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, trailhead, peak, historic, community_garden, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | exclude(19 names) | limit(20)  →  20 places
14. from(Downtown Berkeley) | reach(Downtown Berkeley; ≤30 min) | near(park, trailhead, peak, viewpoint, historic, community_garden; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | exclude(20 names) | match | limit(20)  →  10 places
```

**disc-p6-way_home** · way_home · ✓ passed · 6 programs · 4/4 picks returned by a program
> Let me parse the request.  Person: works counter at hardware store in Temescal (MacArthur BART). Lives near Downtown Berkeley BART. Thursday evenings at community-garden plot near Ashby (Ashby BART). Saturday mornings at edge of marina with binoculars (Marin?). The curiosity: from the train between her two stops, she sees slivers of green behind warehouses, weed-choked lots, row of trees along a wall — which were nev…
```
1. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(10)  →  6 places
2. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | exclude(near Downtown Berkeley, ≤10) | diversify(station, 3)  →  9 places
3. route(MacArthur → Downtown Berkeley) | near(trailhead, viewpoint; ≤12) | long_tail  →  0 places
4. route(MacArthur → Downtown Berkeley) | reach(MacArthur; ≤4 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | exclude(1 names) | diversify(station, 3) | limit(6)  →  6 places
5. route(MacArthur → Downtown Berkeley) | limit(20)  →  3 places
6. route(MacArthur → Downtown Berkeley) | near(park, community_garden, trailhead, viewpoint, historic; ≤10) | long_tail | exclude(2 names) | exclude(near Downtown Berkeley, ≤10) | diversify(kind, 2)  →  5 places
```
Picks: Webb Block *(discovered)*; Greg Brown Mini-Park *(discovered)*; Malcolm X School Park *(discovered)*; Historic Lorin District *(discovered)*

**disc-p7-meet** · meet · ✓ passed · 6 programs · 5/5 picks returned by a program
> Let me hypothesize.  The person is a baker in Menlo Park weekdays, farm stall Saturdays at California Avenue market, friend near Sunnyvale Caltrain. Limits: they live near Redwood City Caltrain; each rides at most 35 minutes. They want a middle ground between Redwood City (home) and friend's Sunnyvale — market or old storefront, plus coffee.  The curiosity: the weekly parking lot market rising and falling — who is fi…
```
1. reach(Redwood City + Sunnyvale; ≤35 min) | near(market; ≤10) | long_tail | diversify(station, 2) | limit(10)  →  7 places
2. reach(Redwood City + Sunnyvale; ≤35 min) | near(historic, gallery, public_bookcase; ≤10) | long_tail | diversify(station, 2) | limit(12)  →  12 places
3. reach(Redwood City + Sunnyvale; ≤35 min) | near(cafe, bakery, market; ≤10) | long_tail | diversify(station, 2) | limit(15)  →  15 places
4. reach(Redwood City + Sunnyvale; ≤35 min) | near(market, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | long_tail | diversify(station, 2) | limit(15)  →  15 places
5. reach(Redwood City + Sunnyvale; ≤35 min) | near(any; ≤10) | match | exclude(near Redwood City, ≤10) | long_tail | diversify(station, 2) | limit(15)  →  2 places
6. reach(Redwood City + Sunnyvale; ≤35 min) | near(any; ≤10) | match | exclude(near Redwood City, ≤10) | long_tail | diversify(station, 2) | limit(15)  →  15 places
```
Picks: Palo Alto Farmer's Market *(discovered)*; Verve Coffe Roasters *(discovered)*; Menlo Park Train Station *(discovered)*; Mountain View Farmer's Market *(discovered)*; Little Free Library *(discovered)*

**disc-p7-outing** · outing · ✓ passed · 8 programs · 5/5 picks returned by a program
> Let me understand the request carefully.  The person: opens bakery counter in Menlo Park weekday mornings, up at 4am, on train after 5. Saturdays at farm stall at market near California Avenue. Whole week built around things that appear early and vanish by noon. Likes coffee standing up, warm loaf, buildings with old signs.  Wonder: Every week the same parking lot turns into a market and then stops being one — never …
```
1. reach(Redwood City; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | diversify(station, 2)  →  53 places
2. reach(Redwood City; ≤35 min) | near(market; ≤10) | exclude(near Redwood City, ≤10) | limit(15)  →  7 places
3. reach(Redwood City; ≤35 min) | limit(40)  →  30 places
4. reach(Redwood City; ≤35 min) | limit(30)  →  30 places
5. reach(Redwood City; ≤35 min) | near(public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | limit(15)  →  10 places
6. reach(Redwood City; ≤35 min) | near(market, cafe, bakery, historic; ≤10) | exclude(near Redwood City, ≤10) | exclude(2 names) | limit(30)  →  30 places
7. route(Redwood City → Hayward Park) | near(any; ≤10) | limit(10)  →  10 places
8. reach(Redwood City; ≤35 min) | near(market; ≤10) | exclude(near Redwood City, ≤10) | match | exclude(2 names) | limit(15)  →  5 places
```
Picks: Belmont Farmer's Market *(discovered)*; Palo Alto Farmer's Market *(discovered)*; Burlingame Fresh Market *(discovered)*; Mountain View Farmer's Market *(discovered)*; Pirooz Market *(discovered)*

**disc-p8-meet** · meet · ✗ format · 0 programs · 0/0 picks returned by a program
> Let me understand this person's request.  The persona: fixes small electronics at a bench in a repair shop in Palo Alto (Palo Alto Caltrain), weekdays. Saturday mornings at bike shop in Sunnyvale (Sunnyvale Caltrain). Bikes the last stretch to the train. Saturday mornings help at bike shop in Sunnyvale. Any other free hour out on flat paths at edge of bay, where they keep a scribbled list of what they've seen.  Curio…
```
```

**disc-p8-outing** · outing · ✗ turn_limit · 14 programs · 0/0 picks returned by a program
> Let me analyze this request carefully.  The person: - Fixes small electronics at a bench in a repair shop in Palo Alto - Bikes the last stretch to the train most evenings (Palo Alto Caltrain) - Saturday mornings at a bike shop in Sunnyvale (Sunnyvale Caltrain) - Any other free hour, out on flat paths at the edge of the bay - Interested in winter when the water comes up — where the water sits, what places look like in…
```
1. route(Mountain View → Palo Alto) | reach(Mountain View + Palo Alto; ≤35 min) | near(park, trailhead, viewpoint; ≤12) | long_tail | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(10)  →  10 places
2. reach(Mountain View + Palo Alto; ≤35 min) | near(any; ≤12) | match | long_tail | exclude(near Mountain View, ≤10) | diversify(station, 1) | limit(10)  →  8 places
3. reach(Mountain View + Palo Alto; ≤35 min) | near(any; ≤12) | match | exclude(near Mountain View, ≤10) | diversify(station, 1) | limit(12)  →  3 places
4. reach(Mountain View; ≤35 min) | near(park; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(25)  →  25 places
5. reach(Mountain View; ≤35 min) | near(any; ≤12) | long_tail | exclude(near Mountain View, ≤10) | rank(ride) | diversify(station, 1) | limit(15)  →  15 places
6. route(Mountain View → Millbrae) | reach(Millbrae; ≤0 min) | near(any; ≤12) | long_tail | exclude(near Mountain View, ≤10) | limit(12)  →  12 places
7. reach(Mountain View; ≤35 min) | near(any; ≤12) | exclude(near Mountain View, ≤10) | rank(ride) | diversify(station, 2) | limit(20)  →  20 places
8. reach(Mountain View; ≤35 min) | near(any; ≤12) | exclude(near Mountain View, ≤10) | rank(ride) | limit(40)  →  40 places
9. route(Mountain View → Millbrae) | near(any; ≤12) | rank(walk) | limit(8)  →  8 places
10. near(park, trailhead, viewpoint, historic, library, books, bike_shop; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 2) | limit(20)  →  ✗ near starts from stations
11. reach(Millbrae + San Mateo + Burlingame + San Carlos + Redwood City; ≤0 min) | near(park, trailhead, viewpoint, historic, library, books, bike_shop; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 3) | limit(24)  →  0 places
12. reach(Millbrae; ≤0 min) | near(park, trailhead, viewpoint, historic, library, books, bike_shop; ≤12) | exclude(near Millbrae, ≤10) | long_tail | limit(12)  →  0 places
13. reach(San Mateo; ≤0 min) | near(park, trailhead, viewpoint, historic, library, books, bike_shop, museum; ≤12) | exclude(near San Mateo, ≤10) | long_tail | limit(12)  →  1 places
14. reach(San Mateo; ≤0 min) | near(park, trailhead, viewpoint, historic, library, books, bike_shop, museum; ≤12) | exclude(near Mountain View, ≤10) | long_tail | limit(12)  →  5 places
```

## thinkingmachines/inkling-2-mini · discover-program

26 tasks · 168 programs · passed 12 · 57/58 picks were returned by one of the task's programs · errors: none · first → last program: {'+route': 2, '-limit': 2, '-reach': 2, '-near': 2, '-long_tail': 7, '-exclude': 4, '-diversify': 11, '+rank': 7, '+exclude': 7, '+diversify': 6, '+limit': 8, '+near': 5, '+long_tail': 6, '+reach': 1, '-route': 2, '+from': 1}

**disc-p0-meet** · meet · ✓ passed · 8 programs · 5/5 picks returned by a program
```
1. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  5 places
2. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | limit(40)  →  40 places
3. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | diversify(kind, 2) | limit(5)  →  5 places
4. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | limit(10)  →  10 places
5. reach(24th St Mission + Rockridge; ≤35 min) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | exclude(near 24th St Mission, ≤10) | long_tail | limit(20)  →  20 places
6. reach(24th St Mission + Rockridge; ≤35 min) | near(public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | limit(10)  →  10 places
7. reach(24th St Mission + Rockridge; ≤35 min) | near(community_garden, park; ≤12) | exclude(near 24th St Mission, ≤10) | limit(10)  →  10 places
8. route(Rockridge → Embarcadero)  →  6 places
```
Picks: Original 1848 shoreline *(discovered)*; Green Apple Books *(discovered)*; Boho Petite *(discovered)*; Samm/Dalton/Cooper Mansion and Cooper Brothers Grocery *(discovered)*; Community garden *(discovered)*

**disc-p0-outing** · outing · ✗ length · 1 program · 0/0 picks returned by a program
```
1. reach(24th Street Mission; ≤35 min) | near(community_garden, historic, bakery, books, public_bookcase; ≤12) | exclude(near 24th Street Mission, ≤10) | exclude(near Downtown Berkeley, ≤12) | exclude(near Palo Alto, ≤12) | long_tail | diversify(station, 1) | limit(6)  →  6 places
```

**disc-p0-way_home** · way_home · ✓ passed · 7 programs · 5/5 picks returned by a program
```
1. route(Palo Alto → 24th St Mission) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | limit(10)  →  10 places
2. route(Palo Alto → 24th St Mission) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | limit(40)  →  40 places
3. route(Palo Alto → 24th St Mission) | near(books, public_bookcase, community_garden, historic, bakery; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | rank(ride) | diversify(station, 3) | limit(30)  →  28 places
4. route(Palo Alto → 24th St Mission) | near(community_garden; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | limit(30)  →  2 places
5. route(Palo Alto → 24th St Mission) | near(historic; ≤12) | long_tail | exclude(near 24th St Mission, ≤10) | rank(ride) | diversify(station, 4) | limit(40)  →  19 places
6. route(Palo Alto → 24th St Mission) | near(public_bookcase; ≤12) | exclude(near 24th St Mission, ≤10) | rank(ride) | limit(30)  →  6 places
7. route(Palo Alto → 24th St Mission) | near(books, public_bookcase, community_garden; ≤12) | exclude(near 24th St Mission, ≤10) | rank(ride) | limit(30)  →  16 places
```
Picks: Eureka Corner *(discovered)*; B Street Books *(discovered)*; Tanforan Memorial *(discovered)*; Historic El Camino Real *(discovered)*; Geneva Community Garden *(discovered)*

**disc-p1-meet** · meet · ✓ passed · 8 programs · 4/4 picks returned by a program
```
1. reach(Rockridge + Embarcadero; ≤30 min) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | long_tail | limit(10)  →  10 places
2. route(Embarcadero → 12th Street / Oakland City Center) | route(Embarcadero → Lake Merritt) | route(Embarcadero → West Oakland)  →  2 places
3. route(Embarcadero → 12th Street / Oakland City Center)  →  3 places
4. reach(Rockridge + Embarcadero; ≤30 min) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 2) | limit(8)  →  8 places
5. route(Embarcadero → 19th Street Oakland) | route(Embarcadero → Lake Merritt)  →  3 places
6. route(Embarcadero → 19th Street Oakland)  →  4 places
7. reach(Rockridge + Embarcadero; ≤30 min)  →  28 places
8. reach(Rockridge + Embarcadero; ≤30 min) | near(art_shop, gallery; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  10 places
```
Picks: Wolfe Pack Studios *(discovered)*; Deegs Money Mural *(discovered)*; Homage to Charlie Parker *(discovered)*; Lulu Cafe *(discovered)*

**disc-p1-outing** · outing · ✓ passed · 6 programs · 5/5 picks returned by a program
```
1. reach(Rockridge; ≤30 min) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 2) | limit(8)  →  8 places
2. reach(Rockridge; ≤30 min) | near(art_shop, gallery, museum, historic, viewpoint; ≤10) | exclude(near Rockridge, ≤10) | limit(20)  →  20 places
3. reach(Rockridge; ≤30 min) | near(art_shop; ≤10) | exclude(near Rockridge, ≤10) | limit(20)  →  20 places
4. reach(Rockridge; ≤30 min) | near(artwork; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
5. route(Rockridge → Fruitvale) | near(art_shop, gallery, artwork, cafe; ≤10) | long_tail | limit(10)  →  10 places
6. reach(Rockridge; ≤30 min) | near(gallery; ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 1) | limit(12)  →  12 places
```
Picks: Rogue Mark Studio *(discovered)*; Wolfe Pack Studios *(discovered)*; Oakstop Gallery *(discovered)*; The Marsh Arts Center *(discovered)*; Deegs Money Mural *(discovered)*

**disc-p1-way_home** · way_home · ✗ length · 8 programs · 0/0 picks returned by a program
```
1. route(Fruitvale → Rockridge)  →  6 places
2. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10) | long_tail | exclude(near Rockridge, ≤10) | diversify(station, 1) | limit(5)  →  5 places
3. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10)  →  142 places
4. route(Fruitvale → Rockridge) | near(art_shop, gallery; ≤10) | limit(20)  →  20 places
5. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Fruitvale, ≤10) | exclude(near Rockridge, ≤10) | long_tail | limit(30)  →  30 places
6. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Fruitvale, ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 1) | limit(5)  →  4 places
7. route(Fruitvale → Rockridge) | near(gallery, art_shop; ≤10) | exclude(near Fruitvale, ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 2) | limit(10)  →  8 places
8. route(Fruitvale → Rockridge) | near(art_shop, gallery, artwork, cafe; ≤10) | exclude(near Fruitvale, ≤10) | exclude(near Rockridge, ≤10) | long_tail | diversify(station, 4) | limit(15)  →  15 places
```

**disc-p1-way_home** · way_home · ✗ length · 0 programs · 0/0 picks returned by a program
```
```

**disc-p2-meet** · meet · ✓ passed · 10 programs · 5/5 picks returned by a program
```
1. reach(Glen Park + MacArthur; ≤35 min) | near(viewpoint, park, cinema, stage; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 2) | limit(12)  →  12 places
2. route(MacArthur → Powell Street) | route(MacArthur → 16th Street / Mission) | route(MacArthur → Embarcadero) | route(MacArthur → West Oakland) | route(MacArthur → 19th Street Oakland)  →  2 places
3. route(MacArthur → Powell Street)  →  7 places
4. route(MacArthur → 16th Street / Mission)  →  9 places
5. route(MacArthur → Embarcadero)  →  5 places
6. route(MacArthur → West Oakland)  →  4 places
7. route(MacArthur → 19th Street Oakland)  →  2 places
8. route(MacArthur → 12th Street / Oakland City Center)  →  3 places
9. reach(Glen Park + MacArthur; ≤20 min) | near(viewpoint; ≤12) | exclude(near Glen Park, ≤10) | long_tail | diversify(station, 2) | limit(12)  →  1 places
10. reach(Glen Park + MacArthur; ≤18 min) | near(park, viewpoint, cinema, stage; ≤12) | exclude(near Glen Park, ≤10) | long_tail | rank(total) | limit(15)  →  15 places
```
Picks: Bay Bridge and Treasure Island Viewpoint *(discovered)*; Rooftop Park *(discovered)*; 50 Beale Street Plaza *(discovered)*; Strand Theatre *(discovered)*; Phyllis Wattis Theater *(discovered)*

**disc-p2-outing** · outing · ✗ length · 3 programs · 0/0 picks returned by a program
```
1. reach(Glen Park; ≤35 min) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(12)  →  12 places
2. reach(Glen Park; ≤35 min) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | exclude(near Glen Park, ≤10) | rank(total) | limit(25)  →  25 places
3. reach(Glen Park; ≤35 min) | near(viewpoint, cinema; ≤12) | exclude(near Glen Park, ≤10) | rank(total) | limit(20)  →  14 places
```

**disc-p2-way_home** · way_home · ✗ length · 5 programs · 0/0 picks returned by a program
```
1. route(16th St Mission → Glen Park)  →  3 places
2. route(16th Street / Mission → Glen Park) | reach(16th Street / Mission; ≤6 min) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(6)  →  6 places
3. route(16th Street / Mission → Glen Park) | reach(24th Street / Mission; ≤4 min) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(station, 2) | limit(6)  →  6 places
4. reach(24th Street / Mission; ≤3 min) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | exclude(near Glen Park, ≤10) | diversify(kind, 2) | limit(10)  →  4 places
5. reach(24th Street / Mission; ≤3 min) | near(cinema, stage, park, viewpoint; ≤12) | long_tail | exclude(near Glen Park, ≤10) | limit(20)  →  14 places
```

**disc-p3-meet** · meet · ✗ length · 5 programs · 0/0 picks returned by a program
```
1. reach(San Mateo + Daly City; ≤25 min) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(6)  →  6 places
2. reach(San Mateo + Daly City; ≤25 min) | near(market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | limit(10)  →  9 places
3. reach(Daly City; ≤25 min) | limit(20)  →  17 places
4. reach(San Mateo; ≤25 min) | limit(20)  →  20 places
5. reach(San Mateo + Daly City; ≤25 min) | near(cafe, market, artwork, library; ≤10) | exclude(near San Mateo, ≤10) | limit(30)  →  30 places
```

**disc-p3-outing** · outing · ✓ passed · 7 programs · 5/5 picks returned by a program
```
1. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 1) | limit(5)  →  4 places
3. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 1) | limit(10)  →  10 places
4. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | exclude(near San Mateo, ≤10) | limit(30)  →  30 places
5. route(San Mateo → Palo Alto) | reach(Palo Alto; ≤10 min) | near(library, cafe, market, artwork; ≤10) | long_tail | limit(15)  →  15 places
6. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(ride) | limit(20)  →  20 places
7. reach(San Mateo; ≤25 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | rank(ride) | limit(25)  →  25 places
```
Picks: Pirooz Market *(discovered)*; The Juggler *(discovered)*; Prometheus Gives Fire To Man *(discovered)*; Ha Tea Handmade *(discovered)*; Tong Sui *(discovered)*

**disc-p3-way_home** · way_home · ✗ turn_limit · 10 programs · 0/0 picks returned by a program
```
1. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10)  →  67 places
2. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 2) | limit(20)  →  6 places
3. route(Palo Alto → San Mateo)  →  4 places
4. reach(Redwood City + Hillsdale; ≤20 min) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 2) | limit(12)  →  8 places
5. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | limit(50)  →  50 places
6. reach(Redwood City + Hillsdale; ≤10 min) | near(library, cafe, market, artwork, gallery, art_shop, coworking, hackerspace, books, public_bookcase, historic, park; ≤10) | exclude(near San Mateo, ≤10) | limit(30)  →  30 places
7. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(station, 5) | limit(30)  →  15 places
8. route(Palo Alto → San Mateo) | near(library, cafe, market, artwork; ≤10) | long_tail | exclude(near San Mateo, ≤10) | diversify(kind, 2) | limit(20)  →  7 places
9. route(Palo Alto → San Mateo) | near(market; ≤10) | long_tail | limit(20)  →  1 places
10. route(Palo Alto → San Mateo) | near(library; ≤10) | long_tail | exclude(near San Mateo, ≤10) | limit(20)  →  3 places
```

**disc-p4-meet** · meet · ✓ passed · 5 programs · 5/5 picks returned by a program
```
1. reach(San Jose Diridon + California Ave; ≤40 min)  →  18 places
2. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, bike_shop, park; ≤12)  →  210 places
3. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | long_tail | diversify(station, 2) | limit(20)  →  20 places
4. reach(San Jose Diridon + California Avenue; ≤40 min) | near(market, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(kind, 3) | limit(15)  →  6 places
5. reach(San Jose Diridon + California Avenue; ≤40 min) | near(bike_shop, park, market; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 3) | limit(25)  →  25 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Redwood Square *(discovered)*; Merrill Street Plaza *(discovered)*; Mora Park *(discovered)*; Palo Alto Bicycles *(discovered)*

**disc-p4-outing** · outing · ✗ turn_limit · 10 programs · 0/0 picks returned by a program
```
1. reach(San Jose Diridon; ≤40 min) | near(market, cafe, park, bike_shop; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(12)  →  12 places
2. reach(San Jose Diridon; ≤40 min) | limit(30)  →  18 places
3. reach(San Jose Diridon; ≤40 min) | limit(18)  →  18 places
4. route(San Jose Diridon → Millbrae)  →  9 places
5. reach(San Jose Diridon; ≤40 min) | near(park, trailhead, viewpoint, peak, market, cafe, bike_shop; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(16)  →  16 places
6. reach(San Jose Diridon; ≤40 min) | near(trailhead, peak, viewpoint; ≤12) | long_tail | limit(16)  →  0 places
7. reach(San Jose Diridon; ≤40 min) | near(park; ≤12) | limit(20)  →  20 places
8. reach(San Jose Diridon; ≤40 min) | near(trailhead, peak, viewpoint; ≤12) | limit(16)  →  0 places
9. reach(San Jose Diridon; ≤40 min) | near(market; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | limit(10)  →  7 places
10. reach(San Jose Diridon; ≤40 min) | near(bike_shop; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | limit(10)  →  10 places
```

**disc-p4-way_home** · way_home · ✓ passed · 7 programs · 5/5 picks returned by a program
```
1. route(Mountain View → San Jose Diridon) | near(market, cafe, bike_shop, park; ≤12) | long_tail | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(8)  →  4 places
2. route(Mountain View → San Jose Diridon) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(12)  →  5 places
3. reach(Mountain View; ≤15 min) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | diversify(station, 2) | limit(15)  →  15 places
4. route(Mountain View → San Jose Diridon)  →  3 places
5. reach(Mountain View + Sunnyvale; ≤8 min) | near(market, cafe, bike_shop, park, bakery, library; ≤12) | diversify(station, 3) | limit(15)  →  12 places
6. reach(Mountain View; ≤18 min) | near(market, cafe, bike_shop, park; ≤12) | exclude(near San Jose Diridon, ≤10) | rank(ride) | diversify(kind, 2) | limit(12)  →  8 places
7. route(Mountain View → San Jose Diridon) | near(market, cafe, bike_shop, park; ≤12) | rank(total) | diversify(kind, 2) | limit(12)  →  7 places
```
Picks: Mountain View Farmer's Market *(lookup)*; Walt's Cycle *(discovered)*; Jackson Park *(lookup)*; Coffee-n-More *(discovered)*; John P. McEnery Park *(lookup)*

**disc-p5-meet** · meet · ✗ length · 1 program · 0/0 picks returned by a program
```
1. reach(Balboa Park + Lake Merritt; ≤30 min) | near(books, public_bookcase, library, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10) | long_tail | diversify(station, 2) | limit(15)  →  15 places
```

**disc-p5-outing** · outing · ✓ passed · 7 programs · 5/5 picks returned by a program
```
1. reach(Balboa Park; ≤30 min) | near(library, books, public_bookcase, art_shop, viewpoint; ≤10) | exclude(near Balboa Park, ≤10) | long_tail  →  114 places
2. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | rank(ride) | limit(40)  →  18 places
3. route(Montgomery Street → Balboa Park)  →  7 places
4. reach(Balboa Park; ≤30 min) | near(viewpoint, books; ≤10) | exclude(near Balboa Park, ≤10) | long_tail | rank(ride) | limit(30)  →  30 places
5. reach(Balboa Park; ≤30 min) | near(viewpoint, art_shop, public_bookcase; ≤10) | exclude(near Balboa Park, ≤10) | long_tail(≤1) | limit(25)  →  25 places
6. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | rank(ride) | limit(30)  →  18 places
7. reach(Balboa Park; ≤30 min) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | diversify(station, 3) | rank(ride) | limit(25)  →  18 places
```
Picks: San Francisco Public Library - Main Library *(discovered)*; Main Branch Oakland Public Library *(discovered)*; Libreria Palabra de Dios *(discovered)*; Native Hand By Hand *(discovered)*; Little free library *(discovered)*

**disc-p5-way_home** · way_home · ✗ length · 3 programs · 0/0 picks returned by a program
```
1. route(Montgomery Street → Balboa Park) | near(library, public_bookcase, books; ≤10) | exclude(near Balboa Park, ≤10) | long_tail | diversify(station, 1) | limit(6)  →  6 places
2. route(Montgomery Street → Balboa Park) | near(library; ≤10) | exclude(near Balboa Park, ≤10) | limit(20)  →  8 places
3. route(Montgomery Street → Balboa Park) | near(public_bookcase, books; ≤10) | exclude(near Balboa Park, ≤10) | limit(30)  →  21 places
```

**disc-p6-meet** · meet · ✗ turn_limit · 13 programs · 0/0 picks returned by a program
```
1. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | exclude(near Downtown Berkeley, ≤10) | long_tail | diversify(station, 1) | limit(10)  →  10 places
2. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | exclude(near Downtown Berkeley, ≤10) | rank(ride) | diversify(station, 1) | limit(12)  →  12 places
3. route(Montgomery Street → MacArthur) | route(Montgomery Street → Ashby) | route(Montgomery Street → Lake Merritt) | route(Montgomery Street → 12th Street / Oakland City Center) | route(Montgomery Street → Coliseum) | route(Montgomery Street → Rockridge) | route(Montgomery Street → 19th Street Oakland)  →  5 places
4. reach(Montgomery Street; ≤30 min)  →  32 places
5. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | limit(40)  →  27 places
6. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(viewpoint, trailhead, community_garden; ≤12) | exclude(near Downtown Berkeley, ≤10) | limit(30)  →  19 places
7. route(Montgomery Street → Orinda) | route(Montgomery Street → North Berkeley) | route(Montgomery Street → 24th Street / Mission) | route(Montgomery Street → 16th Street / Mission) | route(Montgomery Street → MacArthur) | route(Montgomery Street → Ashby) | route(Montgomery Street → West Oakland) | route(Montgomery Street → Fruitvale)  →  5 places
8. route(Montgomery Street → Orinda)  →  8 places
9. route(Montgomery Street → Ashby)  →  7 places
10. route(Montgomery Street → North Berkeley)  →  9 places
11. route(Montgomery Street → 24th Street / Mission)  →  5 places
12. route(Montgomery Street → 16th Street / Mission)  →  4 places
13. reach(Downtown Berkeley + Montgomery Street; ≤30 min) | near(park, trailhead, viewpoint; ≤12) | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(40)  →  40 places
```

**disc-p6-outing** · outing · ✗ turn_limit · 10 programs · 0/0 picks returned by a program
```
1. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10)  →  193 places
2. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(15)  →  15 places
3. route(Downtown Berkeley → Millbrae) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(15)  →  15 places
4. route(Downtown Berkeley → Richmond) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(ride) | limit(15)  →  15 places
5. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(12)  →  12 places
6. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(30)  →  28 places
7. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 1) | limit(28)  →  28 places
8. reach(Downtown Berkeley; ≤30 min) | near(trailhead, viewpoint; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | diversify(station, 2) | limit(15)  →  2 places
9. route(Downtown Berkeley → Millbrae) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10)  →  160 places
10. reach(Downtown Berkeley; ≤30 min) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | exclude(near Ashby, ≤10) | exclude(near North Berkeley, ≤10) | exclude(near MacArthur, ≤10) | exclude(near El Cerrito Plaza, ≤10) | exclude(near El Cerrito Del Norte, ≤10) | diversify(station, 1) | limit(20)  →  20 places
```

**disc-p6-way_home** · way_home · ✓ passed · 4 programs · 5/5 picks returned by a program
```
1. route(MacArthur → Downtown Berkeley)  →  3 places
2. from(Ashby) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(walk) | limit(12)  →  8 places
3. from(MacArthur) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(near Downtown Berkeley, ≤10) | rank(walk) | limit(12)  →  5 places
4. from(Ashby) | near(park, community_garden, trailhead, viewpoint, historic; ≤12) | long_tail | exclude(1 names) | exclude(near Downtown Berkeley, ≤10) | diversify(kind, 2) | limit(8)  →  4 places
```
Picks: Webb Block *(discovered)*; Greg Brown Mini-Park *(discovered)*; Grove Park *(discovered)*; Prince Street Mini Park *(discovered)*; Aerostat Park *(discovered)*

**disc-p7-meet** · meet · ✓ passed · 4 programs · 4/5 picks returned by a program
```
1. reach(Redwood City + Sunnyvale; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | exclude(near Redwood City, ≤10) | diversify(station, 2) | limit(8)  →  8 places
2. reach(Redwood City + Sunnyvale; ≤35 min) | near(market, bakery, cafe, historic, public_bookcase; ≤10) | long_tail | exclude(near Redwood City, ≤10) | diversify(station, 2) | limit(10)  →  10 places
3. reach(Redwood City + Sunnyvale; ≤35 min) | near(market; ≤10) | long_tail | exclude(near Redwood City, ≤10) | limit(10)  →  7 places
4. reach(Redwood City + Sunnyvale; ≤35 min) | near(public_bookcase; ≤10) | long_tail | exclude(near Redwood City, ≤10) | limit(10)  →  7 places
```
Picks: Mountain View Farmer's Market *(discovered)*; Palo Alto Farmer's Market *(discovered)*; Palo Alto's First Community House *(discovered)*; Olympus Caffè & Bakery *(discovered)*; Verve Coffe Roasters *(discovered)*

**disc-p7-outing** · outing · ✓ passed · 6 programs · 4/4 picks returned by a program
```
1. reach(Redwood City; ≤35 min) | near(market; ≤10) | long_tail | exclude(near Redwood City, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Redwood City; ≤35 min) | near(market, cafe, bakery, historic, public_bookcase; ≤10) | long_tail | exclude(near Redwood City, ≤10) | exclude(near Menlo Park, ≤10) | exclude(near California Avenue, ≤10) | diversify(station, 2) | limit(15)  →  15 places
3. reach(Redwood City; ≤35 min) | near(market; ≤10) | long_tail | exclude(near Redwood City, ≤10) | exclude(near Menlo Park, ≤10) | exclude(near California Avenue, ≤10) | limit(20)  →  5 places
4. route(Redwood City → California Avenue) | route(Redwood City → Mountain View) | route(Redwood City → Burlingame)  →  4 places
5. route(Redwood City → California Avenue)  →  3 places
6. route(Redwood City → Mountain View)  →  3 places
```
Picks: Belmont Farmer's Market *(discovered)*; Palo Alto Farmer's Market *(discovered)*; Pirooz Market *(discovered)*; Burlingame Fresh Market *(discovered)*

**disc-p8-meet** · meet · ✗ turn_limit · 10 programs · 0/0 picks returned by a program
```
1. route(Mountain View → Redwood City)  →  3 places
2. reach(Mountain View + Redwood City; ≤35 min)  →  23 places
3. reach(Mountain View + Redwood City; ≤35 min) | near(park, library, books, historic, bike_shop; ≤12)  →  156 places
4. reach(Mountain View + Redwood City; ≤35 min) | near(park, library, books, historic, bike_shop; ≤12) | exclude(near Mountain View, ≤10) | long_tail | rank(total) | diversify(kind, 1) | limit(6)  →  5 places
5. reach(Mountain View + Redwood City; ≤35 min) | near(books, library; ≤12) | exclude(near Mountain View, ≤10) | long_tail  →  26 places
6. route(Mountain View → Menlo Park)  →  3 places
7. route(Palo Alto → Redwood City)  →  2 places
8. route(Mountain View → Redwood City) | near(park, community_garden, trailhead, viewpoint, peak, historic, historic, bike_shop, library, books; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 3) | limit(15)  →  7 places
9. route(Mountain View → Redwood City) | near(park, community_garden, historic, library, bike_shop, books, viewpoint, trailhead; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(kind, 1) | limit(10)  →  5 places
10. route(Mountain View → Redwood City) | near(park, community_garden, historic, library, bike_shop, books, viewpoint, trailhead, peak; ≤12) | exclude(near Mountain View, ≤10) | long_tail | limit(30)  →  30 places
```

**disc-p8-outing** · outing · ✗ turn_limit · 10 programs · 0/0 picks returned by a program
```
1. reach(Mountain View; ≤35 min) | near(park, historic, library, bike_shop, books; ≤12) | exclude(near Mountain View, ≤10) | diversify(station, 1) | limit(5)  →  5 places
2. reach(Mountain View; ≤35 min) | near(park, trailhead, viewpoint, historic, library, bike_shop, books, observatory; ≤12) | exclude(near Mountain View, ≤10) | limit(25)  →  25 places
3. reach(Mountain View; ≤35 min) | near(park, trailhead, viewpoint, historic, library, bike_shop, books, observatory; ≤12) | exclude(near Mountain View, ≤10) | rank(ride) | limit(30)  →  30 places
4. route(Mountain View → Millbrae) | near(park, trailhead, viewpoint, historic, library, books; ≤12) | limit(10)  →  10 places
5. reach(Mountain View; ≤35 min) | near(park, trailhead, viewpoint, historic, library, bike_shop, books; ≤12) | exclude(near Mountain View, ≤10) | long_tail | diversify(station, 2) | limit(12)  →  12 places
6. reach(Mountain View; ≤35 min) | near(park, trailhead, viewpoint, historic, library, bike_shop, books, observatory; ≤12) | long_tail | diversify(station, 1) | limit(40)  →  22 places
7. reach(Mountain View; ≤35 min) | near(park, trailhead, viewpoint, historic, library, bike_shop, books, observatory; ≤12) | long_tail | exclude(near Mountain View, ≤10) | rank(ride) | limit(30)  →  30 places
8. reach(Mountain View; ≤35 min) | near(trailhead, viewpoint, observatory; ≤12) | long_tail | limit(15)  →  1 places
9. reach(San Mateo; ≤15 min) | near(park, historic, viewpoint, trailhead, library, books, bike_shop, observatory; ≤12) | limit(20)  →  20 places
10. reach(Millbrae; ≤15 min) | near(park, historic, viewpoint, trailhead, library, books, bike_shop, observatory; ≤12) | limit(20)  →  20 places
```

