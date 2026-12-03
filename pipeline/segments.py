"""Geospatial segmentation for v1.

1. Tract types: k-means on standardized tract features. k chosen by silhouette over 5..9.
   Names come from fixed rules on centroid z-scores (so they survive relabeling), and every
   type carries its z-score profile so the name can be checked against the numbers.
2. Culture corridors: DBSCAN over culture + café + bar points (UTM metres), then a concave hull
   per cluster. A corridor needs >= 3 culture places (not just restaurants).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

UTM = 26910
FEATURES = {  # column -> transform
    "pop_density": np.log1p, "lively": np.log1p, "culture_1km": np.log1p, "jobs_per_km2": np.log1p,
    "rent_median": None, "pct_25_34": None, "pct_renter": None, "slope_mean_pct": np.log1p, "pct_foreign_born": None,
}
SHORT = {"pop_density": "dense", "lively": "lively", "culture_1km": "culture", "jobs_per_km2": "jobs",
         "rent_median": "rent", "pct_25_34": "25–34s", "pct_renter": "renters", "slope_mean_pct": "hilly",
         "pct_foreign_born": "foreign-born"}


def matrix(df):
    X = []
    for c, f in FEATURES.items():
        v = df[c].astype(float).to_numpy()
        X.append(f(v) if f else v)
    X = np.column_stack(X)
    mu, sd = X.mean(0), X.std(0)
    return (X - mu) / sd


def name_type(z: dict) -> str:
    """Deterministic names from centroid z-scores (z = standard deviations from the Bay tract mean)."""
    if z["jobs_per_km2"] > 1.5 and z["lively"] > 1.0:
        return "Downtown & job core"
    if z["lively"] > 0.9 and z["culture_1km"] > 0.9:
        return "Lively urban village"
    if z["pop_density"] > 0.6 and z["pct_renter"] > 0.6 and z["pct_25_34"] > 0.4:
        return "Dense young renters"
    if z["slope_mean_pct"] > 1.0:
        return "Hillside & green edge"
    if z["pct_foreign_born"] > 0.8 and z["pop_density"] > 0:
        return "Immigrant-rich neighborhoods"
    if z["rent_median"] > 0.7 and z["pct_renter"] < -0.3:
        return "Affluent suburban homes"
    if z["pop_density"] < -0.5 and z["lively"] < -0.5:
        return "Quiet low-density suburbs"
    if z["pct_foreign_born"] > 0.4:
        return "Mixed working neighborhoods"
    return "Middle residential"


def tract_types(df: pd.DataFrame, seed: int = 7):
    """df: candidate tracts with FEATURES columns. Returns labels, names, profiles, diagnostics."""
    Z = matrix(df)
    scores = {}
    for k in range(5, 10):
        km = KMeans(n_clusters=k, n_init=20, random_state=seed).fit(Z)
        scores[k] = float(silhouette_score(Z, km.labels_, sample_size=min(2000, len(Z)), random_state=0))
    k = max(scores, key=scores.get)
    km = KMeans(n_clusters=k, n_init=20, random_state=seed).fit(Z)
    aris = [float(adjusted_rand_score(km.labels_, KMeans(n_clusters=k, n_init=20, random_state=s).fit(Z).labels_))
            for s in (11, 23, 42, 101, 2026)]
    profiles, names = {}, {}
    for c in range(k):
        z = {f: float(km.cluster_centers_[c][i]) for i, f in enumerate(FEATURES)}
        nm = name_type(z)
        # disambiguate duplicate names with the strongest distinguishing feature
        if nm in names.values():
            top = max(z, key=lambda f: abs(z[f]))
            nm = f"{nm} ({'high' if z[top] > 0 else 'low'} {SHORT[top]})"
        names[c] = nm
        top3 = sorted(z, key=lambda f: -abs(z[f]))[:3]
        profiles[c] = {"name": nm, "n": int((km.labels_ == c).sum()), "z": {f: round(v, 2) for f, v in z.items()},
                       "signature": " · ".join(f"{'more' if z[f] > 0 else 'less'} {SHORT[f]}" for f in top3)}
    # order types by density so ids read urban -> suburban
    order = sorted(range(k), key=lambda c: -profiles[c]["z"]["pop_density"])
    remap = {c: i for i, c in enumerate(order)}
    labels = np.array([remap[c] for c in km.labels_])
    profiles = {remap[c]: p for c, p in profiles.items()}
    diag = {"k": k, "silhouette_by_k": scores, "ari_vs_other_seeds": aris, "features": list(FEATURES), "n": len(df)}
    return labels, profiles, diag


CORRIDOR_CATS = {"books", "library", "museum", "gallery", "stage", "cinema", "art_shop"}


def corridors(points: pd.DataFrame, eps=110, min_samples=10, ratio=0.35):
    """points: lon, lat, kind ('culture' or 'social'), cat, street, name."""
    g = gpd.GeoDataFrame(points, geometry=gpd.points_from_xy(points.lon, points.lat), crs=4326).to_crs(UTM)
    xy = np.c_[g.geometry.x, g.geometry.y]
    lab = DBSCAN(eps=eps, min_samples=min_samples).fit(xy).labels_
    g["cl"] = lab
    out = []
    for c in sorted(set(lab) - {-1}):
        m = g[g.cl == c]
        n_culture = int(m["cat"].isin(CORRIDOR_CATS).sum())
        if n_culture < 3 or len(m) < 15:
            continue
        hull = shapely.concave_hull(shapely.MultiPoint(list(zip(m.geometry.x, m.geometry.y))), ratio=ratio).buffer(35)
        area_km2 = hull.area / 1e6
        streets = m["street"].dropna()
        street = streets.value_counts().index[0] if len(streets) else None
        out.append({"geometry": hull, "n": len(m), "n_culture": n_culture, "n_books": int((m["cat"] == "books").sum()),
                    "n_cafes": int((m["cat"] == "cafe").sum()), "street": street, "area_km2": round(area_km2, 3),
                    "examples": [x for x in m.loc[m["cat"].isin(CORRIDOR_CATS), "name"].dropna().tolist()][:6]})
    if not out:
        return gpd.GeoDataFrame(columns=["geometry"], crs=4326)
    cg = gpd.GeoDataFrame(out, crs=UTM).to_crs(4326)
    return cg.sort_values("n", ascending=False).reset_index(drop=True)
