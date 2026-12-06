// Node checks for the v2 pure modules (no browser): URL state, the one box, the home summary, the journal.
// Run: node tests/test_pure.mjs   (exit code 1 on failure; tests/test_data.py runs it)
import { readFileSync } from "node:fs";
import { decodeState, encodeState } from "../site/js/state.js";
import { paletteResults } from "../site/js/palette.js";
import { prepare } from "../site/js/data.js";
import { homeSummary } from "../site/js/living.js";
import { mark, nextDiscovery } from "../site/js/journal.js";
import { compareRows, percentile } from "../site/js/compare.js";
import { tradeoffPoints, frontier } from "../site/js/tradeoff.js";
import { tourStops } from "../site/js/tour.js";

const J = (f) => JSON.parse(readFileSync(new URL(`../site/data/${f}`, import.meta.url)));
let fails = 0;
const check = (name, cond, info = "") => { if (!cond) { fails++; console.log(`FAIL ${name} ${info}`); } else console.log(`ok   ${name}`); };

// URL state round-trips
const st = { lens: "getaways", tab: "mybay", stage: "seed", trip: "day", cats: ["books", "cafe"], on: ["living"], home: [-122.41847, 37.75242], sel: "getaway|Q123", view: { center: [-122.4, 37.7], zoom: 11 } };
const back = decodeState(encodeState(st));
check("state round-trip", JSON.stringify({ ...back, view: undefined }) === JSON.stringify({ ...st, view: undefined }) && back.view.zoom === 11, JSON.stringify(back));
check("state ignores junk", Object.keys(decodeState("#home=abc&lens=")).length === 0);

const D = prepare({ tracts: J("tracts.geojson"), nbs: J("neighborhoods.geojson"), stations: J("stations.geojson"), lines: J("transit_lines.geojson"),
  places: J("places.geojson"), manhattan: J("manhattan_on_sf.geojson"), meta: J("meta.json"), rooms: J("rooms.geojson") });
const ctx = { entries: D.searchEntries, lenses: [{ id: "getaways", label: "Getaways", group: "Explore" }, { id: "waymo", label: "Waymo", group: "Move" }] };

// The one box
check("glen park opens the neighborhood", paletteResults(ctx, "Glen Park")[0].entry?.kind === "neighborhood", JSON.stringify(paletteResults(ctx, "Glen Park")[0]));
check("home prefix sets home", paletteResults(ctx, "home 24th St Mission")[0].type === "home");
check("compare prefix", paletteResults(ctx, "compare Downtown Berkeley")[0].type === "compare");
check("lens by name", paletteResults(ctx, "getaways")[0].type === "lens");
check("a question goes to the parser", paletteResults(ctx, "bookshops within a 10 minute walk of 24th St Mission BART")[0].type === "ask");

// Home summary at 24th St Mission BART: weekly commute follows the frozen rule
const s = D.stations.find((x) => x.name.startsWith("24th"));
const living = J("living.geojson").features.map((f) => ({ ...f.properties, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));
const h = homeSummary(D, living, J("waymo.json"), s.lon, s.lat);
const t = D.tractsById[h.tract];
check("weekly commute = (stanford + berkeley) x 2", h.weekly_commute_min === Math.round((t.min_stanford + t.min_berkeley) * 2), `${h.weekly_commute_min}`);
check("four essentials found", ["grocery", "pharmacy", "laundry", "gym"].every((k) => h.essentials[k] && h.essentials[k].walk_min < 30));
check("Waymo: San Francisco on the map", h.waymo.on_map === true && h.waymo.city === "San Francisco");

// Journal: a place marked "been" is never the next discovery
const j = { version: 1, marks: {} };
const d1 = nextDiscovery(D.places, j, s.lon, s.lat);
mark(j, d1.id, { status: "been", name: d1.name, lon: d1.lon, lat: d1.lat });
const d2 = nextDiscovery(D.places, j, s.lon, s.lat);
check("discovery skips been-there places", d1 && d2 && d1.id !== d2.id && d2.walk_min <= 15, `${d1?.name} -> ${d2?.name}`);

// v3: compare, frontier, tour
D.cities = J("cities.json");
const cmp = compareRows(D, ["San Francisco", "Oakland", "Berkeley", "Palo Alto"].map((id) => ({ kind: "city", id })));
check("compare: 4 cities, rent row with percentiles", cmp.cols.length === 4 && cmp.rows.find((r) => r.key === "rent_median").cells.every((c) => c.pct >= 0 && c.pct <= 1));
check("percentile is monotone", percentile(D, "rent_median", 1000) < percentile(D, "rent_median", 3000));
const pts = tradeoffPoints(D.tracts, "stanford"), fr = frontier(pts);
check("frontier: nobody dominates a frontier tract", fr.every((f) => !pts.some((p) => p.x <= f.x && p.y <= f.y && (p.x < f.x || p.y < f.y))), `${fr.length}`);
check("frontier is sorted fast-to-slow and cheap-ward", fr.every((p, i) => !i || (p.x >= fr[i - 1].x && p.y < fr[i - 1].y)));
D.waymo = J("waymo.json"); D.getaways = J("getaways.json"); D.ai = J("ai_companies.json"); D.groundEffects = J("ground_effects.geojson");
const stops = tourStops(D);
check("tour: >= 6 stops, each with a source and no undefined/NaN", stops.length >= 6 && stops.every((s) => s.sources.length && !/undefined|NaN/.test(s.text)), stops.map((s) => s.title).join(" | "));

console.log(fails ? `${fails} failed` : "all passed");
process.exit(fails ? 1 : 0);
