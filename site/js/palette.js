// One box for everything (the ⌘K pattern): places, lenses, actions and questions.
// Pure: returns ranked results; app.js renders them and runs the chosen one.
//   "glen park"            -> open the Glen Park card
//   "home 24th st mission" -> set the home base there
//   "compare berkeley"     -> set a second home to compare
//   "getaways", "waymo"    -> switch lens
//   anything longer        -> ask the map (rule-based parser)
import { search, norm } from "./query.js";

export const ACTIONS = [
  { id: "share", label: "Copy link to this view", words: ["share", "copy link", "link"] },
  { id: "mybay", label: "Open My Bay (home, journal, compare)", words: ["my bay", "journal", "home base", "memories"] },
  { id: "text", label: "Show this view as text", words: ["text", "table", "describe", "read"] },
  { id: "theme", label: "Switch light / dark", words: ["dark", "light", "theme"] },
  { id: "clear-home", label: "Clear home base", words: ["clear home", "remove home"] },
  { id: "tour", label: "Take the 60-second tour", words: ["tour", "guide", "highlights"] },
  { id: "about", label: "What is this?", words: ["about", "help", "what is this"] },
];

const PREFIX = [["set home ", "home"], ["home ", "home"], ["compare with ", "compare"], ["compare ", "compare"]];

/** ctx: { entries, lenses: [{id,label,group}], getaways: [...]|null, companies: [...]|null, hasHome } */
export function paletteResults(ctx, text, limit = 9) {
  const raw = String(text || "").trim();
  const t = norm(raw);
  if (!t) return [];
  let mode = "open", q = t;
  for (const [p, m] of PREFIX) if (t.startsWith(p)) { mode = m; q = t.slice(p.length).trim(); break; }
  const out = [];
  const words = raw.split(/\s+/).length;
  if (mode !== "open") {
    for (const e of search(ctx.entries, q, 6)) out.push({ type: mode, label: `${mode === "home" ? "Set home" : "Compare with home"}: ${e.name}`, sub: e.kind, entry: e, strong: true });
    return out.slice(0, limit);
  }
  for (const l of ctx.lenses) {
    const n = norm(l.label);
    if (n === t || (t.length >= 3 && n.startsWith(t))) out.push({ type: "lens", label: `Lens: ${l.label}`, sub: l.group, id: l.id, strong: n === t });
  }
  for (const a of ACTIONS) {
    if (a.words.some((w) => w === t || (t.length >= 4 && w.startsWith(t)))) out.push({ type: "action", label: a.label, sub: "action", id: a.id, strong: a.words.includes(t) });
  }
  if (words <= 5) {
    // an exact area name (neighborhood, city, station) beats a place or note that shares it: "Glen Park" opens the neighborhood
    const hits = search(ctx.entries, t, 6).sort((a, b) => ((norm(b.name) === t && ["neighborhood", "city"].includes(b.kind)) - (norm(a.name) === t && ["neighborhood", "city"].includes(a.kind))));
    for (const e of hits) out.push({ type: "open", label: e.name, sub: e.kind === "place" || e.kind === "curated" ? (e.cat || "place") : e.kind, entry: e, strong: e._s >= 75 });
    for (const g of (ctx.getaways || [])) if (norm(g.name).includes(t) && t.length >= 3) out.push({ type: "getaway", label: g.name, sub: `getaway · ${g.kind}`, id: g.id, strong: norm(g.name) === t });
    for (const c of (ctx.companies || [])) if (t.length >= 3 && norm(c.name).startsWith(t)) out.push({ type: "company", label: c.name, sub: "AI company", id: c.id, strong: norm(c.name) === t });
  }
  const res = out.slice(0, limit - 1);
  res.push({ type: "ask", label: `Ask the map: “${raw}”`, sub: "question", text: raw, strong: words > 4 });
  // Enter runs the first row: a strong match if there is one, else the question goes to the parser
  // (keeps "murals in the Mission" working). Sort is stable, so ties keep lens > action > place order.
  const askFirst = words > 4 || !res.some((r) => r.strong && r.type !== "ask");
  res.sort((a, b) => askFirst ? (b.type === "ask") - (a.type === "ask") : (b.strong && b.type !== "ask") - (a.strong && a.type !== "ask"));
  return res;
}
