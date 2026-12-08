# way2bay-Bench: places and questions

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->

| Dataset | #POIs | #QA items | Personas |
|---|---|---|---|
| way2bay-Bench (candidates, 2026-12-08) | 23,360 | 269 | 9 |
| TourismQA-NYC (Spatial-RAG, for scale) | 9,470 | 17,448 | — |

## The places

- **23,360 places** the agents can reach: 12,185 places, 11,155 essentials, 20 ai_companys; 58 categories; most common: restaurant 7,287, cafe 2,438, park 2,190, grocery 1,840, historic 1,059, artwork 888, laundry 836, gym 727, bakery 578, public_bookcase 567.
- **By region:** East Bay 9,259, South Bay 6,386, San Francisco 5,880, Peninsula 1,057, North Bay and beyond 778.
- **Text:** 2,371 (10%) have a description beyond the name (Wikidata, notes, artwork type); 1,272 have a Wikipedia article in some language.
- **Graph:** 6,505 (28%) within a 15-minute walk of one of 79 BART and Caltrain stations; 171 rail links; 41 SF neighborhoods.

## The questions

| Family | Items | Kinds |
|---|---|---|
| QA | 148 | containment 15, walk_time 15, nearest_station 15, transit_time 15, rent_compare 15, hills_compare 15, count_nearby 15, fame_compare 15, direction 15, freshness 13 |
| Analytics | planned | about 40 (GIS analytics with SQL golds; the evaluator agent's families) |
| Decision | 14 | live 7, live_frontier 7 |
| Experience | 74 | explore 8, routine 8, experience 8, memory 8, abstain 8, culture 8, graph 8, personal 7, living 6, opportunities 5 |
| Fellowship | 17 | meet 17 |
| Discovery | 16 | outing 9, way_home 7 |

Questions are 23 words long at the median (245 at the 90th percentile): persona tasks carry the person's own words, their curiosity and the limits they are graded by.
