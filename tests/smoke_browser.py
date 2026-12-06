"""Browser smoke test (v1): load the site, walk every lens, basemaps, contours, asks; collect errors; save screenshots.

Usage: python tests/smoke_browser.py [base_url] [out_dir]
Needs Playwright with Chromium. WebGL runs via SwiftShader in headless mode.
V14 (questions_v1.yaml) passes when the contour layer has rendered features, the satellite basemap
loads tiles, and there are no page errors.
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8799/"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "tests/screenshots")
OUT.mkdir(parents=True, exist_ok=True)
LENSES = ["live", "rooms", "move", "types", "famous", "culture", "everyday", "ecosystem", "kindness", "curiosity", "outdoors", "nature", "care", "scale"]
ASKS = [
    ("ask-rooms", "studio and one-bedroom rent across my target cities"),
    ("ask-famous", "famous places in North Beach"),
    ("ask-books", "bookshops within a 10 minute walk of 24th St Mission BART"),
    ("ask-av", "is Waymo or Zoox available where I'd live?"),
    ("ask-murals", "how many murals and public artworks are in the Mission?"),
]


def main():
    errors, report = [], {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.add_init_script("localStorage.setItem('way2bay-intro-v1','1')")  # returning visitor: the first-visit intro (v3) is measured by H01
        pg.on("console", lambda m: errors.append(f"{m.type}: {m.text[:160]}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        t0 = time.time()
        pg.goto(BASE, wait_until="networkidle", timeout=90000)
        pg.wait_for_function("window.way2bay && window.way2bay.D", timeout=30000)
        report["data_ready_s"] = round(time.time() - t0, 2)
        pg.wait_for_timeout(3500)
        pg.screenshot(path=str(OUT / "01-live.png"))
        for lens in LENSES:
            pg.click(f'[data-lens="{lens}"]')
            pg.wait_for_timeout(2200)
            pg.screenshot(path=str(OUT / f"02-lens-{lens}.png"))
        # terrain: outdoors lens has contours on; zoom into the hills and check rendered contour features
        pg.click('[data-lens="outdoors"]')
        pg.evaluate("() => { const m = document.querySelector('#map'); }")
        pg.evaluate("window.__m = null")
        pg.click('[data-base="topo"]')
        pg.wait_for_timeout(500)
        pg.evaluate("() => window.way2bay.ask('show contours and satellite')")
        pg.wait_for_timeout(500)
        pg.fill("#ask-input", "Twin Peaks"); pg.press("#ask-input", "Enter")
        pg.wait_for_timeout(5000)
        pg.screenshot(path=str(OUT / "03-topo-contours.png"))
        report["contour_features"] = pg.evaluate("""() => { const m = window.__way2bayMap; return m ? m.queryRenderedFeatures({layers: ['contours']}).length : -1 }""")
        pg.click('[data-base="satellite"]')
        pg.wait_for_timeout(4500)
        pg.screenshot(path=str(OUT / "04-satellite.png"))
        report["satellite_loaded"] = pg.evaluate("""() => { const m = window.__way2bayMap; return m ? m.isSourceLoaded('base-satellite') : null }""")
        pg.click('[data-base="map"]')
        for name, q in ASKS:
            pg.fill("#ask-input", q)
            pg.press("#ask-input", "Enter")
            pg.wait_for_timeout(3200)
            report[name] = pg.inner_text("#results")[:240]
            pg.screenshot(path=str(OUT / f"05-{name}.png"))
        pg.click('[data-tab="stories"]')
        pg.wait_for_timeout(600)
        pg.screenshot(path=str(OUT / "06-stories.png"))
        pg.click('[data-tab="plan"]'); pg.click("#run-plan"); pg.wait_for_timeout(2500)
        pg.click("#plan-out li >> nth=0"); pg.wait_for_timeout(2500)
        pg.screenshot(path=str(OUT / "07-plan-profile.png"))
        pg.click("#theme-btn"); pg.wait_for_timeout(4500)
        pg.click('[data-tab="explore"]'); pg.click('[data-lens="types"]'); pg.wait_for_timeout(2500)
        pg.screenshot(path=str(OUT / "08-dark-types.png"))
        mob = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        mob.add_init_script("localStorage.setItem('way2bay-intro-v1','1')")  # returning visitor: the first-visit intro (v3) is measured by H01
        mob.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
        mob.goto(BASE, wait_until="networkidle", timeout=90000)
        mob.wait_for_timeout(3500)
        mob.screenshot(path=str(OUT / "09-mobile.png"))
        b.close()
    report["errors"] = errors
    report["V14_pass"] = (report.get("contour_features", 0) > 0 and bool(report.get("satellite_loaded")) and not [e for e in errors if "pageerror" in e])
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
