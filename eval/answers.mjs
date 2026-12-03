// Run every frozen question through the site's own code (data.js + exec.js) and record answers.
// Two modes per question:
//   structured: the expected parse from questions.yaml -> execute   (is the answer right?)
//   e2e:        parse(text) -> execute                            (does free text get there?)
// Output: eval/results/answers.json. eval/reference.py scores it against independent references.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { prepare } from "../site/js/data.js";
import { execute } from "../site/js/exec.js";
import { parse } from "../site/js/parse.js";
import { aeqdForward, aeqdInverse } from "../site/js/query.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, "site", "data", f), "utf8"));
const D = prepare({ tracts: read("tracts.geojson"), nbs: read("neighborhoods.geojson"), stations: read("stations.geojson"),
  lines: read("transit_lines.geojson"), places: read("places.geojson"), manhattan: read("manhattan_on_sf.geojson"), meta: read("meta.json") });
const questions = JSON.parse(fs.readFileSync(path.join(ROOT, "eval", "questions.json"), "utf8"));
const paraphrases = JSON.parse(fs.readFileSync(path.join(ROOT, "eval", "paraphrases.json"), "utf8"));

// Fixed alias table for the human-written names in questions.yaml (eval-side, not used by the parser).
export const ALIAS = {
  "san francisco caltrain": "caltrain:san_francisco", "embarcadero": "bart:EMBR", "glen park": "bart:GLEN",
  "24th st mission": "bart:24TH", "palo alto caltrain": "stanford", "stanford": "stanford", "downtown berkeley": "berkeley",
};
const al = (s) => (s == null ? s : ALIAS[String(s).toLowerCase()] || s);

function structured(q) {
  const p = JSON.parse(JSON.stringify(q.parse));
  if (p.intent === "trip") { p.from = al(p.from); p.to = al(p.to); }
  if (p.near) p.near = al(p.near);
  return p;
}

function summarize(id, r) {
  const names = (rows, n) => rows.slice(0, n).map((x) => x.neighborhood || x.name);
  switch (r.kind) {
    case "areas": return { kind: r.kind, level: r.level, n: r.rows.length,
      ids: r.rows.map((x) => x.id), names: r.rows.map((x) => x.neighborhood || x.name),
      rows: r.rows.slice(0, 50).map((x) => ({ id: x.id, name: x.neighborhood || x.name, min_stanford: x.min_stanford, min_berkeley: x.min_berkeley,
        value: r.sortField ? x[r.sortField] : null })) };
    case "places": return { kind: r.kind, n: r.rows.length, ids: r.rows.map((x) => x.id), names: r.rows.map((x) => x.curated_name || x.name),
      rows: r.rows.map((x) => ({ id: x.id, name: x.curated_name || x.name, lon: x.lon, lat: x.lat, src: x.src, source_id: x.source_id, cat: x.cat, curated: !!x.curated })) };
    case "count": return { kind: r.kind, n: r.n };
    case "trip": return { kind: r.kind, from: r.from && (r.from.id || r.from.neighborhood), to: r.to, typical: r.typical ?? null, best: r.best ?? null };
    case "plan": return { kind: r.kind, candidates: r.candidates, top: r.ranked.slice(0, 10).map((s) => ({ id: s.row.id, score: s.score, parts: s.parts })) };
    case "lookup": return { kind: r.kind, topic: r.topic, value: r.value };
    case "layer": {
      // Q04: rebuild the overlay the way the browser does (spherical AEQD) at the original centre and at Oakland
      const f = D.geo.manhattan.features[0];
      const [lon0, lat0] = f.properties.center;
      const rebuild = (lon, lat) => f.geometry.coordinates.map((poly) => poly.map((ring) => ring.map(([x, y]) => {
        const [mx, my] = aeqdForward(x, y, lon0, lat0); return aeqdInverse(mx, my, lon, lat); })));
      return { kind: r.kind, layer: r.layer, geometry_type: f.geometry.type, at_sf: rebuild(lon0, lat0), at_oakland: rebuild(-122.27, 37.80) };
    }
    default: return { kind: r.kind, top: r.rows.slice(0, 5).map((x) => ({ name: x.name, kind: x.kind, lon: x.lon, lat: x.lat })) };
  }
}

const out = { built: D.meta.build_date, questions: {} };
for (const q of questions) {
  const sq = structured(q);
  const t0 = performance.now();
  const r = execute(sq, D);
  const ms = performance.now() - t0;
  const pq = parse(q.text, D.gaz);
  const r2 = execute(pq, D);
  out.questions[q.id] = { text: q.text, structured: sq, answer: summarize(q.id, r), ms: Math.round(ms * 10) / 10,
                          parsed: pq, e2e_answer: summarize(q.id, r2) };
}
// paraphrase parses (scored by run_parser.mjs logic inside reference.py)
out.paraphrases = Object.fromEntries(paraphrases.map((p) => [p.id, { text: p.text, parsed: parse(p.text, D.gaz) }]));
fs.mkdirSync(path.join(ROOT, "eval", "results"), { recursive: true });
fs.writeFileSync(path.join(ROOT, "eval", "results", "answers.json"), JSON.stringify(out, null, 1));
console.log(`answers written for ${questions.length} questions; max exec ${Math.max(...Object.values(out.questions).map((x) => x.ms))} ms`);
