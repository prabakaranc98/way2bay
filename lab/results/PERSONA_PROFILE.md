# C08 personas: profile

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->













9 personas written by the persona designer agent (agent:deepseek/deepseek-v4.1-flash-1017); p0 from the owner's brief. 25 tasks kept (way_home 7, outing 9, meet 9).

## The set

- **Homes:** 9 distinct; regions San Francisco 3, East Bay 2, Peninsula 2, South Bay 2.
- **Tastes:** 17 of 58 kinds used; most common historic (4), cafe (4), park (4), books (3), public_bookcase (3), viewpoint (3).
- **How alike (mean pairwise Jaccard, lower = more varied):** tastes 0.141, curiosity words 0.039; the first batch, set aside for copying the prompt's example: tastes 0.166, curiosity words 0.076.

## Each persona

| id | home (region) | weekly | likes | walk / ride | curiosity |
|---|---|---|---|---|---|
| p0 | 24th Street / Mission BART (San Francisco) | Tuesdays Stanford, for lab meeting and the library; Thursdays Berkeley, for a seminar and office hours | books, public_bookcase, community_garden, historic, bakery | 12 / 35 min | The city buried most of its creeks before anyone mapped them properly, and I keep wondering which ones still show above ground — in a garden's damp corner, in the dip of a street, in a name over a shop door. |
| p1 | Rockridge BART (East Bay) | Mondays, Wednesdays and Fridays, nights the hospital ward in Oakland; Saturdays a shared print shop's Saturday open studio | art_shop, gallery, artwork, cafe | 10 / 30 min | New murals keep appearing on walls I walk past twice a week and I have never once seen one being made — I wonder how a wall gets chosen, who pays for it, and how long it takes from first sketch to the last coat of varnish. |
| p2 | Glen Park BART (San Francisco) | Tuesdays through Fridays, evenings the box office of the repertory cinema in the Mission; Saturdays an ushering shift at a downtown theatre | cinema, stage, park, viewpoint | 12 / 35 min | Every place I love has a mood that belongs to an hour — a theatre at eleven in the morning, a pocket park at seven, a rooftop after the last show — and I wonder what the places near me are like in the hours I never get to see them. |
| p3 | San Mateo Caltrain (Peninsula) | Tuesdays and Thursdays the lab bench on campus; Saturdays a Saturday shift at the neighbourhood library | library, cafe, market, artwork | 10 / 25 min | Two years on the same line and every month there is a new chain-link fence and one fewer shop; I want to know what is actually going up behind those fences and who decided it, because from the window I honestly can't tell. |
| p4 | San Jose Diridon Caltrain (South Bay) | Tuesdays the workshop where we rebuild donated bikes; Sundays the Sunday morning market near home | market, cafe, bike_shop, park | 12 / 40 min | The same plaza is packed at eight on a Sunday and empty by eleven, while a corner a block over gets the same six people every single morning — I want to know who decides where people gather, and why one spot works and the next one just sits there. |
| p5 | Balboa Park BART (San Francisco) | Tuesday, Wednesday, Thursday and Friday mornings the bakery counter in North Beach; Saturdays the bike-repair co-op near 16th and Mission | books, public_bookcase, library, art_shop, viewpoint | 10 / 30 min | My ride home passes two branch libraries that look like they were built from the same drawing, but one is packed every time I go by and the other is half empty. I keep wondering what an honest side-by-side of them would actually show, the same books on the shelves or two different ideas of what a library is for. |
| p6 | Downtown Berkeley BART (East Bay) | weekday mornings the hardware store in Temescal; Thursday evenings my community-garden plot near Ashby | park, community_garden, trailhead, viewpoint, historic | 12 / 30 min | From the train between my two stops I can see slivers of green wedged behind warehouses and between fences, a weed-choked lot, a row of trees along a wall. I keep wondering which of those were never built on and which were simply left behind, and what actually lives in them. |
| p7 | Redwood City Caltrain (Peninsula) | weekday mornings the bakery counter in Menlo Park; Saturdays the farm stall at the market near California Avenue | market, bakery, cafe, historic, public_bookcase | 10 / 35 min | Every week the same parking lot turns into a market and then stops being one, and I have never once seen it go up or come down. I keep wondering who is first to arrive, where the trucks come from at that hour, and where all of it goes once the lot is empty again. |
| p8 | Mountain View Caltrain (South Bay) | weekdays the repair bench in Palo Alto; Saturday mornings the bike shop in Sunnyvale | park, historic, library, bike_shop, books | 12 / 35 min | I only ever see the bay edge in the dry months, cracked mud and gold grass and the same few birds, and I have no idea what it turns into once the water comes up in winter. I want to know where the water actually sits then, and what a place I think I already know looks like in a season I've never stood in. |

## What each task allows

| persona | intent | stations allowed | known | lookup set | discoverable pool |
|---|---|---|---|---|---|
| p0 | way_home | 14 | 17 | 45 | 42 |
| p0 | outing | 33 | 17 | 26 | 344 |
| p0 | meet | 26 | 17 | 45 | 298 |
| p1 | way_home | 6 | 11 | 21 | 126 |
| p1 | outing | 32 | 11 | 14 | 623 |
| p1 | meet | 28 | 11 | 38 | 594 |
| p2 | way_home | 3 | 3 | 23 | 7 |
| p2 | outing | 34 | 3 | 10 | 209 |
| p2 | meet | 25 | 3 | 13 | 183 |
| p3 | way_home | 4 | 17 | 29 | 38 |
| p3 | outing | 23 | 17 | 15 | 203 |
| p3 | meet | 8 | 17 | 19 | 35 |
| p4 | way_home | 3 | 5 | 24 | 13 |
| p4 | outing | 17 | 5 | 7 | 204 |
| p4 | meet | 18 | 5 | 26 | 189 |
| p5 | way_home | 7 | 0 | 13 | 36 |
| p5 | outing | 25 | 0 | 0 | 116 |
| p5 | meet | 18 | 0 | 8 | 103 |
| p6 | way_home | 3 | 19 | 20 | 11 |
| p6 | outing | 30 | 19 | 15 | 244 |
| p6 | meet | 27 | 19 | 42 | 220 |
| p7 | outing | 29 | 23 | 21 | 267 |
| p7 | meet | 21 | 23 | 33 | 183 |
| p8 | outing | 22 | 5 | 11 | 150 |
| p8 | meet | 23 | 5 | 23 | 138 |
