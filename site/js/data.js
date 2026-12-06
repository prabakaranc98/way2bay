// Turn the raw site/data files into the in-memory structure exec.js expects. Pure (browser + Node).

export function stationAliases(s) {
  const a = [s.name, s.name.replace(/Street/g, "St"), s.name.replace(/ \/ /g, " "), s.name.replace(/Street/g, "St").replace(/ \/ /g, " ")];
  const sys = s.system === "bart" ? "BART" : "Caltrain";
  a.push(`${s.name} ${sys}`, `${a[3]} ${sys}`);
  if (s.id === "caltrain:san_francisco") a.push("4th and King", "4th & King", "Fourth and King", "SF Caltrain", "San Francisco Caltrain");
  if (s.id === "bart:12TH") a.push("Oakland", "Downtown Oakland");
  if (s.id === "bart:DBRK") a.push("UC Berkeley BART");
  if (s.id === "bart:MONT") a.push("Montgomery");
  return [...new Set(a)];
}

export function prepare(raw) {
  const { tracts, nbs, stations, lines, places, manhattan, meta } = raw;
  const extra = { rooms: raw.rooms, corridors: raw.corridors, bikeshare: raw.bikeshare };
  const pt = (f) => ({ ...f.properties, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] });
  const D = {
    geo: { tracts, nbs, stations, lines, places, manhattan, ...extra },
    stories: raw.stories || null, mobility: raw.mobility || null, tools: raw.tools || null, ai: raw.ai || null,
    tracts: tracts.features.map((f) => f.properties),
    neighborhoods: nbs.features.map((f) => ({ ...f.properties, id: f.properties.neighborhood, name: f.properties.neighborhood })),
    stations: stations.features.map(pt),
    places: places.features.map(pt),
    meta,
  };
  D.stationsById = Object.fromEntries(D.stations.map((s) => [s.id, s]));
  D.aiById = Object.fromEntries((D.ai?.companies || []).map((c) => [c.id, c]));
  D.neighborhoodsByName = Object.fromEntries(D.neighborhoods.map((n) => [n.neighborhood, n]));
  D.tractsById = Object.fromEntries(D.tracts.map((t) => [t.id, t]));
  D.nbGeom = Object.fromEntries(nbs.features.map((f) => [f.properties.neighborhood, f.geometry]));
  D.placesById = Object.fromEntries(D.places.map((p) => [p.id, p]));
  D.gaz = {
    stations: [
      ...D.stations.map((s) => ({ id: s.id, name: s.name, aliases: stationAliases(s) })),
      ...D.neighborhoods.map((n) => ({ id: `nb:${n.neighborhood}`, name: n.neighborhood, aliases: n.neighborhood.split("/").map((x) => x.trim()) })),
    ],
    places: D.places.filter((p) => p.curated).map((p) => ({ name: p.curated_name || p.name })),
    snapshotPlaces: meta.snapshot_rents.rows.map((r) => r.place),
    roomCities: (meta.rooms_cities || []).map((r) => r.city),
  };
  D.searchEntries = buildSearch(D);
  return D;
}

/** Second-phase data (places, ZIP rents, stories) arrives after the first map render: add it and rebuild the indexes. */
export function hydrate(D, { places = null, rooms = null, stories = null } = {}) {
  const pt = (f) => ({ ...f.properties, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] });
  if (places) {
    D.geo.places = places;
    D.places = places.features.map(pt);
    D.placesById = Object.fromEntries(D.places.map((p) => [p.id, p]));
    D.gaz.places = D.places.filter((p) => p.curated).map((p) => ({ name: p.curated_name || p.name }));
  }
  if (rooms) D.geo.rooms = rooms;
  if (stories) D.stories = stories;
  D.searchEntries = buildSearch(D);
  D.late = true;
  return D;
}

function buildSearch(D) {
  const e = [];
  for (const s of D.stations) e.push({ kind: "station", id: s.id, name: `${s.name} ${s.system === "bart" ? "BART" : "Caltrain"}`, aliases: stationAliases(s), lon: s.lon, lat: s.lat });
  for (const n of D.neighborhoods) e.push({ kind: "neighborhood", id: n.neighborhood, name: n.neighborhood, lon: n.lon, lat: n.lat });
  const cities = {};
  for (const t of D.tracts) if (t.city && !t.city.startsWith("Unincorporated")) (cities[t.city] ||= []).push(t);
  for (const [c, ts] of Object.entries(cities)) {
    e.push({ kind: "city", id: c, name: c, lon: ts.reduce((s, t) => s + t.lon, 0) / ts.length, lat: ts.reduce((s, t) => s + t.lat, 0) / ts.length });
  }
  for (const p of D.places) e.push({ kind: p.curated ? "curated" : "place", id: p.id, name: p.curated_name || p.name, aliases: p.curated_name ? [p.name] : [], lon: p.lon, lat: p.lat, cat: p.cat });
  return e;
}
