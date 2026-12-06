// My Bay: the home base, a second home to compare, and the journal. HTML renderers only (no DOM access);
// app.js wires the events. Everything personal stays in this browser.
import { fmt, escapeHtml as h } from "./format.js";
import { CAT_LABEL } from "./query.js";
import { ESSENTIALS, ESSENTIAL_LABEL } from "./living.js";

const hrs = (m) => (m == null ? "n/a" : m >= 60 ? `${Math.floor(m / 60)} h ${String(Math.round(m % 60)).padStart(2, "0")} min` : `${Math.round(m)} min`);
const usd = (v) => (v == null ? "n/a" : fmt(v, "usd"));
const fly = (p, z = 16) => (p ? `data-fly="${p.lon},${p.lat},${z}"` : "");

/** Compact strip under the tabs, visible in every tab once a home is set. */
export function homeBar(home) {
  if (!home) return "";
  const w = home.waymo;
  return `<div class="homebar" role="region" aria-label="Home base">
    <button class="linkish homebar-main" data-act="mybay"><b>Home</b> · ${h(home.area || "here")}</button>
    <span>studio ${usd(home.hud_0br)}</span>
    <span title="One Stanford and one Berkeley trip a week, there and back">week ${hrs(home.weekly_commute_min)}</span>
    ${w ? `<span title="${w.on_map ? "On Waymo's service-area map" : "Not on Waymo's service-area map"}">Waymo ${w.on_map ? "yes" : "no"}</span>` : ""}
    <button class="x" data-act="clear-home" aria-label="Clear home base">×</button>
  </div>`;
}

function essentialsList(home) {
  const rows = ESSENTIALS.map(([k, label]) => {
    const e = home.essentials?.[k];
    return e ? `<li ${fly(e)}><span class="n">·</span><span>${h(label)} <span class="muted">${h(e.name)}</span></span><span class="v">${e.walk_min} min</span></li>` : "";
  }).join("");
  return rows ? `<ul class="list">${rows}</ul>` : `<p class="note">Loading groceries, pharmacies, laundries and gyms…</p>`;
}

export function homeCard(home, { discovery = null, journal = null } = {}) {
  if (!home) return `<div class="empty-home">
      <p class="blurb">Pick a home base to see what living there means day to day: rent, your weekly trips to Stanford and Berkeley, the nearest grocery, pharmacy, laundry and gym, and a place worth discovering.</p>
      <p class="note">Type <kbd>home</kbd> and a place in the search box (for example <i>home Glen Park</i>), use “Set as home” on any card, or</p>
      <button class="primary" data-act="home-center">Use the map centre as home</button></div>`;
  const w = home.within_10_min || {};
  const disc = discovery ? `<div class="discovery" ${fly(discovery)}>
      <div class="kicker">Next discovery</div><b>${h(discovery.name)}</b> <span class="muted">${h(CAT_LABEL[discovery.cat] || discovery.cat)} · ${discovery.walk_min} min walk · not visited yet</span>
      <div class="actions"><button data-open="place|${h(discovery.id)}">Open</button><button data-mark="been|${h(discovery.id)}">Been there</button></div></div>` : "";
  return `<h2 class="home-title">${h(home.area || "Home")}</h2>
    <div class="kicker">${h(home.city || "")}${home.zip ? " · ZIP " + h(home.zip) : ""}${home.type_name ? " · " + h(home.type_name) : ""}</div>
    <div class="stat-row">
      <div class="stat"><span class="k">Studio (HUD 2027)</span><b>${usd(home.hud_0br)}</b><span class="s">1BR ${usd(home.hud_1br)}</span></div>
      <div class="stat"><span class="k">Your week on transit</span><b>${hrs(home.weekly_commute_min)}</b><span class="s">Stanford ${hrs(home.min_stanford)} · Berkeley ${hrs(home.min_berkeley)}, each way</span></div>
    </div>
    ${home.station ? `<p class="note">Nearest rail: ${h(home.station.name)}, ${home.station.walk_min} min walk. Census median rent here ${usd(home.rent_median)} (all renters).</p>` : ""}
    <h3>Essentials, by walking time</h3>${essentialsList(home)}
    <p class="note">Within a 10-minute walk: ${w.cafes ?? "?"} cafés, ${w.bookshops ?? "?"} bookshops${w.restaurants != null ? `, ${w.restaurants} restaurants` : ""}.${home.slope_mean_pct != null ? ` Mean slope ${fmt(home.slope_mean_pct, "pctpt")}.` : ""}</p>
    ${disc}
    ${home.waymo ? `<p class="note"><b>Waymo</b>: ${home.waymo.on_map ? `${h(home.waymo.city)} is on Waymo's service-area map` : `${h(home.waymo.city || "This place")} is not on Waymo's service-area map`}${home.waymo.evidence_in_tract ? "; a Waymo has driven in this tract (CPUC, Jul–Sep 2026)" : ""}. <button class="linkish" data-lens-go="waymo">See where Waymo runs</button></p>` : ""}
    <div class="actions"><button data-act="share">Copy link</button><button data-act="clear-home">Clear home</button></div>`;
}

export function compareHomes(a, b) {
  if (!a || !b) return `<p class="note">${a ? "Add a second home to compare: type <i>compare</i> and a place in the search box, or use “Compare with home” on any card." : ""}</p>`;
  const row = (label, f, better = null) => {
    const va = f(a), vb = f(b);
    const win = better && va.n != null && vb.n != null && va.n !== vb.n ? ((better === "low") === (va.n < vb.n) ? "a" : "b") : null;
    return `<tr><td>${h(label)}</td><td class="num ${win === "a" ? "win" : ""}">${va.t}</td><td class="num ${win === "b" ? "win" : ""}">${vb.t}</td></tr>`;
  };
  const m = (v) => ({ n: v == null ? null : Math.round(v), t: v == null ? "n/a" : `${Math.round(v)} min` });
  return `<h3>Compare homes</h3><table class="t cmp-homes"><tr><th></th><th>${h(a.area || "Home")}</th><th>${h(b.area || "Second")} <button class="x" data-act="clear-home2" aria-label="Remove second home">×</button></th></tr>
    ${row("Studio (HUD 2027)", (x) => ({ n: x.hud_0br, t: usd(x.hud_0br) }), "low")}
    ${row("1 bedroom (HUD 2027)", (x) => ({ n: x.hud_1br, t: usd(x.hud_1br) }), "low")}
    ${row("Week on transit", (x) => ({ n: x.weekly_commute_min, t: hrs(x.weekly_commute_min) }), "low")}
    ${row("To Stanford", (x) => m(x.min_stanford), "low")}
    ${row("To Berkeley", (x) => m(x.min_berkeley), "low")}
    ${ESSENTIALS.slice(0, 4).map(([k, label]) => row(`${label} (walk)`, (x) => m(x.essentials?.[k]?.walk_min ?? null), "low")).join("")}
    ${row("Restaurants within 10 min", (x) => ({ n: x.within_10_min?.restaurants, t: x.within_10_min?.restaurants ?? "n/a" }), "high")}
    ${row("Waymo service map", (x) => ({ n: null, t: x.waymo ? (x.waymo.on_map ? "yes" : "no") : "?" }))}
    </table><p class="note">Green marks the better value. Weekly time = one Stanford and one Berkeley trip, there and back, arriving 8–10 am.</p>`;
}

export function journalHtml(j) {
  const marks = Object.entries(j.marks);
  const list = (status) => marks.filter(([, m]) => m.status === status).sort((x, y) => (y[1].date || "").localeCompare(x[1].date || ""))
    .map(([id, m]) => `<li ${fly(m, 15)}><span class="n">${status === "been" ? "✓" : "○"}</span><span>${h(m.name || id)}${m.note ? `<span class="sub">${h(m.note)}</span>` : ""}</span><span class="v muted">${h(m.date || "")}</span></li>`).join("");
  const been = list("been"), want = list("want");
  return `<h3>Your journal</h3>
    ${!marks.length ? `<p class="note">Mark places on their cards as “Want to go” or “Been there”, with a note. They stay in this browser only, and appear on the map as your own layer.</p>` : ""}
    ${want ? `<h4>Want to go</h4><ul class="list journal">${want}</ul>` : ""}
    ${been ? `<h4>Been there</h4><ul class="list journal">${been}</ul>` : ""}
    <div class="actions"><button data-act="export-journal">Export</button><label class="btn">Import<input type="file" accept="application/json" data-act="import-journal" hidden></label></div>`;
}

/** Want / Been buttons and a note, for any card that can be marked. */
export function markControls(id, m) {
  return `<div class="mark" data-mark-id="${h(id)}">
    <div class="actions"><button data-mark="want|${h(id)}" aria-pressed="${m?.status === "want"}">Want to go</button><button data-mark="been|${h(id)}" aria-pressed="${m?.status === "been"}">Been there</button></div>
    <label class="note-field"><span class="sr-only">Note</span><input type="text" maxlength="200" placeholder="A note for future you" value="${h(m?.note || "")}" data-note="${h(id)}"></label>
    <button data-save-note="${h(id)}">Save note</button>${m ? `<span class="muted"> ${m.status === "been" ? "Been" : "Want to go"} · ${h(m.date)}</span>` : ""}</div>`;
}

export { ESSENTIAL_LABEL };
