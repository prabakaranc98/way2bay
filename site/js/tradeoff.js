// Rent vs commute: every lived-in tract, and the frontier where no tract is both cheaper and closer.
// Pure: no DOM (the SVG string is built here so Node tests and the page draw the same thing).
// Definition frozen in eval/questions_v3.yaml.
import { escapeHtml as h } from "./format.js";

/** rent: "rent_median" (Census, all renters; the frozen definition) or "hud_0br" (HUD studio rent of the tract's ZIP,
 *  closer to what a newcomer pays; needs zipOf(tract) -> ZIP properties). */
export function tradeoffPoints(tracts, target, { rent = "rent_median", zipOf = null } = {}) {
  const k = `min_${target}`;
  const y = (t) => rent === "hud_0br" ? (zipOf ? zipOf(t)?.hud_0br ?? null : null) : t.rent_median;
  return tracts.filter((t) => (t.pop || 0) >= 500 && String(t.id).slice(5, 7) !== "98" && t[k] != null)
    .map((t) => ({ id: t.id, x: t[k], y: y(t), name: t.neighborhood || t.city, city: t.city, tract: t.name, lon: t.lon, lat: t.lat }))
    .filter((p) => p.y != null);
}

/** Pareto frontier (minimise both): sort by minutes, keep a point when its rent is below every faster point's. */
export function frontier(points) {
  const s = [...points].sort((a, b) => a.x - b.x || a.y - b.y);
  const out = [];
  let best = Infinity;
  for (const p of s) {
    if (p.y < best) { out.push(p); best = p.y; }
  }
  // drop points tied on both values with one already kept (they are not strictly better anywhere)
  return out;
}

/** SVG markup. Dense context dots are gray; the frontier is the one mark (fern), joined by a step line. */
export function tradeoffSVG(points, front, { w = 340, hgt = 250, xLabel = "minutes", colors }) {
  const pad = { l: 46, r: 10, t: 10, b: 32 };
  const xs = points.map((p) => p.x), ys = points.map((p) => p.y);
  const x0 = 0, x1 = Math.ceil(Math.max(...xs) / 30) * 30;
  const y0 = Math.floor(Math.min(...ys) / 500) * 500, y1 = Math.ceil(Math.max(...ys) / 500) * 500;
  const X = (v) => pad.l + ((v - x0) / (x1 - x0)) * (w - pad.l - pad.r);
  const Y = (v) => hgt - pad.b - ((v - y0) / (y1 - y0)) * (hgt - pad.t - pad.b);
  const xt = []; for (let v = x0; v <= x1; v += 30) xt.push(v);
  const yt = []; const ystep = (y1 - y0) / 500 > 6 ? 1000 : 500; for (let v = y0; v <= y1; v += ystep) yt.push(v);
  const grid = yt.map((v) => `<line x1="${pad.l}" x2="${w - pad.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${colors.grid}" stroke-width="1"/>
    <text x="${pad.l - 6}" y="${Y(v) + 4}" text-anchor="end" class="ax">$${(v / 1000).toFixed(v % 1000 ? 1 : 0)}k</text>`).join("")
    + xt.map((v) => `<text x="${X(v)}" y="${hgt - pad.b + 16}" text-anchor="middle" class="ax">${v}</text>`).join("");
  const dots = points.map((p) => `<circle cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="2.2" fill="${colors.other}" fill-opacity=".45"/>`).join("");
  let step = "";
  front.forEach((p, i) => { step += i ? ` H${X(p.x).toFixed(1)} V${Y(p.y).toFixed(1)}` : `M${X(p.x).toFixed(1)} ${Y(p.y).toFixed(1)}`; });
  const fdots = front.map((p) => `<circle cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="4" fill="${colors.mark}" stroke="${colors.surface}" stroke-width="2" data-id="${h(p.id)}"/>`).join("");
  const svg = `<svg viewBox="0 0 ${w} ${hgt}" width="100%" role="img" aria-label="Rent versus ${h(xLabel)} for ${points.length} tracts; ${front.length} on the frontier (listed below)">
    ${grid}<line x1="${pad.l}" x2="${w - pad.r}" y1="${hgt - pad.b}" y2="${hgt - pad.b}" stroke="${colors.axis}" stroke-width="1"/>
    <text x="${(pad.l + w - pad.r) / 2}" y="${hgt - 4}" text-anchor="middle" class="ax">${h(xLabel)}</text>
    ${dots}<path d="${step}" fill="none" stroke="${colors.mark}" stroke-width="2" stroke-linejoin="round"/>${fdots}
    <g class="hover-ring" visibility="hidden"><circle r="7" fill="none" stroke="${colors.ink}" stroke-width="1.5"/></g></svg>`;
  return { svg, X, Y, pad, w, hgt };
}
