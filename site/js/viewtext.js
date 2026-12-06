// The text twin of the map: what the current view shows, as data and as plain text.
// The map canvas is invisible to screen readers and to browser agents reading the accessibility tree,
// so every view also writes this text into the page (#view-text) and returns it from way2bay.describe().
// Pure: no DOM.
import { CAT_LABEL } from "./query.js";
import { fmt } from "./format.js";

const inBox = (b, lon, lat) => !b || (lon >= b[0] && lon <= b[2] && lat >= b[1] && lat <= b[3]);

/** ctx: { D, lensId, lens, metric, metricLabel, level, bounds, cats, filters, selected, home, home2, getaways, waymo, ai, url } */
export function describeView(ctx) {
  const { D, lens, bounds } = ctx;
  const out = { lens: ctx.lensId, title: lens.title, url: ctx.url, filters: ctx.filters || {}, selected: ctx.selected || null };
  if (ctx.metric && (ctx.level === "tract" || ctx.level === "nb")) {
    const rows = (ctx.level === "nb" ? D.neighborhoods : D.tracts).filter((r) => r[ctx.metric] != null && inBox(bounds, r.lon, r.lat));
    const dir = (D.meta.fields[ctx.metric] || {}).better === "low" ? 1 : -1;
    rows.sort((a, b) => dir * (a[ctx.metric] - b[ctx.metric]));
    out.areas = { metric: ctx.metric, label: ctx.metricLabel, n_in_view: rows.length, order: dir === 1 ? "lowest first" : "highest first",
      top: rows.slice(0, 10).map((r) => ({ name: r.neighborhood || r.city, id: r.id, value: r[ctx.metric], text: fmt(r[ctx.metric], (D.meta.fields[ctx.metric] || {}).fmt) })) };
  }
  if (ctx.cats && ctx.cats.length) {
    const want = new Set(ctx.cats);
    const vis = D.places.filter((p) => (want.has(p.cat) || want.has(p.curated_layer)) && inBox(bounds, p.lon, p.lat));
    const by = {};
    for (const p of vis) { const k = p.curated_layer || p.cat; by[k] = (by[k] || 0) + 1; }
    out.places = { n_in_view: vis.length, by_category: by,
      sample: vis.sort((a, b) => (b.fame || 0) - (a.fame || 0)).slice(0, 12).map((p) => ({ name: p.curated_name || p.name, category: CAT_LABEL[p.curated_layer || p.cat] || p.cat, id: p.id })) };
  }
  if (ctx.home) out.home = ctx.home;
  if (ctx.home2) out.home2 = ctx.home2;
  if (ctx.getaways) out.getaways = ctx.getaways;
  if (ctx.waymo) out.waymo = ctx.waymo;
  if (ctx.ai) out.ai_companies = ctx.ai;
  if (ctx.compare) out.compare = ctx.compare;
  if (ctx.frontier) out.frontier = ctx.frontier;
  return out;
}

const min = (v) => (v == null ? "n/a" : `${Math.round(v)} min`);
const usd = (v) => (v == null ? "n/a" : `$${Math.round(v).toLocaleString("en-US")}`);

export function homeLines(h, label = "Home") {
  if (!h) return [];
  const L = [`${label}: ${h.area || "outside the mapped tracts"}${h.city && h.area !== h.city ? ", " + h.city : ""}${h.zip ? " (ZIP " + h.zip + ")" : ""}.`];
  L.push(`Rent: Census median ${usd(h.rent_median)}; HUD 2027 studio ${usd(h.hud_0br)}, 1 bedroom ${usd(h.hud_1br)}.`);
  L.push(`Weekly commute (one Stanford and one Berkeley trip, there and back): ${h.weekly_commute_min == null ? "n/a (no transit time for this tract)" : `${h.weekly_commute_min} min (${(h.weekly_commute_min / 60).toFixed(1)} h)`}; Stanford ${min(h.min_stanford)}, Berkeley ${min(h.min_berkeley)}.`);
  if (h.station) L.push(`Nearest rail: ${h.station.name}, ${h.station.walk_min} min walk.`);
  const e = Object.entries(h.essentials || {}).filter(([, v]) => v);
  if (e.length) L.push("Nearest essentials: " + e.map(([k, v]) => `${k} ${v.name} (${v.walk_min} min walk)`).join("; ") + ".");
  const w = h.within_10_min || {};
  L.push(`Within a 10-minute walk: ${w.cafes ?? "?"} cafés, ${w.bookshops ?? "?"} bookshops${w.restaurants != null ? `, ${w.restaurants} restaurants` : ""}.`);
  if (h.waymo) L.push(`Waymo: ${h.waymo.on_map ? `${h.waymo.city} is on Waymo's service-area map` : `${h.waymo.city || "this place"} is not on Waymo's service-area map`}${h.waymo.evidence_in_tract ? "; Waymo has driven in this tract (CPUC Q3 2026)" : ""}.`);
  if (h.discovery) L.push(`Next discovery: ${h.discovery.name} (${CAT_LABEL[h.discovery.cat] || h.discovery.cat}), ${h.discovery.walk_min} min walk, not yet visited.`);
  return L;
}

/** Plain-text rendering, one line per fact, for the DOM region and for agents that read text. */
export function toLines(d) {
  const L = [`View: ${d.title} (lens ${d.lens}).`];
  const f = Object.entries(d.filters).filter(([, v]) => v != null && v !== "" && !(Array.isArray(v) && !v.length));
  if (f.length) L.push("Filters: " + f.map(([k, v]) => `${k} = ${Array.isArray(v) ? v.join(", ") : v}`).join("; ") + ".");
  if (d.selected) L.push(`Open card: ${d.selected.kind} ${d.selected.name || d.selected.id}.`);
  L.push(...homeLines(d.home, "Home"), ...homeLines(d.home2, "Second home"));
  if (d.areas) {
    L.push(`Areas in view coloured by ${d.areas.label}: ${d.areas.n_in_view}. ${d.areas.order === "lowest first" ? "Lowest" : "Highest"} first:`);
    d.areas.top.forEach((a, i) => L.push(`${i + 1}. ${a.name}: ${a.text}`));
  }
  if (d.places) {
    L.push(`Places in view: ${d.places.n_in_view} (` + Object.entries(d.places.by_category).map(([k, n]) => `${CAT_LABEL[k] || k} ${n}`).join(", ") + ").");
    if (d.places.sample.length) L.push("Including: " + d.places.sample.map((p) => p.name).join(", ") + ".");
  }
  if (d.getaways) {
    L.push(`Getaways shown: ${d.getaways.n} (${d.getaways.scope}), most read about first:`);
    d.getaways.top.forEach((g, i) => L.push(`${i + 1}. ${g.name} (${g.kind}), ${g.km} km${g.from_home ? " from home" : ""}, ${g.views.toLocaleString("en-US")} Wikipedia views in 12 months.`));
  }
  if (d.waymo) {
    L.push(`Waymo service-area map names ${d.waymo.cities.length} cities: ${d.waymo.cities.join(", ")}. Not a street-level boundary.`);
    L.push(`Tracts where a Waymo drove (CPUC collision reports, Jul–Sep 2026): ${d.waymo.evidence_tracts}. Pickup points: ${d.waymo.hubs.join("; ")}.`);
  }
  if (d.ai_companies) {
    L.push(`AI companies matching: ${d.ai_companies.n}. Top by disclosed funding: ` + d.ai_companies.top.map((c) => `${c.name} (${c.funding || "no total"})`).join(", ") + ".");
  }
  if (d.compare) {
    L.push(`Comparing ${d.compare.places.join(", ")}:`);
    d.compare.rows.forEach((r) => L.push(`${r.metric}: ${r.values.map((v, i) => `${d.compare.places[i]} ${v == null ? "n/a" : Math.round(v * 100) / 100}${r.bay_percentile[i] != null ? ` (Bay percentile ${r.bay_percentile[i]})` : ""}`).join("; ")}.`));
  }
  if (d.frontier) {
    L.push(`Rent vs commute frontier to ${d.frontier.target} (${d.frontier.tracts.length} tracts, no other tract is both cheaper and closer):`);
    d.frontier.tracts.forEach((t, i) => L.push(`${i + 1}. ${t.name}, ${t.city}: ${t.minutes} min, $${t.rent.toLocaleString("en-US")}`));
  }
  L.push(`Link to this view: ${d.url}`);
  return L;
}
