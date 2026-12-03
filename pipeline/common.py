"""Shared paths, constants and a cached downloader that records provenance.

Every raw file lands in data/raw/ once and is never edited. data/raw/MANIFEST.json records
url, retrieval time, size and sha256 so each number on the site can be traced to a fetch.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
CURATED = ROOT / "data" / "curated"
SITE_DATA = ROOT / "site" / "data"
for p in (RAW, INTERIM, SITE_DATA):
    p.mkdir(parents=True, exist_ok=True)

# Generic client name on purpose: no personal details go to outside services.
UA = {"User-Agent": "Mozilla/5.0 (compatible; way2bay-pipeline/0.1; open-data map build)"}

STATE = "06"
BAY_COUNTIES = {
    "001": "Alameda",
    "013": "Contra Costa",
    "041": "Marin",
    "055": "Napa",
    "075": "San Francisco",
    "081": "San Mateo",
    "085": "Santa Clara",
    "095": "Solano",
    "097": "Sonoma",
}
# lon_min, lat_min, lon_max, lat_max: SF, the peninsula to San Jose, and the inner East Bay.
CORE_BBOX = (-122.56, 37.20, -121.75, 37.98)

MANIFEST = RAW / "MANIFEST.json"


def _load_manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def record(name: str, url: str, path: Path, note: str = "") -> None:
    m = _load_manifest()
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    m[name] = {
        "url": url,
        "file": str(path.relative_to(ROOT)),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": path.stat().st_size,
        "sha256": h,
        "note": note,
    }
    MANIFEST.write_text(json.dumps(m, indent=2, sort_keys=True))


def fetch(name: str, url: str, dest: Path, *, params=None, force=False, timeout=180,
          retries=4, note: str = "") -> Path:
    """Download url to dest once (cached). Retries with exponential backoff."""
    if dest.exists() and not force and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    wait = 5
    for attempt in range(retries):
        try:
            with requests.get(url, params=params, headers=UA, timeout=timeout, stream=True) as r:
                r.raise_for_status()
                tmp = dest.with_suffix(dest.suffix + ".part")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                tmp.rename(dest)
                full = r.url
            record(name, full, dest, note)
            return dest
        except Exception as e:  # noqa: BLE001
            print(f"  [{name}] attempt {attempt + 1} failed: {e}; retry in {wait}s")
            time.sleep(wait)
            wait *= 2
    raise RuntimeError(f"could not fetch {name} from {url}")
