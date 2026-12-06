// Side-by-side comparison of any places: cities, SF neighborhoods, tracts, your home. Pure: no DOM.
// Percentile = share of Bay tracts with population >= 500 (special-use excluded) that have a lower value
// (eval/questions_v3.yaml). City values come from data/cities.json (built from the same tracts).
export const COMPARE_METRICS = [
  { key: "rent_median", label: "Median rent, all renters (Census)", fmt: "usd", better: "low" },
  { key: "hud_0br", label: "Studio fair-market rent (HUD 2027)", fmt: "usd", better: "low", noPct: true },
  { key: "min_stanford", label: "Transit to Stanford", fmt: "min", better: "low" },
  { key: "min_berkeley", label: "Transit to Berkeley", fmt: "min", better: "low" },
  { key: "walk15", label: "Everyday life within 15 min (of 8)", fmt: "num", better: "high" },
  { key: "pct_liq_high", label: "High liquefaction ground", fmt: "pct", better: "low" },
  { key: "pct_fill", label: "Built on artificial fill", fmt: "pct", better: "low" },
  { key: "pct_pre1940", label: "Homes built before 1940", fmt: "pct" },
  { key: "pop_density", label: "People per km²", fmt: "int" },
  { key: "pct_foreign_born", label: "Born outside the US", fmt: "pct" },
  { key: "pct_tree", label: "Tree cover", fmt: "pct", better: "high" },
  { key: "slope_mean_pct", label: "Mean slope", fmt: "pctpt", better: "low" },
];

const refCache = new WeakMap();
function reference(D) {
  if (refCache.has(D)) return refCache.get(D);
  const ref = D.tracts.filter((t) => (t.pop || 0) >= 500 && String(t.id).slice(5, 7) !== "98");
  const sorted = {};
  for (const m of COMPARE_METRICS) sorted[m.key] = ref.map((t) => t[m.key]).filter((v) => v != null).sort((a, b) => a - b);
  refCache.set(D, sorted);
  return sorted;
}

/** Share of reference tracts with a strictly lower value (0-1), or null. */
export function percentile(D, key, v) {
  const s = reference(D)[key];
  if (v == null || !s || !s.length) return null;
  let lo = 0, hi = s.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (s[mid] < v) lo = mid + 1; else hi = mid; }
  return lo / s.length;
}

/** Values of one item. kind: city | neighborhood | tract | home. home items carry their summary. */
export function itemValues(D, item) {
  if (item.kind === "city") {
    const c = D.cities?.cities?.[item.id];
    return c ? { name: item.id, sub: `${c.county} County · ${c.pop.toLocaleString("en-US")} people`, ...c } : null;
  }
  if (item.kind === "neighborhood") {
    const n = D.neighborhoodsByName[item.id];
    return n ? { name: item.id, sub: "San Francisco neighborhood", ...n, rent_median: n.rent_median_wavg ?? n.rent_median } : null;
  }
  if (item.kind === "tract") {
    const t = D.tractsById[item.id];
    return t ? { name: t.neighborhood || t.city, sub: `${t.name}, ${t.city}`, ...t } : null;
  }
  if (item.kind === "home" && item.summary) {
    const h = item.summary, t = D.tractsById[h.tract] || {};
    return { ...t, name: item.label || "Home", sub: `${h.area || ""}${h.city && h.city !== h.area ? ", " + h.city : ""}`, hud_0br: h.hud_0br };
  }
  return null;
}

export function compareRows(D, items) {
  const cols = items.map((it) => ({ item: it, v: itemValues(D, it) })).filter((c) => c.v);
  const rows = COMPARE_METRICS.map((m) => ({
    ...m,
    cells: cols.map((c) => { const value = c.v[m.key] ?? null; return { value, pct: m.noPct ? null : percentile(D, m.key, value) }; }),
  })).filter((r) => r.cells.some((c) => c.value != null));
  for (const r of rows) {  // mark the best value when the metric has a direction and values differ
    if (!r.better) continue;
    const vals = r.cells.map((c) => c.value).filter((v) => v != null);
    if (new Set(vals).size < 2) continue;
    const best = r.better === "low" ? Math.min(...vals) : Math.max(...vals);
    r.cells.forEach((c) => { c.best = c.value === best; });
  }
  return { cols: cols.map((c) => ({ ...c.item, name: c.v.name, sub: c.v.sub })), rows };
}

export const PRESETS = [
  { label: "SF · Oakland · Berkeley · Palo Alto", items: ["San Francisco", "Oakland", "Berkeley", "Palo Alto"].map((id) => ({ kind: "city", id })) },
  { label: "Peninsula: Redwood City · San Mateo · Mountain View", items: ["Redwood City", "San Mateo", "Mountain View"].map((id) => ({ kind: "city", id })) },
  { label: "SF: Marina · Mission · Sunset", items: ["Marina", "Mission", "Sunset/Parkside"].map((id) => ({ kind: "neighborhood", id })) },
];
