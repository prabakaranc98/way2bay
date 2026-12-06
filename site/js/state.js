// Every view is a URL. A person can share it; an agent can set or read it without clicking.
// Pure: no DOM. Keys (all optional; documented in llms.txt):
//   lens, t (trip target), m (metric), base (map|satellite|topo), tab (explore|mybay|plan|compare|stories|sources)
//   sel  = kind|id of the open card (tract, neighborhood, station, zip, corridor, place, company, getaway)
//   @    = lon,lat,zoom
//   q    = a question for the Ask box
//   home, home2 = lon,lat of the home base and of a second home to compare
//   stage, seg  = AI company filters (Ecosystem)
//   cats = comma-separated place categories, when they differ from the lens default
//   on, off = comma-separated layer overrides against the lens default
//   gk   = getaway kind filter; trip = day|weekend

const LIST_KEYS = ["cats", "on", "off", "cmp"];  // cmp = comparison items as kind:id (city:Oakland, neighborhood:Marina)
const POINT_KEYS = ["home", "home2"];

export function decodeState(hash) {
  const p = new URLSearchParams(String(hash || "").replace(/^#/, ""));
  const st = {};
  for (const [k, v] of p) {
    if (!v) continue;
    if (LIST_KEYS.includes(k)) st[k] = v.split(",").filter(Boolean);
    else if (POINT_KEYS.includes(k)) {
      const [lon, lat] = v.split(",").map(Number);
      if (Number.isFinite(lon) && Number.isFinite(lat)) st[k] = [lon, lat];
    } else if (k === "@") {
      const [lon, lat, z] = v.split(",").map(Number);
      if (Number.isFinite(lon) && Number.isFinite(lat)) st.view = { center: [lon, lat], zoom: Number.isFinite(z) ? z : 11 };
    } else st[k] = v;
  }
  return st;
}

export function encodeState(st) {
  const p = new URLSearchParams();
  const order = ["lens", "tab", "t", "m", "base", "stage", "seg", "gk", "trip", "cats", "on", "off", "cmp", "home", "home2", "sel", "q"];
  for (const k of order) {
    const v = st[k];
    if (v == null || v === "" || (Array.isArray(v) && !v.length)) continue;
    if (POINT_KEYS.includes(k)) p.set(k, `${(+v[0]).toFixed(5)},${(+v[1]).toFixed(5)}`);
    else if (Array.isArray(v)) p.set(k, v.join(","));
    else p.set(k, v);
  }
  if (st.view) p.set("@", `${st.view.center[0].toFixed(4)},${st.view.center[1].toFixed(4)},${(+st.view.zoom).toFixed(2)}`);
  return "#" + p.toString().replace(/%2C/g, ",").replace(/%7C/g, "|").replace(/%40/g, "@");
}
