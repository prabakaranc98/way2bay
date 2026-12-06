// Number formatting shared by the UI and the eval. Pure, no DOM.

const nf0 = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const nf1 = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });

export function fmt(v, kind, { capped = false } = {}) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  switch (kind) {
    case "usd": return "$" + nf0.format(v) + (capped ? "+" : "");
    case "pct": return (v * 100 < 10 ? nf1.format(v * 100) : nf0.format(v * 100)) + "%";
    case "pctpt": return nf1.format(v) + "%";
    case "min": return nf0.format(v) + " min";
    case "idx": return v.toFixed(2);
    case "int": return nf0.format(v);
    case "m": return nf0.format(v) + " m (" + nf0.format(v * 3.28084) + " ft)";
    case "num": return nf1.format(v);
    case "text": return String(v);
    case "year": return v <= 1938 ? "1939 or earlier" : String(v);  // ACS codes "1939 or earlier" as 1938
    default: return String(v);
  }
}

export const SOURCE_SHORT = {
  acs: "ACS 2020–24",
  gtfs: "GTFS, wkday 8–10am",
  sfpd: "SFPD, 12 mo",
  osm: "OpenStreetMap",
  terrain: "USGS 3DEP",
  trees: "DataSF trees",
  derived: "way2bay",
  usgs_liq: "USGS 2006 / 2000",
  cgs: "Calif. Geological Survey",
  zumper: "Zumper, hand-read",
  curated: "Owner's notes",
  hud: "HUD FY2027",
  lodes: "LODES 2023",
  wikidata: "Wikidata",
  wikipedia: "Wikipedia",
  gbfs: "Bay Wheels",
  cpuc: "CPUC Q3 2026",
  tiger: "Census TIGER",
  worldcover: "ESA WorldCover",
};

export function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
