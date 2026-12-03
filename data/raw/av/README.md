# data/raw/av: regulator files on autonomous-vehicle passenger service

Retrieved 2026-12-03. Both files are unmodified downloads from the California Public Utilities
Commission (CPUC) quarterly reporting page:
https://www.cpuc.ca.gov/regulatory-services/licensing/transportation-licensing-and-analysis-branch/autonomous-vehicle-programs/quarterly-reporting
(page footer: "last updated on November 17, 2026").

No operator publishes a machine-readable service-area boundary. Waymo's help center shows its Bay
Area service area only as an image, and the CPUC and DMV publish their operating-area maps as a PDF
and as JPG images. Those maps are not saved here. Their URLs are in
`data/curated/mobility_notes.json`.

| File | Source URL | Retrieved | Bytes | SHA-256 |
|---|---|---|---|---|
| `cpuc_av_pilot_2026q3.zip` | https://www.cpuc.ca.gov/-/media/cpuc-website/divisions/consumer-protection-and-enforcement-division/documents/tlab/av-programs/av-pilot-2026q3.zip | 2026-12-03 | 7980090 | 4b65840cdf9efa93c3c861f4cd4afb443f1a5c62d322134058a4d6638e70126d |
| `cpuc_waymo_deployment_2026q3.zip` | https://www.cpuc.ca.gov/-/media/cpuc-website/divisions/consumer-protection-and-enforcement-division/documents/tlab/av-programs/waymo-deployment-2026q3.zip | 2026-12-03 | 19379528 | baf474a1f747d3d53b0afd2106dc504836e2e271ff84cd0c1febd0939abdd410 |

Server `Last-Modified` header: 2026-11-17 for both zips.

## What is inside, and what has geography

Reporting period for both files: 2026-07-01 to 2026-09-30 (Q3 2026). The data covers all of
California, not only the Bay Area.

`cpuc_av_pilot_2026q3.zip` (free-ride pilot programs; carriers Nuro, Tensor, Waymo, WeRide, Zoox):
- `AV Pilot 2026Q3/Zoox/Driverless/Q3_2026_CPUC_PUBLIC_Driverless_Trip-Level.csv`: one row per
  trip, with `PickUpTract`, `DropOffTract`, `PickUpZip`, `DropOffZip`. This is the only file in
  either zip with usable geography. 60,841 rows. 18,137 rows (about 30%) are fully `REDACTED`.
  Of the rest, pickups are in San Francisco County (06075, 39,511 trips) and San Mateo County
  (06081, 3,193 trips, all in ZIP 94404). `FaredRide` is `N` on every row.
- `.../Zoox/*/Q3_2026_CPUC_PUBLIC_*_Monthly_Tract.csv`: every value is `REDACTED`.
- `.../Zoox/*/..._Month-Level.csv`: monthly totals with no geography. Driverless: 14,053 / 14,579 /
  14,066 trips in July / August / September 2026.
- `.../Waymo/Driverless Pilot (Public)/PSG0038152_2026_11_AV_Monthly_Tract_Part0-Pilot-Public.csv`:
  a list of California census tracts. `TripsStart` and `TripsEnd` are `Redacted` on every row.
- Nuro, Tensor and WeRide report per-vehicle totals in `.xlsx` files, with no geography.

`cpuc_waymo_deployment_2026q3.zip` (paid driverless deployment, Waymo only; about 2.7 GB once
unzipped):
- `..._AV_Month_Part0-Deployment.csv`: statewide monthly totals. TotalTrips 1,267,193 / 1,287,267 /
  1,528,823 in July / August / September 2026. No geography.
- `..._AV_Monthly_Tract_Part0-Deployment-Public.csv`: 18,894 rows of tract x month.
  `TripsStart` and `TripsEnd` are `Redacted` on every row.
- `..._AV_Trips_Part*-Deployment-Public.csv`: pickup and dropoff tract and ZIP columns exist, but
  they are `Redacted`.
- `..._AV_Incidents_Location_Part0-Deployment-Public.csv`: collisions by tract (`CollisionsAll`,
  `CollisionsPUDO`). These are collision counts, not trip counts.

The CPUC notes that Waymo and Zoox confidentiality claims "are currently under review". Redacted
fields may be released later. Check the reporting page again before using these files.

To unzip only the useful files, keep the archive here and extract to a scratch folder:
`unzip cpuc_av_pilot_2026q3.zip "*Zoox/Driverless/*Trip-Level.csv" -d <scratch>`.
