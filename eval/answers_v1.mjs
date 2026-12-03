// v1 frozen questions -> answers via the site's own code (data.js + exec.js + parse.js).
// Output: eval/results/answers_v1.json, scored by eval/reference_v1.py.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { prepare } from "../site/js/data.js";
import { execute } from "../site/js/exec.js";
import { parse } from "../site/js/parse.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (f) => { const p = path.join(ROOT, "site", "data", f); return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf8")) : null; };
const D = prepare({ tracts: read("tracts.geojson"), nbs: read("neighborhoods.geojson"), stations: read("stations.geojson"),
  lines: read("transit_lines.geojson"), places: read("places.geojson"), manhattan: read("manhattan_on_sf.geojson"), meta: read("meta.json"),
  rooms: read("rooms.geojson"), corridors: read("corridors.geojson"), bikeshare: read("bikeshare.geojson"),
  stories: read("stories.json"), mobility: read("mobility.json"), tools: read("tools.json") });
const Q = JSON.parse(fs.readFileSync(path.join(ROOT, "eval", "questions_v1.json"), "utf8"));
const ALIAS = { "north beach": "nb:North Beach", "glen park": "bart:GLEN", "downtown berkeley": "bart:DBRK" };

function structured(q) {
  const p = JSON.parse(JSON.stringify(q.parse));
  if (p.near) p.near = ALIAS[String(p.near).toLowerCase()] || p.near;
  return p;
}
function summarize(r) {
  if (r.kind === "areas") return { kind: r.kind, ids: r.rows.map((x) => x.id), names: r.rows.map((x) => x.neighborhood || x.name) };
  if (r.kind === "places") return { kind: r.kind, n: r.rows.length, ids: r.rows.map((x) => x.id), names: r.rows.map((x) => x.curated_name || x.name),
    rows: r.rows.slice(0, 50).map((x) => ({ id: x.id, name: x.name, fame: x.fame ?? null, lon: x.lon, lat: x.lat })) };
  if (r.kind === "count") return { kind: r.kind, n: r.n };
  if (r.kind === "lookup") return { kind: r.kind, topic: r.topic, value: r.value };
  if (r.kind === "tools") return { kind: r.kind, n: r.value?.tools?.length ?? 0 };
  if (r.kind === "layer") return { kind: r.kind, layer: r.layer };
  if (r.kind === "search") return { kind: r.kind, top: r.rows.slice(0, 3).map((x) => ({ name: x.name, kind: x.kind })) };
  return { kind: r.kind };
}
const out = { built: D.meta.build_date, questions: {}, tools: [] };
for (const q of Q) {
  const sq = structured(q);
  out.questions[q.id] = { text: q.text, structured: sq, answer: summarize(execute(sq, D)), parsed: parse(q.text, D.gaz) };
}
// V05 profile content: the neighborhood type shown for the Inner Sunset
out.questions.V05.type_shown = D.neighborhoodsByName["Inner Sunset"]?.type_name ?? null;
// V13: every tool example must execute and return something non-empty
for (const t of D.tools?.tools || []) {
  let ok = false, err = null;
  try {
    const r = execute(t.example, D);
    ok = !!r && ((r.rows && r.rows.length > 0) || r.n > 0 || r.value != null || r.typical != null || (r.ranked && r.ranked.length > 0));
  } catch (e) { err = String(e); }
  out.tools.push({ name: t.name, ok, err, has_schema: !!t.input_schema });
}
fs.mkdirSync(path.join(ROOT, "eval", "results"), { recursive: true });
fs.writeFileSync(path.join(ROOT, "eval", "results", "answers_v1.json"), JSON.stringify(out, null, 1));
console.log(`v1 answers for ${Q.length} questions; tools ${out.tools.filter((t) => t.ok).length}/${out.tools.length} ok`);
