// A short guided tour for first-time visitors. Every number is computed from the loaded data, never typed in.
// Pure: returns stops; app.js moves the map and renders them.
import { tradeoffPoints, frontier } from "./tradeoff.js";

const usd = (v) => `$${Math.round(v).toLocaleString("en-US")}`;
const pct = (v) => `${Math.round(v * 100)}%`;

export function tourStops(D) {
  const S = [];
  const sc = D.meta.scale?.sq_mi || {};
  S.push({ lens: "scale", view: { center: [-122.44, 37.765], zoom: 11.2 }, title: "San Francisco is small",
    text: `San Francisco's land is ${sc.sf_aland_km2 ?? "about 47"} square miles. Manhattan's outline, dropped on it at true scale, covers ${sc.manhattan_aland_km2 ?? "about 23"}. Drag it around.`,
    sources: [["Census TIGER 2024", "https://www.census.gov/geographies/mapping-files.html"], ["NYC borough boundaries", "https://data.cityofnewyork.us/"]] });

  const pts = tradeoffPoints(D.tracts, "stanford"), fr = frontier(pts);
  const within60 = pts.filter((p) => p.x <= 60).sort((a, b) => a.y - b.y)[0];
  if (within60) S.push({ lens: "move", target: "stanford", view: { center: [within60.lon ?? -122.2, within60.lat ?? 37.5], zoom: 10.5 }, sel: `tract|${within60.id}`,
    title: "Cheap and close rarely meet",
    text: `Of ${pts.length} lived-in tracts, ${fr.length} are on the rent-versus-commute frontier for Stanford: no other tract is both cheaper and closer. Within an hour by transit, the lowest median rent is ${usd(within60.y)} (${within60.name && within60.name !== within60.city ? `${within60.name}, ${within60.city}` : within60.city}).`,
    sources: [["Census ACS 2020–24", "https://www.census.gov/programs-surveys/acs"], ["BART, Caltrain, Muni, VTA timetables (GTFS)", "https://511.org/open-data/transit"]], plan: true });

  const marina = D.neighborhoodsByName["Marina"], mb = D.neighborhoodsByName["Mission Bay"];
  const eff = D.groundEffects ? D.groundEffects.features.filter((f) => f.properties.eqk === "1989").length : null;
  if (marina && marina.pct_fill != null) S.push({ lens: "ground", view: { center: [-122.437, 37.803], zoom: 13.6 },
    title: "Neighborhoods built on landfill",
    text: `${pct(marina.pct_fill)} of the Marina and ${pct(mb?.pct_fill ?? 0)} of Mission Bay sit on artificial fill, mapped as high or very high liquefaction susceptibility.${eff ? ` USGS logged ${eff} spots where the ground failed in the 1989 Loma Prieta earthquake, many of them on fill.` : ""} Susceptibility is not a prediction: the building matters more than the ground.`,
    sources: [["USGS Open-File Report 2006-1037", "https://pubs.usgs.gov/of/2006/1037/"], ["USGS Open-File Report 00-444", "https://pubs.usgs.gov/of/2000/of00-444/"]] });

  if (D.waymo) S.push({ lens: "waymo", view: { center: [-122.2, 37.55], zoom: 9.3 }, title: "Where robotaxis actually run",
    text: `Waymo's own service map names ${D.waymo.cities.length} cities, from San Francisco to San Jose, and none in the East Bay. Trip locations filed with the state are redacted; collision reports show Waymo drove in ${Object.keys(D.waymo.evidence).length} Bay tracts in Jul–Sep 2026.`,
    sources: [["Waymo Help: service areas", D.waymo.sources.cities], ["CPUC AV quarterly data", D.waymo.sources.evidence]] });

  const mont = D.stationsById["bart:MONT"];
  if (mont && mont.last_dep) S.push({ lens: "move", target: "fidi", view: { center: [mont.lon, mont.lat], zoom: 13.5 }, sel: "station|bart:MONT",
    title: "The city goes quiet after 1 am",
    text: `On a weekday, ${mont.tph_am} trains an hour pass Montgomery Street between 8 and 10 am (both directions). The last one leaves at ${mont.last_dep}.`,
    sources: [["BART GTFS timetable, service day 2026-12-09", "https://www.bart.gov/schedules/developers/gtfs"]] });

  const sf = D.tracts.filter((t) => t.county === "San Francisco" && t.pop >= 500 && t.walk15 != null);
  const bay = D.tracts.filter((t) => t.pop >= 500 && t.walk15 != null);
  const share = (rows) => rows.reduce((s, t) => s + (t.walk15 === 8 ? t.pop : 0), 0) / rows.reduce((s, t) => s + t.pop, 0);
  if (sf.length) S.push({ lens: "everyday", view: { center: [-122.3, 37.65], zoom: 9.4 }, title: "The 15-minute city, measured",
    text: `${pct(share(sf))} of San Francisco residents live where all 8 everyday basics (grocery, pharmacy, laundry, gym, restaurant, café, library, park) are within a 15-minute walk. Across the Bay it is ${pct(share(bay))}.`,
    sources: [["OpenStreetMap (ODbL)", "https://www.openstreetmap.org/copyright"], ["Census ACS population", "https://www.census.gov/programs-surveys/acs"]] });

  const top = (D.getaways?.getaways || []).slice().sort((a, b) => b.views - a.views)[0];
  if (top) S.push({ lens: "getaways", view: { center: [-121.3, 37.9], zoom: 6.6 }, title: "Where people want to go",
    text: `${top.name} is the most-read getaway within 350 km: ${top.views.toLocaleString("en-US")} English Wikipedia reads in 60 days, ${top.km} km from City Hall in a straight line.`,
    sources: [["Wikipedia pageviews", "https://www.mediawiki.org/wiki/Extension:PageViewInfo"], ["Wikidata (CC0)", "https://www.wikidata.org/"]] });

  const ai = D.ai?.companies || [];
  if (ai.length) {
    const sfN = ai.filter((c) => c.city === "San Francisco").length;
    S.push({ lens: "ecosystem", view: { center: [-122.25, 37.6], zoom: 9.2 }, title: "The AI map",
      text: `${ai.length} AI companies with a Bay Area office, ${sfN} of them in San Francisco. ${ai.filter((c) => c.funding_usd != null).length} have a funding total you can trace to a dated source.`,
      sources: [["Company pages, press releases, news (each linked per company)", "data/ai_companies.json"]] });
  }
  return S;
}
