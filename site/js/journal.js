// Your journal: places you want to go and places you have been, with a note and a date.
// It lives only in this browser (localStorage); nothing is sent anywhere. Export and import as JSON.
import { haversine, walkMinutes } from "./query.js";

const KEY = "way2bay-journal-v1";

export function loadJournal(store = globalThis.localStorage) {
  try { const j = JSON.parse(store?.getItem(KEY) || "null"); if (j && j.marks) return j; } catch { /* corrupt: start fresh */ }
  return { version: 1, marks: {} };
}
export function saveJournal(j, store = globalThis.localStorage) { store?.setItem(KEY, JSON.stringify(j)); }

/** status: "want" | "been" | null (remove). The date is when it was marked (local day). */
export function mark(j, id, { status, note, name, lon, lat, kind }) {
  if (!status) { delete j.marks[id]; return j; }
  const prev = j.marks[id] || {};
  const today = new Date(); const date = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
  j.marks[id] = { ...prev, status, note: note ?? prev.note ?? "", name: name ?? prev.name, lon: lon ?? prev.lon, lat: lat ?? prev.lat,
                  kind: kind ?? prev.kind ?? "place", date: status !== prev.status ? date : prev.date || date };
  return j;
}

export const exportJournal = (j) => JSON.stringify(j, null, 1);
export function importJournal(text) {
  const j = JSON.parse(text);
  if (!j || typeof j.marks !== "object") throw new Error("not a way2bay journal");
  return { version: 1, marks: j.marks };
}

/** A café or bookshop within `maxMin` walk minutes you have not been to: owner's picks first, then the
 *  most written-about, then the nearest. Deterministic, so it can be tested. */
export function nextDiscovery(places, j, lon, lat, maxMin = 15) {
  const been = (id) => j.marks[id]?.status === "been";
  const ok = (p) => (p.cat === "cafe" || p.cat === "books" || p.curated_layer === "bookshop_notable") && p.name && !p.unnamed && !been(p.id);
  const c = [];
  for (const p of places) {
    if (!ok(p)) continue;
    const m = walkMinutes(haversine(lon, lat, p.lon, p.lat));
    if (m <= maxMin) c.push({ p, m });
  }
  c.sort((a, b) => (b.p.curated_by === "owner") - (a.p.curated_by === "owner") || (b.p.fame || 0) - (a.p.fame || 0)
    || (a.p.cat === "books" ? 0 : 1) - (b.p.cat === "books" ? 0 : 1) || a.m - b.m);
  const x = c[0];
  return x ? { id: x.p.id, name: x.p.curated_name || x.p.name, cat: x.p.cat, walk_min: Math.round(x.m), lon: x.p.lon, lat: x.p.lat } : null;
}
