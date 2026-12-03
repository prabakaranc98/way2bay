// way2bay query engine. Pure functions over plain objects: no DOM, no map.
// The browser UI and the Node eval (eval/answers.mjs) both run this exact code.

export const TARGETS = {
  stanford: { label: "Stanford", station: "Palo Alto Caltrain" },
  berkeley: { label: "Berkeley", station: "Downtown Berkeley BART" },
  fidi: { label: "FiDi", station: "Montgomery St BART" },
  mtv: { label: "Mountain View", station: "Mountain View Caltrain" },
};

export const WALK = { detour: 1.3, mPerMin: 80 };
export const walkMinutes = (metres) => (metres * WALK.detour) / WALK.mPerMin;
export const walkMetres = (minutes) => (minutes * WALK.mPerMin) / WALK.detour;

export function haversine(lon1, lat1, lon2, lat2) {
  const R = 6371008.8, r = Math.PI / 180;
  const dφ = (lat2 - lat1) * r, dλ = (lon2 - lon1) * r;
  const a = Math.sin(dφ / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dλ / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

// Logical field names (used by the parser and the questions) -> per-level data fields.
const FIELD_ALIAS = {
  neighborhood: { rent_median: "rent_median_wavg", slope_mean: "slope_mean_pct", income_median: "income_median_wavg" },
  tract: { slope_mean: "slope_mean_pct", tech_jobs: "jobs_tech" },
  station: {},
};
export const fieldFor = (level, f) => (FIELD_ALIAS[level] && FIELD_ALIAS[level][f]) || f;

const OPS = {
  "<": (a, b) => a < b, "<=": (a, b) => a <= b, ">": (a, b) => a > b, ">=": (a, b) => a >= b,
  "=": (a, b) => a === b, "!=": (a, b) => a !== b,
};

export function applyFilters(rows, filters = [], level = "tract") {
  return rows.filter((r) => filters.every(([f, op, v]) => {
    const x = r[fieldFor(level, f)];
    return x !== undefined && x !== null && OPS[op](x, v);
  }));
}

/** Rank areas (tracts, neighborhoods or stations). Rows lacking the sort field drop out. */
export function rankAreas(rows, { level = "tract", filters = [], sort = null, limit = null } = {}) {
  let out = applyFilters(rows, filters, level);
  if (sort) {
    const [f, dir] = sort, k = fieldFor(level, f);
    out = out.filter((r) => r[k] !== undefined && r[k] !== null);
    out.sort((a, b) => (dir === "asc" ? a[k] - b[k] : b[k] - a[k]) || String(a.id ?? a.name).localeCompare(String(b.id ?? b.name)));
  }
  return limit ? out.slice(0, limit) : out;
}

/** When nothing passes every filter: rows ranked by total relative overshoot across filters. */
export function nearMisses(rows, filters, level = "tract", limit = 8) {
  const out = [];
  for (const r of rows) {
    let miss = 0, ok = true;
    const fails = [];
    for (const [f, op, v] of filters) {
      const x = r[fieldFor(level, f)];
      if (x === undefined || x === null) { ok = false; break; }
      let over = 0;
      if (op === "<" || op === "<=") over = Math.max(0, x - v);
      else if (op === ">" || op === ">=") over = Math.max(0, v - x);
      else if (x !== v) { ok = false; break; }
      if (over > 0) fails.push(f);
      miss += over / Math.max(Math.abs(v), 1);
    }
    if (ok) out.push({ row: r, miss, fails });
  }
  return out.sort((a, b) => a.miss - b.miss).slice(0, limit);
}

// ---------------------------------------------------------------- planner
export const CRITERIA = {
  rent: { field: "rent_median", better: "low", label: "Rent (ACS median)" },
  stanford: { field: "min_stanford", better: "low", label: "Transit to Stanford" },
  berkeley: { field: "min_berkeley", better: "low", label: "Transit to Berkeley" },
  fidi: { field: "min_fidi", better: "low", label: "Transit to FiDi" },
  mtv: { field: "min_mtv", better: "low", label: "Transit to Mountain View" },
  calm: { field: "calm", better: "high", label: "Calm" },
  culture: { field: "culture_1km", better: "high", label: "Culture within 1 km" },
  flat: { field: "slope_mean_pct", better: "low", label: "Flat (bikeable)" },
  diversity: { field: "diversity", better: "high", label: "Diversity" },
  young: { field: "pct_25_34", better: "high", label: "Aged 25–34" },
};

/**
 * Planner score: score = Σ wᵢ·nᵢ / Σ wᵢ, oriented so 1 is better.
 * v2 (2026-12-03, DECISIONS.md): nᵢ = clip((x − p5) / (p95 − p5), 0, 1) over candidates, and
 * candidates exclude Census special land-use tracts (tract code 98xx) and tracts under 500
 * residents. v1 (plain min-max, no exclusions) put a park tract with 4 subsidized units first.
 * Candidates also need a transit time, must pass the filters, and have every weighted field.
 */
export const PLAN_MIN_POP = 500;
export const isSpecialUseTract = (id) => String(id).slice(5, 7) === "98";
const quantile = (sorted, q) => sorted[Math.min(sorted.length - 1, Math.max(0, Math.round(q * (sorted.length - 1))))];
export function plan(tracts, weights, { filters = [], counties = null, limit = 20 } = {}) {
  const active = Object.entries(weights).filter(([k, w]) => w > 0 && CRITERIA[k]);
  let cand = tracts.filter((t) => t.min_stanford != null && !isSpecialUseTract(t.id) && (t.pop ?? 0) >= PLAN_MIN_POP);
  if (counties) cand = cand.filter((t) => counties.includes(t.county));
  cand = applyFilters(cand, filters, "tract");
  cand = cand.filter((t) => active.every(([k]) => t[CRITERIA[k].field] !== undefined && t[CRITERIA[k].field] !== null));
  const ranges = {};
  for (const [k] of active) {
    const f = CRITERIA[k].field;
    const v = cand.map((t) => t[f]).sort((a, b) => a - b);
    ranges[k] = v.length ? [quantile(v, 0.05), quantile(v, 0.95)] : [0, 0];
  }
  const wsum = active.reduce((s, [, w]) => s + w, 0) || 1;
  const scored = cand.map((t) => {
    const parts = {};
    let s = 0;
    for (const [k, w] of active) {
      const [lo, hi] = ranges[k], f = CRITERIA[k].field;
      let n = hi > lo ? Math.min(1, Math.max(0, (t[f] - lo) / (hi - lo))) : 1;
      if (CRITERIA[k].better === "low") n = 1 - n;
      parts[k] = n;
      s += w * n;
    }
    return { row: t, score: s / wsum, parts };
  });
  scored.sort((a, b) => b.score - a.score || a.row.id.localeCompare(b.row.id));
  return { candidates: cand.length, ranges, ranked: limit ? scored.slice(0, limit) : scored, all: scored };
}

// ---------------------------------------------------------------- places
export const THEMES = {
  culture: { label: "Culture", cats: ["books", "library", "museum", "gallery", "stage", "cinema", "art_shop", "culture", "bookshop_notable"] },
  build: { label: "Build", cats: ["hackerspace", "coworking", "research", "university", "builders", "ai_lab", "company", "campus",
                                  "investor", "big_tech", "startup_hub", "accelerator", "org_hq", "ai_infra", "ai_startup"] },
  outdoors: { label: "Outdoors", cats: ["viewpoint", "peak", "trailhead", "park", "outdoors"] },
  everyday: { label: "Everyday", cats: ["cafe", "market", "community", "climbing", "bike_shop", "food_street", "grocery", "bakery", "grocer_notable"] },
  kindness: { label: "Kindness", cats: ["public_bookcase", "community_garden", "food_bank"] },
  curiosity: { label: "Curiosity", cats: ["artwork", "historic", "attraction", "observatory", "landmark"] },
  move: { label: "Move", cats: ["ferry"] },
  notes: { label: "Area notes", cats: ["calm", "busy", "care"] },
};
export const CAT_LABEL = {
  books: "Bookshop", library: "Library", museum: "Museum", gallery: "Gallery / arts centre", stage: "Theatre / music venue",
  cinema: "Cinema", art_shop: "Art, music & craft shop", hackerspace: "Hackerspace", coworking: "Coworking",
  research: "Research institute", university: "University", builders: "Builder venue", ai_lab: "AI lab", company: "Company",
  campus: "Campus", viewpoint: "Viewpoint", peak: "Summit", trailhead: "Trailhead", park: "Park", outdoors: "Outdoors",
  cafe: "Café", market: "Market", community: "Community centre", climbing: "Climbing", bike_shop: "Bike shop",
  food_street: "Food street", culture: "Culture", calm: "Calmer area", busy: "Busier area", care: "Use more care",
  grocery: "Grocery", bakery: "Bakery / deli", public_bookcase: "Little free library", community_garden: "Community garden",
  food_bank: "Food bank / pantry", artwork: "Public art / mural", historic: "Historic site", attraction: "Attraction",
  observatory: "Observatory", landmark: "Landmark", ferry: "Ferry terminal", investor: "Investor (VC)", big_tech: "Big tech",
  startup_hub: "Startup hub", org_hq: "Organization HQ", ai_infra: "AI infrastructure", ai_startup: "AI-native company", accelerator: "Accelerator", bookshop_notable: "Notable bookshop", grocer_notable: "Notable grocer",
};
export const themeOf = (cat) => Object.keys(THEMES).find((k) => THEMES[k].cats.includes(cat)) || "everyday";

// Composite categories the parser can emit.
const CAT_EXPAND = { builders: ["hackerspace", "builders"], grocery: ["grocery", "grocer_notable"] };

/** Ray-casting point-in-polygon for GeoJSON Polygon / MultiPolygon geometries. */
export function inGeometry(lon, lat, g) {
  const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
  for (const poly of polys) {
    let inside = false;
    poly.forEach((ring, ri) => {
      let c = false;
      for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const [xi, yi] = ring[i], [xj, yj] = ring[j];
        if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) c = !c;
      }
      if (ri === 0) inside = c; else if (c) inside = false; // holes
    });
    if (inside) return true;
  }
  return false;
}

export function findPlaces(places, { category, near = null, walkMin = null, region = null, curatedOnly = false, within = null } = {}) {
  const list = Array.isArray(category) ? category : [category];
  let out;
  if (list.includes("famous")) out = places.filter((p) => p.fame >= 1).sort((a, b) => b.fame - a.fame);
  else {
    const cats = new Set(list.flatMap((c) => CAT_EXPAND[c] || [c]));
    out = places.filter((p) => cats.has(p.cat) || (p.curated_layer && cats.has(p.curated_layer)));
  }
  if (curatedOnly) out = out.filter((p) => p.curated);
  if (region === "sf") out = out.filter((p) => p.in_sf);
  if (within) out = out.filter((p) => inGeometry(p.lon, p.lat, within));
  if (near) {
    const maxM = walkMin != null ? walkMetres(walkMin) : Infinity;
    out = out.map((p) => ({ ...p, dist_m: haversine(near.lon, near.lat, p.lon, p.lat) }))
      .filter((p) => p.dist_m <= maxM)
      .sort((a, b) => a.dist_m - b.dist_m);
  }
  return out;
}

/** Named line features (creeks, trails) with any vertex within maxM of a point; one row per name, nearest first. */
export function nearLines(features, lon, lat, maxM) {
  const best = new Map();
  for (const f of features || []) {
    const n = f.properties.name;
    for (const [x, y] of f.geometry.coordinates) {
      const d = haversine(lon, lat, x, y);
      if (d <= maxM && (!best.has(n) || d < best.get(n).dist_m)) best.set(n, { ...f.properties, dist_m: d, lon: x, lat: y });
    }
  }
  return [...best.values()].sort((a, b) => a.dist_m - b.dist_m);
}

// ---------------------------------------------------------------- search
export const norm = (s) => String(s ?? "").toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g, "")
  .replace(/&/g, " and ").replace(/[^a-z0-9 ]+/g, " ").replace(/\s+/g, " ").trim();

const KIND_RANK = { curated: 0, station: 1, neighborhood: 2, city: 3, place: 4, tract: 5 };

/** entries: [{name, kind, aliases?, ...}] -> best matches for q */
export function search(entries, q, limit = 8) {
  const nq = norm(q);
  if (!nq) return [];
  const words = nq.split(" ");
  const res = [];
  for (const e of entries) {
    let best = -1;
    for (const nm of [e.name, ...(e.aliases || [])]) {
      const n = norm(nm);
      let s = -1;
      if (n === nq) s = 100;
      else if (n.startsWith(nq)) s = 80;
      else if (words.every((w) => n.split(" ").some((t) => t.startsWith(w)))) s = 60;
      else if (n.includes(nq)) s = 40;
      best = Math.max(best, s);
    }
    if (best > 0) res.push({ ...e, _s: best - (KIND_RANK[e.kind] ?? 6) });
  }
  res.sort((a, b) => b._s - a._s || a.name.length - b.name.length);
  return res.slice(0, limit);
}

// ---------------------------------------------------------------- trips
/** Minutes from a station/tract/neighborhood row to a target key; typical and best. */
export function tripTimes(row, target) {
  if (!row) return null;
  return { typical: row[`min_${target}`] ?? null, best: row[`best_${target}`] ?? null };
}

// ---------------------------------------------------------------- aggregates
export function foreignBornShare(tracts, { county }) {
  let fb = 0, tot = 0;
  for (const t of tracts) if (t.county === county && t.pct_foreign_born != null && t.pop) {
    // tract file carries shares; counts were summed in the pipeline for neighborhoods only.
    fb += t.pct_foreign_born * t.pop; tot += t.pop;
  }
  return tot ? fb / tot : null;
}

// ---------------------------------------------------------------- Manhattan at true scale
// Spherical azimuthal-equidistant inverse: local metres (x east, y north) around a centre -> lon/lat.
export function aeqdInverse(x, y, lon0, lat0) {
  const R = 6371008.8, r = Math.PI / 180;
  const rho = Math.hypot(x, y);
  if (rho === 0) return [lon0, lat0];
  const c = rho / R, φ0 = lat0 * r;
  const φ = Math.asin(Math.cos(c) * Math.sin(φ0) + (y * Math.sin(c) * Math.cos(φ0)) / rho);
  const λ = lon0 * r + Math.atan2(x * Math.sin(c), rho * Math.cos(φ0) * Math.cos(c) - y * Math.sin(φ0) * Math.sin(c));
  return [λ / r, φ / r];
}

// Spherical azimuthal-equidistant forward: lon/lat -> local metres around a centre.
export function aeqdForward(lon, lat, lon0, lat0) {
  const R = 6371008.8, r = Math.PI / 180;
  const φ = lat * r, φ0 = lat0 * r, dλ = (lon - lon0) * r;
  const cosc = Math.sin(φ0) * Math.sin(φ) + Math.cos(φ0) * Math.cos(φ) * Math.cos(dλ);
  const c = Math.acos(Math.max(-1, Math.min(1, cosc)));
  const k = c === 0 ? 1 : c / Math.sin(c);
  return [R * k * Math.cos(φ) * Math.sin(dλ), R * k * (Math.cos(φ0) * Math.sin(φ) - Math.sin(φ0) * Math.cos(φ) * Math.cos(dλ))];
}
