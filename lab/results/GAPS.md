# Improvement backlog (generated)

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->













From the runs' traces by `lab/evals/gaps.py`. The gis-steward agent picks one item per cycle, states what should improve, fixes it, and re-measures. Counts are (model, item) pairs.

## Names agents gave that the data does not contain (coverage or resolution)

- **Montgomery St Library**: 1 × (lfm-3-1.7b)
- **None found for pharmacy**: 1 × (ministral-3b-2512)
- **The Strand Bookstore**: 1 × (ministral-3b-2512)
- **Mission San Francisco Solano**: 1 × (ministral-3b-2512)
- **San Francisco Public Library – Main Branch**: 1 × (ministral-3b-2512)
- **The Coffee Bean & Tea Leaf**: 2 × (ministral-3b-2512)
- **The Great Emu War Monument**: 1 × (ministral-3b-2512)
- **Bread & Puppet Bakery (SF)**: 1 × (ministral-3b-2512)
- **Lands End Park (SF)**: 1 × (ministral-3b-2512)
- **Mission Museum**: 1 × (ministral-3b-2512)
- **The Contemporary Jewish Museum**: 1 × (ministral-3b-2512)
- **Powell’s City of Books**: 1 × (ministral-3b-2512)
- **Laundry by the Bay**: 1 × (ministral-3b-2512)
- **Lands End Park**: 1 × (ministral-3b-2512)
- **Powell Street Books (Powell & Market)**: 1 × (ministral-3b-2512)
- **Twin Peaks Overlook (San Francisco)**: 1 × (ministral-3b-2512)
- **The Exploratorium (Mission District)**: 1 × (ministral-3b-2512)
- **Baker Beach (North Beach)**: 1 × (ministral-3b-2512)
- **SFMOMA (San Francisco Museum of Modern Art)**: 2 × (ministral-3b-2512)
- **Tenderloin Park**: 1 × (ministral-3b-2512)
- **Mission History Plaza (Mission District)**: 1 × (ministral-3b-2512)
- **San Francisco Public Library – Main Branch (Civic Center)**: 1 × (ministral-3b-2512)
- **The Last Bookstore**: 1 × (ministral-3b-2512)
- **San Francisco Museum of Modern Art (SFMOMA) – Mission District**: 1 × (ministral-3b-2512)
- **Museo de Arte de San Francisco (MASF) – North Beach**: 1 × (ministral-3b-2512)
- **San Francisco Public Library – Tilden Park Branch**: 1 × (ministral-3b-2512)
- **Caffè Nero**: 1 × (ministral-3b-2512)
- **The Bookstore at The Mission**: 1 × (ministral-3b-2512)
- **Lake Merced Regional Park**: 1 × (ministral-3b-2512)
- **San Francisco Public Library – Civic Center Branch**: 1 × (ministral-3b-2512)

## Tool look-ups that found nothing

- `bart:CIVC`: 7
- `Golden Gate Park`: 5
- `bart:MONT`: 5
- `caltrain:22nd_street`: 4
- `bart:24TH`: 4
- `caltrain:san_francisco`: 4
- `City Lights Booksellers`: 4
- `24th Street BART`: 4
- `bart:POWL`: 3
- `-122.413826, 37.779408`: 3
- `bart:16TH`: 3
- `Nuro`: 2
- `Twin Peaks`: 2
- `bart:DBRK`: 2
- `caltrain:palo_alto`: 2
- `San Francisco City Hall`: 2
- `-122.392492, 37.756972`: 2
- `Montgomery St BART`: 2
- `-122.401587, 37.789173`: 2
- `De Young Museum`: 2
- `SFMOMA`: 2
- `bart:GLEN`: 1
- `Anthropic`: 1
- `Cerebras Systems`: 1
- `-122.413826,37.779408`: 1
- `Embarcadero BART`: 1
- `osm:way/27369705`: 1
- `osm:node/13311274107`: 1
- `arize-ai`: 1
- `distyl-ai`: 1

## Solvable tasks an agent declined

- explore: 34
- routine: 29
- living: 26
- opportunities: 22
- experience: 32
- memory: 26
- culture: 7
- graph: 3

## Benchmark items flagged as wrong

- `freshness-09`: Asks about Lyft's 'autonomous service'; the mobility note is Bay Wheels bike share. The template put 'autonomous' on every operator, and the gold reads 'public service' as yes.
- `freshness-10`: San Francisco Bay Ferry has no autonomous service; same template bug.
- `freshness-11`: Clipper is a fare card, not an autonomous service; same template bug.
- `freshness-12`: Caltrain has no autonomous service; same template bug.
- `freshness-13`: BART has no autonomous service; same template bug.

## Known data gaps (PROBLEM.md, DATA_CARD.md)

- ACS gross rent covers *all* renters, including long rent-controlled tenancies, so it runs well below today's asking rents. Asking rent (Zumper) is a dated hand-read snapshot only.
- Transit model covers BART, Caltrain and Muni; no SamTrans, VTA or AC Transit buses, so peninsula and East Bay tracts far from rail look worse than they are.
- SFPD data covers San Francisco only; other cities have no comparable layer.
- No driving times (no routing server on a static site).
