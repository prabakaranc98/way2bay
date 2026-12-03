// v1.1 (Nature) answers via the site's own code: exec.js line queries + shipped land-cover data.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { prepare } from "../site/js/data.js";
import { execute } from "../site/js/exec.js";
import { parse } from "../site/js/parse.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, "site", "data", f), "utf8"));
const D = prepare({ tracts: read("tracts.geojson"), nbs: read("neighborhoods.geojson"), stations: read("stations.geojson"),
  lines: read("transit_lines.geojson"), places: read("places.geojson"), manhattan: read("manhattan_on_sf.geojson"), meta: read("meta.json") });
D.lines = { creeks: read("creeks.geojson"), trails: read("trails.geojson") };
const lc = read("landcover.json");
const out = {};
const n01 = execute({ intent: "find_places", category: "creek", near: "bart:GLEN", walk_min: (1500 * 1.3) / 80 }, D);
out.N01 = { names: n01.rows.map((r) => r.name), parsed: parse("Creeks near Glen Park BART", D.gaz) };
const nbs = D.neighborhoods.filter((n) => n.pct_tree != null).sort((a, b) => b.pct_tree - a.pct_tree);
out.N02 = { top: nbs[0].neighborhood, top3: nbs.slice(0, 3).map((n) => [n.neighborhood, n.pct_tree]) };
out.N03 = { shares: { tree: lc.bay_shares.tree, grass: lc.bay_shares.grass, shrub: lc.bay_shares.shrub } };
const n04 = execute({ intent: "find_places", category: "trail", near: "bart:GLEN", walk_min: 15 }, D);
out.N04 = { names: n04.rows.map((r) => r.name), parsed: parse("Named trails within a 15 minute walk of Glen Park BART", D.gaz) };
fs.writeFileSync(path.join(ROOT, "eval", "results", "answers_v1_1.json"), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ N01: out.N01.names, N02: out.N02.top3, N03: out.N03.shares, N04: out.N04.names.slice(0, 12), parse01: out.N01.parsed, parse04: out.N04.parsed }));
