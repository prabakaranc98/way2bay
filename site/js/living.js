// A home base: what living at one point means day to day. Pure: no DOM, shared with tests and agents.
// Definitions are frozen in eval/questions_v2.yaml (weekly commute, essentials, walk minutes).
import { haversine, walkMinutes, inGeometry } from "./query.js";

export const ESSENTIALS = [
  ["grocery", "Grocery"], ["pharmacy", "Pharmacy"], ["laundry", "Laundry"], ["gym", "Gym"],
  ["hardware", "Hardware store"], ["post", "Post office"], ["shopping", "Shopping"],
];
export const ESSENTIAL_LABEL = Object.fromEntries([...ESSENTIALS, ["restaurant", "Restaurant"]]);

function bboxOf(g) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  const walk = (c) => { if (typeof c[0] === "number") { w = Math.min(w, c[0]); e = Math.max(e, c[0]); s = Math.min(s, c[1]); n = Math.max(n, c[1]); } else c.forEach(walk); };
  walk(g.coordinates);
  return [w, s, e, n];
}
function featureAt(fc, lon, lat) {
  if (!fc) return null;
  for (const f of fc.features) {
    const b = f._bbox || (f._bbox = bboxOf(f.geometry));
    if (lon < b[0] || lon > b[2] || lat < b[1] || lat > b[3]) continue;
    if (inGeometry(lon, lat, f.geometry)) return f.properties;
  }
  return null;
}
export const tractAt = (D, lon, lat) => featureAt(D.geo.tracts, lon, lat);
export const zipAt = (D, lon, lat) => featureAt(D.geo.rooms, lon, lat);

export function nearest(points, lon, lat, pred = () => true) {
  let best = null;
  for (const p of points) {
    if (!pred(p)) continue;
    const d = haversine(lon, lat, p.lon, p.lat);
    if (!best || d < best.d) best = { p, d };
  }
  return best && { id: best.p.id, name: best.p.curated_name || best.p.name, lon: best.p.lon, lat: best.p.lat, cat: best.p.cat,
                   sub: best.p.sub, dist_m: Math.round(best.d), walk_min: Math.round(walkMinutes(best.d)) };
}

const countWithin = (points, lon, lat, minutes, pred) =>
  points.reduce((n, p) => n + (pred(p) && walkMinutes(haversine(lon, lat, p.lon, p.lat)) <= minutes ? 1 : 0), 0);

/** Everything the home card shows. `living` = points from living.geojson (may be null until loaded). */
export function homeSummary(D, living, waymo, lon, lat) {
  const t = tractAt(D, lon, lat), z = zipAt(D, lon, lat);
  const st = nearest(D.stations, lon, lat);
  const out = {
    point: [lon, lat],
    area: t ? (t.neighborhood || t.city) : null, tract: t ? t.id : null, city: t ? t.city : null, county: t ? t.county : null,
    rent_median: t?.rent_median ?? null, hud_0br: z?.hud_0br ?? null, hud_1br: z?.hud_1br ?? null, zip: z?.zip ?? null,
    min_stanford: t?.min_stanford ?? null, min_berkeley: t?.min_berkeley ?? null,
    weekly_commute_min: t && t.min_stanford != null && t.min_berkeley != null ? Math.round((t.min_stanford + t.min_berkeley) * 2) : null,
    slope_mean_pct: t?.slope_mean_pct ?? null, calm: t?.calm ?? null, type_name: t?.type_name ?? null,
    station: st && { id: st.id, name: st.name, walk_min: st.walk_min },
    essentials: {}, within_10_min: {},
  };
  if (living) for (const [cat] of ESSENTIALS) out.essentials[cat] = nearest(living, lon, lat, (p) => p.cat === cat);
  const cafe = (p) => p.cat === "cafe", books = (p) => p.cat === "books" || p.curated_layer === "bookshop_notable";
  out.within_10_min = {
    cafes: countWithin(D.places, lon, lat, 10, cafe), bookshops: countWithin(D.places, lon, lat, 10, books),
    restaurants: living ? countWithin(living, lon, lat, 10, (p) => p.cat === "restaurant") : null,
  };
  if (waymo) {
    const city = out.city || null;
    out.waymo = { city, on_map: !!city && waymo.cities.includes(city), evidence_in_tract: !!(t && waymo.evidence[t.id]) };
  }
  return out;
}
