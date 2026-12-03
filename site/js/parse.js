// Free text -> structured query. Rule-based and deterministic: the baseline any LLM layer
// would have to beat (DECISIONS.md, 2026-12-03). Pure; the gazetteer is passed in.
//
// gaz = { stations: [{id, name, aliases[]}], places: [{name}], snapshotPlaces: [name] }
import { norm } from "./query.js";

// Lighter than norm(): keeps $ , . - ' so numbers like "$2,500" survive.
const tnorm = (s) => String(s ?? "").toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
  .replace(/[\u2018\u2019]/g, "'").replace(/&/g, " and ").replace(/[^a-z0-9$,.\-' ]+/g, " ").replace(/\s+/g, " ").trim();

const TARGET_WORDS = [
  ["stanford", "stanford"], ["palo alto", "stanford"], ["berkeley", "berkeley"], ["uc berkeley", "berkeley"],
  ["financial district", "fidi"], ["fidi", "fidi"], ["downtown sf", "fidi"], ["montgomery", "fidi"],
  ["mountain view", "mtv"], ["google", "mtv"],
];

// order matters: longer, more specific phrases first
const CATEGORY_WORDS = [
  [/\b(little free librar(y|ies)|free librar(y|ies)|book exchanges?|public bookcases?)\b/, "public_bookcase"],
  [/\b(famous|iconic|landmarks?|well[- ]known|must[- ]see)\b/, "famous"],
  [/\b(murals?|public art|street art|artworks?|sculptures?)\b/, "artwork"],
  [/\b(grocer(y|ies)|supermarkets?|groceries|produce markets?|food shopping)\b/, "grocery"],
  [/\b(baker(y|ies)|delis?)\b/, "bakery"],
  [/\b(community gardens?)\b/, "community_garden"],
  [/\b(food banks?|food pantr(y|ies))\b/, "food_bank"],
  [/\b(historic( sites?)?|history spots?)\b/, "historic"],
  [/\b(observator(y|ies)|planetarium)\b/, "observatory"],
  [/\b(investors?|vcs?|venture( capital)?( firms?)?)\b/, "investor"],
  [/\b(ferr(y|ies)|ferry terminals?)\b/, "ferry"],
  [/\b(book ?shops?|book ?stores?|booksellers?|books)\b/, "books"],
  [/\b(cafes?|cafés?|coffee( shops?)?)\b/, "cafe"],
  [/\bmuseums?\b/, "museum"],
  [/\b(galleries|gallery|arts? cent(er|re)s?)\b/, "gallery"],
  [/(?<!free )\b(librar(y|ies))\b/, "library"],
  [/\b(viewpoints?|lookouts?|vistas?|scenic)\b/, "viewpoint"],
  [/\b(summits?|peaks?|hilltops?)\b/, "peak"],
  [/\b(trailheads?)\b/, "trailhead"],
  [/\b(creeks?|streams?|rivers?|waterways?)\b/, "creek"],
  [/\b(trails?|hikes?|hiking paths?)\b/, "trail"],
  [/\bparks?\b/, "park"],
  [/\b(theat(er|re)s?|music venues?|live music|concerts?)\b/, "stage"],
  [/\b(cinemas?|movie theat(er|re)s?|movies)\b/, "cinema"],
  [/\b(co ?working)\b/, "coworking"],
  [/\b(universit(y|ies)|campus(es)?)\b/, "university"],
  [/\bclimbing\b/, "climbing"],
  [/\b(research (labs?|institutes?)|labs?)\b/, "research"],
  [/\b(hacker ?spaces?|maker ?spaces?)\b/, "hackerspace"],
];

const SORT_WORDS = [
  [/\b(flat(test)?|least hilly|less hilly|not hilly)\b/, ["slope_mean", "asc"]],
  [/\b(steep(est)?|hilliest|most hilly)\b/, ["slope_mean", "desc"]],
  [/\bcar break ?-?ins?\b|\bauto burglar/, ["car_breakins", "desc"]],
  [/\b(crime|incidents?|police reports?)\b/, ["incidents_per_km2", "desc"]],
  [/\b(calm|quiet(est)?|peaceful|sleepy)\b/, ["calm", "desc"]],
  [/\b(lively|livel(y|iest)|busiest|nightlife)\b/, ["lively", "desc"]],
  [/\b(diverse|diversity|ethnically mixed|most mixed|multicultural)\b/, ["diversity", "desc"]],
  [/\b(young|25 ?- ?34|twenty ?somethings?)\b/, ["pct_25_34", "desc"]],
  [/\b(trees|leafy|greenest)\b/, ["trees_per_km2", "desc"]],
  [/\b(cheapest|lowest (median )?rent|least expensive|affordable|lowest median rent)\b/, ["rent_median", "asc"]],
  [/\b(most|highest|biggest)\b[^.?]*\btech jobs?\b|\btech jobs?\b[^.?]*\b(most|highest)\b/, ["tech_jobs", "desc"]],
  [/\b(most expensive|priciest|highest rent)\b/, ["rent_median", "desc"]],
];
const RENT_SUPERLATIVE = /\b(lowest|cheapest|least)\b[^.?]*\brent\b|\brent\b[^.?]*\b(lowest|cheapest)\b|\bcheapest\b/;
const SF_ONLY_SORT = new Set(["car_breakins", "incidents_per_km2", "trees_per_km2"]);

const NUM = "\\$?\\s?(\\d[\\d,]*(?:\\.\\d+)?)\\s?(k)?";
const toNum = (s, k) => parseFloat(s.replace(/,/g, "")) * (k ? 1000 : 1);

function findStation(t, gaz) {
  // longest alias that appears as a whole phrase in t
  let best = null;
  for (const s of gaz.stations || []) {
    for (const a of [s.name, ...(s.aliases || [])]) {
      const n = norm(a);
      if (n.length < 4) continue;
      const re = new RegExp(`\\b${n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`);
      const m = t.match(re);
      if (m && (!best || n.length > best.len)) best = { id: s.id, len: n.length, idx: m.index, text: n };
    }
  }
  return best;
}

function targetIn(s) {
  for (const [w, k] of TARGET_WORDS) if (new RegExp(`\\b${w}\\b`).test(s)) return k;
  return null;
}

function regionOf(t) {
  return /\b(sf|san francisco|the city)\b/.test(t) ? "sf" : null;
}

function walkMinutes(t) {
  const m = t.match(new RegExp(`(\\d+)\\s?-?\\s?(?:min(?:ute)?s?)'?\\s?(?:walk(?:ing)?|on foot|by foot)`))
    || t.match(/walk(?:ing)?\s(?:of\s)?(?:under\s|within\s)?(\d+)\s?min/)
    || t.match(/(\d+)\s?min(?:ute)?s?\s(?:walk(?:ing)?|on foot)/)
    || t.match(/within\s(?:a\s)?(\d+)\s?min(?:ute)?s?'?\s?walk/);
  if (m) return +m[1];
  const m2 = t.match(/(\d+)\s?min(?:ute)?s?\s?walking/);
  return m2 ? +m2[1] : null;
}

function categories(t) {
  if (/\b(builder|builders|ai)\b/.test(t) && /\b(venues?|hubs?|hacker|hackers|spaces?)\b/.test(t)) return ["builders"];
  const found = [];
  for (const [re, c] of CATEGORY_WORDS) if (re.test(t) && !found.includes(c)) found.push(c);
  return found;
}

function minutesFilters(t) {
  // "within 60 minutes of (both) stanford and berkeley", "an hour or less", "under 45 min to stanford"
  const out = [];
  let m = t.match(/(?:within|under|less than|at most|in)\s(?:an?\s)?(\d+)\s?(?:min(?:ute)?s?|hours?)/);
  let n = m ? +m[1] * (/(hour)/.test(m[0]) ? 60 : 1) : null;
  let op = m && /less than|under/.test(m[0]) ? "<" : "<=";
  if (n === null && /\b(an|one) hour or less\b|\bwithin an hour\b|\bunder an hour\b/.test(t)) {
    n = 60; op = /under an hour/.test(t) ? "<" : "<=";
  }
  if (n === null) {
    const m2 = t.match(/(\d+)\s?min(?:ute)?s?\s(?:or less|max)/);
    if (m2) { n = +m2[1]; op = "<="; }
  }
  if (n === null) return out;
  for (const [w, k] of TARGET_WORDS) {
    if (new RegExp(`\\b${w}\\b`).test(t) && !out.some((f) => f[0] === `min_${k}`)) out.push([`min_${k}`, op, n]);
  }
  return out;
}

function rentFilter(t) {
  const m = t.match(new RegExp(`(under|below|less than|at most|max(?:imum)?|<=?|up to)\\s${NUM}`));
  if (m && (/\brent\b|\$/.test(t))) {
    const v = toNum(m[2], m[3]);
    if (v >= 300) return ["rent_median", /at most|max|<=|up to/.test(m[1]) ? "<=" : "<", v];
  }
  return null;
}

export function parse(text, gaz = {}) {
  const raw = String(text || "");
  const t = tnorm(raw);
  const region = regionOf(t);

  // ---- layers and lookups
  if (/\bmanhattan\b/.test(t) && /\b(show|overlay|draw|put|drag|map)\b/.test(t) && !/\b(how big|smaller|bigger|compare)\b/.test(t))
    return { intent: "layer", layer: "manhattan" };
  if (/\bmanhattan\b/.test(t) || /\bhow big\b.*\b(sf|san francisco|city)\b/.test(t) || /\bland area\b/.test(t))
    return { intent: "lookup", topic: "scale" };
  if (/\b(highest|tallest) (point|hill|peak|spot)\b/.test(t))
    return { intent: "lookup", topic: "highest_point", region: "sf" };
  if (/\b(studios?|1 ?b(hk|r|d|edroom)s?|one[- ]bed(room)?s?)\b/.test(t) && /\b(cost|price|prices|rent|rents|pay)\b/.test(t)) {
    const names = [...new Set([...(gaz.roomCities || []), ...(gaz.snapshotPlaces || [])])];
    const places = names.filter((p) => new RegExp(`\\b${norm(p)}\\b`).test(norm(t)) && !/target|my/.test(norm(p)));
    const q = { intent: "lookup", topic: "rooms", places: [...new Set(places)] };
    const studio = /\bstudios?\b/.test(t), one = /\b(1 ?b(hk|r|d|edroom)s?|one[- ]bed(room)?s?)\b/.test(t);
    if (studio && !one) q.bedrooms = 0; else if (one && !studio) q.bedrooms = 1;
    return q;
  }
  if (/\b(foreign[ -]?born|immigrants?)\b/.test(t) && /\b(vs|versus|compared|compare|and)\b/.test(t)) {
    const places = [];
    if (/\bsan francisco\b|\bsf\b/.test(t)) places.push("San Francisco");
    for (const c of ["santa clara", "alameda", "san mateo", "contra costa", "marin"])
      if (t.includes(c)) places.push(c.replace(/\b\w/g, (x) => x.toUpperCase()) + " County");
    return { intent: "lookup", topic: "foreign_born", places };
  }

  // ---- v1 lookups and layers
  if (/\b(waymo|zoox|nuro|robotaxis?|self[- ]driving|driverless|autonomous)\b/.test(t)) return { intent: "lookup", topic: "mobility" };
  if (/\b(culture corridors?|corridors?)\b/.test(t)) return { intent: "layer", layer: "corridors" };
  if (/\b(contours?|satellite|topo(graphic)?|terrain|elevation map)\b/.test(t) && !/\b(flat|steep|hill)/.test(t)) return { intent: "layer", layer: "terrain" };
  if (/\b(agents?|tool calls?|as a tool|api)\b/.test(t) && /\b(call|use|tool)/.test(t)) return { intent: "tools" };
  if (/\b(facts?|trivia|things to know|did you know)\b/.test(t)) return { intent: "lookup", topic: "facts" };
  if (/\btech jobs?\b/.test(t) && /\b(vs|versus|compared|compare)\b/.test(t)) {
    const places = [];
    if (/\bsan francisco\b|\bsf\b/.test(t)) places.push("San Francisco");
    for (const c of ["santa clara", "alameda", "san mateo", "contra costa", "marin"])
      if (t.includes(c)) places.push(c.replace(/\b\w/g, (x) => x.toUpperCase()) + " County");
    return { intent: "lookup", topic: "tech_jobs", places };
  }
  {
    const m = t.match(/\b(?:what kind of (?:neighbou?rhood|area|place) is|what is|tell me about|what's) (?:the )?([a-z][a-z .'-]+?)(?: like)?[?.!]*$/);
    if (m && !/\b(rent|cost|price|how|facts?)\b/.test(m[1])) return { intent: "search", q: m[1].replace(/\b\w/g, (x) => x.toUpperCase()).trim() };
  }

  // ---- planner
  if (/\b(home base|where should i live|where to live|best place to live|weigh|weighing|balance|balancing)\b/.test(t)) {
    const weights = {};
    if (/\brent|cheap|afford/.test(t)) weights.rent = 1;
    for (const [w, k] of TARGET_WORDS) if (new RegExp(`\\b${w}\\b`).test(t)) weights[k] = 1;
    if (/\b(calm|quiet)\b/.test(t)) weights.calm = 1;
    if (/\b(culture|bookshops?|museums?)\b/.test(t)) weights.culture = 1;
    if (/\b(flat|bike|biking|cycling)\b/.test(t)) weights.flat = 1;
    if (/\b(diverse|diversity)\b/.test(t)) weights.diversity = 1;
    return { intent: "plan", weights };
  }

  // ---- trips
  const tripCue = /\b(how long|how many minutes|travel time|commute|get to|getting to|ride|trip)\b/.test(t)
    || /\bfrom\b.+\bto\b/.test(t) || /\bto\b.+\bby (bart|caltrain|train|transit)\b/.test(t);
  if (tripCue && !/\b(stations|stops)\b/.test(t)) {
    // split around " to " (last occurrence that has a target after it)
    let from = null, to = null;
    const parts = t.split(/\bto\b/);
    for (let i = parts.length - 1; i >= 1 && !to; i--) {
      const k = targetIn(parts.slice(i).join(" to "));
      if (k) { to = k; from = parts.slice(0, i).join(" to "); }
    }
    if (to) {
      const st = findStation(from, gaz) || findStation(t.replace(/\bto\b.*$/, ""), gaz);
      const fromSF = /\b(san francisco|sf)\b/.test(from) ? "caltrain:san_francisco" : null;
      return { intent: "trip", from: st ? st.id : fromSF, to };
    }
  }

  // ---- places (category words inside a place name, e.g. "Glen Park", don't count as categories)
  const anchor = findStation(t, gaz);
  const cats = categories(anchor ? t.split(anchor.text).join(" ") : t);
  const countCue = /\b(how many|count of|number of)\b/.test(t);
  if (cats.length && countCue) {
    const nbm = findStation(t, gaz);
    const reg = nbm && nbm.id.startsWith("nb:") && /\bin (the )?[a-z]/.test(t) ? nbm.id.slice(3) : region || "sf";
    return { intent: "count_places", category: cats[0], region: reg };
  }
  if (cats.length && !SORT_WORDS.some(([re]) => re.test(t))) {
    const wm = walkMinutes(t);
    const nearCue = /\b(near|nearby|around|close to|of|from)\b/.test(t);
    let st = nearCue ? findStation(t, gaz) : null;
    if (!st && /\bin (the )?[a-z]/.test(t)) { const s2 = findStation(t, gaz); if (s2 && s2.id.startsWith("nb:")) st = s2; }
    // a named place wins over a category ("city lights bookstore" is one shop), but only
    // when nothing else anchors the query (no walk time, no station, no region)
    if (wm === null && !st && !region) for (const p of gaz.places || []) {
      const n = norm(p.name);
      if (n.split(" ").length >= 2 && n.length >= 8 && t.includes(n.split(" ").slice(0, 2).join(" "))
          && !CATEGORY_WORDS.some(([re]) => re.test(n.split(" ").slice(0, 2).join(" "))))
        return { intent: "search", q: p.name };
    }
    const q = { intent: "find_places", category: cats.length === 1 ? cats[0] : cats };
    if (st) q.near = st.id;
    if (wm !== null) q.walk_min = wm;
    if (!st && region) q.region = region;
    return q;
  }

  // ---- rank areas
  let sort = null;
  for (const [re, s] of SORT_WORDS) if (re.test(t)) { sort = s; break; }
  if (RENT_SUPERLATIVE.test(t) && (!sort || sort[0] !== "rent_median")) sort = ["rent_median", "asc"];
  const filters = [];
  const isStations = /\b(stations|stops)\b/.test(t);
  if (isStations) {
    if (/\bcaltrain\b/.test(t)) filters.push(["system", "=", "caltrain"]);
    if (/\bbart\b/.test(t)) filters.push(["system", "=", "bart"]);
  }
  const walk = walkMinutes(t);
  if (walk !== null && !isStations) {
    if (/\bcaltrain\b/.test(t)) filters.push(["walk_caltrain_min", "<=", walk]);
    else if (/\bbart\b/.test(t)) filters.push(["walk_bart_min", "<=", walk]);
  }
  const rf = rentFilter(t);
  if (rf) filters.push(rf);
  const tmin = isStations || walk === null ? minutesFilters(t) : minutesFilters(t.replace(/\d+\s?min(?:ute)?s?\s?(?:walk|on foot)[^,]*/, ""));
  for (const f of tmin) filters.push(f);

  if (sort || filters.length || /\b(which|where|neighbou?rhoods?|areas?|tracts?)\b/.test(t)) {
    let level = "tract";
    if (isStations) level = "station";
    else if (/\btracts?\b/.test(t)) level = "tract";
    else if (/\bneighbou?rhoods?\b/.test(t) || region === "sf" || (sort && SF_ONLY_SORT.has(sort[0]))) level = "neighborhood";
    const q = { intent: "rank_areas", level };
    if (level === "neighborhood") q.region = "sf";
    if (sort) q.sort = sort;
    if (filters.length) q.filters = filters;
    if (sort || filters.length) return q;
  }

  // ---- fallback: search
  const q = raw.replace(/^\s*(find|show( me)?|where is|locate|go to)\s+/i, "").replace(/[?.!]+$/, "").trim();
  return { intent: "search", q };
}
