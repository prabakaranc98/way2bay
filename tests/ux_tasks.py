"""Frozen v2 tasks (eval/questions_v2.yaml) performed by a scripted browser, on v1 (baseline) or v2.

Steps = user actions: a click, a typed string (with its Enter) or a key shortcut each count 1.
Each task starts from a fresh browser context (empty journal) unless its rule says otherwise.
Also records, per task, the end-state URL and page text, and runs the agent-access checks A01-A04.

Usage: python3 tests/ux_tasks.py <base_url> <v1|v2> <out.json>
Needs Playwright with Chromium (same as tests/smoke_browser.py).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE, VERSION, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2], Path(sys.argv[3])
MAX = {"T01": 4, "T02": 5, "T03": 5, "T04": 5, "T05": 3, "T06": 3, "T07": 3, "T08": 3, "T09": 8}
STATION_24TH = None  # filled from the page: 24th Street / Mission BART coordinates


class Run:
    def __init__(self, page):
        self.page, self.steps = page, 0

    def click(self, sel, **kw):
        self.page.locator(sel).first.click(**kw); self.steps += 1; self.page.wait_for_timeout(500)

    def key(self, combo):
        self.page.keyboard.press(combo); self.steps += 1; self.page.wait_for_timeout(150)

    def type(self, text, enter=True):
        self.page.keyboard.type(text)
        if enter:
            self.page.wait_for_timeout(250); self.page.keyboard.press("Enter")
        self.steps += 1; self.page.wait_for_timeout(1500)


def settle(page):
    """The end state is after the map stops moving and the URL has been written (debounced 250 ms)."""
    page.wait_for_function("window.__way2bayMap && !window.__way2bayMap.isMoving()", timeout=20000)
    page.wait_for_timeout(700)


def text(page, sel="body"):
    return page.inner_text(sel) if page.locator(sel).count() else ""


def view_text(page):
    t = text(page, "#view-text")
    return "\n".join(l for l in t.splitlines() if not l.startswith("Link to this view"))


def fresh(browser, url=BASE):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    ctx.add_init_script("localStorage.setItem('way2bay-intro-v1','1')")  # returning visitor: the first-visit intro (v3) is measured by H01
    page = ctx.new_page()
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.goto(url, wait_until="networkidle"); page.wait_for_timeout(1800)
    return ctx, page


def hrs(m):
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


# ---------------------------------------------------------------- v2 task paths
def v2_tasks(browser):
    res = {}

    def home_24th(r):
        r.key("Meta+k"); r.type("home 24th St Mission")
        r.page.wait_for_function("window.way2bay && way2bay.home() && Object.keys(way2bay.home().essentials).length > 0", timeout=20000)

    # T01
    ctx, pg = fresh(browser); r = Run(pg); home_24th(r)
    h = pg.evaluate("way2bay.home()"); t = pg.evaluate(f"way2bay.D.tractsById['{h['tract']}']")
    want = round((t["min_stanford"] + t["min_berkeley"]) * 2)
    ok = h["weekly_commute_min"] == want and hrs(want) in text(pg, "#mybay-out")
    res["T01"] = dict(steps=r.steps, ok=ok, detail=f"weekly {h['weekly_commute_min']} vs rule {want}", url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=[hrs(want)])
    ctx.close()

    # T02
    ctx, pg = fresh(browser); r = Run(pg); home_24th(r)
    h = pg.evaluate("way2bay.home()"); body = text(pg, "#mybay-out")
    four = {k: h["essentials"].get(k) for k in ("grocery", "pharmacy", "laundry", "gym")}
    ok = all(v and v["name"] in body and f"{v['walk_min']} min" in body for v in four.values())
    res["T02"] = dict(steps=r.steps, ok=ok, shown={k: (v["name"], v["walk_min"]) for k, v in four.items() if v}, home=h["point"], url=pg.url,
                      view=view_text(pg), body=text(pg), answer=[v["name"] for v in four.values() if v])
    ctx.close()

    # T03
    ctx, pg = fresh(browser); r = Run(pg); home_24th(r)
    d = pg.evaluate("way2bay.home().discovery")
    ok = bool(d) and d["walk_min"] <= 15 and d["name"] in text(pg, "#mybay-out") and "not visited yet" in text(pg, "#mybay-out")
    res["T03"] = dict(steps=r.steps, ok=ok, detail=d and f"{d['name']} {d['walk_min']} min", url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=[d["name"]] if d else [])
    ctx.close()

    # T04: note first, then "Been there" (the button saves the note with the mark)
    ctx, pg = fresh(browser); r = Run(pg)
    r.key("Meta+k"); r.type("City Lights")
    title = text(pg, "#profile h2")
    r.click("#profile [data-note]"); r.type("Poetry room upstairs", enter=False)
    r.click("#profile [data-mark^='been|']")
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.locator("button[data-tab=mybay]").click(); pg.wait_for_timeout(500)
    jt = text(pg, "#mybay-out")
    ok = "City Lights" in title and "City Lights" in jt and "Poetry room upstairs" in jt and re.search(r"\d{4}-\d{2}-\d{2}", jt) is not None
    res["T04"] = dict(steps=r.steps, ok=ok, detail=title, url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=["City Lights", "Poetry room upstairs"])
    ctx.close()

    # T05
    ctx, pg = fresh(browser); r = Run(pg)
    r.click("[data-lens=getaways]")
    G = pg.evaluate("way2bay.D.getaways.getaways")
    day = sorted([g for g in G if g["km"] <= 100], key=lambda g: -g["views"])
    shown = pg.locator("#lens-extra ol").first.locator("li").all_inner_texts()
    names = [s.split("\n")[1] if s.split("\n")[0].isdigit() else s.split("\n")[0] for s in shown]
    ok = len(shown) >= 10 and all(" km" in s for s in shown) and names[:10] == [g["name"] for g in day[:10]]
    res["T05"] = dict(steps=r.steps, ok=ok, detail=f"{len(shown)} day trips shown; {len(day)} within 100 km", url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=[g["name"] for g in day[:3]])
    ctx.close()

    # T06: starts with a home near 24th St Mission set by URL (the rule's start state)
    hp = res["T02"]["home"]
    ctx, pg = fresh(browser, f"{BASE}#home={hp[0]},{hp[1]}"); r = Run(pg)
    pg.wait_for_function("way2bay.home() && way2bay.home().waymo", timeout=20000)
    r.click("[data-lens=waymo]")
    vis = pg.evaluate("window.__way2bayMap.getLayoutProperty('waymo-fill','visibility')")
    ex = text(pg, "#lens-extra")
    ok = vis == "visible" and "Waymo's service-area map" in ex and "Your home city" in ex
    res["T06"] = dict(steps=r.steps, ok=ok, detail=f"layer {vis}", url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=["is on Waymo's service-area map"])
    ctx.close()

    # T07
    ctx, pg = fresh(browser); r = Run(pg)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    r.click("[data-lens=ecosystem]"); r.click("[data-ai='aiStage|seed']"); r.click("#share-btn")
    settle(pg); url = pg.url; rows = pg.locator("#lens-extra li[data-open^=company]").all_inner_texts()
    ctx2, pg2 = fresh(browser, url)
    rows2 = pg2.locator("#lens-extra li[data-open^=company]").all_inner_texts()
    on = pg2.locator("[data-ai='aiStage|seed'].on").count()
    ok = "stage=seed" in url and on == 1 and rows == rows2 and len(rows) > 0
    res["T07"] = dict(steps=r.steps, ok=ok, detail=f"{len(rows)} rows; reopened {len(rows2)}", url=url, view=view_text(pg), body=text(pg), answer=[rows[0].split("\n")[1]] if rows else [])
    ctx.close(); ctx2.close()

    # T08
    ctx, pg = fresh(browser); r = Run(pg)
    r.key("Meta+k"); r.type("Glen Park")
    card = text(pg, "#profile")
    ok = card.startswith("×\nGlen Park") or "\nGlen Park\n" in card[:40]
    ok = ok and "Stanford" in card and "$" in card
    res["T08"] = dict(steps=r.steps, ok=ok, detail=card[:80].replace("\n", " | "), url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=["Glen Park", "Stanford"])
    ctx.close()

    # T09
    ctx, pg = fresh(browser); r = Run(pg)
    r.key("Meta+k"); r.type("home Glen Park")
    r.key("Meta+k"); r.type("compare Downtown Berkeley")
    pg.wait_for_function("way2bay.home() && Object.keys(way2bay.home().essentials).length > 0", timeout=20000); pg.wait_for_timeout(800)
    tbl = text(pg, ".cmp-homes")
    ok = "Glen Park" in tbl and "Berkeley" in tbl and "Week on transit" in tbl and "Pharmacy" in tbl
    res["T09"] = dict(steps=r.steps, ok=ok, detail=tbl[:120].replace("\n", " | "), url=(settle(pg), pg.url)[1], view=view_text(pg), body=text(pg), answer=["Week on transit", "Pharmacy (walk)"])
    ctx.close()
    return res


# ---------------------------------------------------------------- v1 baseline paths (where any path exists)
def v1_tasks(browser):
    res = {}
    no = lambda why: dict(steps=None, ok=False, possible=False, detail=why)
    res["T01"] = no("v1 has no home base or weekly commute; the tract card shows one-way minutes only")
    res["T02"] = no("v1 maps groceries but not pharmacies, laundries or gyms")
    res["T03"] = no("v1 has no journal or visited state")
    res["T04"] = no("v1 has no journal")
    res["T05"] = no("v1 has no getaways beyond the core Bay")
    res["T06"] = no("v1 has Waymo notes in the Move lens but no Waymo layer and no home")
    # T07: filter possible; sharing = copying the address bar (1 step)
    ctx, pg = fresh(browser); r = Run(pg)
    r.click("[data-lens=ecosystem]"); r.click("[data-ai='aiStage|seed']"); r.steps += 1  # copy address bar
    url = pg.url; rows = pg.locator("#lens-extra li[data-open^=company]").all_inner_texts()
    ctx2, pg2 = fresh(browser, url)
    rows2 = pg2.locator("#lens-extra li[data-open^=company]").all_inner_texts()
    res["T07"] = dict(steps=r.steps, ok=rows == rows2 and "stage=seed" in url, possible=True, detail=f"url keeps stage: {'stage=seed' in url}; rows {len(rows)} vs reopened {len(rows2)}",
                      url=url, body=text(pg), answer=[rows[0].split("\n")[1]] if rows else [])
    ctx.close(); ctx2.close()
    # T08: search box, type, pick the neighborhood suggestion
    ctx, pg = fresh(browser); r = Run(pg)
    r.click("#ask-input"); r.type("Glen Park", enter=False)
    items = pg.locator("#suggest li")
    idx = next((i for i in range(items.count()) if "neighborhood" in items.nth(i).inner_text()), 0)
    pg.locator("#suggest li").nth(idx).dispatch_event("mousedown"); r.steps += 1; pg.wait_for_timeout(1500)
    card = text(pg, "#profile")
    res["T08"] = dict(steps=r.steps, ok="Glen Park" in card[:40] and "Stanford" in card and "$" in card, possible=True, detail=card[:80].replace("\n", " | "),
                      url=pg.url, body=text(pg), answer=["Glen Park", "Stanford"])
    ctx.close()
    res["T09"] = no("v1 compares pinned areas but shows no weekly commute or essentials")
    return res


# ---------------------------------------------------------------- agent access A01-A04 (v2 only)
def agent_access(browser, tasks):
    out = {}
    same = 0
    for k, t in tasks.items():
        if not t.get("url"):
            continue
        ctx, pg = fresh(browser, t["url"])
        if "home=" in t["url"]:
            pg.wait_for_function("way2bay.home() && Object.keys(way2bay.home().essentials).length > 0", timeout=20000); pg.wait_for_timeout(600)
        v = view_text(pg)
        t["reopened_same"] = v == t["view"]
        same += t["reopened_same"]
        ctx.close()
    out["A01"] = dict(ok=same >= 8, detail=f"{same} of {len(tasks)} end states give the same view text from their URL")
    found = {k: all(a in t.get("body", "") for a in t.get("answer", [])) and bool(t.get("answer")) for k, t in tasks.items()}
    out["A02"] = dict(ok=all(found.values()), detail=f"{sum(found.values())} of {len(found)} answers in DOM text", per_task=found)
    ctx, pg = fresh(browser, f"{BASE}#lens=ecosystem&stage=seed")
    a = pg.locator("[data-ai='aiStage|seed'].on").count() == 1 and pg.locator("#lens-extra li[data-open^=company]").count() > 0
    ctx.close()
    hp = tasks["T02"]["home"]
    ctx, pg = fresh(browser, f"{BASE}#home={hp[0]},{hp[1]}")
    pg.wait_for_timeout(1500)
    b = "Home" in text(pg, "#homebar")
    ctx.close()
    out["A03"] = dict(ok=a and b, detail=f"stage by URL {a}; home by URL {b}")
    ctx, pg = fresh(browser)
    d0 = pg.evaluate("way2bay.describe()")
    d1 = pg.evaluate("way2bay.go({lens: 'getaways'})")
    ok = all(k in d0 for k in ("lens", "filters", "url")) and d1["lens"] == "getaways" and pg.evaluate("way2bay.describe().lens") == "getaways" and "getaways" in d1
    ctx.close()
    out["A04"] = dict(ok=ok, detail=f"describe keys {sorted(d0)}; after go: lens {d1.get('lens')}")
    return out


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tasks = v2_tasks(browser) if VERSION == "v2" else v1_tasks(browser)
        for k, t in tasks.items():
            t["max_steps"] = MAX[k]
            t["pass"] = bool(t["ok"]) and t["steps"] is not None and t["steps"] <= MAX[k]
        access = agent_access(browser, tasks) if VERSION == "v2" else {}
        if VERSION == "v1":  # A02 baseline: is the answer in the DOM text where a path exists?
            access["A02"] = {k: all(a in t.get("body", "") for a in t.get("answer", [])) if t.get("possible") else None for k, t in tasks.items()}
        browser.close()
    slim = {k: {kk: vv for kk, vv in t.items() if kk not in ("body", "view")} for k, t in tasks.items()}
    OUT.write_text(json.dumps({"version": VERSION, "base": BASE, "tasks": slim, "agent_access": access}, indent=1))
    n = sum(t["pass"] for t in tasks.values())
    print(f"{VERSION}: {n}/{len(tasks)} tasks pass")
    for k, t in slim.items():
        print(f"  {k} {'PASS' if t['pass'] else 'FAIL'}  steps {t['steps']} (max {t['max_steps']})  {t.get('detail', '')}")
    for k, a in access.items():
        print(f"  {k} {('PASS' if a.get('ok') else 'FAIL') if isinstance(a, dict) and 'ok' in a else ''} {a.get('detail', a) if isinstance(a, dict) else a}")


if __name__ == "__main__":
    main()
