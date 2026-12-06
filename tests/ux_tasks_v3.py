"""Frozen v3 tasks (eval/questions_v3.yaml) in a scripted browser, on v3 or on the v2 baseline (commit 4762faa).

Steps = clicks, taps, typed strings (with Enter) and key shortcuts. H01-H03 start as a first-time visitor
(the intro is part of the path); H04-H08 start as a returning visitor (intro already seen).
H09 counts what was transferred before the map first became interactive: our data and code at the
compressed size GitHub Pages serves (local files are re-compressed here, gzip -6), and third-party
basemap tiles reported separately.

Usage: python3 tests/ux_tasks_v3.py <base_url> <v3|v2> <out.json>
"""
from __future__ import annotations

import gzip
import json
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE, VERSION, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2], Path(sys.argv[3])
MAX = {"H01": 1, "H02": 9, "H03": 6, "H04": 3, "H05": 3, "H06": 3, "H07": 3, "H08": 5, "H09": 0}
SEEN = "localStorage.setItem('way2bay-intro-v1','1')"


class Run:
    def __init__(self, page): self.page, self.steps = page, 0
    def click(self, sel):
        self.page.locator(sel).first.click(); self.steps += 1; self.page.wait_for_timeout(600)
    def tap(self, sel):
        self.page.locator(sel).first.tap(); self.steps += 1; self.page.wait_for_timeout(700)
    def key(self, k):
        self.page.keyboard.press(k); self.steps += 1; self.page.wait_for_timeout(150)
    def type(self, t, enter=True):
        self.page.keyboard.type(t)
        if enter: self.page.wait_for_timeout(250); self.page.keyboard.press("Enter")
        self.steps += 1; self.page.wait_for_timeout(1600)


def fresh(browser, url=BASE, seen=True, mobile=False):
    kw = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2) if mobile else dict(viewport={"width": 1440, "height": 900})
    ctx = browser.new_context(**kw)
    if seen: ctx.add_init_script(SEEN)
    page = ctx.new_page(); page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and page.errors.append(m.text))
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_function("window.__way2bayMap && window.__way2bayMap.loaded()", timeout=60000)
    try:
        page.wait_for_function("document.documentElement.dataset.ready === '1' || !window.way2bay || !('compare' in window.way2bay)", timeout=30000)
    except Exception:
        pass
    page.wait_for_timeout(1200)
    return ctx, page


def no(why):
    return dict(steps=None, ok=False, possible=False, detail=why)


def v3_tasks(browser):
    R = {}
    # H01 first visit
    ctx, pg = fresh(browser, seen=False); r = Run(pg)
    pg.wait_for_selector("#intro:not([hidden])", timeout=20000)
    intro = pg.inner_text("#intro"); doors = pg.locator("#intro [data-door]").count()
    r.click("#intro [data-door=close]")
    gone = not pg.locator("#intro").is_visible()
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(2500)
    back = pg.locator("#intro").is_visible()
    R["H01"] = dict(steps=r.steps, ok=("source" in intro and doors - 1 >= 3 and gone and not back), detail=f"{doors - 1} entry points; dismissed {gone}; back after reload {back}")
    ctx.close()

    # H02 tour
    ctx, pg = fresh(browser, seen=False); r = Run(pg)
    pg.wait_for_selector("#intro:not([hidden])", timeout=20000)
    r.click("#intro [data-door=tour]"); pg.wait_for_timeout(1800)
    stops, links, centers = 0, [], []
    while True:
        stops += 1
        links.append(pg.locator("#tour .src a").count())
        centers.append(pg.evaluate("[window.__way2bayMap.getCenter().lng, window.__way2bayMap.getCenter().lat, window.__way2bayMap.getZoom()]"))
        label = pg.inner_text("#tour [data-tour=next]")
        r.click("#tour [data-tour=next]"); pg.wait_for_timeout(1700)
        if label.strip() == "Done" or stops > 12:
            break
    moved = sum(1 for a, b in zip(centers, centers[1:]) if abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) > 1e-3)
    R["H02"] = dict(steps=r.steps, ok=stops >= 6 and all(n >= 1 for n in links) and moved >= stops - 2 and not pg.locator("#tour").is_visible(),
                    detail=f"{stops} stops; source links per stop {links}; map moved between {moved} of {stops - 1} pairs")
    ctx.close()

    # H03 compare 4 cities: from the intro door
    ctx, pg = fresh(browser, seen=False); r = Run(pg)
    pg.wait_for_selector("#intro:not([hidden])", timeout=20000)
    r.click("#intro [data-door=compare]"); pg.wait_for_timeout(1000)
    heads = [t.split("\n")[0].strip() for t in pg.locator("#compare-out table.cmp th").all_inner_texts()[1:]]
    txt = pg.inner_text("#compare-out")
    want = ["Median rent", "Transit to Stanford", "Everyday life within 15 min", "High liquefaction", "built before 1940"]
    bars = pg.locator("#compare-out .pbar").count()
    shown = pg.evaluate("way2bay.compare(['San Francisco','Oakland','Berkeley','Palo Alto'].map(id => ({kind:'city', id})))")
    vals = {r_["key"]: [c["value"] for c in r_["cells"]] for r_ in shown["rows"]}
    R["H03"] = dict(steps=r.steps, ok=heads == ["San Francisco", "Oakland", "Berkeley", "Palo Alto"] and all(w in txt for w in want) and bars >= 20,
                    detail=f"columns {heads}; percentile bars {bars}", values=vals, url=pg.url)
    ctx.close()

    # H04 rent vs commute
    ctx, pg = fresh(browser); r = Run(pg)
    r.click("button[data-tab=plan]")
    listed = [x.split("|", 1)[1] for x in pg.locator("#tradeoff li[data-open]").evaluate_all("els => els.map(e => e.dataset.open)")]
    fr = [p["id"] for p in pg.evaluate("way2bay.frontier('stanford')")]
    first = pg.locator("#tradeoff svg circle[data-id]").first
    fid = first.get_attribute("data-id"); first.click(); r.steps += 1; pg.wait_for_timeout(1500)
    sel = pg.evaluate("location.hash")
    R["H04"] = dict(steps=r.steps, ok=listed == fr and len(fr) >= 3 and f"sel=tract|{fid}" in sel.replace("%7C", "|"), detail=f"frontier {len(fr)} tracts; clicked {fid}", frontier=fr)
    ctx.close()

    # H05 Marina ground
    ctx, pg = fresh(browser); r = Run(pg)
    r.key("Meta+k"); r.type("Marina")
    card = pg.inner_text("#profile"); nb = pg.evaluate("way2bay.D.neighborhoodsByName['Marina']")
    pf, pl = round(nb["pct_fill"] * 100), round(nb["pct_liq_high"] * 100)
    ok = card.split("\n")[1].strip() == "Marina" and "On artificial fill" in card and f"{pf}%" in card and f"{pl}%" in card and "not a prediction" in card
    R["H05"] = dict(steps=r.steps, ok=ok, detail=f"fill {pf}%, high {pl}%", pct_fill=nb["pct_fill"], pct_liq_high=nb["pct_liq_high"])
    ctx.close()

    # H06 Glen Park trains
    ctx, pg = fresh(browser); r = Run(pg)
    r.key("Meta+k"); r.type("Glen Park BART")
    card = pg.inner_text("#profile"); st = pg.evaluate("way2bay.D.stationsById['bart:GLEN']")
    ok = "Glen Park" in card.split("\n")[1] and str(st["last_dep"]) in card and "Trains per hour" in card.replace("TRAINS PER HOUR", "Trains per hour")
    R["H06"] = dict(steps=r.steps, ok=ok, detail=f"{st['tph_am']} per hour, last {st['last_dep']}", tph_am=st["tph_am"], last_dep=st["last_dep"])
    ctx.close()

    # H07 15-minute score
    ctx, pg = fresh(browser); r = Run(pg)
    r.click("[data-lens=everyday]"); pg.wait_for_timeout(800)
    d = pg.evaluate("way2bay.describe()")
    vt = pg.inner_text("#view-text")
    top = d.get("areas", {}).get("top", [])
    R["H07"] = dict(steps=r.steps, ok=d.get("areas", {}).get("metric") == "walk15" and len(top) == 10 and "Everyday life within 15 minutes" in vt,
                    detail=f"top values {[t['value'] for t in top]}", top=[t["id"] for t in top], top_values=[t["value"] for t in top])
    ctx.close()

    # H08 phone
    ctx, pg = fresh(browser, mobile=True); r = Run(pg)
    r.tap("#panel-btn"); r.tap("[data-lens=ground]"); pg.wait_for_timeout(1500)
    r.tap("#panel-btn")  # close the panel to see the map
    pg.evaluate("window.__way2bayMap.jumpTo({center:[-122.437,37.80], zoom:13.5})"); pg.wait_for_timeout(1800)
    pt = pg.evaluate("(() => { const n = way2bay.D.neighborhoodsByName['Marina']; const m = window.__way2bayMap, r = m.getCanvas().getBoundingClientRect(), q = m.project([n.lon, n.lat]); return [q.x + r.left, q.y + r.top]; })()")
    pg.mouse.click(pt[0], pt[1]); r.steps += 1; pg.wait_for_timeout(1500)  # tap the Marina
    opened = pg.locator("#profile").is_visible()
    box = pg.locator("#profile").bounding_box() if opened else None
    cbox = pg.locator("#profile .close").bounding_box() if opened else None
    sw = pg.evaluate("document.documentElement.scrollWidth")
    if opened: r.tap("#profile .close")
    closed = not pg.locator("#profile").is_visible()
    fits = bool(box) and box["x"] >= 0 and box["x"] + box["width"] <= 390 and box["y"] >= 0 and box["y"] + box["height"] <= 844
    R["H08"] = dict(steps=r.steps, ok=opened and fits and bool(cbox) and cbox["y"] >= 0 and sw <= 390 and closed and not pg.errors,
                    detail=f"card opened {opened}, fits {fits}, close visible {bool(cbox)}, scrollWidth {sw}, closed {closed}, errors {pg.errors[:2]}")
    ctx.close()
    return R


def h09(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}); ctx.add_init_script(SEEN)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.goto(BASE, wait_until="domcontentloaded")
    pg.wait_for_function("window.__way2bayMap && window.__way2bayMap.loaded()", timeout=60000)
    pg.wait_for_function("window.__way2bayFirstIdle || (window.__way2bayMap && !window.__way2bayMap.isMoving())", timeout=60000)
    t_idle = pg.evaluate("window.__way2bayFirstIdle || performance.now()")
    res = pg.evaluate("performance.getEntriesByType('resource').map(e => ({u: e.name, end: e.responseEnd, t: e.transferSize, b: e.encodedBodySize}))")
    ctx.close()
    by = {"data": 0, "code": 0, "tiles": 0}
    for e in res:
        if e["end"] > t_idle:
            continue
        u = e["u"]
        kind = "data" if "/data/" in u else "code" if u.endswith((".js", ".css", ".html", "/")) or "unpkg.com" in u else "tiles"
        n = e["t"] or e["b"]
        if u.startswith(BASE):  # local server sends identity: count gzip -6 of the file as Pages would send it
            n = len(gzip.compress(urllib.request.urlopen(u).read(), 6))
        elif not n:
            req = urllib.request.Request(u, headers={"Accept-Encoding": "gzip", "User-Agent": "Mozilla/5.0"})
            try: n = len(urllib.request.urlopen(req, timeout=30).read())
            except Exception: n = 0
        by[kind] += n
    mb = {k: round(v / 1e6, 2) for k, v in by.items()}
    return dict(steps=0, ok=(by["data"] + by["code"]) <= 2.0e6 and not errs, detail=f"before interactive: data {mb['data']} MB + code {mb['code']} MB = {round(mb['data'] + mb['code'], 2)} MB; basemap tiles {mb['tiles']} MB (third party); console errors {len(errs)}", mb=mb)


def v2_baseline(browser):
    R = {"H01": no("v2 has no intro"), "H02": no("v2 has no tour"), "H03": no("v2 compares pinned tracts and SF neighborhoods only, no cities or percentiles"),
         "H04": no("v2 has no rent-vs-commute chart"), "H05": no("v2 has no ground or liquefaction data"), "H06": no("v2 station cards show minutes to 4 targets only"),
         "H07": no("v2 has no 15-minute score")}
    ctx, pg = fresh(browser, mobile=True)
    bb = pg.locator("#panel-btn").bounding_box()
    R["H08"] = dict(steps=None, ok=False, possible=False, detail=f"v2 has no Ground lens; its panel button sits at x={round(bb['x']) if bb else None} of a 390 px screen")
    ctx.close()
    return R


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        R = v3_tasks(browser) if VERSION == "v3" else v2_baseline(browser)
        R["H09"] = h09(browser)
        browser.close()
    for k, t in R.items():
        t["max_steps"] = MAX[k]
        t["pass"] = bool(t["ok"]) and t["steps"] is not None and t["steps"] <= MAX[k]
    OUT.write_text(json.dumps({"version": VERSION, "base": BASE, "tasks": R}, indent=1))
    print(f"{VERSION}: {sum(t['pass'] for t in R.values())}/{len(R)} pass")
    for k, t in R.items():
        print(f"  {k} {'PASS' if t['pass'] else 'FAIL'}  steps {t['steps']} (max {t['max_steps']})  {t.get('detail', '')}")


if __name__ == "__main__":
    main()
