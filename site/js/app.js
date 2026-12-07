// way2bay v1 — map + UI. Query logic lives in query.js / parse.js / exec.js / data.js (pure, shared with the eval).
import { parse } from "./parse.js";
import { execute } from "./exec.js";
import { TARGETS, CRITERIA, THEMES, CAT_LABEL, walkMetres, walkMinutes, aeqdInverse, aeqdForward,
         plan, haversine, nearMisses, nearLines } from "./query.js";
import { fmt, SOURCE_SHORT, escapeHtml as h } from "./format.js";
import { prepare, hydrate } from "./data.js";
import { decodeState, encodeState } from "./state.js";
import { homeSummary, ESSENTIALS, ESSENTIAL_LABEL, zipAt, tractAt } from "./living.js";
import { loadJournal, saveJournal, mark as markPlace, exportJournal, importJournal, nextDiscovery } from "./journal.js";
import { describeView, toLines } from "./viewtext.js";
import { paletteResults } from "./palette.js";
import { homeBar, homeCard, compareHomes, journalHtml, markControls } from "./mybay.js";
import { compareRows, PRESETS, COMPARE_METRICS } from "./compare.js";
import { tradeoffPoints, frontier, tradeoffSVG } from "./tradeoff.js";
import { tourStops } from "./tour.js";

const maplibregl = window.maplibregl;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

// ------------------------------------------------------------------ palette: the owner's fern roles; night values derived and contrast-checked
const STYLES = { light: "https://tiles.openfreemap.org/styles/positron", dark: "https://tiles.openfreemap.org/styles/dark" };
const DEM_TILES = ["https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"];
const RASTERS = {
  satellite: { tiles: ["https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}"], max: 16, attribution: "Imagery: USGS The National Map" },
  topo: { tiles: ["https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"], max: 16, attribution: "Topo: USGS The National Map" },
};
const FONT = ["Noto Sans Regular"], FONT_B = ["Noto Sans Bold"];
const RAMP = { // sequential greens (lichen → forest); OKLab lightness monotone; night reversed so low values recede
  light: ["#e3ead9", "#bccbb0", "#8fa588", "#5f8455", "#2f6b2e", "#1d4a32"],
  dark: ["#22301f", "#2f4a2a", "#3f6a35", "#6a9a5c", "#9fc78e", "#d2e6c4"],
};
const SLOTS = { light: ["#3567b0", "#c2602a", "#0f8f76"], dark: ["#6a9ae6", "#dc7a3e", "#22a88d"] }; // validated all-pairs, both modes
const INK = {
  light: { ink: "#2b2f28", ink2: "#5d6557", surface: "#fbfaf6", line: "rgba(43,47,40,.20)", fern: "#2f6b2e", forest: "#1d4a32",
           olive: "#666c3a", bark: "#6b4f36", serious: "#c2602a", other: "#7b8275" },
  dark: { ink: "#e6ebe3", ink2: "#a3ad9c", surface: "#181e18", line: "rgba(230,235,227,.22)", fern: "#86bb72", forest: "#d2e2c8",
          olive: "#bfc38a", bark: "#cfa27a", serious: "#dc7a3e", other: "#8f978a" },
};

// ------------------------------------------------------------------ lenses
// slots = up to three category groups per lens, each with a fixed identity colour; anything else shown is "other"
const LENSES = {
  live: { label: "Live", set: "tract", metric: "rent_median", title: "Where you could live",
    blurb: "Census rent for all renters (well below asking rent), with transit and SF neighborhoods. Rooms has studio and 1-bedroom rents closer to what a newcomer pays.",
    layers: { areas: true, neighborhoods: true, transit: true, notes: true } },
  rooms: { label: "Rooms", set: "zip", metric: "hud_0br", title: "Studios and 1-bedrooms",
    blurb: "HUD's 2027 Small Area Fair Market Rents by ZIP: the 40th-percentile rent plus utilities paid by recent movers. Closer to market than Census medians, still below many listings.",
    layers: { transit: true } },
  move: { label: "Move", set: "tract", metric: "min_stanford", target: true, title: "Getting around",
    blurb: "Typical weekday trip arriving 8–10 am by BART, Caltrain, Muni and VTA, walk and waits included. Bay Wheels and ferries on top; robotaxi flows are Zoox's own trip records filed with the CPUC.",
    layers: { areas: true, transit: true, bikeshare: true, places: true, avflows: false }, slots: [["ferry"], [], []], slotLabels: ["Ferry terminals", "", ""] },
  types: { label: "Types", set: "types", metric: null, title: "Neighborhood types",
    blurb: "Lived-in tracts grouped by nine traits (density, liveliness, culture nearby, jobs, rent, 25–34s, renters, hills, foreign-born) with k-means, ordered from most urban (dark) to least. Names are rules over each group's averages.",
    layers: { areas: true, neighborhoods: true } },
  famous: { label: "Famous", set: "none", title: "What the world knows",
    blurb: "Places sized by how many Wikipedia languages have an article on them. A rough, global measure of fame, not a recommendation. Click one for its story.",
    layers: { famous: true, neighborhoods: true } },
  culture: { label: "Culture", set: "tract", metric: "culture_1km", title: "Books, art, stages",
    blurb: "Bookshops, libraries, galleries, stages and cafés from OpenStreetMap. Green outlines are culture corridors: tight clusters found by DBSCAN. Your picks are ringed.",
    layers: { neighborhoods: true, places: true, notes: true, corridors: true },
    slots: [["books", "bookshop_notable", "library"], ["museum", "gallery", "stage", "cinema", "art_shop", "culture"], ["cafe", "food_street"]],
    slotLabels: ["Books & libraries", "Galleries & stages", "Cafés"] },
  everyday: { label: "Everyday", set: "tract", metric: "walk15", title: "Groceries and daily life",
    blurb: "Supermarkets, greengrocers, bakeries, markets and cafés; notable grocers and independent bookshops from a sourced list. Small olive dots: the other essentials of living alone (pharmacies, laundries, gyms, hardware stores, post offices, shopping, and restaurants when you turn them on), all from OpenStreetMap.",
    layers: { areas: true, places: true, neighborhoods: true, living: true },
    slots: [["grocery", "grocer_notable"], ["bakery", "market"], ["cafe", "bookshop_notable"]], slotLabels: ["Groceries", "Bakeries & markets", "Cafés & bookshops"] },
  ecosystem: { label: "Ecosystem", set: "tract", metric: "tech_per_km2", title: "Tech, capital, builders",
    blurb: "Shaded by tech jobs per km² where people work (LODES 2023: information + professional/technical services). Points: investors, big tech and AI labs, and where builders gather.",
    layers: { areas: true, places: true },
    slots: [["investor"], ["big_tech", "ai_lab", "company", "org_hq", "ai_infra", "ai_startup"], ["startup_hub", "accelerator", "hackerspace", "coworking", "builders", "research", "university", "campus"]],
    slotLabels: ["Investors", "Companies & AI labs", "Hubs, hackerspaces, research"] },
  kindness: { label: "Kindness", set: "none", title: "Commons and kindness",
    blurb: "Libraries and little free libraries, community gardens, food banks and community centres: the shared side of the city.",
    layers: { places: true, neighborhoods: true },
    slots: [["library", "public_bookcase"], ["community_garden"], ["food_bank", "community"]], slotLabels: ["Libraries & free libraries", "Community gardens", "Food banks & community centres"] },
  curiosity: { label: "Curiosity", set: "none", title: "Things to wonder at",
    blurb: "Murals and public art, historic sites and landmarks, museums and observatories.",
    layers: { places: true, neighborhoods: true },
    slots: [["artwork"], ["historic", "landmark", "attraction"], ["museum", "observatory"]], slotLabels: ["Public art & murals", "History & landmarks", "Museums & observatories"] },
  outdoors: { label: "Outdoors", set: "tract", metric: "slope_mean_pct", title: "Hills, views, trails",
    blurb: "Shaded by mean slope from USGS elevation (darker = steeper), with contour lines in feet. Try Topo or Satellite, or 3D terrain.",
    layers: { areas: true, places: true, notes: true, contours: true },
    slots: [["viewpoint", "peak"], ["park", "outdoors"], ["trailhead"]], slotLabels: ["Views & summits", "Parks", "Trailheads"] },
  nature: { label: "Nature", set: "tract", metric: "pct_tree", title: "Creeks, trails, forest, meadow",
    blurb: "Land cover from ESA WorldCover (10 m satellite classification): tree cover, shrubland and chaparral, grassland and meadow, wetland and marsh. Named creeks (dashed = seasonal, dotted = culverted underground) and named trails from OpenStreetMap. Areas are shaded by tree cover.",
    layers: { landcover: true, creeks: true, trails: true, places: true, hillshade: true },
    slots: [["viewpoint", "peak"], ["park", "outdoors", "community_garden"], ["trailhead"]], slotLabels: ["Views & summits", "Parks & gardens", "Trailheads"] },
  waymo: { label: "Waymo", set: "none", title: "Where Waymo runs",
    blurb: "No operator publishes its service area as data, so this shows what sources support. Blue: the 20 cities Waymo's own service-area map names (a city on the list is not served street by street). Orange outlines: tracts where a Waymo drove in Jul–Sep 2026, from collision reports filed with the CPUC (trip locations are redacted). Dots: pickup points Waymo names at SFO, SJC and Berryessa BART.",
    layers: { waymo: true, transit: true } },
  getaways: { label: "Getaways", set: "none", title: "Day trips and weekends",
    blurb: "Parks, beaches, lakes, peaks, reserves and towns 25–350 km from San Francisco, ranked by how many people read their English Wikipedia article in the last 60 days (a winter window: snow places rise, beaches fall). Distances are straight lines, not driving. Open one for a travel guide, and mark it as want-to-go.",
    layers: { getaways: true } },
  ground: { label: "Ground", set: "tract", metric: "pct_liq_high", title: "Ground and earthquakes",
    blurb: "Orange: ground the USGS maps as moderately, highly or very highly susceptible to liquefaction (darker = more), with artificial fill outlined. Dark lines: officially mapped active fault traces. Circles: historic earthquakes of magnitude 5.5 and up. Blue and teal dots: where the ground actually failed in 1906 and 1989. Susceptibility is not a prediction: the building matters more than the ground. Official maps: California's EQ Zapp.",
    layers: { liquefaction: true, faults: true, quakes: true, effects: true, neighborhoods: true } },
  care: { label: "Care", set: "nb", metric: "incidents_per_km2", title: "Where to take care",
    blurb: "San Francisco only. Police incident reports per km² over 12 months (Dec 2025–Nov 2026). Per km², not per resident: downtown has many workers and visitors and few residents. Mixed neighborhoods, not no-go zones. Leave the car empty, including at trailhead lots.",
    layers: { neighborhoods: true, notes: true } },
  scale: { label: "Scale", set: "none", title: "How big is it, really?",
    blurb: "San Francisco is about 47 square miles, roughly 7 by 7. Manhattan is about 23 but long and narrow. Its outline is drawn at true scale; drag it anywhere.",
    layers: { neighborhoods: true, manhattan: true } },
};
const LENS_GROUPS = [["live", "Live", ["live", "rooms", "types", "ground", "care"]], ["move", "Move", ["move", "waymo"]],
  ["explore", "Explore", ["famous", "culture", "everyday", "kindness", "curiosity", "outdoors", "nature", "getaways"]],
  ["work", "Work", ["ecosystem"]], ["tools", "Tools", ["scale"]]];
const NB_METRICS = ["incidents_per_km2", "property_per_km2", "violent_per_km2", "car_breakins_per_km2", "drug_per_km2",
                    "calm", "trees_per_km2", "lively", "rent_median_wavg", "diversity", "slope_mean_pct"];
const ZIP_METRICS = { hud_0br: "HUD fair market rent, studio (2027)", hud_1br: "HUD fair market rent, 1 bedroom (2027)", hud_2br: "HUD fair market rent, 2 bedrooms (2027)" };
const TOGGLES = [["areas", "Shaded areas"], ["neighborhoods", "SF neighborhoods"], ["transit", "Transit lines"], ["places", "Places"],
                 ["notes", "Owner's picks"], ["corridors", "Culture corridors"], ["famous", "Famous places"], ["bikeshare", "Bay Wheels"],
                 ["avflows", "Robotaxi flows"], ["landcover", "Land cover"], ["creeks", "Creeks"], ["trails", "Trails"], ["hillshade", "Hillshade"], ["contours", "Contours"], ["terrain3d", "3D terrain"], ["manhattan", "Manhattan overlay"],
                 ["living", "Essentials (pharmacy, laundry, gym…)"], ["waymo", "Waymo"], ["getaways", "Getaways"], ["journal", "Your journal"],
                 ["liquefaction", "Liquefaction (USGS)"], ["faults", "Active faults"], ["quakes", "Historic quakes M5.5+"], ["effects", "Ground failure 1906 / 1989"], ["tsunami", "Tsunami zone"]];
const BASE_LAYERS = { areas: false, neighborhoods: false, transit: false, places: false, notes: false, corridors: false, bikeshare: false,
                      famous: false, avflows: false, landcover: false, creeks: false, trails: false, hillshade: true, contours: false, terrain3d: false, manhattan: false,
                      living: false, waymo: false, getaways: false, journal: true,
                      liquefaction: false, faults: false, quakes: false, effects: false, tsunami: false };
const LIVING_DEFAULT = ["grocery", "pharmacy", "laundry", "gym", "hardware", "post", "shopping"];

// ------------------------------------------------------------------ state
const STAGES = { pre_seed: "Pre-seed", seed: "Seed", series_a: "Series A", series_b: "Series B", series_c_plus: "Series C+",
                 growth: "Growth / late", public: "Public", acquired: "Acquired", unknown: "Stage not found" };
const SEGMENTS = { frontier_models: "Frontier models", ai_infra_compute: "Infra & compute", chips_hardware: "Chips & hardware",
                   data_tooling: "Data & tooling", devtools_coding: "Dev tools & coding", agents_automation: "Agents & automation",
                   robotics_embodied: "Robotics & embodied", vertical_health_bio: "Health & bio", vertical_finance_legal: "Finance & legal",
                   vertical_other: "Other verticals", consumer_creative: "Consumer & creative", safety_eval: "Safety & evals",
                   search_knowledge: "Search & knowledge" };
const S = { theme: currentTheme(), lens: "live", target: "stanford", metric: "rent_median", base: "map", typeFocus: null, aiStage: null, aiSegment: null, aiAll: false,
            home: null, home2: null, homeSum: null, home2Sum: null, gk: null, trip: null, tab: "explore", textOpen: false,
            livingCats: new Set(LIVING_DEFAULT), journal: loadJournal(),
            layers: { ...BASE_LAYERS }, cats: new Set(), planActive: false, planScores: null, selected: null, pins: [], manhattanCenter: null };
let D = null, map = null, hoverPopup = null, breaks = null, eventsWired = false, contourUrl = null;

function currentTheme() {
  const t = document.documentElement.dataset.theme;
  if (t) return t;
  return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
const lens = () => LENSES[S.lens];

// ------------------------------------------------------------------ data
async function loadData() {
  const get = (f, optional = false) => fetch(`data/${f}`).then((r) => { if (!r.ok) { if (optional) return null; throw new Error(f); } return r.json(); });
  const [tracts, nbs, stations, lines, places, manhattan, meta, rooms, corridors, bikeshare, stories, mobility, tools, avflows, ai, waymo, getaways, cities, quakes, effects, faults] = await Promise.all([
    get("tracts.geojson"), get("neighborhoods.geojson"), get("stations.geojson"), get("transit_lines.geojson"),
    // places, ZIP rents and stories (0.8 MB compressed) load right after the first map render (loadLate)
    Promise.resolve({ type: "FeatureCollection", features: [] }), get("manhattan_on_sf.geojson"), get("meta.json"), Promise.resolve(null), get("corridors.geojson", true),
    get("bikeshare.geojson", true), Promise.resolve(null), get("mobility.json", true), get("tools.json", true), get("av_flows.geojson", true),
    get("ai_companies.json", true), get("waymo.json", true), get("getaways.json", true),
    get("cities.json", true), get("quakes.json", true), get("ground_effects.geojson", true), get("faults.geojson", true)]);
  const D0 = prepare({ tracts, nbs, stations, lines, places, manhattan, meta, rooms, corridors, bikeshare, stories, mobility, tools, ai });
  D0.geo.avflows = avflows;
  D0.waymo = waymo; D0.getaways = getaways; D0.cities = cities; D0.quakes = quakes; D0.groundEffects = effects; D0.faults = faults;
  D0.getawaysById = Object.fromEntries((getaways?.getaways || []).map((g) => [g.id, g]));
  return D0;
}

let lateLoading = null;
function loadLate() {
  if (!lateLoading) lateLoading = Promise.all(["places.geojson", "rooms.geojson", "stories.json"].map((f) => fetch(`data/${f}`).then((r) => (r.ok ? r.json() : null))))
    .then(([places, rooms, stories]) => {
      hydrate(D, { places, rooms, stories });
      if (map && map.getSource("places")) map.getSource("places").setData(D.geo.places);
      if (map && map.getSource("rooms") && D.geo.rooms) map.getSource("rooms").setData(D.geo.rooms);
      renderExplore(); renderStories(); refreshHome(); applyAll(); updateViewText();
      window.way2bay.D = D;
      document.documentElement.dataset.ready = "1";  // tests and agents: everything is loaded
    });
  return lateLoading;
}

// Liquefaction (1 MB compressed) and tsunami zones load only with the Ground lens or their toggles.
let groundLoading = null;
function ensureGround() {
  if (!groundLoading) groundLoading = Promise.all(["liquefaction.geojson", "tsunami.geojson"].map((f) => fetch(`data/${f}`).then((r) => r.json())))
    .then(([liq, tsu]) => { D.geo.liquefaction = liq; D.geo.tsunami = tsu; if (map && map.getStyle() && !map.getSource("liquefaction")) addGroundLayers(); applyAll(); });
  return groundLoading;
}
const LIQ = { light: { M: "#f1d2b6", H: "#df9661", VH: "#b9561f" }, dark: { M: "#5c3c27", H: "#9d5c31", VH: "#e0843f" } };  // one warm hue, light to dark
function addGroundLayers() {
  const T = S.theme, ink = INK[T], L = LIQ[T];
  map.addSource("liquefaction", { type: "geojson", data: D.geo.liquefaction, attribution: "USGS OFR 2006-1037 and 00-444" });
  const below = map.getLayer("faults") ? "faults" : firstOf("symbol");
  map.addLayer({ id: "liquefaction", type: "fill", source: "liquefaction", filter: ["has", "liq"], layout: { visibility: "none" },
    paint: { "fill-color": ["match", ["get", "liq"], "VH", L.VH, "H", L.H, L.M], "fill-opacity": 0.62 } }, below);
  map.addLayer({ id: "fill-outline", type: "line", source: "liquefaction", filter: ["has", "fill"], layout: { visibility: "none" },
    paint: { "line-color": ink.ink, "line-width": ["interpolate", ["linear"], ["zoom"], 10, 0.6, 15, 1.6], "line-dasharray": [2, 1.5], "line-opacity": 0.7 } }, below);
  map.addSource("tsunami", { type: "geojson", data: D.geo.tsunami, attribution: "California Geological Survey" });
  map.addLayer({ id: "tsunami", type: "line", source: "tsunami", layout: { visibility: "none" },
    paint: { "line-color": SLOTS[T][0], "line-width": 1.6, "line-dasharray": [1, 1.5] } }, below);
}

// Essentials (11k points, ~2.6 MB) load only when a home base is set or the Everyday lens needs them.
let livingLoading = null;
function ensureLiving() {
  if (!livingLoading) livingLoading = fetch("data/living.geojson").then((r) => r.json()).then((fc) => {
    D.geo.living = fc;
    D.living = fc.features.map((f) => ({ ...f.properties, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));
    if (map && map.getStyle() && !map.getSource("living")) addLivingLayers();
    refreshHome(); applyAll(); if (S.lens === "everyday") renderExplore();
  });
  return livingLoading;
}
function addLivingLayers() {
  const ink = INK[S.theme];
  map.addSource("living", { type: "geojson", data: D.geo.living, attribution: "© OpenStreetMap contributors (ODbL)" });
  map.addLayer({ id: "living", type: "circle", source: "living", minzoom: 11, layout: { visibility: "none" },
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 11, 1.8, 15, 4.5], "circle-color": ink.olive, "circle-opacity": 0.85,
             "circle-stroke-color": ink.surface, "circle-stroke-width": 0.8 } }, map.getLayer("journal") ? "journal" : undefined);
  map.addLayer({ id: "living-labels", type: "symbol", source: "living", minzoom: 15.5, layout: { visibility: "none",
    "text-field": ["get", "name"], "text-font": FONT, "text-size": 10.5, "text-offset": [0, 0.9], "text-anchor": "top", "text-optional": true },
    paint: { "text-color": ink.olive, "text-halo-color": ink.surface, "text-halo-width": 1.3 } });
}

// Nature data is lazy: ~5 MB of lines and a 1.7 MB overlay load only when a Nature layer is turned on.
let natureLoading = null;
function ensureNature() {
  if (D.lines) return Promise.resolve();
  if (!natureLoading) natureLoading = Promise.all(["landcover.json", "creeks.geojson", "trails.geojson"].map((f) => fetch(`data/${f}`).then((r) => r.json())))
    .then(([lc, creeks, trails]) => { D.landcover = lc; D.lines = { creeks, trails }; if (map && map.getLayer("tracts-fill")) addNatureLayers(); renderExplore(); });
  return natureLoading;
}
function addNatureLayers() {
  if (!D.lines || map.getSource("landcover")) return;
  const ink = INK[S.theme], labels = firstOf("symbol");
  map.addSource("landcover", { type: "image", url: "data/landcover.png", coordinates: D.landcover.coordinates });
  map.addLayer({ id: "landcover", type: "raster", source: "landcover", layout: { visibility: "none" }, paint: { "raster-opacity": 0.55, "raster-resampling": "nearest" } }, "tracts-fill");
  map.addSource("creeks", { type: "geojson", data: D.lines.creeks, attribution: "© OpenStreetMap contributors · ESA WorldCover 2021" });
  const water = S.theme === "dark" ? "#6a9ae6" : "#2f63a8";
  map.addLayer({ id: "creeks", type: "line", source: "creeks", filter: ["all", ["!=", ["get", "seasonal"], true], ["!=", ["get", "culvert"], true]], layout: { visibility: "none", "line-cap": "round" },
    paint: { "line-color": water, "line-width": ["interpolate", ["linear"], ["zoom"], 9, ["match", ["get", "kind"], "river", 2, 0.8], 14, ["match", ["get", "kind"], "river", 4, 2]] } }, labels);
  map.addLayer({ id: "creeks-seasonal", type: "line", source: "creeks", filter: ["all", ["==", ["get", "seasonal"], true], ["!=", ["get", "culvert"], true]], layout: { visibility: "none" },
    paint: { "line-color": water, "line-width": ["interpolate", ["linear"], ["zoom"], 9, 0.7, 14, 1.8], "line-dasharray": [3, 2] } }, labels);
  map.addLayer({ id: "creeks-culvert", type: "line", source: "creeks", filter: ["==", ["get", "culvert"], true], layout: { visibility: "none" },
    paint: { "line-color": water, "line-opacity": 0.45, "line-width": 1.2, "line-dasharray": [0.6, 1.6] } }, labels);
  map.addLayer({ id: "creek-labels", type: "symbol", source: "creeks", minzoom: 12.5, layout: { visibility: "none", "symbol-placement": "line", "text-field": ["get", "name"], "text-font": ["Noto Sans Italic"], "text-size": 11 },
    paint: { "text-color": water, "text-halo-color": ink.surface, "text-halo-width": 1.4 } });
  map.addSource("trails", { type: "geojson", data: D.lines.trails });
  map.addLayer({ id: "trails", type: "line", source: "trails", layout: { visibility: "none", "line-cap": "round" },
    paint: { "line-color": ink.bark, "line-width": ["interpolate", ["linear"], ["zoom"], 10, 0.8, 15, 2.4], "line-dasharray": [2, 1.2],
             "line-opacity": ["case", ["==", ["get", "paved"], true], 0.55, 0.95] } }, labels);
  map.addLayer({ id: "trail-labels", type: "symbol", source: "trails", minzoom: 13.5, layout: { visibility: "none", "symbol-placement": "line", "text-field": ["get", "name"], "text-font": FONT, "text-size": 10.5 },
    paint: { "text-color": ink.bark, "text-halo-color": ink.surface, "text-halo-width": 1.4 } });
  applyAll();
}

// ------------------------------------------------------------------ map
function initMap() {
  const v = readHash();
  map = new maplibregl.Map({
    container: "map", style: STYLES[S.theme], center: v.center || [-122.33, 37.66], zoom: v.zoom ?? (innerWidth < 820 ? 8.6 : 9.4),
    attributionControl: { compact: true }, maxPitch: 75,
  });
  map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");
  map.addControl(new maplibregl.ScaleControl({ unit: "imperial" }), "bottom-right");
  map.addControl(new maplibregl.GeolocateControl({ trackUserLocation: false }), "top-right");
  if (window.mlcontour && !contourUrl) {
    const dem = new window.mlcontour.DemSource({ url: DEM_TILES[0], encoding: "terrarium", maxzoom: 13, worker: true });
    dem.setupMaplibre(maplibregl);
    contourUrl = dem.contourProtocolUrl({
      multiplier: 3.28084, elevationKey: "ele", levelKey: "level", contourLayer: "contours",
      thresholds: { 9: [500, 2000], 10: [200, 1000], 11: [100, 500], 12: [100, 500], 13: [50, 250], 14: [20, 100], 15: [10, 50] },
    });
  }
  map.on("style.load", addLayers);
  map.on("moveend", () => { writeHash(); updateViewText(); });
  hoverPopup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10, maxWidth: "280px" });
}

const firstOf = (type) => (map.getStyle().layers.find((x) => x.type === type) || {}).id;
const fc = (features) => ({ type: "FeatureCollection", features });

function addLayers() {
  const T = S.theme, ink = INK[T];
  const labels = firstOf("symbol"), roads = firstOf("line") || labels;
  for (const [k, r] of Object.entries(RASTERS)) {
    map.addSource(`base-${k}`, { type: "raster", tiles: r.tiles, tileSize: 256, maxzoom: r.max, attribution: r.attribution });
    map.addLayer({ id: `base-${k}`, type: "raster", source: `base-${k}`, layout: { visibility: "none" },
                   paint: { "raster-saturation": k === "satellite" ? -0.15 : 0 } }, k === "satellite" ? roads : labels);
  }
  map.addSource("dem-shade", { type: "raster-dem", tiles: DEM_TILES, tileSize: 256, maxzoom: 14, encoding: "terrarium", attribution: "Elevation: AWS Terrain Tiles (USGS 3DEP)" });
  map.addSource("dem-3d", { type: "raster-dem", tiles: DEM_TILES, tileSize: 256, maxzoom: 14, encoding: "terrarium" });
  map.addLayer({ id: "hillshade", type: "hillshade", source: "dem-shade",
    paint: { "hillshade-exaggeration": 0.35, "hillshade-shadow-color": T === "dark" ? "#000000" : "#4a5243",
             "hillshade-highlight-color": T === "dark" ? "#33402f" : "#ffffff", "hillshade-accent-color": T === "dark" ? "#0f140f" : "#6b735f" } }, labels);

  map.addSource("tracts", { type: "geojson", data: D.geo.tracts, promoteId: "id", attribution: "Census ACS 2020–24 · LODES 2023 · BART · Caltrain · SFMTA · VTA" });
  map.addLayer({ id: "tracts-fill", type: "fill", source: "tracts",
    paint: { "fill-color": "rgba(0,0,0,0)", "fill-opacity": ["interpolate", ["linear"], ["zoom"], 9, 0.66, 13, 0.48, 15, 0.32] } }, labels);
  map.addLayer({ id: "tracts-line", type: "line", source: "tracts", minzoom: 9,
    paint: { "line-color": ink.line, "line-width": ["interpolate", ["linear"], ["zoom"], 9, 0.2, 13, 0.8] } }, labels);
  {
    map.addSource("rooms", { type: "geojson", data: D.geo.rooms || fc([]), promoteId: "zip", attribution: "HUD Small Area FMR FY2027 · Census ZCTA" });
    map.addLayer({ id: "rooms-fill", type: "fill", source: "rooms", layout: { visibility: "none" },
      paint: { "fill-color": "rgba(0,0,0,0)", "fill-opacity": ["interpolate", ["linear"], ["zoom"], 9, 0.7, 14, 0.4] } }, labels);
    map.addLayer({ id: "rooms-line", type: "line", source: "rooms", layout: { visibility: "none" }, paint: { "line-color": ink.ink, "line-opacity": 0.35, "line-width": 0.7 } }, labels);
    map.addLayer({ id: "rooms-label", type: "symbol", source: "rooms", minzoom: 11, layout: { visibility: "none",
      "text-field": ["get", "zip"], "text-font": FONT, "text-size": 10 }, paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.3 } });
  }
  map.addSource("nbs", { type: "geojson", data: D.geo.nbs, promoteId: "neighborhood", attribution: "DataSF" });
  map.addLayer({ id: "nb-fill", type: "fill", source: "nbs", paint: { "fill-color": "rgba(0,0,0,0)", "fill-opacity": 0.66 } }, labels);
  map.addLayer({ id: "nb-line", type: "line", source: "nbs", paint: { "line-color": ink.forest, "line-opacity": 0.5, "line-width": ["interpolate", ["linear"], ["zoom"], 10, 0.6, 14, 1.6] } });
  map.addLayer({ id: "nb-label", type: "symbol", source: "nbs", minzoom: 12.2, layout: { "text-field": ["get", "neighborhood"], "text-font": FONT_B,
    "text-size": 11, "text-transform": "uppercase", "text-letter-spacing": 0.08, "text-max-width": 8 },
    paint: { "text-color": ink.olive, "text-halo-color": ink.surface, "text-halo-width": 1.5 } });
  if (contourUrl) {
    map.addSource("contours", { type: "vector", tiles: [contourUrl], maxzoom: 15 });
    map.addLayer({ id: "contours", type: "line", source: "contours", "source-layer": "contours", layout: { visibility: "none" },
      paint: { "line-color": ink.olive, "line-opacity": ["match", ["get", "level"], 1, 0.75, 0.35], "line-width": ["match", ["get", "level"], 1, 1.1, 0.5] } }, labels);
    map.addLayer({ id: "contour-labels", type: "symbol", source: "contours", "source-layer": "contours", filter: [">", ["get", "level"], 0],
      layout: { visibility: "none", "symbol-placement": "line", "text-size": 10, "text-font": FONT, "text-field": ["concat", ["number-format", ["get", "ele"], {}], " ft"] },
      paint: { "text-color": ink.olive, "text-halo-color": ink.surface, "text-halo-width": 1.2 } });
  }
  if (D.geo.corridors) {
    map.addSource("corridors", { type: "geojson", data: D.geo.corridors });
    map.addLayer({ id: "corridors-fill", type: "fill", source: "corridors", layout: { visibility: "none" }, paint: { "fill-color": ink.fern, "fill-opacity": 0.14 } });
    map.addLayer({ id: "corridors-line", type: "line", source: "corridors", layout: { visibility: "none" }, paint: { "line-color": ink.fern, "line-width": 1.8 } });
    map.addLayer({ id: "corridors-label", type: "symbol", source: "corridors", minzoom: 11.5, layout: { visibility: "none",
      "text-field": ["get", "name"], "text-font": FONT_B, "text-size": 11, "text-max-width": 10 }, paint: { "text-color": ink.fern, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });
  }
  map.addLayer({ id: "tracts-hl", type: "line", source: "tracts", filter: ["in", ["get", "id"], ["literal", []]], paint: { "line-color": ink.fern, "line-width": 2.4 } });
  map.addLayer({ id: "type-hl", type: "line", source: "tracts", filter: ["==", ["get", "type"], -1], paint: { "line-color": ink.ink, "line-width": 1.2 } });
  map.addLayer({ id: "nb-hl", type: "line", source: "nbs", filter: ["in", ["get", "neighborhood"], ["literal", []]], paint: { "line-color": ink.fern, "line-width": 2.8 } });
  map.addLayer({ id: "tracts-hover", type: "line", source: "tracts", paint: { "line-color": ink.ink, "line-width": ["case", ["boolean", ["feature-state", "hover"], false], 1.6, 0] } });

  map.addSource("manhattan", { type: "geojson", data: manhattanGeo() });
  map.addLayer({ id: "manhattan-fill", type: "fill", source: "manhattan", paint: { "fill-color": ink.bark, "fill-opacity": 0.2 } });
  map.addLayer({ id: "manhattan-line", type: "line", source: "manhattan", paint: { "line-color": ink.bark, "line-width": 2, "line-dasharray": [2, 1.5] } });
  map.addLayer({ id: "manhattan-label", type: "symbol", source: "manhattan", layout: { "text-field": "Manhattan, true scale · drag me", "text-font": FONT_B, "text-size": 12 },
    paint: { "text-color": ink.bark, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });

  if (D.geo.avflows) {
    map.addSource("avflows", { type: "geojson", data: D.geo.avflows, attribution: "Zoox trip records, CPUC Q3 2026" });
    map.addLayer({ id: "avflows", type: "line", source: "avflows", layout: { visibility: "none", "line-cap": "round" },
      paint: { "line-color": ink.bark, "line-opacity": 0.6, "line-width": ["interpolate", ["linear"], ["get", "trips"], 50, 1, 400, 4, 1500, 9] } });
  }
  map.addSource("lines", { type: "geojson", data: D.geo.lines });
  map.addLayer({ id: "transit-lines", type: "line", source: "lines", layout: { "line-cap": "round", "line-join": "round" },
    paint: { "line-color": ["get", "color"], "line-opacity": 0.85, "line-width": ["match", ["get", "system"], "bart", 3, "caltrain", 3.4, 1.6] } });
  if (D.geo.bikeshare) {
    map.addSource("bikeshare", { type: "geojson", data: D.geo.bikeshare, attribution: "Bay Wheels (GBFS)" });
    map.addLayer({ id: "bikeshare", type: "circle", source: "bikeshare", minzoom: 11, layout: { visibility: "none" },
      paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 11, 1.8, 15, 4.5], "circle-color": SLOTS[T][2], "circle-stroke-color": ink.surface, "circle-stroke-width": 0.8 } });
  }
  map.addSource("stations", { type: "geojson", data: D.geo.stations, promoteId: "id" });
  map.addLayer({ id: "stations", type: "circle", source: "stations",
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 8, 3, 13, 7], "circle-color": ink.surface, "circle-stroke-color": ink.ink, "circle-stroke-width": 1.6 } });
  map.addLayer({ id: "station-labels", type: "symbol", source: "stations", minzoom: 10.5,
    layout: { "text-field": ["get", "name"], "text-font": FONT_B, "text-size": 11, "text-offset": [0, 1.1], "text-anchor": "top", "text-optional": true },
    paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.4 } });

  map.addSource("places", { type: "geojson", data: D.geo.places, promoteId: "id", attribution: "© OpenStreetMap contributors (ODbL) · Wikidata" });
  map.addLayer({ id: "places", type: "circle", source: "places", filter: ["in", ["get", "cat"], ["literal", []]],
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 9, 2.2, 14, 5.5], "circle-color": ink.other,
             "circle-stroke-color": ink.surface, "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 9, 0.4, 14, 1.3] } });
  map.addLayer({ id: "place-labels", type: "symbol", source: "places", minzoom: 14.5, filter: ["in", ["get", "cat"], ["literal", []]],
    layout: { "text-field": ["get", "name"], "text-font": FONT, "text-size": 11, "text-offset": [0, 0.9], "text-anchor": "top", "text-optional": true },
    paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.3 } });
  const famousFilter = [">=", ["coalesce", ["get", "fame"], 0], 4];
  map.addLayer({ id: "famous", type: "circle", source: "places", filter: famousFilter, layout: { visibility: "none", "circle-sort-key": ["-", 0, ["coalesce", ["get", "fame"], 0]] },
    paint: { "circle-radius": ["interpolate", ["linear"], ["coalesce", ["get", "fame"], 0], 4, 3, 20, 6, 60, 11, 120, 16], "circle-color": ink.bark,
             "circle-opacity": 0.85, "circle-stroke-color": ink.surface, "circle-stroke-width": 1.2 } });
  map.addLayer({ id: "famous-labels", type: "symbol", source: "places", filter: famousFilter, layout: { visibility: "none",
    "text-field": ["get", "name"], "text-font": FONT_B, "text-size": ["interpolate", ["linear"], ["coalesce", ["get", "fame"], 0], 4, 10, 60, 13],
    "text-offset": [0, 1.2], "text-anchor": "top", "text-optional": true, "symbol-sort-key": ["-", 0, ["coalesce", ["get", "fame"], 0]] },
    paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });

  const notesFilter = ["all", ["==", ["get", "curated"], true], ["!", ["in", ["get", "cat"], ["literal", ["calm", "busy", "care"]]]]];
  map.addLayer({ id: "notes", type: "circle", source: "places", filter: notesFilter,
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 9, 2.5, 12, 5, 15, 8], "circle-color": ink.surface,
             "circle-stroke-color": ink.fern, "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 9, 1.5, 13, 3] } });
  map.addLayer({ id: "notes-labels", type: "symbol", source: "places", minzoom: 11.5, filter: notesFilter,
    layout: { "text-field": ["coalesce", ["get", "curated_name"], ["get", "name"]], "text-font": FONT_B, "text-size": 11.5, "text-offset": [0, 1.1], "text-anchor": "top", "text-optional": true },
    paint: { "text-color": ink.forest, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });
  const areaNotes = ["in", ["get", "cat"], ["literal", ["calm", "busy", "care"]]];
  map.addLayer({ id: "area-notes", type: "circle", source: "places", filter: areaNotes,
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 9, 3, 13, 7], "circle-color": ["match", ["get", "cat"], "calm", ink.surface, "busy", ink.ink, ink.serious],
             "circle-stroke-color": ink.ink, "circle-stroke-width": 2 } });
  map.addLayer({ id: "area-notes-labels", type: "symbol", source: "places", filter: areaNotes, minzoom: 10.5,
    layout: { "text-field": ["concat", ["get", "name"], ["match", ["get", "cat"], "calm", " · calmer", "busy", " · busier", " · use more care"]],
              "text-font": FONT_B, "text-size": 11.5, "text-offset": [0, 1.2], "text-anchor": "top" },
    paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });

  map.addSource("results", { type: "geojson", data: fc([]) });
  map.addSource("radius", { type: "geojson", data: fc([]) });
  map.addLayer({ id: "radius", type: "fill", source: "radius", paint: { "fill-color": ink.fern, "fill-opacity": 0.07 } });
  map.addLayer({ id: "radius-line", type: "line", source: "radius", paint: { "line-color": ink.fern, "line-width": 1.4, "line-dasharray": [2, 2] } });
  map.addLayer({ id: "results", type: "circle", source: "results", paint: { "circle-radius": 9, "circle-color": ink.fern, "circle-stroke-color": ink.surface, "circle-stroke-width": 2 } });
  map.addLayer({ id: "results-n", type: "symbol", source: "results",
    layout: { "text-field": ["to-string", ["get", "n"]], "text-font": FONT_B, "text-size": 10, "text-allow-overlap": true }, paint: { "text-color": ink.surface } });

  addV2Layers();
  if (S.planScores) for (const [id, score] of S.planScores) map.setFeatureState({ source: "tracts", id }, { score });
  if (D.lines) addNatureLayers();
  if (!eventsWired) { wireMapEvents(); eventsWired = true; }
  applyAll();
}

// v2 layers: Waymo, getaways, essentials, your journal, your home. Colours: Waymo uses the validated
// categorical slots (blue cities, orange evidence); your own marks use bark (the stories role); home is forest.
function addV2Layers() {
  const T = S.theme, ink = INK[T], slot = SLOTS[T];
  if (D.waymo) {
    map.addSource("waymo-cities", { type: "geojson", data: D.waymo.city_geo, attribution: "Waymo service-area map (cities named) · CPUC AV data Q3 2026" });
    map.addLayer({ id: "waymo-fill", type: "fill", source: "waymo-cities", layout: { visibility: "none" }, paint: { "fill-color": slot[0], "fill-opacity": 0.1 } }, firstOf("symbol"));
    map.addLayer({ id: "waymo-line", type: "line", source: "waymo-cities", layout: { visibility: "none" }, paint: { "line-color": slot[0], "line-width": 1.2, "line-opacity": 0.8 } });
    map.addLayer({ id: "waymo-evidence", type: "line", source: "tracts", layout: { visibility: "none" },
      filter: ["in", ["get", "id"], ["literal", Object.keys(D.waymo.evidence)]], paint: { "line-color": slot[1], "line-width": 2 } });
    map.addSource("waymo-hubs", { type: "geojson", data: fc(D.waymo.hubs.map((x) => ({ type: "Feature", geometry: { type: "Point", coordinates: [x.lon, x.lat] }, properties: { name: x.name } }))) });
    map.addLayer({ id: "waymo-hubs", type: "circle", source: "waymo-hubs", layout: { visibility: "none" },
      paint: { "circle-radius": 6, "circle-color": slot[0], "circle-stroke-color": ink.surface, "circle-stroke-width": 2 } });
    map.addLayer({ id: "waymo-hub-labels", type: "symbol", source: "waymo-hubs", layout: { visibility: "none", "text-field": ["get", "name"], "text-font": FONT_B,
      "text-size": 11, "text-offset": [0, 1.1], "text-anchor": "top", "text-optional": true }, paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.5 } });
  }
  if (D.getaways) {
    map.addSource("getaways", { type: "geojson", data: fc(D.getaways.getaways.map((g) => ({ type: "Feature", geometry: { type: "Point", coordinates: [g.lon, g.lat] },
      properties: { id: g.id, name: g.name, kind: g.kind, views: g.views, trip: g.trip } }))), attribution: "OpenStreetMap · Wikidata · Wikipedia pageviews" });
    map.addLayer({ id: "getaways", type: "circle", source: "getaways", layout: { visibility: "none", "circle-sort-key": ["-", 0, ["get", "views"]] },
      paint: { "circle-radius": ["interpolate", ["linear"], ["sqrt", ["get", "views"]], 0, 4, 300, 8, 1000, 15], "circle-color": ink.fern, "circle-opacity": 0.85,
               "circle-stroke-color": ink.surface, "circle-stroke-width": 1.5 } });
    map.addLayer({ id: "getaway-labels", type: "symbol", source: "getaways", layout: { visibility: "none", "text-field": ["get", "name"], "text-font": FONT_B,
      "text-size": 11, "text-offset": [0, 1.2], "text-anchor": "top", "text-optional": true, "symbol-sort-key": ["-", 0, ["get", "views"]] },
      paint: { "text-color": ink.forest, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });
  }
  if (D.geo.living) addLivingLayers();
  map.addSource("journal", { type: "geojson", data: journalGeo() });
  map.addLayer({ id: "journal", type: "circle", source: "journal",
    paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 9, 4, 14, 8], "circle-color": ["match", ["get", "status"], "been", ink.bark, ink.surface],
             "circle-stroke-color": ink.bark, "circle-stroke-width": 2.2 } });
  map.addLayer({ id: "journal-labels", type: "symbol", source: "journal", minzoom: 12, layout: { "text-field": ["get", "name"], "text-font": FONT_B, "text-size": 11,
    "text-offset": [0, 1.2], "text-anchor": "top", "text-optional": true }, paint: { "text-color": ink.bark, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });
  if (D.faults) {
    map.addSource("faults", { type: "geojson", data: D.faults, attribution: "California Geological Survey" });
    map.addLayer({ id: "faults", type: "line", source: "faults", layout: { visibility: "none", "line-cap": "round" },
      paint: { "line-color": ink.ink, "line-width": ["interpolate", ["linear"], ["zoom"], 8, 1, 14, 2.4] } });
    map.addLayer({ id: "fault-labels", type: "symbol", source: "faults", minzoom: 11, layout: { visibility: "none", "symbol-placement": "line",
      "text-field": ["get", "FAULT_NAME"], "text-font": FONT, "text-size": 10.5 }, paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.4 } });
  }
  if (D.quakes) {
    const qf = fc(D.quakes.quakes.map((q) => ({ type: "Feature", geometry: { type: "Point", coordinates: [q.lon, q.lat] },
      properties: { mag: q.mag, label: `M${q.mag} · ${String(q.time).slice(0, 4)}`, place: q.place, url: q.url } })));
    map.addSource("quakes", { type: "geojson", data: qf, attribution: "USGS ComCat via CGS" });
    map.addLayer({ id: "quakes", type: "circle", source: "quakes", layout: { visibility: "none", "circle-sort-key": ["get", "mag"] },
      paint: { "circle-radius": ["interpolate", ["exponential", 2], ["get", "mag"], 5.5, 6, 7.9, 30], "circle-color": "rgba(0,0,0,0)",
               "circle-stroke-color": ink.ink, "circle-stroke-width": 1.6 } });
    map.addLayer({ id: "quake-labels", type: "symbol", source: "quakes", filter: [">=", ["get", "mag"], 6.5], layout: { visibility: "none",
      "text-field": ["get", "label"], "text-font": FONT_B, "text-size": 11, "text-offset": [0, 1.4], "text-anchor": "top", "text-optional": true },
      paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.6 } });
  }
  if (D.groundEffects) {
    map.addSource("effects", { type: "geojson", data: D.groundEffects, attribution: "USGS OFR 00-444 (Youd & Hoose 1978; Tinsley et al. 1998)" });
    const eqColor = ["match", ["get", "eqk"], "1906", SLOTS[T][0], "1989", SLOTS[T][2], ink.other];
    map.addLayer({ id: "effects-area", type: "fill", source: "effects", filter: ["==", ["geometry-type"], "Polygon"], layout: { visibility: "none" }, paint: { "fill-color": eqColor, "fill-opacity": 0.35 } });
    map.addLayer({ id: "effects-line", type: "line", source: "effects", filter: ["==", ["geometry-type"], "LineString"], layout: { visibility: "none" }, paint: { "line-color": eqColor, "line-width": 2.5 } });
    map.addLayer({ id: "effects", type: "circle", source: "effects", filter: ["==", ["geometry-type"], "Point"], layout: { visibility: "none" },
      paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 9, 2.5, 14, 6], "circle-color": eqColor, "circle-stroke-color": ink.surface, "circle-stroke-width": 1.2 } });
  }
  if (D.geo.liquefaction) addGroundLayers();
  map.addSource("home", { type: "geojson", data: homeGeo() });
  map.addLayer({ id: "home", type: "circle", source: "home", paint: { "circle-radius": 9, "circle-color": ink.surface, "circle-stroke-color": ink.forest, "circle-stroke-width": 4 } });
  map.addLayer({ id: "home-labels", type: "symbol", source: "home", layout: { "text-field": ["get", "label"], "text-font": FONT_B, "text-size": 12.5,
    "text-offset": [0, 1.4], "text-anchor": "top", "text-allow-overlap": true }, paint: { "text-color": ink.forest, "text-halo-color": ink.surface, "text-halo-width": 2 } });
  map.addSource("home-kit", { type: "geojson", data: homeKitGeo() });
  map.addLayer({ id: "home-kit", type: "circle", source: "home-kit", paint: { "circle-radius": 5.5, "circle-color": ink.olive, "circle-stroke-color": ink.surface, "circle-stroke-width": 1.6 } });
  map.addLayer({ id: "home-kit-labels", type: "symbol", source: "home-kit", minzoom: 13, layout: { "text-field": ["get", "label"], "text-font": FONT, "text-size": 11,
    "text-offset": [0, 1], "text-anchor": "top", "text-optional": true }, paint: { "text-color": ink.ink, "text-halo-color": ink.surface, "text-halo-width": 1.5 } });
}
const journalGeo = () => fc(Object.entries(S.journal.marks).filter(([, m]) => m.lon != null)
  .map(([id, m]) => ({ type: "Feature", geometry: { type: "Point", coordinates: [m.lon, m.lat] }, properties: { id, name: m.name, status: m.status } })));
const homeGeo = () => fc([[S.home, "Home"], [S.home2, "Second home"]].filter(([p]) => p)
  .map(([p, label]) => ({ type: "Feature", geometry: { type: "Point", coordinates: p }, properties: { label } })));
const homeKitGeo = () => fc(Object.entries(S.homeSum?.essentials || {}).filter(([, e]) => e)
  .map(([k, e]) => ({ type: "Feature", geometry: { type: "Point", coordinates: [e.lon, e.lat] }, properties: { label: `${ESSENTIAL_LABEL[k]}: ${e.name}` } })));

// ------------------------------------------------------------------ choropleths
function quantileBreaks(values, k = 6) {
  const v = values.filter((x) => x !== null && x !== undefined && !Number.isNaN(x)).sort((a, b) => a - b);
  if (!v.length) return [];
  const out = [];
  for (let i = 1; i < k; i++) out.push(v[Math.min(v.length - 1, Math.floor((i * v.length) / k))]);
  return [...new Set(out)];
}
function stepExpr(getter, br, colors) {
  if (!br.length) return colors[colors.length - 1];
  const e = ["step", getter, colors[0]];
  br.forEach((b, i) => e.push(b, colors[Math.min(i + 1, colors.length - 1)]));
  return e;
}
function typeColors() {
  const k = Object.keys(D.meta.types?.profiles || {}).length || 1, R = RAMP[S.theme];
  const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const out = [];
  for (let i = 0; i < k; i++) { // type 0 (most urban) darkest
    // ordinal: skip the palest step so the least-urban type still clears the light basemap
    const t = 1 + ((k - 1 - i) / Math.max(1, k - 1)) * (R.length - 2), a = Math.floor(t), b = Math.min(R.length - 1, a + 1), f = t - a;
    const [c1, c2] = [hex(R[a]), hex(R[b])];
    out.push("#" + c1.map((v, j) => Math.round(v + (c2[j] - v) * f).toString(16).padStart(2, "0")).join(""));
  }
  return out;
}

function applyChoropleth() {
  const ramp = RAMP[S.theme], L = lens(), clear = "rgba(0,0,0,0)";
  breaks = null;
  if (S.planActive) {
    breaks = [0.2, 0.35, 0.5, 0.65, 0.8];
    map.setPaintProperty("tracts-fill", "fill-color", ["case", ["!=", ["feature-state", "score"], null], stepExpr(["feature-state", "score"], breaks, ramp), clear]);
  } else if (L.set === "types") {
    const m = ["match", ["get", "type"]];
    typeColors().forEach((c, i) => m.push(i, c));
    m.push(clear);
    map.setPaintProperty("tracts-fill", "fill-color", ["case", ["!=", ["get", "type"], null], m, clear]);
  } else if (L.set === "tract" && S.metric) {
    breaks = quantileBreaks(D.tracts.map((t) => t[S.metric]));
    map.setPaintProperty("tracts-fill", "fill-color", ["case", ["!=", ["get", S.metric], null], stepExpr(["get", S.metric], breaks, ramp), clear]);
  }
  if (map.getLayer("rooms-fill") && L.set === "zip") {
    if (!D.geo.rooms) return;  // ZIP rents arrive with the second load
    breaks = quantileBreaks(D.geo.rooms.features.map((f) => f.properties[S.metric]));
    map.setPaintProperty("rooms-fill", "fill-color", ["case", ["!=", ["get", S.metric], null], stepExpr(["get", S.metric], breaks, ramp), clear]);
    map.setLayoutProperty("rooms-label", "text-field", ["concat", ["get", "zip"], "\n$", ["to-string", ["coalesce", ["get", S.metric], ""]]]);
  }
  if (L.set === "nb") {
    breaks = quantileBreaks(D.neighborhoods.map((n) => n[S.metric]));
    map.setPaintProperty("nb-fill", "fill-color", ["case", ["!=", ["get", S.metric], null], stepExpr(["get", S.metric], breaks, ramp), clear]);
  } else map.setPaintProperty("nb-fill", "fill-color", clear);
  map.setPaintProperty("stations", "circle-color", L.target && breaks && S.metric?.startsWith("min_")
    ? ["case", ["!=", ["get", `min_${S.target}`], null], stepExpr(["get", `min_${S.target}`], breaks, ramp), INK[S.theme].surface] : INK[S.theme].surface);
  const slots = L.slots || [[], [], []], cols = SLOTS[S.theme];
  const m = ["match", ["coalesce", ["get", "curated_layer"], ["get", "cat"]]];
  slots.forEach((cats, i) => { if (cats.length) m.push(cats, cols[i]); });
  m.push(INK[S.theme].other);
  map.setPaintProperty("places", "circle-color", m.length > 3 ? m : INK[S.theme].other);
  map.setPaintProperty("notes", "circle-stroke-color", m.length > 3 ? m : INK[S.theme].fern);
  renderLegend();
}

function renderLegend() {
  const el = $("#legend"), F = D.meta.fields, ramp = RAMP[S.theme], L = lens(), ink = INK[S.theme];
  const parts = [];
  let title = null, fmtk = null;
  if (S.planActive) { title = "Planner score (1 = best match)"; fmtk = "idx"; }
  else if (L.set === "zip") { title = ZIP_METRICS[S.metric]; fmtk = "usd"; }
  else if (L.set === "nb") { title = (F[S.metric]?.label || S.metric) + " · SF"; fmtk = F[S.metric]?.fmt; }
  else if (L.set === "tract" && S.layers.areas && S.metric) { title = F[S.metric]?.label; fmtk = F[S.metric]?.fmt; }
  if (L.set === "types" && S.layers.areas && !S.planActive) {
    const cols = typeColors(), P = D.meta.types.profiles;
    parts.push(`<div class="ttl">Neighborhood types <span class="muted">urban → suburban</span></div><ul class="types">${Object.entries(P).map(([i, p]) =>
      `<li data-type="${i}" class="${S.typeFocus === +i ? "on" : ""}"><i style="background:${cols[+i]}"></i><span>${h(p.name)}</span><b>${p.n}</b></li>`).join("")}</ul><div class="note">Click a type to outline it.</div>`);
  } else if (title && breaks) {
    parts.push(`<div class="ttl">${h(title)}</div><div class="ramp">${ramp.slice(0, breaks.length + 1).map((c) => `<span style="background:${c}"></span>`).join("")}</div>
      <div class="ticks"><span></span>${breaks.map((b) => `<span>${h(short(b, fmtk))}</span>`).join("")}</div><div class="nodata"><i></i>no estimate / not covered</div>`);
  }
  const keys = [];
  if (S.layers.places && L.slots) L.slots.forEach((cats, i) => { if (cats.length && cats.some((c) => S.cats.has(c))) keys.push(`<span><i class="dot" style="background:${SLOTS[S.theme][i]}"></i>${h(L.slotLabels[i])}</span>`); });
  if (S.layers.places && [...S.cats].some((c) => !(L.slots || []).flat().includes(c))) keys.push(`<span><i class="dot" style="background:${ink.other}"></i>Other</span>`);
  if (S.layers.notes) keys.push(`<span><i class="dot ring"></i>Owner's pick</span>`);
  if (S.layers.famous) keys.push(`<span><i class="dot" style="background:${ink.bark}"></i>Size = Wikipedia languages</span>`);
  if (S.layers.corridors) keys.push(`<span><i class="sq"></i>Culture corridor</span>`);
  if (S.layers.bikeshare) keys.push(`<span><i class="dot" style="background:${SLOTS[S.theme][2]}"></i>Bay Wheels</span>`);
  if (S.layers.avflows) keys.push(`<span><i class="ln" style="background:${ink.bark}"></i>Zoox trips, tract to tract (Q3 2026)</span>`);
  if (S.layers.contours) keys.push(`<span><i class="ln"></i>Contours, feet</span>`);
  if (S.layers.creeks) keys.push(`<span><i class="ln" style="background:#2f63a8"></i>Creek</span><span><i class="ln dash" style="border-color:#2f63a8"></i>Seasonal creek</span>`);
  if (S.layers.trails) keys.push(`<span><i class="ln dash" style="border-color:${ink.bark}"></i>Trail</span>`);
  if (S.layers.landcover && D.landcover) parts.push(`<div class="ttl" style="margin-top:8px">Land cover <span class="muted">ESA WorldCover 2021</span></div><div class="lc">${D.landcover.classes.map((c) => `<span><i style="background:${c.color}"></i>${h(c.label)}</span>`).join("")}</div>`);
  if (keys.length) parts.push(`<div class="keys">${keys.join("")}</div>`);
  el.innerHTML = parts.join("");
}
function short(v, f) {
  if (v == null) return "";
  if (f === "usd") return "$" + (v >= 1000 ? (v / 1000).toFixed(1).replace(/\.0$/, "") + "k" : Math.round(v));
  if (f === "pct") return Math.round(v * 100) + "%";
  if (f === "min") return Math.round(v) + "m";
  if (f === "idx") return v.toFixed(2);
  if (f === "pctpt") return (v < 10 ? v.toFixed(1) : v.toFixed(0)) + "%";
  return v >= 1000 ? (v / 1000).toFixed(1).replace(/\.0$/, "") + "k" : String(Math.round(v * 10) / 10);
}

// ------------------------------------------------------------------ apply state to map
function applyAll() {
  if (!map || !map.getLayer("tracts-fill")) return;
  const Ly = S.layers, L = lens();
  const vis = (id, on) => map.getLayer(id) && map.setLayoutProperty(id, "visibility", on ? "visible" : "none");
  for (const k of Object.keys(RASTERS)) vis(`base-${k}`, S.base === k);
  const tractFill = (Ly.areas && (L.set === "tract" || L.set === "types")) || S.planActive;
  vis("tracts-fill", tractFill); vis("tracts-line", tractFill); vis("type-hl", L.set === "types");
  for (const id of ["rooms-fill", "rooms-line", "rooms-label"]) vis(id, L.set === "zip");
  vis("nb-fill", Ly.neighborhoods && L.set === "nb"); vis("nb-line", Ly.neighborhoods); vis("nb-label", Ly.neighborhoods);
  vis("transit-lines", Ly.transit); vis("stations", Ly.transit || !!L.target); vis("station-labels", Ly.transit);
  vis("places", Ly.places); vis("place-labels", Ly.places); vis("famous", Ly.famous); vis("famous-labels", Ly.famous);
  for (const id of ["notes", "notes-labels", "area-notes", "area-notes-labels"]) vis(id, Ly.notes);
  for (const id of ["corridors-fill", "corridors-line", "corridors-label"]) vis(id, Ly.corridors);
  if ((Ly.landcover || Ly.creeks || Ly.trails) && !D.lines) ensureNature();
  vis("landcover", Ly.landcover); for (const id of ["creeks", "creeks-seasonal", "creeks-culvert", "creek-labels"]) vis(id, Ly.creeks);
  vis("trails", Ly.trails); vis("trail-labels", Ly.trails);
  vis("bikeshare", Ly.bikeshare); vis("avflows", Ly.avflows); vis("hillshade", Ly.hillshade); vis("contours", Ly.contours); vis("contour-labels", Ly.contours);
  for (const id of ["waymo-fill", "waymo-line", "waymo-evidence", "waymo-hubs", "waymo-hub-labels"]) vis(id, Ly.waymo);
  const gF = ["all", ...(S.gk ? [["==", ["get", "kind"], S.gk]] : []), ...(S.trip ? [["==", ["get", "trip"], S.trip]] : [])];
  for (const id of ["getaways", "getaway-labels"]) { vis(id, Ly.getaways); if (map.getLayer(id)) map.setFilter(id, gF.length > 1 ? gF : null); }
  if (Ly.living && !D.living) ensureLiving();
  for (const id of ["living", "living-labels"]) { vis(id, Ly.living); if (map.getLayer(id)) map.setFilter(id, ["in", ["get", "cat"], ["literal", [...S.livingCats]]]); }
  vis("journal", Ly.journal); vis("journal-labels", Ly.journal);
  if ((Ly.liquefaction || Ly.tsunami) && !D.geo.liquefaction) ensureGround();
  vis("liquefaction", Ly.liquefaction); vis("fill-outline", Ly.liquefaction); vis("tsunami", Ly.tsunami);
  vis("faults", Ly.faults); vis("fault-labels", Ly.faults); vis("quakes", Ly.quakes); vis("quake-labels", Ly.quakes);
  for (const id of ["effects", "effects-line", "effects-area"]) vis(id, Ly.effects);
  map.setPaintProperty("hillshade", "hillshade-exaggeration", S.lens === "outdoors" ? 0.6 : S.base === "satellite" ? 0.15 : 0.35);
  for (const id of ["manhattan-fill", "manhattan-line", "manhattan-label"]) vis(id, Ly.manhattan);
  const catF = ["any", ["in", ["get", "cat"], ["literal", [...S.cats]]], ["in", ["coalesce", ["get", "curated_layer"], ""], ["literal", [...S.cats]]]];
  const aiF = S.lens === "ecosystem" && (S.aiStage || S.aiSegment)
    ? ["all", catF, ["has", "ai_segment"], ...(S.aiStage ? [["==", ["coalesce", ["get", "stage"], "unknown"], S.aiStage]] : []),
       ...(S.aiSegment ? [["==", ["get", "ai_segment"], S.aiSegment]] : [])] : catF;
  map.setFilter("places", aiF); map.setFilter("place-labels", aiF);
  map.setFilter("type-hl", ["==", ["get", "type"], S.typeFocus ?? -1]);
  // Ecosystem: companies sized by disclosed (sourced) funding; elsewhere the usual zoom-based size
  map.setPaintProperty("places", "circle-radius", S.lens === "ecosystem"
    ? ["interpolate", ["linear"], ["coalesce", ["get", "funding_usd"], 0], 0, 3.5, 1e8, 5, 1e9, 8, 1e10, 13, 6e10, 19]
    : ["interpolate", ["linear"], ["zoom"], 9, 2.2, 14, 5.5]);
  if (Ly.terrain3d && !map.getTerrain()) { map.setTerrain({ source: "dem-3d", exaggeration: 1.4 }); if (map.getPitch() < 30) map.easeTo({ pitch: 60, duration: 800 }); }
  if (!Ly.terrain3d && map.getTerrain()) { map.setTerrain(null); map.easeTo({ pitch: 0, duration: 600 }); }
  applyChoropleth();
  $("#place-count").textContent = S.cats.size ? `${D.places.filter((p) => S.cats.has(p.cat) || S.cats.has(p.curated_layer)).length.toLocaleString()} shown` : "";
  $$("#basemaps button").forEach((b) => b.setAttribute("aria-checked", b.dataset.base === S.base));
}

// ------------------------------------------------------------------ explore panel
function metricOptions() {
  const L = lens(), F = D.meta.fields, sel = S.metric;
  if (L.set === "zip") return Object.entries(ZIP_METRICS).map(([k, v]) => `<option value="${k}" ${k === sel ? "selected" : ""}>${h(v)}</option>`).join("");
  if (L.set === "nb") return NB_METRICS.map((k) => `<option value="${k}" ${k === sel ? "selected" : ""}>${h(F[k]?.label || k)}</option>`).join("");
  if (L.set !== "tract") return "";
  const groups = {};
  for (const k of Object.keys(F).filter((k) => D.tracts.some((t) => typeof t[k] === "number") && !k.startsWith("best_"))) (groups[F[k]?.group || "Other"] ||= []).push(k);
  return Object.entries(groups).map(([g, ks]) => `<optgroup label="${h(g)}">${ks.map((k) => `<option value="${k}" ${k === sel ? "selected" : ""}>${h(F[k]?.label || k)}</option>`).join("")}</optgroup>`).join("");
}

function renderExplore() {
  const L = lens();
  $("#lenses").innerHTML = LENS_GROUPS.map(([g, label, ks]) => `<div class="lens-group" role="group" aria-label="${label}"><span class="g">${label}</span>${
    ks.map((k) => `<button role="radio" aria-checked="${k === S.lens}" data-lens="${k}">${LENSES[k].label}</button>`).join("")}</div>`).join("");
  $("#lens-title").textContent = L.title;
  $("#lens-blurb").textContent = L.blurb;
  $("#target-row").hidden = !L.target;
  $("#target").value = S.target;
  const opts = metricOptions();
  $("#metric-row").hidden = !opts;
  $("#metric").innerHTML = opts;
  const F = D.meta.fields, cur = F[S.metric];
  $("#metric-note").textContent = L.set === "zip" ? "Source: HUD FY2027 Small Area FMRs, by ZIP." : cur && opts ? [cur.note, `Source: ${SOURCE_SHORT[cur.src] || cur.src}.`].filter(Boolean).join(" ") : "";
  $("#toggles").innerHTML = TOGGLES.map(([k, l]) => `<label><input type="checkbox" data-layer="${k}" ${S.layers[k] ? "checked" : ""}> ${l}</label>`).join("");
  const counts = {};
  for (const p of D.places) { counts[p.cat] = (counts[p.cat] || 0) + 1; if (p.curated_layer && p.curated_layer !== p.cat) counts[p.curated_layer] = (counts[p.curated_layer] || 0) + 1; }
  $("#cats").innerHTML = Object.entries(THEMES).filter(([k]) => k !== "notes").map(([, th]) => {
    const cs = th.cats.filter((c) => counts[c]);
    return cs.length ? `<div class="grp"><b>${th.label}</b>${cs.map((c) => `<label><input type="checkbox" data-cat="${c}" ${S.cats.has(c) ? "checked" : ""}>${h(CAT_LABEL[c] || c)} <span class="muted">${counts[c].toLocaleString()}</span></label>`).join("")}</div>` : "";
  }).join("");
  $("#lens-extra").innerHTML = lensExtra();
  updateViewText();
}

function lensExtra() {
  if (S.lens === "rooms") return roomsTable(execute({ intent: "lookup", topic: "rooms" }, D).value);
  if (S.lens === "move") return mobilityHtml();
  if (S.lens === "types") return typesHtml();
  if (S.lens === "famous") {
    const top = D.places.filter((p) => p.fame >= 1).sort((a, b) => b.fame - a.fame).slice(0, 15);
    return `<h2 class="h">Most written-about</h2><ol class="list">${top.map((p, i) => `<li data-open="place|${h(p.id)}"><span class="n">${i + 1}</span><span>${h(p.name)}</span><span class="v">${p.fame}</span><span class="sub">${h(p.wdesc || CAT_LABEL[p.cat] || "")}</span></li>`).join("")}</ol><p class="note">Number = Wikipedia languages with an article (Wikidata, CC0).</p>`;
  }
  if (S.lens === "ecosystem") {
    const ai = D.ai?.companies || [];
    if (!ai.length) return `<p class="note">The AI company list (data/ai_companies.json) did not load.</p>`;
    const counts = (k) => ai.reduce((m, p) => (p[k] ? (m[p[k]] = (m[p[k]] || 0) + 1, m) : m), {});
    const sc = counts("stage"), gc = counts("ai_segment");
    const chips = (dict, cnt, key) => Object.entries(dict).filter(([k]) => cnt[k]).map(([k, l]) =>
      `<button class="chip ${S[key] === k ? "on" : ""}" data-ai="${key}|${k}">${h(l)} <span class="muted">${cnt[k]}</span></button>`).join("");
    const filters = `<h2 class="h">AI companies · stage</h2><div class="chips">${chips(STAGES, sc, "aiStage")}</div>
      <h2 class="h">AI segment</h2><div class="chips">${chips(SEGMENTS, gc, "aiSegment")}</div>`;
    const rows = ai.filter((p) => (!S.aiStage || p.stage === S.aiStage) && (!S.aiSegment || p.ai_segment === S.aiSegment));
    if (!rows.length) return filters + `<p class="note">No company matches these filters.</p>`;
    const shown = S.aiAll ? rows : rows.slice(0, 40), nMap = rows.filter((p) => p.place_id).length;
    return filters + `<ol class="list">${shown.map((p, i) => `<li data-open="company|${h(p.id)}"><span class="n">${i + 1}</span><span>${h(p.name)}${p.place_id ? ` <span class="pin-dot" title="On the map"></span>` : ""}</span><span class="v">${p.funding_usd != null ? usdShort(p.funding_usd) : "—"}</span><span class="sub">${h(STAGES[p.stage] || "")} · ${h(SEGMENTS[p.ai_segment] || p.ai_segment || "")} · ${h(p.city || "")}${p.funding_as_of ? " · total as of " + h(p.funding_as_of) : ""}</span></li>`).join("")}</ol>
      ${rows.length > shown.length ? `<button class="linkish" data-act="ai-all">Show all ${rows.length}</button>` : ""}
      <p class="note">${rows.length} of ${ai.length} companies with a Bay Area office (list of ${h(D.ai.as_of)}), ordered by disclosed total funding; "—" means no sourced total. ${nMap} have a sourced street address and a point on the map (●); the rest are known only to the city. Totals are as stated by each source, can include debt, and some are months old: open a company for its sources and dates.</p>`;
  }
  if (S.lens === "everyday") {
    const n = {}; for (const p of D.living || []) n[p.cat] = (n[p.cat] || 0) + 1;
    const cats = [...ESSENTIALS, ["restaurant", "Restaurants"]];
    return `<h2 class="h">Essentials of living alone</h2><div class="chips">${cats.map(([k, l]) =>
      `<button class="chip ${S.livingCats.has(k) ? "on" : ""}" data-living="${k}">${h(l)}${n[k] ? ` <span class="muted">${n[k].toLocaleString()}</span>` : ""}</button>`).join("")}</div>
      <p class="note">${D.living ? "Named places in OpenStreetMap (Dec 2026), Bay core. Zoom in for names." : "Loading…"} ${S.home ? "" : "Set a home base (type <i>home</i> and a place above) to see the nearest of each, in walking minutes."}</p>`;
  }
  if (S.lens === "waymo" && D.waymo) {
    const W = D.waymo, entry = (D.mobility?.entries || []).find((e) => e.operator === "Waymo");
    const homeLine = S.homeSum?.waymo ? `<p class="callout">${S.homeSum.waymo.on_map ? `Your home city, <b>${h(S.homeSum.waymo.city)}</b>, is on Waymo's service-area map.` : `Your home city, <b>${h(S.homeSum.waymo.city || "?")}</b>, is not on Waymo's service-area map.`}${S.homeSum.waymo.evidence_in_tract ? " A Waymo has driven in your tract (CPUC, Jul–Sep 2026)." : ""}</p>` : "";
    return `${homeLine}<h2 class="h">Cities on Waymo's map (${W.cities.length})</h2><p class="blurb">${W.cities.map(h).join(" · ")}</p>
      <p class="note">Waymo shows its service area only as an image; these are the cities it labels. <a href="${h(W.sources.cities)}" target="_blank" rel="noopener">Waymo Help</a>. ${Object.keys(W.evidence).length} tracts had a reported Waymo collision in Jul–Sep 2026 (<a href="${h(W.sources.evidence)}" target="_blank" rel="noopener">CPUC</a>): proof Waymo drove there, nothing about safety per trip.</p>
      <h2 class="h">Pickup points</h2><ul class="list">${W.hubs.map((x) => `<li data-fly="${x.lon},${x.lat},15"><span class="n">·</span><span>${h(x.name)}</span></li>`).join("")}</ul>
      ${entry ? `<h2 class="h">What Waymo says, dated</h2><ul class="list facts">${entry.facts.slice(0, 9).map((f) => `<li><span>${h(f.text)} <a href="${h(f.source_url)}" target="_blank" rel="noopener">source</a>${f.published ? ` · ${h(f.published)}` : ""}</span></li>`).join("")}</ul>` : ""}`;
  }
  if (S.lens === "getaways" && D.getaways) {
    const G = D.getaways.getaways, from = S.home;
    const km = (g) => (from ? Math.round(haversine(from[0], from[1], g.lon, g.lat) / 1000) : g.km);
    const kinds = {}; for (const g of G) kinds[g.kind] = (kinds[g.kind] || 0) + 1;
    const chip = (key, v, label, n) => `<button class="chip ${S[key] === v ? "on" : ""}" data-gfilter="${key}|${v}">${h(label)}${n != null ? ` <span class="muted">${n}</span>` : ""}</button>`;
    const rows = G.filter((g) => (!S.gk || g.kind === S.gk)).sort((a, b) => b.views - a.views);
    const day = rows.filter((g) => g.trip === "day"), wk = rows.filter((g) => g.trip === "weekend");
    const li = (g, i) => `<li data-open="getaway|${h(g.id)}"><span class="n">${i + 1}</span><span>${h(g.name)}${S.journal.marks[g.id] ? ` <span class="pin-dot bark" title="In your journal"></span>` : ""}</span><span class="v">${km(g)} km</span><span class="sub">${h(g.kind)} · ${g.views.toLocaleString("en-US")} reads in 60 days${g.near_station ? ` · ${h(g.near_station)} station nearby` : ""}</span></li>`;
    const show = (list) => (S.trip ? list : list.slice(0, 15));
    return `<div class="chips">${Object.entries(kinds).map(([k, n]) => chip("gk", k, k, n)).join("")}</div>
      ${S.trip !== "weekend" ? `<h2 class="h">Day trips · within 100 km ${from ? "of SF" : ""}</h2>${day.length ? `<ol class="list">${show(day).map(li).join("")}</ol>` : `<p class="note">None match.</p>`}` : ""}
      ${S.trip !== "day" ? `<h2 class="h">Weekends · 100–350 km</h2>${wk.length ? `<ol class="list">${show(wk).map(li).join("")}</ol>` : `<p class="note">None match.</p>`}` : ""}
      <div class="chips">${chip("trip", "day", "Only day trips")}${chip("trip", "weekend", "Only weekends")}</div>
      <p class="note">Distances are straight lines${from ? " from your home" : " from SF City Hall"}, not driving. Ranking = English Wikipedia reads, last 60 days. Coordinates from OpenStreetMap or Wikidata; descriptions from Wikidata (CC0).</p>`;
  }
  if (S.lens === "nature") {
    if (!D.lines) return `<p class="note">Loading creeks, trails and land cover…</p>`;
    const sh = D.landcover.bay_shares, lc = D.landcover.classes;
    const agg = (fc) => { const m = new Map(); for (const f of fc.features) { const p = f.properties, o = m.get(p.name) || { name: p.name, m: 0, lon: f.geometry.coordinates[0][0], lat: f.geometry.coordinates[0][1] }; o.m += p.length_m || 0; m.set(p.name, o); } return [...m.values()].sort((a, b) => b.m - a.m); };
    const cr = agg(D.lines.creeks).slice(0, 10), trl = agg(D.lines.trails).slice(0, 10);
    const rowLi = (x, i) => `<li data-fly="${x.lon},${x.lat},13"><span class="n">${i + 1}</span><span>${h(x.name)}</span><span class="v">${(x.m / 1000).toFixed(1)} km</span></li>`;
    const bar = (label, v, color) => `<div><span>${h(label)}</span><div class="track"><i style="width:${Math.min(100, Math.round((v || 0) * 250))}%;background:${color}"></i></div><b>${fmt(v || 0, "pct")}</b></div>`;
    return `<h2 class="h">Core Bay land cover</h2><div class="lcbars">${lc.map((c) => bar(c.label, sh[c.key], c.color)).join("")}${bar("Built-up", sh.builtup, "var(--other)")}${bar("Open water", sh.open_water, "#7fa7d0")}</div>
      <p class="note">${h(D.landcover.note)} Shares of the map window (SF, peninsula to San Jose, inner East Bay).</p>
      <h2 class="h">Longest named creeks</h2><ol class="list">${cr.map(rowLi).join("")}</ol>
      <h2 class="h">Longest named trails</h2><ol class="list">${trl.map(rowLi).join("")}</ol>
      <p class="note">Lengths add up all mapped segments with that name inside the map window. OpenStreetMap, ODbL.</p>`;
  }
  if (S.lens === "culture" && D.geo.corridors) {
    const cs = D.geo.corridors.features.slice(0, 12).map((f) => f.properties);
    return `<h2 class="h">Culture corridors</h2><ol class="list">${cs.map((c, i) => `<li data-open="corridor|${h(c.id)}"><span class="n">${i + 1}</span><span>${h(c.name)}</span><span class="v">${c.n}</span><span class="sub">${c.n_books} bookshops · ${c.n_cafes} cafés · ${h((c.examples || []).slice(0, 3).join(", "))}</span></li>`).join("")}</ol><p class="note">DBSCAN over bookshops, galleries, stages, cafés and bars: 110 m reach, 10+ neighbours, at least 3 culture places.</p>`;
  }
  return "";
}
function typesHtml() {
  const P = D.meta.types.profiles, dg = D.meta.types.diagnostics, cols = typeColors();
  return `<h2 class="h">The types</h2><ul class="tcards">${Object.entries(P).map(([i, p]) => `<li data-type="${i}" class="${S.typeFocus === +i ? "on" : ""}">
    <i style="background:${cols[+i]}"></i><div><b>${h(p.name)}</b> <span class="muted">${p.n} tracts</span><div class="sub">${h(p.signature)}</div></div></li>`).join("")}</ul>
    <p class="note">k = ${dg.k}, chosen by silhouette (${Object.entries(dg.silhouette_by_k).map(([k, s]) => `${k}: ${s.toFixed(2)}`).join(", ")}). Stability against 5 other seeds, adjusted Rand: ${dg.ari_vs_other_seeds.map((a) => a.toFixed(2)).join(", ")}. ${dg.n} tracts with 500+ residents.</p>`;
}
function roomsTable(rows) {
  const money = (x) => x == null ? "—" : typeof x === "number" ? "$" + Math.round(x).toLocaleString() : h(x);
  return `<h2 class="h">Your target cities</h2><table class="t"><tr><th>City</th><th class="num">HUD studio</th><th class="num">HUD 1BR</th><th class="num">ACS studio</th><th class="num">ACS 1BR</th><th class="num">Zumper studio</th></tr>${
    rows.map((r) => `<tr data-city="${h(r.city)}"><td>${h(r.city)}<div class="src">${r.zips.length} ZIP${r.zips.length === 1 ? "" : "s"}</div></td><td class="num">${money(r.hud_0br)}</td><td class="num">${money(r.hud_1br)}</td><td class="num">${money(r.acs_studio)}</td><td class="num">${money(r.acs_1br)}</td><td class="num">${money(r.zumper_studio)}</td></tr>`).join("")}</table>
    <p class="note">HUD: 2027 fair market rent, median over ZIPs whose centre lies in the city (recent movers, 40th percentile). ACS: 2020–24 medians for all renters, renter-weighted across tracts. Zumper: your hand-read asking medians (Nov 2026). Sacramento is outside the nine Bay counties on this map.</p>`;
}
function mobilityHtml() {
  const m = D.mobility;
  const bs = m?.bikeshare ? `<p class="note">Bike share: ${m.bikeshare.stations} stations in the live feed snapshot.</p>` : "";
  if (!m || !m.entries || !m.entries.length) return `<h2 class="h">Robotaxis and new mobility</h2><p class="empty">Operator notes not loaded yet.</p>${bs}`;
  const av = D.meta.av;
  return `<h2 class="h">Robotaxis and new mobility <span class="muted">as of ${h(m.retrieved || "")}</span></h2>
    ${av ? `<p class="note">${h(av.summary)} <button class="chip" data-act="avflows">Show flows</button></p>` : ""}
    ${m.entries.map((e) => `<details class="av"><summary><b>${h(e.operator)}</b> <span class="status s-${h((e.status || "unknown").split(/[ |]/)[0])}">${h(e.status || "unknown")}</span><div class="sub">${h(e.mode || "")}${e.since ? " · since " + h(e.since) : ""}</div></summary>
      <p>${h(e.area_text || "")}</p>${e.access ? `<p class="note">${h(e.access)}</p>` : ""}
      <ul class="facts">${(e.facts || []).map((f) => `<li>${h(f.text)} <a href="${h(f.source_url)}" target="_blank" rel="noopener">${h(f.source_title || "source")}</a>${f.published ? ` <span class="src">${h(f.published)}</span>` : ""}</li>`).join("")}</ul>
      <p class="note">${e.geodata?.official ? h(e.geodata.note || "Official data available.") : "No official service-area boundary is published, so none is drawn."}</p></details>`).join("")}${bs}`;
}

function setLens(k) {
  const L = LENSES[k];
  S.lens = k; S.planActive = false; S.typeFocus = null;
  S.layers = { ...BASE_LAYERS, ...L.layers, terrain3d: S.layers.terrain3d, journal: S.layers.journal ?? true };
  S.cats = new Set((L.slots || []).flat());
  S.metric = L.target ? `min_${S.target}` : L.metric ?? null;
  if (k === "getaways" && map && D.getaways) {
    const b = new maplibregl.LngLatBounds(); for (const g of D.getaways.getaways) b.extend([g.lon, g.lat]);
    map.fitBounds(b, { padding: 40, duration: 700 });
  }
  if (k === "waymo" && map) map.fitBounds([[-122.53, 37.22], [-121.8, 37.82]], { padding: 30, duration: 700 });
  renderExplore(); applyAll(); writeHash();
}

// ------------------------------------------------------------------ hover + click
function wireMapEvents() {
  const tip = (e, html) => hoverPopup.setLngLat(e.lngLat).setHTML(`<div class="tip">${html}</div>`).addTo(map);
  let hovered = null;
  const clearHover = () => { if (hovered != null) map.setFeatureState({ source: "tracts", id: hovered }, { hover: false }); hovered = null; };
  const interactive = ["quakes", "effects", "effects-line", "effects-area", "faults", "home", "journal", "getaways", "waymo-hubs", "home-kit", "living", "results", "notes", "area-notes", "famous", "places", "bikeshare", "stations", "avflows", "creeks", "creeks-seasonal", "creeks-culvert", "trails", "corridors-fill", "rooms-fill", "nb-fill", "tracts-fill", "manhattan-fill"];
  const visible = (id) => map.getLayer(id) && map.getLayoutProperty(id, "visibility") !== "none";
  const hover = (e) => {
    const f = map.queryRenderedFeatures(e.point, { layers: interactive.filter(visible) })[0];
    map.getCanvas().style.cursor = f ? "pointer" : "";
    clearHover();
    if (!f) { hoverPopup.remove(); return; }
    const p = f.properties, F = D.meta.fields, id = f.layer.id;
    if (id === "tracts-fill") {
      hovered = p.id; map.setFeatureState({ source: "tracts", id: p.id }, { hover: true });
      const val = S.planActive ? `score ${fmt(map.getFeatureState({ source: "tracts", id: p.id }).score, "idx")}`
        : lens().set === "types" ? (p.type_name || "") : S.metric ? `${F[S.metric]?.label}: ${val2(p, S.metric)}` : "";
      tip(e, `<b>${h(p.neighborhood || p.city)}</b>${h(p.name)}<br><span class="v">${h(val)}</span>`);
    } else if (id === "rooms-fill") tip(e, `<b>ZIP ${h(p.zip)}${p.city ? " · " + h(p.city) : ""}</b>studio ${fmt(p.hud_0br, "usd")} · 1BR ${fmt(p.hud_1br, "usd")} · 2BR ${fmt(p.hud_2br, "usd")}`);
    else if (id === "nb-fill") tip(e, `<b>${h(p.neighborhood)}</b><span class="v">${h(F[S.metric]?.label)}: ${h(val2(p, S.metric))}</span>`);
    else if (id === "stations") tip(e, `<b>${h(p.name)} ${p.system === "bart" ? "BART" : "Caltrain"}</b>${Object.keys(TARGETS).map((t) => `${TARGETS[t].label} ${fmt(p[`min_${t}`], "min")}`).join(" · ")}`);
    else if (id === "corridors-fill") tip(e, `<b>${h(p.name)}</b>${p.n} places · ${p.n_books} bookshops · ${p.n_cafes} cafés`);
    else if (id === "bikeshare") tip(e, `<b>${h(p.name)}</b>Bay Wheels · ${p.capacity ?? "?"} docks`);
    else if (id.startsWith("creeks")) tip(e, `<b>${h(p.name)}</b>${p.kind === "river" ? "River" : "Creek"}${p.seasonal ? " · seasonal" : ""}${p.culvert ? " · in a culvert here" : ""} · this segment ${fmt(p.length_m, "int")} m`);
    else if (id === "trails") tip(e, `<b>${h(p.name)}</b>Trail (${h(p.kind)})${p.surface ? " · " + h(p.surface) : ""}${p.sac_scale ? " · " + h(SAC[p.sac_scale] || p.sac_scale) : ""} · segment ${fmt(p.length_m, "int")} m`);
    else if (id === "avflows") tip(e, `<b>${h(p.from_name)} → ${h(p.to_name)}</b>${fmt(p.trips, "int")} Zoox trips, Jul–Sep 2026`);
    else if (id === "quakes") tip(e, `<b>${h(p.label)}</b>${h(p.place || "")}<br><span class="v">click for the USGS event page</span>`);
    else if (id.startsWith("effects")) tip(e, `<b>${p.eqk} earthquake: ground failure</b>${h((p.what || "").slice(0, 90))}<br><span class="v">${h(p.effects || "")} · ${h(p.src || "")}</span>`);
    else if (id === "faults") tip(e, `<b>${h(p.FAULT_NAME || "Active fault trace")}</b>Alquist-Priolo fault trace (CGS)`);
    else if (id === "getaways") tip(e, `<b>${h(p.name)}</b>${h(p.kind)} · ${(+p.views).toLocaleString("en-US")} reads in 60 days`);
    else if (id === "waymo-hubs") tip(e, `<b>${h(p.name)}</b>Waymo pickup point`);
    else if (id === "living") tip(e, `<b>${h(p.name)}</b>${h(ESSENTIAL_LABEL[p.cat] || p.cat)}${p.sub ? " · " + h(p.sub) : ""}${p.hours ? `<br>${h(p.hours)}` : ""}`);
    else if (id === "home-kit") tip(e, `<b>${h(p.label)}</b>nearest to your home`);
    else if (id === "home") tip(e, `<b>${h(p.label)}</b>open My Bay for the details`);
    else if (id === "journal") tip(e, `<b>${h(p.name)}</b>${p.status === "been" ? "Been there" : "Want to go"} · your journal`);
    else if (id === "manhattan-fill") tip(e, `<b>Manhattan at true scale</b>${fmt(D.meta.scale.manhattan_km2_source / 2.589988, "num")} sq mi · drag to move`);
    else tip(e, `<b>${h(p.curated_name || p.name)}</b>${h(CAT_LABEL[p.curated_layer || p.cat] || p.cat)}${p.fame ? ` · ${p.fame} Wikipedia languages` : ""}${p.note ? `<br>${h(p.note)}` : ""}`);
  };
  map.on("mousemove", hover);
  map.on("mouseout", () => { hoverPopup.remove(); clearHover(); });
  map.on("click", (e) => {
    if (dragState) return;
    // large ground-failure areas keep their hover tooltip but don't swallow taps: a tap there opens the area's card
    const f = map.queryRenderedFeatures(e.point, { layers: interactive.filter((id) => id !== "manhattan-fill" && id !== "effects-area" && visible(id)) })[0];
    if (!f) {  // nothing clickable here: in an area lens, open the census tract under the pointer ("what's here?")
      if (["tract", "types"].includes(lens().set)) { const t = tractAt(D, e.lngLat.lng, e.lngLat.lat); if (t) openProfile("tract", t.id); }
      return;
    }
    const p = f.properties, id = f.layer.id;
    if (id === "tracts-fill") openProfile("tract", p.id);
    else if (id === "nb-fill") openProfile("neighborhood", p.neighborhood);
    else if (id === "stations") openProfile("station", p.id);
    else if (id === "rooms-fill") openProfile("zip", p.zip);
    else if (id === "corridors-fill") openProfile("corridor", p.id);
    else if (id === "getaways") openProfile("getaway", p.id);
    else if (id === "quakes") { if (p.url) window.open(p.url, "_blank", "noopener"); return; }
    else if (id.startsWith("effects") || id === "faults") { hover(e); return; }  // no card: a tap shows the tooltip (phones have no hover)
    else if (id === "home") { showTab("mybay"); renderMyBay(); }
    else if (id === "journal") openProfile(D.getawaysById[p.id] ? "getaway" : D.placesById[p.id] ? "place" : "none", p.id);
    else if (id === "bikeshare" || id === "avflows" || id.startsWith("creeks") || id === "trails" || id === "waymo-hubs" || id === "living" || id === "home-kit") { hover(e); return; }
    else openProfile("place", p.id);
  });
  map.on("dblclick", "nb-line", (e) => { e.preventDefault(); openProfile("neighborhood", e.features[0].properties.neighborhood); });
  wireManhattanDrag();
}
function val2(p, k) {
  const F = D.meta.fields[k] || {};
  if (F.fmt === "text") return p[k] ?? "—";
  const capped = (k === "rent_median" && p.rent_capped) || (k === "rent_studio" && p.rent_studio_capped) || (k === "income_median" && p.income_capped);
  return fmt(p[k], F.fmt, { capped });
}

const SAC = { hiking: "easy hiking", mountain_hiking: "mountain hiking", demanding_mountain_hiking: "demanding", alpine_hiking: "alpine" };

// ------------------------------------------------------------------ Manhattan overlay (true scale, draggable)
let manLocal = null, dragState = null;
function manhattanGeo() {
  const f = D.geo.manhattan.features[0];
  if (!manLocal) {
    const [lon0, lat0] = f.properties.center;
    const mapRing = (ring) => ring.map(([x, y]) => aeqdForward(x, y, lon0, lat0));
    const g = f.geometry;
    manLocal = g.type === "Polygon" ? [g.coordinates.map(mapRing)] : g.coordinates.map((poly) => poly.map(mapRing));
  }
  const [lon, lat] = S.manhattanCenter || f.properties.center;
  return fc([{ type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: manLocal.map((poly) => poly.map((ring) => ring.map(([x, y]) => aeqdInverse(x, y, lon, lat)))) } }]);
}
function wireManhattanDrag() {
  map.on("mousedown", "manhattan-fill", (e) => {
    e.preventDefault();
    const c = S.manhattanCenter || D.geo.manhattan.features[0].properties.center;
    dragState = { dx: e.lngLat.lng - c[0], dy: e.lngLat.lat - c[1] };
    map.getCanvas().style.cursor = "grabbing";
    const move = (ev) => { S.manhattanCenter = [ev.lngLat.lng - dragState.dx, ev.lngLat.lat - dragState.dy]; map.getSource("manhattan").setData(manhattanGeo()); };
    map.on("mousemove", move);
    map.once("mouseup", () => { map.off("mousemove", move); setTimeout(() => { dragState = null; }, 0); map.getCanvas().style.cursor = ""; });
  });
}

// ------------------------------------------------------------------ profile card
function storyHtml(s) {
  if (!s || !s.extract) return "";
  return `<div class="story"><p>${h(s.extract)}</p><a href="${h(s.url)}" target="_blank" rel="noopener">Wikipedia · CC BY-SA</a></div>`;
}
function openProfile(kind, id, { fly = false } = {}) {
  const el = $("#profile"), F = D.meta.fields;
  let html = "", center = null, hl = null, extra = "";
  const row = (k, p, label) => {
    if (p[k] === undefined || p[k] === null) return "";
    const f = F[k] || {};
    return `<dt title="${h(f.note || "")}">${h(label || f.label || k)}</dt><dd>${h(val2(p, k))}<span class="src">${h(SOURCE_SHORT[f.src] || "")}</span></dd>`;
  };
  const section = (title, keys, p) => { const b = keys.map((k) => row(k, p)).join(""); return b ? `<h3>${h(title)}</h3><dl>${b}</dl>` : ""; };
  const commute = (p) => `<h3>Commute · weekday, arrive 8–10 am</h3><table class="t"><tr><th>To</th><th class="num">Typical</th><th class="num">Fastest</th></tr>${
    Object.keys(TARGETS).map((t) => `<tr><td>${TARGETS[t].label}<div class="src">${TARGETS[t].station}</div></td><td class="num">${fmt(p[`min_${t}`], "min")}</td><td class="num">${fmt(p[`best_${t}`], "min")}</td></tr>`).join("")}</table>`;
  const badge = (name) => name ? `<span class="badge-type">${h(name)}</span>` : "";
  if (kind === "tract") {
    const p = D.tractsById[id]; if (!p) return;
    center = [p.lon, p.lat]; hl = ["tract", [id]];
    html = `<h2>${h(p.neighborhood || p.city)}</h2><div class="kicker">${h(p.name)} · ${h(p.city)}, ${h(p.county)} County</div>${badge(p.type_name)}
      ${section("Live", ["rent_median", "rent_studio", "rent_1br", "pct_renter"], p)}
      <p class="note">ACS rent covers all renters, including long rent-controlled leases, so it runs below asking rent. The Rooms lens has HUD studio and 1BR rents.</p>
      ${p.min_stanford != null ? commute(p) : `<p class="note">No BART, Caltrain, Muni or VTA stop within a 20-minute walk.</p>`}
      <dl>${row("walk_caltrain_min", p, `Walk to ${p.nearest_caltrain} Caltrain`)}${row("walk_bart_min", p, `Walk to ${p.nearest_bart} BART`)}${row("zoox_pickups", p)}</dl>
      ${section("Vibe", ["calm", "lively", "culture_1km", "n_cafes"], p)}
      ${section("Opportunity", ["jobs_tech", "tech_per_km2", "jobs_total"], p)}
      ${section("People", ["pop", "pop_density", "median_age", "pct_25_34", "pct_foreign_born", "diversity", "pct_bachelors_plus", "pct_grad_degree", "income_median"], p)}
      ${section("Getting around", ["pct_transit", "pct_bike", "pct_walk", "pct_wfh"], p)}
      ${section("Everyday", ["walk15"], p)}${p.walk15_missing ? `<p class="note">Not within 15 minutes: ${h(p.walk15_missing.split(",").join(", "))}.</p>` : ""}
      ${section("Homes", ["year_built_median", "pct_pre1940"], p)}
      ${groundSection(p)}
      ${section("Terrain", ["elev_mean_m", "slope_mean_pct", "pct_steep"], p)}
      ${section("Nature", ["pct_tree", "pct_grass", "pct_shrub", "pct_wetland", "pct_green"], p)}
      ${natureNearby(p.lon, p.lat)}
      ${nearbyHtml(p.lon, p.lat)}`;
  } else if (kind === "neighborhood") {
    const p = D.neighborhoodsByName[id]; if (!p) return;
    center = [p.lon, p.lat]; hl = ["nb", [id]];
    html = `<h2>${h(p.neighborhood)}</h2><div class="kicker">San Francisco · ${fmt(p.area_km2, "num")} km² · ${p.n_tracts} census tracts</div>${badge(p.type_name)}
      ${storyHtml(D.stories?.areas?.[id])}
      ${section("Live", ["rent_median_wavg"], p)}${commute(p)}
      ${section("Vibe", ["calm", "lively", "trees_per_km2"], p)}
      <dl>${["books", "cafe", "museum", "gallery", "library", "park"].map((c) => p[`n_${c}`] ? `<dt>${CAT_LABEL[c]}s</dt><dd>${p[`n_${c}`]}<span class="src">OpenStreetMap</span></dd>` : "").join("")}</dl>
      ${section("Care · 12 months to Nov 2026", ["incidents_per_km2", "property_per_km2", "violent_per_km2", "car_breakins", "drug_per_km2", "night_share"], p)}
      <p class="note">Per km², not per resident. Mixed neighborhoods, not no-go zones.</p>
      ${section("People", ["pop", "pop_density", "median_age_wavg", "pct_25_34", "pct_foreign_born", "diversity", "pct_bachelors_plus"], p)}
      ${groundSection(p)}
      ${section("Everyday and homes", ["walk15", "pct_pre1940"], p)}
      ${section("Terrain", ["elev_mean_m", "elev_max_m", "slope_mean_pct", "pct_steep"], p)}
      ${section("Nature", ["pct_tree", "pct_grass", "pct_shrub", "pct_wetland", "pct_green"], p)}
      ${natureNearby(p.lon, p.lat)}`;
  } else if (kind === "station") {
    const p = D.stationsById[id]; if (!p) return;
    center = [p.lon, p.lat];
    html = `<h2>${h(p.name)}</h2><div class="kicker">${p.system === "bart" ? "BART" : "Caltrain"} station</div>
      ${p.tph_am != null ? `<div class="stat-row"><div class="stat"><span class="k">Trains per hour, 8–10 am</span><b>${fmt(p.tph_am, "num")}</b><span class="s">both directions, all lines</span></div>
        <div class="stat"><span class="k">Last train</span><b>${h(p.last_dep)}</b><span class="s">first ${h(p.first_dep)} · weekday timetable</span></div></div>
        <p class="note">Scheduled departures on Wednesday 2026-12-09 (${p.system === "bart" ? "BART" : "Caltrain"} GTFS). Times after midnight belong to the same service day.</p>` : ""}
      ${commute(p)}${nearbyHtml(p.lon, p.lat)}`;
  } else if (kind === "zip") {
    const f = D.geo.rooms?.features.find((x) => x.properties.zip === id); if (!f) return;
    const p = f.properties; center = [p.lon, p.lat];
    html = `<h2>ZIP ${h(p.zip)}</h2><div class="kicker">${h(p.city || "")}${p.hud_area ? " · " + h(p.hud_area) : ""}</div>
      <dl><dt>Studio</dt><dd>${fmt(p.hud_0br, "usd")}<span class="src">HUD FY2027</span></dd><dt>1 bedroom</dt><dd>${fmt(p.hud_1br, "usd")}<span class="src">HUD FY2027</span></dd><dt>2 bedrooms</dt><dd>${fmt(p.hud_2br, "usd")}<span class="src">HUD FY2027</span></dd></dl>
      <p class="note">Fair market rent = 40th-percentile gross rent (rent + utilities) paid by recent movers, set by HUD for vouchers.</p>`;
  } else if (kind === "corridor") {
    const f = D.geo.corridors.features.find((x) => x.properties.id === id); if (!f) return;
    const p = f.properties; center = [p.lon, p.lat];
    html = `<h2>${h(p.name)}</h2><div class="kicker">Culture corridor · ${fmt(p.area_km2, "num")} km²</div>
      <dl><dt>Places in cluster</dt><dd>${p.n}</dd><dt>Culture places</dt><dd>${p.n_culture}</dd><dt>Bookshops</dt><dd>${p.n_books}</dd><dt>Cafés</dt><dd>${p.n_cafes}</dd></dl>
      <p class="note">Includes ${h((p.examples || []).join(", "))}.</p>`;
  } else if (kind === "getaway") {
    const g = D.getawaysById[id]; if (!g) return;
    center = [g.lon, g.lat];
    const fromHome = S.home ? Math.round(haversine(S.home[0], S.home[1], g.lon, g.lat) / 1000) : null;
    const [typ, oid] = g.osm.split("/");
    html = `<h2>${h(g.name)}</h2><div class="kicker">${h(g.kind)} · ${g.km} km from SF City Hall${fromHome != null ? ` · ${fromHome} km from home` : ""} (straight line)</div>
      ${g.desc ? `<p class="blurb">${h(g.desc[0].toUpperCase() + g.desc.slice(1))}.</p>` : ""}
      <dl><dt>People reading about it</dt><dd>${g.views.toLocaleString("en-US")}<span class="src">Wikipedia, 60 days</span></dd>
      <dt>Wikipedia languages</dt><dd>${g.fame}<span class="src">Wikidata</span></dd>
      ${g.near_station ? `<dt>Rail nearby</dt><dd>${h(g.near_station)}, ${g.near_station_km} km</dd>` : ""}
      <dt>Trip</dt><dd>${g.trip === "day" ? "Day trip (within 100 km)" : "Weekend (100–350 km)"}</dd></dl>
      ${markControls(g.id, S.journal.marks[g.id])}`;
    extra = `${g.voyage ? `<a href="https://en.wikivoyage.org/wiki/${encodeURIComponent(g.voyage.replace(/ /g, "_"))}" target="_blank" rel="noopener">Travel guide</a>` : ""}${g.wiki ? `<a href="https://en.wikipedia.org/wiki/${encodeURIComponent(g.wiki.replace(/ /g, "_"))}" target="_blank" rel="noopener">Wikipedia</a>` : ""}<a href="https://www.openstreetmap.org/${typ}/${oid}" target="_blank" rel="noopener">OpenStreetMap</a>`;
  } else if (kind === "company") {
    const p = D.aiById[id]; if (!p) return;
    const pl = p.place_id ? D.placesById[p.place_id] : null;
    if (pl) center = [pl.lon, pl.lat];
    const link = (u, t) => u ? `<a href="${h(u)}" target="_blank" rel="noopener">${h(t)}</a>` : "";
    html = `<h2>${h(p.name)}</h2><div class="kicker">${h(AI_CATEGORY[p.category] || p.category || "")} · ${h(p.city || "")}</div>
      <div class="kicker">${h(STAGES[p.stage] || "")} · ${h(SEGMENTS[p.ai_segment] || p.ai_segment || "")}</div>
      ${fundingHtml(p) || `<p class="note">No total funding figure was found in a citable source${p.stage === "public" ? " (a public company)" : ""}.</p>`}
      <h3>Office</h3><dl><dt>Location</dt><dd style="font-weight:400">${p.address ? h(p.address) : `${h(p.city || "")} (city only)`}<span class="src">${link(p.office_src, "source")}</span></dd></dl>
      ${pl ? "" : `<p class="note">No street address was sourced, so this company has no point on the map.</p>`}
      <dl><dt>Found in</dt><dd style="font-weight:400">${h(p.list_source || "")}</dd>
      <dt>Figures checked</dt><dd style="font-weight:400">${p.figures_verified ? "Office city and total both read from the linked pages" : "Not fully: the office city or the total rests on a weak or missing source"}</dd></dl>
      ${p.research_note ? `<details><summary>Research note</summary><p class="note">${h(p.research_note)}</p></details>` : ""}`;
    extra = pl ? `<button data-open="place|${h(pl.id)}">Show on map</button>` : "";
  } else {
    const p = D.placesById[id]; if (!p) return;
    center = [p.lon, p.lat];
    const [typ, oid] = (p.id.startsWith("osm:") ? p.id.slice(4) : (p.source_id || "").replace("osm:", "")).split("/");
    const osmUrl = oid ? `https://www.openstreetmap.org/${typ}/${oid}` : null;
    const st = nearestStation(p.lon, p.lat);
    html = `<h2>${h(p.curated_name || p.name)}</h2><div class="kicker">${h(CAT_LABEL[p.curated_layer || p.cat] || p.cat)}${p.addr ? " · " + h(p.addr) : ""}${p.wdesc ? " · " + h(p.wdesc) : ""}</div>
      ${p.note ? `<div class="owner-note">${h(p.note)}<div class="src">${p.curated_by === "owner" ? "Owner's note" : p.curated ? "way2bay sourced list" : ""}</div></div>` : ""}
      ${storyHtml(D.stories?.places?.[p.id])}
      ${p.stage || p.ai_segment ? `<div class="kicker">${h(STAGES[p.stage] || "")}${p.stage && p.ai_segment ? " · " : ""}${h(SEGMENTS[p.ai_segment] || "")}</div>` : ""}
      ${fundingHtml(p)}
      ${aiCompanyFor(p) ? `<p class="note"><button class="linkish" data-open="company|${h(aiCompanyFor(p).id)}">Sources and research notes for ${h(aiCompanyFor(p).name)}</button></p>` : ""}
      <dl>${p.fame ? `<dt>Wikipedia languages</dt><dd>${p.fame}<span class="src">Wikidata</span></dd>` : ""}${p.hours ? `<dt>Hours (OSM)</dt><dd>${h(p.hours)}</dd>` : ""}
      ${st ? `<dt>Nearest rail</dt><dd>${h(st.s.name)} · ${fmt(walkMinutes(st.d), "min")} walk</dd><dt>From there to Stanford</dt><dd>${fmt(st.s.min_stanford, "min")}</dd><dt>To Berkeley</dt><dd>${fmt(st.s.min_berkeley, "min")}</dd>` : ""}</dl>
      ${markControls(p.id, S.journal.marks[p.id])}
      ${nearbyHtml(p.lon, p.lat, p.id)}`;
    extra = `${p.web ? `<a href="${h(p.web)}" target="_blank" rel="noopener">Website</a>` : ""}${osmUrl ? `<a href="${osmUrl}" target="_blank" rel="noopener">OpenStreetMap</a>` : ""}`;
  }
  const pinnable = kind === "tract" || kind === "neighborhood";
  const homeBtns = center && kind !== "getaway" && kind !== "company" ? `<button data-home="${center.join(",")}">Set as home</button>${S.home ? `<button data-home2="${center.join(",")}">Compare with home</button>` : ""}` : "";
  el.innerHTML = `<button class="x close" aria-label="Close">×</button>${html}<div class="actions">${homeBtns}${pinnable ? `<button data-pin="1">${S.pins.some((x) => x.id === id) ? "Pinned" : "Pin to compare"}</button>` : ""}${center ? "<button data-zoom>Zoom here</button>" : ""}${extra}</div>`;
  const nm = el.querySelector("h2")?.textContent || id;
  S.selectedName = nm; document.title = `${nm} · way2bay`;
  el.hidden = false;
  S.selected = { kind, id };
  setHighlight(hl);
  if (fly && center) map.flyTo({ center, zoom: kind === "getaway" ? 10 : Math.max(map.getZoom(), kind === "place" ? 15 : 13) });
  el.onclick = (ev) => {
    const b = ev.target.closest("button"); if (!b) return;
    if (b.classList.contains("close")) { el.hidden = true; S.selected = null; S.selectedName = null; document.title = `${lens().title} · way2bay`; setHighlight(null); writeHash(); updateViewText(); return; }
    if (b.dataset.zoom !== undefined && center) map.flyTo({ center, zoom: kind === "place" ? 16 : kind === "getaway" ? 11 : 13.5 });
    if (b.dataset.pin) { togglePin(kind, id); b.textContent = S.pins.some((x) => x.id === id) ? "Pinned" : "Pin to compare"; }
    const o = b.dataset.open; if (o) { const [k, ...i] = o.split("|"); openProfile(k, i.join("|"), { fly: true }); }
    if (commonClick(b)) openProfile(kind, id);
  };
  writeHash(); updateViewText();
}
const AI_CATEGORY = { frontier_lab: "Frontier AI lab", neo_lab: "New AI research lab", ai_infra: "AI infrastructure", ai_app: "AI-native company" };
function usdShort(v) { return v === 0 ? "$0" : v >= 1e9 ? `$${(v / 1e9).toFixed(v >= 1e10 ? 0 : 1)}B` : `$${Math.round(v / 1e6)}M`; }
function fundingHtml(p) {
  if (p.funding_usd == null && !p.last_round && !p.investors) return "";
  const src = (u, d) => `<span class="src">${u ? `<a href="${h(u)}" target="_blank" rel="noopener">source</a>` : ""}${d ? " · " + h(d) : ""}</span>`;
  // a total dated before the last round, or smaller than it, is out of date: say so rather than hide either number
  const later = (a, b) => { const n = Math.min(a.length, b.length); return a.slice(0, n) > b.slice(0, n); };  // dates may be year/month/day
  const stale = p.funding_usd && ((p.last_round_usd && p.last_round_usd > p.funding_usd) || (p.last_round_date && p.funding_as_of && later(p.last_round_date, p.funding_as_of)));
  return `<h3>Funding</h3><dl>${p.funding_usd != null ? `<dt>Total disclosed</dt><dd>${fmt(p.funding_usd, "usd")}${src(p.funding_src, p.funding_as_of || (p.funding_undated ? "undated source" : ""))}</dd>` : ""}
    ${p.last_round ? `<dt>Last round</dt><dd>${h(p.last_round)}${p.last_round_usd ? " · " + fmt(p.last_round_usd, "usd") : ""}${src(p.last_round_src, p.last_round_date)}</dd>` : ""}
    ${p.investors ? `<dt>Notable investors</dt><dd style="font-weight:400">${h(p.investors.split(/\s*;\s*/).join(", "))}</dd>` : ""}</dl>
    ${stale ? `<p class="note">The last round is newer than the total, so the total is out of date. No source states a newer total.</p>` : ""}`;
}
function aiCompanyFor(place) { return (D.ai?.companies || []).find((c) => c.place_id === place.id) || null; }
function groundSection(p) {
  if (p.pct_liq_high == null && p.pct_fill == null && p.pct_tsunami == null) return "";
  const F = D.meta.fields, r = (k, label) => p[k] == null ? "" : `<dt title="${h(F[k]?.note || "")}">${h(label)}</dt><dd>${h(val2(p, k))}<span class="src">${h(SOURCE_SHORT[F[k]?.src] || F[k]?.src || "")}</span></dd>`;
  return `<h3>Ground</h3><dl>${r("pct_liq_high", "High liquefaction susceptibility")}${r("pct_fill", "On artificial fill")}${r("pct_tsunami", "In a tsunami hazard zone")}${r("fault_km", "Nearest mapped active fault (km)")}</dl>
    <p class="note">Share of land area. Susceptibility is not a prediction: building type and retrofits matter more than the ground. <a href="https://maps.conservation.ca.gov/cgs/EQZApp/app/" target="_blank" rel="noopener">Official California hazard maps</a>.</p>`;
}
function natureNearby(lon, lat) {
  if (!D.lines) return `<p class="note">Open the Nature lens to list nearby creeks and trails.</p>`;
  const c = nearLines(D.lines.creeks.features, lon, lat, 1500).slice(0, 6), t = nearLines(D.lines.trails.features, lon, lat, 1500).slice(0, 6);
  if (!c.length && !t.length) return "";
  const li = (x) => `<li><span class="n">·</span><span>${h(x.name)}</span><span class="v">${fmt(walkMinutes(x.dist_m), "min")}</span></li>`;
  return `<h3>Creeks and trails within 1.5 km</h3><ul class="list">${c.map(li).join("")}${t.map(li).join("")}</ul>`;
}
function nearestStation(lon, lat) {
  let best = null;
  for (const s of D.stations) { const d = haversine(lon, lat, s.lon, s.lat); if (!best || d < best.d) best = { s, d }; }
  return best;
}
function nearbyHtml(lon, lat, skipId) {
  const keep = ["books", "library", "museum", "gallery", "stage", "cafe", "hackerspace", "viewpoint", "park", "grocery", "artwork", "public_bookcase", "landmark", "historic"];
  const near = D.places.filter((p) => p.id !== skipId && keep.includes(p.cat)).map((p) => ({ p, d: haversine(lon, lat, p.lon, p.lat) })).filter((x) => x.d <= walkMetres(10))
    .sort((a, b) => (b.p.curated ? 1 : 0) - (a.p.curated ? 1 : 0) || (b.p.fame || 0) - (a.p.fame || 0) || a.d - b.d).slice(0, 10);
  if (!near.length) return "";
  return `<h3>Within a 10-minute walk</h3><ul class="list">${near.map(({ p, d }) =>
    `<li><span class="n">·</span><button class="linkish" data-open="place|${h(p.id)}">${h(p.curated_name || p.name)}</button><span class="v">${fmt(walkMinutes(d), "min")}</span><span class="sub">${h(CAT_LABEL[p.cat] || p.cat)}${p.curated_by === "owner" ? " · owner's pick" : ""}</span></li>`).join("")}</ul>`;
}
function setHighlight(hl) {
  map.setFilter("tracts-hl", ["in", ["get", "id"], ["literal", hl && hl[0] === "tract" ? hl[1] : []]]);
  map.setFilter("nb-hl", ["in", ["get", "neighborhood"], ["literal", hl && hl[0] === "nb" ? hl[1] : []]]);
}

// ------------------------------------------------------------------ ask box
function runAsk(text) {
  const q = parse(text, D.gaz);
  const cat = [].concat(q.category || [])[0];
  if ((cat === "creek" || cat === "trail") && !D.lines) { ensureNature().then(() => renderResult(text, q, execute(q, D))); return; }
  renderResult(text, q, execute(q, D));
}
function parsedChips(q) {
  const bits = [`intent: ${q.intent}`];
  for (const k of ["level", "region", "topic", "layer"]) if (q[k]) bits.push(`${k}: ${q[k]}`);
  if (q.sort) bits.push(`sort: ${q.sort[0]} ${q.sort[1]}`);
  for (const f of q.filters || []) bits.push(`${f[0]} ${f[1]} ${f[2]}`);
  if (q.category) bits.push(`category: ${[].concat(q.category).join(", ")}`);
  if (q.near) bits.push(`near: ${q.near}`);
  if (q.walk_min != null) bits.push(`walk ≤ ${q.walk_min} min`);
  if (q.from) bits.push(`from: ${q.from}`);
  if (q.to) bits.push(`to: ${q.to}`);
  if (q.places?.length) bits.push(`places: ${q.places.join(", ")}`);
  if (q.weights) bits.push(`weights: ${Object.keys(q.weights).join(", ")}`);
  return bits.map((b) => `<span>${h(b)}</span>`).join("");
}
function renderResult(text, q, r) {
  const el = $("#results"), F = D.meta.fields;
  let body = "", title = "";
  map.getSource("results").setData(fc([])); map.getSource("radius").setData(fc([]));
  setHighlight(null);
  if (r.kind === "areas") {
    const n = r.rows.length, lvl = { tract: "tracts", neighborhood: "SF neighborhoods", station: "stations" }[r.level];
    title = `${n.toLocaleString()} ${lvl}`;
    if (r.sortField === "jobs_tech") setLens("ecosystem");
    else if (r.level === "tract" && lens().set !== "tract") setLens("live");
    if (r.level === "neighborhood" && r.sortField && NB_METRICS.includes(r.sortField)) { setLens("care"); S.metric = r.sortField; renderExplore(); applyAll(); }
    const valKey = r.sortField || r.filters.find((f) => f[0] !== "system")?.[0];
    body = `<ol class="list">${r.rows.slice(0, 30).map((p, i) => {
      const id = r.level === "neighborhood" ? p.neighborhood : p.id;
      const name = r.level === "tract" ? `${p.neighborhood || p.city}` : p.name;
      const sub = r.level === "tract" ? `${p.name}${r.filters.length ? " · " : ""}${r.filters.map((f) => `${F[f[0]]?.label || f[0]} ${val2(p, f[0])}`).join(" · ")}`
        : r.filters.map((f) => f[0] === "system" ? "" : `${F[f[0]]?.label || f[0]} ${val2(p, f[0])}`).filter(Boolean).join(" · ");
      return `<li data-open="${r.level}|${h(id)}"><span class="n">${i + 1}</span><span>${h(name)}</span><span class="v">${valKey ? h(val2(p, valKey)) : ""}</span>${sub ? `<span class="sub">${h(sub)}</span>` : ""}</li>`;
    }).join("")}</ol>${n > 30 ? `<p class="note">Showing 30 of ${n}. All matches are outlined on the map.</p>` : ""}${n === 0 ? missesHtml(r) : ""}`;
    if (r.level === "tract") { if (n) setHighlight(["tract", r.rows.slice(0, 500).map((p) => p.id)]); S.layers.areas = true; applyAll(); }
    if (r.level === "neighborhood") setHighlight(["nb", r.rows.map((p) => p.neighborhood)]);
    if (r.level === "station") map.getSource("results").setData(fc(r.rows.map((p, i) => ({ type: "Feature", properties: { n: i + 1 }, geometry: { type: "Point", coordinates: [p.lon, p.lat] } }))));
    fitRows(r.rows.slice(0, 200));
  } else if (r.kind === "places" || r.kind === "count") {
    const rows = r.rows;
    const catLabel = [].concat(r.category).map((c) => c === "famous" ? "famous places" : (CAT_LABEL[c] || c).toLowerCase() + "s").join(" & ");
    title = r.kind === "count" ? `${rows.length.toLocaleString()} ${catLabel}${r.region === "sf" ? " in San Francisco" : r.region ? " in " + r.region : ""}` : `${rows.length} ${catLabel}`;
    body = (r.kind === "count" ? `<div class="big">${rows.length.toLocaleString()}</div><p class="note">OpenStreetMap features${r.region && r.region !== "sf" ? " inside the " + h(r.region) + " neighborhood" : " inside the SF boundary"}. OSM coverage is good but not complete.</p>` : "")
      + `<ol class="list">${rows.slice(0, 40).map((p, i) => `<li data-open="place|${h(p.id)}"><span class="n">${i + 1}</span><span>${h(p.curated_name || p.name)}</span><span class="v">${p.dist_m != null ? fmt(walkMinutes(p.dist_m), "min") + " walk" : p.fame ? p.fame + " langs" : ""}</span><span class="sub">${h(CAT_LABEL[p.curated_layer || p.cat] || p.cat)}${p.addr ? " · " + h(p.addr) : ""}${p.curated_by === "owner" ? " · owner's pick" : ""}</span></li>`).join("")}</ol>`
      + (rows.length === 0 ? `<p class="empty">No matches.</p>` : "");
    map.getSource("results").setData(fc(rows.slice(0, 99).map((p, i) => ({ type: "Feature", properties: { n: i + 1 }, geometry: { type: "Point", coordinates: [p.lon, p.lat] } }))));
    if (r.near && r.walkMin != null) map.getSource("radius").setData(fc([circle(r.near.lon, r.near.lat, walkMetres(r.walkMin))]));
    if (r.within && r.near?.neighborhood) setHighlight(["nb", [r.near.neighborhood]]);
    if ([].concat(r.category).includes("famous")) { S.layers.famous = true; applyAll(); }
    else { for (const c of [].concat(r.category).flatMap((c) => c === "builders" ? ["hackerspace", "builders"] : c === "grocery" ? ["grocery", "grocer_notable"] : [c])) S.cats.add(c); S.layers.places = true; applyAll(); renderExplore(); }
    fitRows(rows.length ? rows.slice(0, 200) : r.near ? [r.near] : []);
  } else if (r.kind === "lines") {
    title = `${r.rows.length} named ${r.category === "creek" ? "creeks" : "trails"} within ${Math.round(r.walkMin)} min walk`;
    body = `<ol class="list">${r.rows.slice(0, 30).map((x, i) => `<li data-fly="${x.lon},${x.lat},15"><span class="n">${i + 1}</span><span>${h(x.name)}</span><span class="v">${fmt(walkMinutes(x.dist_m), "min")}</span><span class="sub">${x.seasonal ? "seasonal · " : ""}${x.culvert ? "culverted here · " : ""}${h(x.surface || x.kind || "")}</span></li>`).join("")}</ol>${r.rows.length ? "" : `<p class="empty">None within that walk.</p>`}`;
    setLens("nature");
    if (r.near) map.getSource("radius").setData(fc([circle(r.near.lon, r.near.lat, walkMetres(r.walkMin))]));
    fitRows(r.near ? [r.near, ...r.rows.slice(0, 30)] : r.rows);
  } else if (r.kind === "trip") {
    if (!r.from) { title = "Trip"; body = `<p class="empty">I couldn't tell where you're starting. Try a station or SF neighborhood name, e.g. “from Glen Park to Stanford”.</p>`; }
    else {
      S.target = r.to; setLens("move");
      title = `${r.from.name || r.from.neighborhood} → ${r.toLabel}`;
      body = `<div class="big">${fmt(r.typical, "min")} <span class="muted" style="font-size:14px;font-weight:400">typical</span></div>
        <p>Fastest scheduled trip: <b>${fmt(r.best, "min")}</b>. Typical includes waiting, for a weekday arrival between 8 and 10 am at ${h(TARGETS[r.to].station)}.</p>
        <p class="note">BART, Caltrain, Muni and VTA timetables (GTFS) for Wednesday 9 Dec 2026, walking transfers up to 400 m.</p>`;
      map.getSource("results").setData(fc([{ type: "Feature", properties: { n: "A" }, geometry: { type: "Point", coordinates: [r.from.lon, r.from.lat] } }]));
      map.flyTo({ center: [r.from.lon, r.from.lat], zoom: 11 });
    }
  } else if (r.kind === "lookup") ({ title, body } = lookupHtml(r));
  else if (r.kind === "layer") {
    if (r.layer === "manhattan") { setLens("scale"); title = "Manhattan at true scale"; body = `<p>Drawn with an azimuthal equidistant projection centred on each island, so size and shape are true. Drag it anywhere.</p>`; map.flyTo({ center: [-122.44, 37.76], zoom: 10.6 }); }
    else if (r.layer === "corridors") { setLens("culture"); title = "Culture corridors"; body = `<p>${D.geo.corridors?.features.length || 0} clusters of bookshops, galleries, stages and cafés; listed under Explore.</p>`; }
    else { setLens("outdoors"); S.base = "topo"; applyAll(); title = "Terrain"; body = `<p>Topo basemap with contour lines in feet. Satellite is one click away on the map; 3D terrain is under Layers.</p>`; }
  } else if (r.kind === "plan") { title = "Planner"; body = `<p>Opened the Plan tab with your weights.</p>`; renderWeights(q.weights); showTab("plan"); runPlan(); }
  else if (r.kind === "tools") { title = "way2bay as a tool"; body = `<p>${r.value?.tools?.length || 0} tools with JSON Schemas in <a href="data/tools.json">data/tools.json</a>; the data contract is in <a href="llms.txt">llms.txt</a>.</p>`; }
  else {
    title = r.rows.length ? `Search: ${text}` : "No match";
    body = `<ol class="list">${r.rows.map((e, i) => `<li data-search="${i}"><span class="n">${i + 1}</span><span>${h(e.name)}</span><span class="v muted">${h(e.kind === "place" || e.kind === "curated" ? CAT_LABEL[e.cat] || e.cat : e.kind)}</span></li>`).join("")}</ol>`
      + (r.rows.length ? "" : `<p class="empty">Nothing found. Try a place, station, neighborhood or city name, or a question.</p>`);
    if (r.rows[0]) goSearch(r.rows[0]);
    el._search = r.rows;
  }
  el.innerHTML = `<header><div><h3>${h(title)}</h3></div><button class="x" aria-label="Clear">×</button></header><div class="parsed" title="How way2bay read your question">${parsedChips(q)}</div>${body}`;
  el.hidden = false;
  if (r.kind !== "plan" && !(r.kind === "lookup" && r.topic === "facts")) showTab("explore");
}
function missesHtml(r) {
  if (!r.filters.length) return `<p class="empty">Nothing matches.</p>`;
  const rows = r.level === "neighborhood" ? D.neighborhoods : r.level === "station" ? D.stations : D.tracts;
  const near = nearMisses(rows, r.filters, r.level), F = D.meta.fields;
  if (r.level === "tract") setTimeout(() => setHighlight(["tract", near.map((m) => m.row.id)]), 0);
  return `<p class="empty">Nothing meets all ${r.filters.length} filters. Closest:</p><ol class="list">${near.map((m, i) => {
    const p = m.row, id = r.level === "neighborhood" ? p.neighborhood : p.id;
    const name = r.level === "tract" ? (p.neighborhood || p.city) + " · " + p.name : p.name;
    const vals = r.filters.filter((f) => f[0] !== "system").map((f) => `${m.fails.includes(f[0]) ? "✗" : "✓"} ${F[f[0]]?.label || f[0]} ${val2(p, f[0])}`).join(" · ");
    return `<li data-open="${r.level}|${h(id)}"><span class="n">${i + 1}</span><span>${h(name)}</span><span class="v"></span><span class="sub">${h(vals)}</span></li>`;
  }).join("")}</ol>`;
}
function lookupHtml(r) {
  const v = r.value;
  if (r.topic === "scale") {
    const sq = (km) => fmt(km / 2.589988, "num");
    return { title: "San Francisco vs Manhattan", body: `<table class="t"><tr><th></th><th class="num">Land, sq mi</th><th class="num">km²</th></tr>
      <tr><td>San Francisco<div class="src">DataSF neighborhoods · Census land</div></td><td class="num">${sq(v.sf_land_km2_neighborhoods)} · ${sq(v.sf_aland_km2)}</td><td class="num">${fmt(v.sf_aland_km2, "num")}</td></tr>
      <tr><td>Manhattan<div class="src">NYC boroughs · Census land</div></td><td class="num">${sq(v.manhattan_km2_source)} · ${sq(v.manhattan_aland_km2)}</td><td class="num">${fmt(v.manhattan_aland_km2, "num")}</td></tr></table>
      <p>Manhattan has about half SF's land but twice its people, and it's long and thin (about 13 by 2.3 miles), so it feels bigger. <button class="chip" data-act="manhattan">Show it over SF</button></p>` };
  }
  if (r.topic === "highest_point") return { title: "Highest point in San Francisco", body: `<div class="big">${h(v.name || "Unnamed")} · ${fmt(v.elev_m, "m")}</div>
      <p class="note">Highest 7.5 m elevation pixel inside SF (USGS 3DEP), named by the nearest OSM summit (${v.name_dist_m} m away). Published summit height: 928 ft.</p><button class="chip" data-fly="${v.lon},${v.lat},15">Fly there</button>` };
  if (r.topic === "studio_snapshot") return { title: "Studio asking rents (hand-read)", body: snapshotTable(v.rows) + `<p class="note">${h(v.source)}, ${h(v.as_of)}. ${h(v.caveat)}</p>` };
  if (r.topic === "rooms") { setLens("rooms"); if (r.bedrooms === 1) { S.metric = "hud_1br"; renderExplore(); applyAll(); } return { title: "Studio and 1-bedroom rents", body: roomsTable(v) }; }
  if (r.topic === "foreign_born") return { title: "Foreign-born residents", body: `<table class="t"><tr><th>Place</th><th class="num">Share</th><th class="num">People</th></tr>${v.map((x) =>
      `<tr><td>${h(x.place)}</td><td class="num">${fmt(x.share, "pct")}</td><td class="num">${fmt(x.foreign_born, "int")}</td></tr>`).join("")}</table><p class="note">ACS 2020–2024, summed over census tracts.</p>` };
  if (r.topic === "tech_jobs") return { title: "Tech jobs (where people work)", body: `<table class="t"><tr><th>Place</th><th class="num">Tech jobs</th><th class="num">All jobs</th></tr>${v.map((x) =>
      `<tr><td>${h(x.place)}</td><td class="num">${fmt(x.tech_jobs, "int")}</td><td class="num">${fmt(x.all_jobs, "int")}</td></tr>`).join("")}</table><p class="note">LODES 2023: NAICS 51 information + 54 professional, scientific and technical services.</p>` };
  if (r.topic === "facts") { showTab("stories"); return { title: "Things to know", body: `<p>${(v || []).length} facts, each with its source, are in the Stories tab.</p>` }; }
  if (r.topic === "mobility") { setLens("move"); return { title: "Robotaxis and new mobility", body: `<p>Operator notes with sources are under Explore → Move.</p>` }; }
  return { title: "Lookup", body: `<p class="empty">No answer for that yet.</p>` };
}
function snapshotTable(rows) {
  const money = (x) => x == null ? "—" : typeof x === "number" ? fmt(x, "usd") : h(x);
  return `<table class="t"><tr><th>Place</th><th class="num">Studio</th><th class="num">All beds</th></tr>${rows.map((r) =>
    `<tr><td>${h(r.place)}<div class="src">${h(r.note || "")}</div></td><td class="num">${money(r.studio)}</td><td class="num">${money(r.all_beds)}</td></tr>`).join("")}</table>`;
}
function goSearch(e) {
  if (e.kind === "station") openProfile("station", e.id, { fly: true });
  else if (e.kind === "neighborhood") openProfile("neighborhood", e.id, { fly: true });
  else if (e.kind === "city") map.flyTo({ center: [e.lon, e.lat], zoom: 12.5 });
  else openProfile("place", e.id, { fly: true });
}

// ------------------------------------------------------------------ home base, journal, My Bay
function setHome(pt, which = "home") {
  S[which] = pt ? [+(+pt[0]).toFixed(5), +(+pt[1]).toFixed(5)] : null;
  if (which === "home" && !pt) S.home2 = null;
  if (pt) ensureLiving();
  refreshHome(); writeHash();
}
function refreshHome() {
  const sum = (p) => {
    if (!p) return null;
    const s = homeSummary(D, D.living || null, D.waymo, p[0], p[1]);
    s.discovery = nextDiscovery(D.places, S.journal, p[0], p[1]);
    return s;
  };
  S.homeSum = sum(S.home); S.home2Sum = sum(S.home2);
  if (map && map.getSource("home")) { map.getSource("home").setData(homeGeo()); map.getSource("home-kit").setData(homeKitGeo()); }
  $("#homebar").innerHTML = homeBar(S.homeSum);
  renderMyBay(); if (S.lens === "waymo" || S.lens === "getaways" || S.lens === "everyday") $("#lens-extra").innerHTML = lensExtra();
  updateViewText();
}
function renderMyBay() {
  $("#mybay-out").innerHTML = homeCard(S.homeSum, { discovery: S.homeSum?.discovery }) + (S.home ? compareHomes(S.homeSum, S.home2Sum) : "") + journalHtml(S.journal);
}
function journalEntity(id) {
  const p = D.placesById[id]; if (p) return { name: p.curated_name || p.name, lon: p.lon, lat: p.lat, kind: "place" };
  const g = D.getawaysById[id]; if (g) return { name: g.name, lon: g.lon, lat: g.lat, kind: "getaway" };
  const m = S.journal.marks[id]; return m ? { name: m.name, lon: m.lon, lat: m.lat, kind: m.kind } : null;
}
function journalChanged() {
  saveJournal(S.journal);
  if (map && map.getSource("journal")) map.getSource("journal").setData(journalGeo());
  refreshHome();
}
function writeHashNow() { clearTimeout(hashTimer); writeHashRaw(); }
async function share() {
  writeHashNow();
  try { await navigator.clipboard.writeText(location.href); toast("Link to this view copied"); } catch { toast("Copy the address bar to share this view"); }
}
/** Buttons that work the same in cards, the panel and My Bay. Returns true when the open card should re-render. */
function commonClick(b) {
  if (b.dataset.home) { setHome(b.dataset.home.split(",").map(Number)); showTab("mybay"); toast("Home base set"); return false; }
  if (b.dataset.home2) { setHome(b.dataset.home2.split(",").map(Number), "home2"); showTab("mybay"); return false; }
  if (b.dataset.mark) {
    const [status, id] = b.dataset.mark.split("|"), cur = S.journal.marks[id], ent = journalEntity(id);
    if (!ent) return false;
    const note = document.querySelector(`[data-note="${CSS.escape(id)}"]`)?.value;
    markPlace(S.journal, id, { status: cur?.status === status ? null : status, note, ...ent });
    journalChanged(); return true;
  }
  if (b.dataset.saveNote) {
    const id = b.dataset.saveNote, ent = journalEntity(id), note = document.querySelector(`[data-note="${CSS.escape(id)}"]`)?.value || "";
    if (!ent) return false;
    markPlace(S.journal, id, { status: S.journal.marks[id]?.status || "want", note, ...ent });
    journalChanged(); toast("Saved in your journal (this browser only)"); return true;
  }
  const act = b.dataset.act;
  if (act === "share") { share(); return false; }
  if (act === "mybay") { showTab("mybay"); renderMyBay(); return false; }
  if (act === "clear-home") { setHome(null); return false; }
  if (act === "clear-home2") { setHome(null, "home2"); return false; }
  if (act === "home-center") { const c = map.getCenter(); setHome([c.lng, c.lat]); return false; }
  if (act === "export-journal") {
    const url = URL.createObjectURL(new Blob([exportJournal(S.journal)], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: "way2bay-journal.json" }); a.click(); URL.revokeObjectURL(url);
    return false;
  }
  if (b.dataset.lensGo) { showTab("explore"); setLens(b.dataset.lensGo); return false; }
  if (act === "tour") { startTour(); return false; }
  if (act === "about") { showIntro(); return false; }
  return false;
}

// ------------------------------------------------------------------ first visit: intro and tour
function showIntro() {
  const el = $("#intro"); if (!el) return;
  el.hidden = false; el.querySelector("[data-door]")?.focus();
  el.onclick = (e) => {
    const b = e.target.closest("[data-door]"); if (!b) return;
    localStorage.setItem("way2bay-intro-v1", "1"); el.hidden = true;
    const d = b.dataset.door;
    if (d === "tour") startTour();
    else if (d === "plan") { showTab("plan"); document.body.classList.add("panel-open"); }
    else if (d === "compare") { S.pins = PRESETS[0].items.map((x) => ({ ...x })); showTab("compare"); document.body.classList.add("panel-open"); writeHash(); }
    else if (d !== "close") { showTab("explore"); setLens(d); }
  };
  el.onkeydown = (e) => { if (e.key === "Escape") { localStorage.setItem("way2bay-intro-v1", "1"); el.hidden = true; } };
}
let tour = null;
function startTour() {
  tour = { stops: tourStops(D), i: 0 }; showStop();
}
function showStop() {
  const el = $("#tour"), s = tour?.stops[tour.i]; if (!el || !s) return;
  showTab(s.plan && innerWidth > 820 ? "plan" : "explore");
  applyState({ lens: s.lens, ...(s.target ? { t: s.target } : {}) });
  map.flyTo({ center: s.view.center, zoom: s.view.zoom, duration: 1400 });
  if (s.sel) setTimeout(() => { const [k, ...r] = s.sel.split("|"); openProfile(k, r.join("|")); }, 1500); else { $("#profile").hidden = true; S.selected = null; }
  el.hidden = false;
  el.innerHTML = `<div class="tour-k">Tour · ${tour.i + 1} of ${tour.stops.length}</div><h2>${h(s.title)}</h2><p>${h(s.text)}</p>
    <p class="src">${s.sources.map(([l, u]) => `<a href="${h(u)}" target="_blank" rel="noopener">${h(l)}</a>`).join(" · ")}</p>
    <div class="actions">${tour.i ? `<button data-tour="back">Back</button>` : ""}<button class="primary" data-tour="next">${tour.i + 1 < tour.stops.length ? "Next" : "Done"}</button><button data-tour="close">Close</button></div>`;
  el.onclick = (e) => {
    const b = e.target.closest("[data-tour]"); if (!b) return;
    if (b.dataset.tour === "next") { if (tour.i + 1 < tour.stops.length) { tour.i++; showStop(); } else endTour(); }
    else if (b.dataset.tour === "back") { tour.i--; showStop(); } else endTour();
  };
  el.querySelector("[data-tour=next]").focus({ preventScroll: true });
}
function endTour() { $("#tour").hidden = true; tour = null; }

// ------------------------------------------------------------------ the text twin and the agent API
let vtTimer = null;
function viewContext() {
  const L = lens(), F = D.meta.fields;
  const level = L.set === "tract" && (S.layers.areas || S.planActive) ? "tract" : L.set === "nb" ? "nb" : null;
  const b = map ? map.getBounds() : null;
  const ctx = { D, lensId: S.lens, lens: L, metric: level ? S.metric : null, metricLabel: F[S.metric]?.label || S.metric, level,
    bounds: b ? [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()] : null,
    cats: S.layers.places ? [...S.cats] : [], filters: { stage: S.aiStage, segment: S.aiSegment, getaway_kind: S.gk, trip: S.trip },
    selected: S.selected ? { ...S.selected, name: S.selectedName } : null, home: S.homeSum, home2: S.home2Sum, url: location.href };
  if (S.lens === "getaways" && D.getaways) {
    const rows = D.getaways.getaways.filter((g) => (!S.gk || g.kind === S.gk) && (!S.trip || g.trip === S.trip)).sort((a, b) => b.views - a.views);
    ctx.getaways = { n: rows.length, scope: S.trip ? `${S.trip} trips` : "day trips and weekends", top: rows.slice(0, 10).map((g) => ({ name: g.name, kind: g.kind,
      km: S.home ? Math.round(haversine(S.home[0], S.home[1], g.lon, g.lat) / 1000) : g.km, from_home: !!S.home, views: g.views, id: g.id })) };
  }
  if (S.tab === "compare" && S.pins.length) {
    const { cols, rows } = compareRows(D, cmpItems());
    ctx.compare = { places: cols.map((c) => c.name), rows: rows.map((r) => ({ metric: r.label, values: r.cells.map((c) => c.value), bay_percentile: r.cells.map((c) => c.pct == null ? null : Math.round(c.pct * 100)) })) };
  }
  if (S.tab === "plan") {
    const t = S.tradeTarget || "stanford", rent = S.tradeRent || "rent_median";
    const fr = frontier(tradeoffPoints(D.tracts, t, { rent, zipOf: (x) => D.zipOfTract?.[x.id] }));
    ctx.frontier = { target: t, rent, tracts: fr.map((p) => ({ name: p.name, city: p.city, id: p.id, minutes: Math.round(p.x), rent: p.y })) };
  }
  if (S.lens === "waymo" && D.waymo) ctx.waymo = { cities: D.waymo.cities, evidence_tracts: Object.keys(D.waymo.evidence).length, hubs: D.waymo.hubs.map((x) => x.name) };
  if (S.lens === "ecosystem" && D.ai) {
    const rows = D.ai.companies.filter((p) => (!S.aiStage || p.stage === S.aiStage) && (!S.aiSegment || p.ai_segment === S.aiSegment));
    ctx.ai = { n: rows.length, top: rows.slice(0, 10).map((c) => ({ name: c.name, id: c.id, stage: c.stage, funding: c.funding_usd != null ? usdShort(c.funding_usd) : null })) };
  }
  return ctx;
}
function describe() { return describeView(viewContext()); }

// WebMCP: where the browser offers a model context (Chrome's origin trial; the API name is still moving), the page
// registers its query tools and two view tools, so an in-browser agent can use the map without a server.
function registerWebMCP() {
  const mc = navigator.modelContext || document.modelContext;
  if (!mc || typeof mc.registerTool !== "function") return;
  const text = (v) => ({ content: [{ type: "text", text: (typeof v === "string" ? v : JSON.stringify(v)).slice(0, 20000) }] });
  const tools = (D.tools?.tools || []).map((t) => ({ name: `way2bay_${t.name}`, description: t.description, inputSchema: t.input_schema,
    execute: async (input) => text(execute({ intent: t.name, ...(input || {}) }, D)) }));
  tools.push({ name: "way2bay_describe_view", description: "The current map view as text: lens, selection, home base and what is visible.",
               inputSchema: { type: "object", properties: {} }, execute: async () => text(describe()) });
  tools.push({ name: "way2bay_show_view", description: "Change the map view (same keys as the URL hash: lens, sel, home, cmp, stage, trip, ...) and return it as text.",
               inputSchema: { type: "object", additionalProperties: true }, execute: async (input) => { applyState(input || {}); return text(describe()); } });
  for (const t of tools) { try { mc.registerTool(t); } catch (e) { console.warn("WebMCP", t.name, e); } }
}
function updateViewText() {
  clearTimeout(vtTimer);
  vtTimer = setTimeout(() => {
    const el = $("#view-text"); if (!el || !D) return;
    el.innerHTML = `<h2>This view as text</h2>` + toLines(describe()).map((l) => `<p>${h(l)}</p>`).join("");
    if (!S.selected) document.title = `${lens().title} · way2bay`;
  }, 120);
}
function fitRows(rows) {
  const pts = rows.filter((p) => p.lon != null);
  if (!pts.length) return;
  if (pts.length === 1) { map.flyTo({ center: [pts[0].lon, pts[0].lat], zoom: 14 }); return; }
  const b = new maplibregl.LngLatBounds();
  for (const p of pts) b.extend([p.lon, p.lat]);
  map.fitBounds(b, { padding: { top: 60, bottom: 60, left: 60, right: $("#profile").hidden ? 60 : 400 }, maxZoom: 15, duration: 800 });
}
function circle(lon, lat, m, n = 64) {
  const ring = [];
  for (let i = 0; i <= n; i++) { const a = (i / n) * 2 * Math.PI; ring.push(aeqdInverse(m * Math.sin(a), m * Math.cos(a), lon, lat)); }
  return { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [ring] } };
}
function wireAsk() {
  const input = $("#ask-input"), list = $("#suggest");
  let items = [], idx = -1;
  const close = () => { list.hidden = true; idx = -1; };
  const ctx = () => ({ entries: D.searchEntries, lenses: LENS_GROUPS.flatMap(([, g, ks]) => ks.map((k) => ({ id: k, label: LENSES[k].label, group: g }))),
                       getaways: D.getaways?.getaways || null, companies: D.ai?.companies || null, hasHome: !!S.home });
  const run = (r) => {
    close(); if (!r) return;
    if (r.type === "open") goSearch(r.entry);
    else if (r.type === "home" || r.type === "compare") { setHome([r.entry.lon, r.entry.lat], r.type === "home" ? "home" : "home2"); showTab("mybay"); if (r.type === "home") map.flyTo({ center: [r.entry.lon, r.entry.lat], zoom: Math.max(map.getZoom(), 13.5) }); }
    else if (r.type === "lens") { showTab("explore"); setLens(r.id); }
    else if (r.type === "getaway") { if (S.lens !== "getaways") setLens("getaways"); openProfile("getaway", r.id, { fly: true }); }
    else if (r.type === "company") { if (S.lens !== "ecosystem") setLens("ecosystem"); openProfile("company", r.id); }
    else if (r.type === "action") {
      if (r.id === "theme") $("#theme-btn").click(); else if (r.id === "text") $("#text-btn").click();
      else if (r.id === "tour") startTour(); else if (r.id === "about") showIntro();
      else commonClick({ dataset: { act: r.id } });
    } else runAsk(r.text);
    input.blur();
  };
  input.addEventListener("input", () => {
    const v = input.value.trim();
    items = v.length < 2 ? [] : paletteResults(ctx(), v);
    idx = items.length ? 0 : -1;
    list.innerHTML = items.map((r, i) => `<li role="option" data-i="${i}" aria-selected="${i === idx}"><span>${h(r.label)}</span><span class="k">${h(r.sub || "")}</span></li>`).join("");
    list.hidden = !items.length;
  });
  input.addEventListener("keydown", (e) => {
    if (list.hidden) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); idx = (idx + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
      $$("li", list).forEach((li, i) => li.setAttribute("aria-selected", i === idx));
    } else if (e.key === "Escape") close();
  });
  list.addEventListener("mousedown", (e) => { const li = e.target.closest("li"); if (li) { e.preventDefault(); run(items[+li.dataset.i]); } });
  input.addEventListener("blur", () => setTimeout(close, 150));
  $("#ask").addEventListener("submit", (e) => {
    e.preventDefault();
    const v = input.value.trim(); if (!v) return;
    const res = items.length ? items : paletteResults(ctx(), v);
    run(res[Math.max(0, idx)] || { type: "ask", text: v });
  });
  $$(".chip.ex").forEach((b) => b.addEventListener("click", () => { input.value = b.textContent; runAsk(b.textContent); }));
}

// ------------------------------------------------------------------ planner
const DEFAULT_WEIGHTS = { rent: 1, stanford: 1, berkeley: 1, calm: 1 };
function renderWeights(w = DEFAULT_WEIGHTS) {
  $("#weights").innerHTML = Object.entries(CRITERIA).map(([k, c]) => `<label for="w-${k}">${h(c.label)}</label><input id="w-${k}" type="range" min="0" max="3" step="1" value="${w[k] || 0}" data-w="${k}"><output>${w[k] || 0}</output>`).join("");
}
function readWeights() { return Object.fromEntries($$("[data-w]").map((i) => [i.dataset.w, +i.value]).filter(([, v]) => v > 0)); }
function runPlan() {
  const w = readWeights();
  if (!Object.keys(w).length) { $("#plan-out").innerHTML = `<p class="empty">Give at least one criterion a weight.</p>`; return; }
  const filters = [];
  if ($("#f-rent").value) filters.push(["rent_median", "<=", +$("#f-rent").value]);
  if ($("#f-stan").value) filters.push(["min_stanford", "<=", +$("#f-stan").value]);
  if ($("#f-berk").value) filters.push(["min_berkeley", "<=", +$("#f-berk").value]);
  const reg = $("#f-region").value;
  const res = plan(D.tracts, w, { filters, counties: reg ? reg.split("|") : null, limit: 25 });
  for (const t of D.tracts) map.setFeatureState({ source: "tracts", id: t.id }, { score: null });
  for (const s of res.all) map.setFeatureState({ source: "tracts", id: s.row.id }, { score: s.score });
  S.planScores = res.all.map((s) => [s.row.id, s.score]);
  if (lens().set !== "tract") setLens("live");
  S.planActive = true; S.layers.areas = true; applyAll();
  const keys = Object.keys(w);
  $("#plan-out").innerHTML = `<p class="note">${res.candidates.toLocaleString()} candidate tracts. Score = Σ weight × scaled criterion ÷ Σ weight (scaled between the 5th and 95th percentile).</p>
    <ol class="list">${res.ranked.map((s, i) => `<li data-open="tract|${h(s.row.id)}"><span class="n">${i + 1}</span><span>${h(s.row.neighborhood || s.row.city)} <span class="muted">${h(s.row.name)}</span></span><span class="v">${s.score.toFixed(2)}</span>
      <div class="bars">${keys.map((k) => `<div class="bar"><span>${h(CRITERIA[k].label.replace(/ \(.*\)/, "").replace("Transit to ", "→ "))}</span><div class="track"><i style="width:${Math.round(s.parts[k] * 100)}%"></i></div></div>`).join("")}</div>
      <span class="sub">${[w.rent ? `rent ${val2(s.row, "rent_median")}` : "", `Stanford ${fmt(s.row.min_stanford, "min")}`, `Berkeley ${fmt(s.row.min_berkeley, "min")}`, s.row.type_name || ""].filter(Boolean).join(" · ")}</span></li>`).join("")}</ol>
    <button class="chip" id="plan-clear">Clear planner colors</button>`;
  $("#plan-clear").onclick = () => { S.planActive = false; S.planScores = null; applyAll(); };
  fitRows(res.ranked.map((s) => s.row));
}

// ------------------------------------------------------------------ rent vs commute
function renderTradeoff() {
  const el = $("#tradeoff"); if (!el) return;
  const target = S.tradeTarget || "stanford", rent = S.tradeRent || "rent_median", T = INK[S.theme];
  if (rent === "hud_0br" && !D.zipOfTract) { D.zipOfTract = {}; for (const t of D.tracts) D.zipOfTract[t.id] = zipAt(D, t.lon, t.lat); }
  const pts = tradeoffPoints(D.tracts, target, { rent, zipOf: (t) => D.zipOfTract?.[t.id] }), fr = frontier(pts);
  const g = tradeoffSVG(pts, fr, { xLabel: `typical minutes to ${TARGETS[target].label} by transit, arriving 8–10 am`, colors: { other: T.other, mark: T.fern, surface: T.surface, grid: T.line, axis: T.ink2, ink: T.ink } });
  el.innerHTML = `<h2 class="h">Rent vs commute</h2>
    <div class="row"><label for="trade-target">Trip to</label><select id="trade-target">${Object.keys(TARGETS).map((k) => `<option value="${k}" ${k === target ? "selected" : ""}>${h(TARGETS[k].label)}</option>`).join("")}</select></div>
    <div class="row"><label for="trade-rent">Rent</label><select id="trade-rent"><option value="rent_median" ${rent === "rent_median" ? "selected" : ""}>Census median, all renters</option><option value="hud_0br" ${rent === "hud_0br" ? "selected" : ""}>HUD studio, by ZIP (closer to a newcomer's)</option></select></div>
    <div class="chart-wrap">${g.svg}<div class="chart-tip" hidden></div></div>
    <div class="legend-inline"><span><i class="dot" style="background:${T.other}"></i>Lived-in tract</span><span><i class="dot" style="background:${T.fern}"></i>Frontier: no tract is both cheaper and closer</span></div>
    <h3>The frontier (${fr.length} tracts)</h3><ol class="list">${fr.map((p, i) => `<li data-open="tract|${h(p.id)}"><span class="n">${i + 1}</span><span>${h(p.name)}${p.city !== p.name ? ` <span class="muted">${h(p.city)}</span>` : ""}</span><span class="v">${fmt(p.y, "usd")}</span><span class="sub">${fmt(p.x, "min")} · ${h(p.tract)}</span></li>`).join("")}</ol>
    <p class="note">${pts.length} tracts with at least 500 people and a transit time. ${rent === "rent_median" ? "Census median rent covers all renters, so long rent-controlled and subsidized leases pull it down: a $550 median in the Tenderloin reflects single-room-occupancy hotels, not a newcomer's rent. Switch to HUD studio rent for that. Capped at $3,501." : "HUD fair-market studio rent of the tract's ZIP (40th percentile paid by recent movers, FY2027)."} Transit = BART, Caltrain, Muni and VTA timetables, walking included.</p>`;
  $("#trade-target").onchange = (e) => { S.tradeTarget = e.target.value; renderTradeoff(); };
  $("#trade-rent").onchange = (e) => { S.tradeRent = e.target.value; renderTradeoff(); };
  const svg = el.querySelector("svg"), tip = el.querySelector(".chart-tip"), ring = svg.querySelector(".hover-ring");
  const near = (ev) => {
    const r = svg.getBoundingClientRect(), sx = g.w / r.width, mx = (ev.clientX - r.left) * sx, my = (ev.clientY - r.top) * sx;
    let best = null, bd = 24 * sx;
    for (const p of pts) { const d = Math.hypot(g.X(p.x) - mx, g.Y(p.y) - my); if (d < bd) { bd = d; best = p; } }
    return best;
  };
  svg.onpointermove = (ev) => {
    const p = near(ev);
    if (!p) { tip.hidden = true; ring.setAttribute("visibility", "hidden"); return; }
    ring.setAttribute("visibility", "visible"); ring.setAttribute("transform", `translate(${g.X(p.x)},${g.Y(p.y)})`);
    tip.textContent = ""; const b = document.createElement("b"); b.textContent = `${fmt(p.y, "usd")} · ${fmt(p.x, "min")}`;
    tip.append(b, document.createTextNode(` ${p.name}, ${p.city}${fr.includes(p) ? " · frontier" : ""}`));
    tip.hidden = false; tip.style.left = `${Math.min(70, (g.X(p.x) / g.w) * 100)}%`; tip.style.top = `${(g.Y(p.y) / g.hgt) * 100}%`;
  };
  svg.onpointerleave = () => { tip.hidden = true; ring.setAttribute("visibility", "hidden"); };
  svg.onclick = (ev) => { const p = near(ev); if (p) openProfile("tract", p.id, { fly: true }); };
}

// ------------------------------------------------------------------ compare
function togglePin(kind, id) {
  const i = S.pins.findIndex((x) => x.id === id && x.kind === kind);
  if (i >= 0) S.pins.splice(i, 1); else { if (S.pins.length >= 4) S.pins.shift(); S.pins.push({ kind, id }); }
  renderCompare(); writeHash(); toast(i >= 0 ? "Removed from compare" : "Added to compare");
}
function cmpItems() {
  return S.pins.map((p) => p.kind === "home" ? { kind: "home", id: p.id, label: p.id === "home2" ? "Second home" : "Home", summary: p.id === "home2" ? S.home2Sum : S.homeSum } : p);
}
function renderCompare() {
  $("#cmp-count").hidden = !S.pins.length; $("#cmp-count").textContent = S.pins.length;
  const out = $("#compare-out");
  const presets = `<div class="chips">${PRESETS.map((p, i) => `<button class="chip" data-preset="${i}">${h(p.label)}</button>`).join("")}${S.home ? `<button class="chip" data-cmp-add="home|home">+ My home</button>` : ""}${S.home2 ? `<button class="chip" data-cmp-add="home|home2">+ Second home</button>` : ""}</div>`;
  const adder = `<div class="cmp-add"><label class="sr-only" for="cmp-input">Add a city or neighborhood</label><input id="cmp-input" list="cmp-list" placeholder="Add a city or SF neighborhood…"><datalist id="cmp-list">${
    Object.keys(D.cities?.cities || {}).sort().map((c) => `<option value="${h(c)}">`).join("")}${D.neighborhoods.map((n) => `<option value="${h(n.neighborhood)}">`).join("")}</datalist></div>`;
  if (!S.pins.length) { out.innerHTML = `${adder}<p class="note">Start with a preset, add cities or San Francisco neighborhoods, or use “Pin to compare” on any area card. Up to four.</p>${presets}`; wireCompare(); return; }
  const { cols, rows } = compareRows(D, cmpItems());
  const bar = (pct) => pct == null ? "" : `<span class="pbar" title="Higher than ${Math.round(pct * 100)}% of Bay tracts"><i style="width:${Math.max(2, Math.round(pct * 100))}%"></i></span>`;
  const fmtv = (r, v) => v == null ? "—" : r.fmt === "num" ? fmt(v, "num") : fmt(v, r.fmt);
  out.innerHTML = `${adder}<div class="cmp-scroll"><table class="t cmp"><tr><th></th>${cols.map((c, i) => `<th>${h(c.name)}<div class="src">${h(c.sub || "")}</div><button class="x" data-unpin="${i}" aria-label="Remove ${h(c.name)}">×</button></th>`).join("")}</tr>
    ${rows.map((r) => `<tr><td>${h(r.label)}</td>${r.cells.map((c) => `<td class="num ${c.best ? "win" : ""}">${h(fmtv(r, c.value))}${bar(c.pct)}</td>`).join("")}</tr>`).join("")}</table></div>
    <p class="note">Bars: where the value sits among the Bay's lived-in census tracts (left = lowest). Green marks the better value where better has a direction. City values are population-weighted over their tracts; rent is renter-weighted. Sources: Census ACS, HUD, GTFS timetables, OpenStreetMap, USGS, ESA WorldCover.</p>
    <div class="actions"><button data-act="share">Copy link to this comparison</button><button data-act="cmp-clear">Clear</button></div>${presets}`;
  wireCompare();
}
function wireCompare() {
  const out = $("#compare-out"), inp = $("#cmp-input");
  const add = (v) => {
    const c = D.cities?.cities?.[v] ? { kind: "city", id: v } : D.neighborhoodsByName[v] ? { kind: "neighborhood", id: v } : null;
    if (!c) { toast("Pick a city or neighborhood from the list"); return; }
    if (!S.pins.some((p) => p.kind === c.kind && p.id === c.id)) { if (S.pins.length >= 4) S.pins.shift(); S.pins.push(c); }
    renderCompare(); writeHash();
  };
  if (inp) { inp.onchange = () => add(inp.value.trim()); inp.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); add(inp.value.trim()); } }; }
  out.onclick = (e) => {
    const u = e.target.closest("[data-unpin]"); if (u) { S.pins.splice(+u.dataset.unpin, 1); renderCompare(); writeHash(); return; }
    const pr = e.target.closest("[data-preset]"); if (pr) { S.pins = PRESETS[+pr.dataset.preset].items.map((x) => ({ ...x })); renderCompare(); writeHash(); return; }
    const ad = e.target.closest("[data-cmp-add]"); if (ad) { const [k, id] = ad.dataset.cmpAdd.split("|"); if (!S.pins.some((p) => p.id === id)) S.pins.push({ kind: k, id }); renderCompare(); writeHash(); return; }
    const b = e.target.closest("button"); if (b?.dataset.act === "cmp-clear") { S.pins = []; renderCompare(); writeHash(); return; }
    if (b) commonClick(b);
  };
}
// ------------------------------------------------------------------ stories
function renderStories() {
  const st = D.stories, m = D.meta;
  const src = (s) => `<span class="src" title="${h(m.sources[s]?.label || "")}">${h(SOURCE_SHORT[s] || m.sources[s]?.label || s)}</span>`;
  const areas = st ? Object.entries(st.areas).sort((a, b) => (a[1].kind === "sf_neighborhood" ? 0 : 1) - (b[1].kind === "sf_neighborhood" ? 0 : 1) || a[0].localeCompare(b[0])) : [];
  const trips = m.trip_reference.map((t) => { const s = D.stationsById[t.station];
    return `<tr><td>${h(t.from)} → ${h(t.to)}<div class="src">${h(t.how)}</div></td><td class="num">${h(t.published)}</td><td class="num">${s ? fmt(s[`best_${t.target}`], "min") : "—"}</td><td class="num">${s ? fmt(s[`min_${t.target}`], "min") : "—"}</td></tr>`; }).join("");
  $("#stories-out").innerHTML = `
    <h2 class="h stories">Did you know</h2>
    <ol class="facts">${(st?.facts || []).map((f) => `<li>${h(f.text)} ${src(f.source)}</li>`).join("")}</ol>
    <h2 class="h stories">Places, in their own words</h2>
    <input id="story-filter" class="filter" placeholder="Filter: Mission, Berkeley, Palo Alto…" aria-label="Filter stories">
    <ul class="list" id="story-list">${areas.map(([name, s]) => `<li data-story="${h(name)}"><span class="n">·</span><span>${h(name)}</span><span class="v muted">${s.kind === "sf_neighborhood" ? "SF neighborhood" : h(s.kind)}</span></li>`).join("")}</ul>
    <div id="story-card"></div>
    <h2 class="h stories">Your notes</h2>
    <h3 class="sub-h">Weekly trips: your page vs computed</h3>
    <table class="t"><tr><th>Trip</th><th class="num">Your page</th><th class="num">Fastest</th><th class="num">Typical</th></tr>${trips}</table>
    <div class="callout">If the week includes both campuses, living in San Francisco keeps Berkeley easy on BART and Stanford doable on Caltrain. San Mateo or Redwood City shortens the Stanford ride and still leaves a Caltrain-plus-BART path to Berkeley. Palo Alto is best if Stanford is the center of gravity.</div>
    <div class="callout">The west side, the Sunset and the Richmond, is the quiet, foggy, residential half of the city, split by Golden Gate Park. Noe Valley and Glen Park are calmer villages on the south side of the hills. The Mission, especially Valencia and 16th, is the liveliest everyday neighborhood. FiDi is busy on weekdays and thinner at night. Union Square is crowded and touristy.</div>
    <div class="callout care">Use more care, especially after dark, in the Tenderloin, along 6th and 7th Streets in SoMa between Market and Folsom, and around Civic Center and UN Plaza. These are mixed neighborhoods with homes, work and services, not cartoon no-go zones. Car break-ins are a citywide problem, including at Lands End and other trailhead lots: leave the car empty.</div>
    <h3 class="sub-h">Studio asking rents (your Zumper reads)</h3>${snapshotTable(m.snapshot_rents.rows)}
    <p class="note">${h(m.snapshot_rents.as_of)}. ${h(m.snapshot_rents.caveat)}</p>
    <h3 class="sub-h">Places not yet on the map</h3>
    <ul class="list">${(m.unplaced_curated || []).map((u) => `<li style="cursor:default"><span class="n">·</span><span>${h(u.name)}</span><span class="v muted">${h(CAT_LABEL[u.layer] || u.layer)}</span><span class="sub">${h(u.verify_note || "")}</span></li>`).join("")}</ul>`;
  $("#story-filter").addEventListener("input", (e) => { const q = e.target.value.toLowerCase(); $$("#story-list li").forEach((li) => { li.hidden = q && !li.dataset.story.toLowerCase().includes(q); }); });
  $("#story-list").addEventListener("click", (e) => {
    const li = e.target.closest("[data-story]"); if (!li) return;
    const s = st.areas[li.dataset.story];
    $("#story-card").innerHTML = `<div class="story big-story"><h3>${h(li.dataset.story)}</h3><p>${h(s.extract)}</p><a href="${h(s.url)}" target="_blank" rel="noopener">Wikipedia · CC BY-SA</a></div>`;
    if (s.kind === "sf_neighborhood") openProfile("neighborhood", li.dataset.story, { fly: true });
    else if (s.lon != null) map.flyTo({ center: [s.lon, s.lat], zoom: 12.5 });
  });
}
function renderSources() {
  const m = D.meta;
  $("#sources-out").innerHTML = `<p class="blurb">Every number on this map comes from one of these. Built ${h(m.build_date)}.</p>
    <table class="t"><tr><th>Source</th><th>Retrieved</th></tr>${Object.values(m.sources).map((s) =>
      `<tr><td>${s.url ? `<a href="${h(s.url)}" target="_blank" rel="noopener">${h(s.label)}</a>` : h(s.label)}<div class="src">${h(s.license)}</div></td><td>${h(s.retrieved || "—")}</td></tr>`).join("")}</table>
    <h2 class="h">How the numbers are made</h2>
    <ul class="note" style="padding-left:16px;line-height:1.5">
      <li><b>Transit minutes</b>: reverse Connection Scan over BART, Caltrain, Muni and VTA timetables for Wed 9 Dec 2026; arrival deadlines every 5 min 8–10 am; typical = median, fastest = best journey; walking transfers up to 400 m; an area's value is its best stop within a 20-minute walk plus the walk.</li>
      <li><b>Walk minutes</b> = straight-line metres × 1.3 ÷ 80 m/min.</li>
      <li><b>Rent</b>: ACS median gross rent across all renters ($3,501+ = top-coded); HUD Small Area FMRs for studio/1BR by ZIP.</li>
      <li><b>Neighborhood types</b>: k-means over 9 standardized tract traits; names are fixed rules over each group's average profile.</li>
      <li><b>Culture corridors</b>: DBSCAN (110 m, 10 neighbours) over bookshops, galleries, stages, cafés and bars, with at least 3 culture places.</li>
      <li><b>Famous</b>: Wikipedia language editions of the place's Wikidata item.</li>
      <li><b>Tech jobs</b>: LODES 2023 workplace jobs, NAICS 51 + 54.</li>
      <li><b>Robotaxi flows</b>: Zoox's Q3 2026 trip records filed with the CPUC (tract to tract; about 30% of rows redacted).</li>
      <li><b>Calm</b>: percentile of low food-and-drink density and low population density (SF neighborhoods also low incident density; 2,000+ residents/km² only).</li>
    </ul>
    <h2 class="h">Known gaps</h2>
    <ul class="note" style="padding-left:16px;line-height:1.5">
      <li>No SamTrans or AC Transit buses yet (their feeds need a key), and no driving times.</li>
      <li>Incident data covers San Francisco only. No operator publishes a robotaxi service-area boundary as data.</li>
      <li>OpenStreetMap places are as complete as their mappers made them; Wikipedia fame favours old, global landmarks.</li>
    </ul>
    <h2 class="h">For agents and notebooks</h2>
    <p class="note">Plain JSON with a schema: <a href="llms.txt">llms.txt</a>; tool definitions in <a href="data/tools.json">tools.json</a>. In the browser console: <code>way2bay.ask("…")</code>.</p>
    <p class="note">Base map © OpenFreeMap, © OpenMapTiles, data © OpenStreetMap contributors. Imagery and topo: USGS The National Map.</p>`;
}

// ------------------------------------------------------------------ tabs, theme, hash, misc
function showTab(name) {
  if (!$(`.tab[data-tab="${name}"]`)) return;
  S.tab = name; if (name === "mybay") renderMyBay(); if (name === "plan") renderTradeoff(); if (name === "compare") renderCompare(); writeHash();
  $$(".tabs [role=tab]").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === name));
  $$(".tab").forEach((s) => { s.hidden = s.dataset.tab !== name; });
}
function toast(msg) { const t = $("#toast"); t.textContent = msg; t.hidden = false; clearTimeout(t._t); t._t = setTimeout(() => { t.hidden = true; }, 1800); }
function readHash() {
  const st = decodeState(location.hash);
  return { ...st, center: st.view?.center, zoom: st.view?.zoom, target: st.t, metric: st.m };
}
/** The current view as a state object (the URL grammar in state.js). */
function currentState() {
  const L = lens(), def = { ...BASE_LAYERS, ...L.layers };
  const on = Object.keys(S.layers).filter((k) => S.layers[k] && !def[k] && k !== "terrain3d");
  const off = Object.keys(S.layers).filter((k) => !S.layers[k] && def[k]);
  const dc = (L.slots || []).flat(), cats = [...S.cats];
  const sameCats = cats.length === dc.length && dc.every((c) => S.cats.has(c));
  const c = map ? map.getCenter() : null;
  return { lens: S.lens, tab: S.tab !== "explore" ? S.tab : null, t: L.target ? S.target : null,
    m: S.metric && S.metric !== (L.target ? `min_${S.target}` : L.metric) ? S.metric : null, base: S.base !== "map" ? S.base : null,
    stage: S.aiStage, seg: S.aiSegment, gk: S.gk, trip: S.trip, cats: sameCats ? null : cats, on, off,
    cmp: S.pins.length ? S.pins.map((p) => `${p.kind}:${p.id}`) : null,
    home: S.home, home2: S.home2, sel: S.selected ? `${S.selected.kind}|${S.selected.id}` : null,
    view: c ? { center: [c.lng, c.lat], zoom: map.getZoom() } : null };
}
let hashTimer = null;
function writeHashRaw() { if (map) history.replaceState(null, "", encodeState(currentState())); }
function writeHash() { clearTimeout(hashTimer); hashTimer = setTimeout(writeHashRaw, 250); }
/** Apply a (partial) state object: from the URL at load, from a hash change, or from way2bay.go(). */
function applyState(st, { initial = false } = {}) {
  if (st.t && TARGETS[st.t]) S.target = st.t;
  if (st.base && (st.base === "map" || RASTERS[st.base])) S.base = st.base;
  if (st.lens && LENSES[st.lens] && (initial || st.lens !== S.lens)) setLens(st.lens);
  if (st.m) S.metric = st.m;
  if ("stage" in st || initial) S.aiStage = st.stage || null;
  if ("seg" in st || initial) S.aiSegment = st.seg || null;
  if ("gk" in st || initial) S.gk = st.gk || null;
  if ("trip" in st || initial) S.trip = st.trip || null;
  if (st.cats) { S.cats = new Set(st.cats); if (S.cats.size) S.layers.places = true; }
  for (const k of st.on || []) if (k in S.layers) S.layers[k] = true;
  for (const k of st.off || []) if (k in S.layers) S.layers[k] = false;
  if ("home" in st || initial) S.home = st.home || null;
  if ("home2" in st || initial) S.home2 = st.home2 || null;
  if (st.cmp) S.pins = st.cmp.map((x) => { const i = x.indexOf(":"); return { kind: x.slice(0, i), id: x.slice(i + 1) }; }).filter((p) => p.id).slice(0, 4);
  if (S.home) ensureLiving();
  refreshHome();
  if (st.tab) showTab(st.tab);
  if (map && st.view && !initial) map.jumpTo({ center: st.view.center, zoom: st.view.zoom });
  renderExplore(); applyAll();
  if (st.sel && map) { const [k, ...rest] = st.sel.split("|"); openProfile(k, rest.join("|")); }
  if (!initial) writeHash();
}
function wirePanel() {
  $(".tabs").addEventListener("click", (e) => { const b = e.target.closest("[role=tab]"); if (b) showTab(b.dataset.tab); });
  $("#lenses").addEventListener("click", (e) => { const b = e.target.closest("[data-lens]"); if (b) setLens(b.dataset.lens); });
  $("#basemaps").addEventListener("click", (e) => { const b = e.target.closest("[data-base]"); if (b) { S.base = b.dataset.base; applyAll(); writeHash(); } });
  $("#target").addEventListener("change", (e) => { S.target = e.target.value; S.metric = `min_${S.target}`; renderExplore(); applyAll(); writeHash(); });
  $("#metric").addEventListener("change", (e) => { S.metric = e.target.value; S.planActive = false; if (lens().set === "tract") S.layers.areas = true; renderExplore(); applyAll(); writeHash(); });
  $("#toggles").addEventListener("change", (e) => { const k = e.target.dataset.layer; if (k) { S.layers[k] = e.target.checked; applyAll(); } });
  $("#cats").addEventListener("change", (e) => {
    const c = e.target.dataset.cat; if (!c) return;
    e.target.checked ? S.cats.add(c) : S.cats.delete(c);
    if (S.cats.size) S.layers.places = true;
    renderExplore(); applyAll();
  });
  $("#weights").addEventListener("input", (e) => { if (e.target.dataset.w) e.target.nextElementSibling.textContent = e.target.value; });
  $("#run-plan").addEventListener("click", runPlan);
  const typeClick = (t) => { const v = +t.dataset.type; S.typeFocus = S.typeFocus === v ? null : v; renderExplore(); applyAll(); };
  $("#legend").addEventListener("click", (e) => { const t = e.target.closest("[data-type]"); if (t) typeClick(t); });
  $("#panel").addEventListener("click", (e) => {
    const t = e.target.closest("[data-type]"); if (t) { typeClick(t); return; }
    const li = e.target.closest("[data-open]");
    if (li) { const [k, ...rest] = li.dataset.open.split("|"); openProfile(k, rest.join("|"), { fly: true }); return; }
    const s = e.target.closest("[data-search]"); if (s) { goSearch($("#results")._search[+s.dataset.search]); return; }
    if (e.target.closest("#results .x")) { $("#results").hidden = true; map.getSource("results").setData(fc([])); map.getSource("radius").setData(fc([])); setHighlight(null); return; }
    if (e.target.closest("[data-act=manhattan]")) { runAsk("show Manhattan at the same scale"); return; }
    const lv = e.target.closest("[data-living]");
    if (lv) { const k = lv.dataset.living; S.livingCats.has(k) ? S.livingCats.delete(k) : S.livingCats.add(k); S.layers.living = true; renderExplore(); applyAll(); return; }
    const gf = e.target.closest("[data-gfilter]");
    if (gf) { const [k, v] = gf.dataset.gfilter.split("|"); S[k] = S[k] === v ? null : v; renderExplore(); applyAll(); writeHash(); return; }
    const btn = e.target.closest("button");
    if (btn && commonClick(btn)) { if (S.selected) openProfile(S.selected.kind, S.selected.id); return; }
    const aiB = e.target.closest("[data-ai]");
    if (aiB) { const [k, v] = aiB.dataset.ai.split("|"); S[k] = S[k] === v ? null : v; S.aiAll = false; renderExplore(); applyAll(); writeHash(); return; }
    if (e.target.closest("[data-act=ai-all]")) { S.aiAll = true; renderExplore(); return; }
    if (e.target.closest("[data-act=avflows]")) { S.layers.avflows = true; applyAll(); renderExplore(); map.flyTo({ center: [-122.42, 37.765], zoom: 12 }); return; }
    const fl = e.target.closest("[data-fly]"); if (fl) { const [lon, lat, z] = fl.dataset.fly.split(",").map(Number); map.flyTo({ center: [lon, lat], zoom: z || 15 }); return; }
    const city = e.target.closest("[data-city]"); if (city) { const c = D.searchEntries.find((x) => x.kind === "city" && x.name === city.dataset.city); if (c) map.flyTo({ center: [c.lon, c.lat], zoom: 12 }); }
  });
  $("#panel").addEventListener("change", (e) => {
    if (e.target.dataset.act !== "import-journal" || !e.target.files[0]) return;
    e.target.files[0].text().then((t) => { const j = importJournal(t); Object.assign(S.journal.marks, j.marks); journalChanged(); toast(`Imported ${Object.keys(j.marks).length} journal entries`); })
      .catch((err) => toast(`Could not import: ${err.message}`));
  });
  $("#share-btn").addEventListener("click", share);
  $("#text-btn").addEventListener("click", () => { S.textOpen = !S.textOpen; $("#view-text").classList.toggle("sr-only", !S.textOpen); $("#text-btn").setAttribute("aria-pressed", S.textOpen); });
  window.addEventListener("hashchange", () => applyState(decodeState(location.hash)));  // agents and people can drive the map by URL
  document.addEventListener("keydown", (e) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || "");
    if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !typing)) { e.preventDefault(); const i = $("#ask-input"); i.focus(); i.select(); }
  });
  $("#theme-btn").addEventListener("click", () => {
    S.theme = S.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = S.theme; localStorage.setItem("way2bay-theme", S.theme);
    const sel = S.selected;
    map.setStyle(STYLES[S.theme]);
    renderExplore();
    if (sel) setTimeout(() => openProfile(sel.kind, sel.id), 600);
  });
  $("#panel-btn").addEventListener("click", () => document.body.classList.toggle("panel-open"));
}

async function main() {
  try { D = await loadData(); } catch (e) {
    document.body.insertAdjacentHTML("beforeend", `<div class="toast">Could not load data (${h(e.message)}). Serve the site folder over HTTP.</div>`);
    throw e;
  }
  // The page API for agents that can run JavaScript (documented in llms.txt). Read with describe()/state(), act with go().
  window.way2bay = { D, parse: (t) => parse(t, D.gaz), ask: runAsk, execute: (q) => execute(q, D), tools: D.tools,
    describe, state: () => encodeState(currentState()), go: (partial) => { applyState(partial); return describe(); },
    setHome: (lon, lat) => { setHome([lon, lat]); return S.homeSum; }, home: () => S.homeSum, journal: () => S.journal,
    compare: (items) => compareRows(D, items), frontier: (target = "stanford") => frontier(tradeoffPoints(D.tracts, target)), tour: () => tourStops(D), help: "see llms.txt" };
  registerWebMCP();
  const v = readHash();
  renderWeights(); renderStories(); renderSources(); renderCompare(); wirePanel(); wireAsk();
  setLens(v.lens && LENSES[v.lens] ? v.lens : "live");
  initMap();
  window.__way2bayMap = map; // for the browser smoke test
  applyState({ ...v, sel: null }, { initial: true });
  map.once("idle", async () => {
    window.__way2bayFirstIdle = performance.now();  // the map is interactive: measured by tests/ux_tasks_v3.py (H09)
    await loadLate();
    if (v.sel) { const [k, ...rest] = v.sel.split("|"); openProfile(k, rest.join("|")); }
    if (v.q) { $("#ask-input").value = v.q; runAsk(v.q); }
    updateViewText();
    // first visit with no shared view in the URL: say what this is
    if (!localStorage.getItem("way2bay-intro-v1") && !location.hash.includes("sel=") && !v.home && !v.cmp && !v.lens) showIntro();
  });
}
main();
