// Execute a structured query (from parse.js or the UI) against loaded data.
// Pure: the browser renders the result; eval/answers.mjs scores it. Same code path.
import { rankAreas, fieldFor, findPlaces, plan, search, tripTimes, haversine, TARGETS, nearLines, walkMetres } from "./query.js";

/**
 * D = { tracts, neighborhoods, stations, places, meta, searchEntries,
 *       stationsById, neighborhoodsByName }
 * rows are plain property objects; places/stations/neighborhoods carry lon/lat.
 */
export function resolveAnchor(id, D) {
  if (!id) return null;
  if (id.startsWith("nb:")) return D.neighborhoodsByName[id.slice(3)] || null;
  return D.stationsById[id] || null;
}

export function execute(q, D) {
  switch (q.intent) {
    case "rank_areas": {
      const level = q.level || "tract";
      const rows = level === "neighborhood" ? D.neighborhoods : level === "station" ? D.stations : D.tracts;
      const out = rankAreas(rows, { level, filters: q.filters || [], sort: q.sort || null });
      return { kind: "areas", level, rows: out, sortField: q.sort ? fieldFor(level, q.sort[0]) : null,
               sortDir: q.sort ? q.sort[1] : null, filters: q.filters || [] };
    }
    case "find_places": {
      const near = resolveAnchor(q.near, D);
      const cat = [].concat(q.category)[0];
      if ((cat === "creek" || cat === "trail") && D.lines) {
        const fcs = cat === "creek" ? D.lines.creeks : D.lines.trails;
        const rows = near ? nearLines(fcs.features, near.lon, near.lat, walkMetres(q.walk_min ?? 15)) : [];
        return { kind: "lines", rows, near, walkMin: q.walk_min ?? 15, category: cat };
      }
      // a neighborhood anchor without a walk time means "inside that neighborhood"
      const within = q.near && q.near.startsWith("nb:") && q.walk_min == null ? D.nbGeom[q.near.slice(3)] : null;
      const rows = findPlaces(D.places, { category: q.category, near: within ? null : near, walkMin: q.walk_min ?? null,
                                         region: q.region || null, within });
      return { kind: "places", rows, near, within: !!within, walkMin: q.walk_min ?? null, category: q.category };
    }
    case "count_places": {
      const reg = q.region || null, nbg = reg && reg !== "sf" ? D.nbGeom[reg] : null;
      const rows = findPlaces(D.places.filter((p) => p.src === "osm"), { category: q.category, region: nbg ? null : reg, within: nbg });
      return { kind: "count", n: rows.length, rows, category: q.category, region: reg };
    }
    case "trip": {
      const from = resolveAnchor(q.from, D);
      const t = tripTimes(from, q.to);
      return { kind: "trip", from, to: q.to, toLabel: TARGETS[q.to]?.label, ...(t || {}) };
    }
    case "plan":
      return { kind: "plan", ...plan(D.tracts, q.weights || {}, { filters: q.filters || [], counties: q.counties || null }) };
    case "layer":
      return { kind: "layer", layer: q.layer };
    case "tools":
      return { kind: "tools", value: D.tools || null };
    case "lookup":
      return { kind: "lookup", topic: q.topic, ...lookup(q, D) };
    case "search":
    default:
      return { kind: "search", rows: search(D.searchEntries, q.q || "") };
  }
}

function lookup(q, D) {
  const m = D.meta;
  if (q.topic === "scale") return { value: m.scale };
  if (q.topic === "highest_point") {
    const hp = m.sf_highest_point;
    const peaks = D.places.filter((p) => p.cat === "peak" || (p.curated && p.cat === "outdoors"));
    let best = null;
    for (const p of peaks) {
      const d = haversine(hp.lon, hp.lat, p.lon, p.lat);
      if (!best || d < best.d) best = { name: p.name, d };
    }
    return { value: { ...hp, name: best && best.d < 400 ? best.name : null, name_dist_m: best ? Math.round(best.d) : null } };
  }
  if (q.topic === "studio_snapshot") {
    const want = (q.places || []).map((s) => s.toLowerCase());
    const rows = m.snapshot_rents.rows.filter((r) => !want.length || want.includes(r.place.toLowerCase()));
    return { value: { ...m.snapshot_rents, rows } };
  }
  if (q.topic === "foreign_born") {
    const rows = (q.places || []).map((p) => {
      const county = p.replace(/ County$/, "");
      let fb = 0, tot = 0;
      for (const t of D.tracts) if (t.county === county && t.n_foreign_born != null && t.pop) { fb += t.n_foreign_born; tot += t.pop; }
      return { place: p, share: tot ? fb / tot : null, foreign_born: fb, population: tot };
    });
    return { value: rows };
  }
  if (q.topic === "rooms") {
    const want = (q.places || []).map((s) => s.toLowerCase());
    const rows = (m.rooms_cities || []).filter((r) => !want.length || want.includes(r.city.toLowerCase()));
    const snap = Object.fromEntries(m.snapshot_rents.rows.map((r) => [r.place.replace(" (citywide)", "").replace(/^The /, ""), r]));
    return { value: rows.map((r) => ({ ...r, zumper_studio: snap[r.city]?.studio ?? null, zumper_all_beds: snap[r.city]?.all_beds ?? null })),
             bedrooms: q.bedrooms ?? null, snapshot: m.snapshot_rents };
  }
  if (q.topic === "tech_jobs") {
    const rows = (q.places || []).map((p) => {
      const county = p.replace(/ County$/, "");
      let jobs = 0, all = 0;
      for (const t of D.tracts) if (t.county === county) { jobs += t.jobs_tech || 0; all += t.jobs_total || 0; }
      return { place: p, tech_jobs: jobs, all_jobs: all };
    });
    return { value: rows };
  }
  if (q.topic === "facts") return { value: D.stories ? D.stories.facts : [] };
  if (q.topic === "mobility") return { value: D.mobility || null };
  return { value: null };
}
