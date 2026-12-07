"""B01: a real LLM browser agent does the frozen v2 tasks T01-T09 (eval/questions_v2.yaml).

Frozen in v2: "A real LLM browser agent, given only the site URL, does T01-T09. Measure: success rate,
steps and cost per task, v1 vs v2." The protocol below (tools, prompt, limits, grading) is written down
in EVAL.md before any paid run; a change after the first paid run is logged in DECISIONS.md.

What the agent gets: the site URL and the task, nothing else. No selectors, and no mention of llms.txt,
the URL grammar or the page API: it finds them as any visitor would. It drives a real Chromium (1400x900,
a fresh profile per task, so every task is a first visit) through generic tools, and sees the page as
text: the URL, a numbered list of the visible interactive elements, and the visible text. No screenshots,
so the map canvas is invisible to it. Every arm gets the same eyes, hands, prompt and limits.

Steps = page actions (click, type, press, select, goto), counted as in tests/ux_tasks.py. read, find and
answer are free. Limits per task: 20 steps and 30 model calls. A task does not start, and a running task
stops, once the run's spend reaches --max-usd.

Grading is deterministic: the final answer text and the browser's end state, against the site's data
(every graded field is identical in v1, v2 and v3). A place name only counts if it also appeared on a
page the agent was shown, so an answer from the model's own memory does not pass. Rules: g_T01..g_T09.

Free plumbing checks (no key needed):
  python3 eval/browser_agent.py --site http://127.0.0.1:8799/ --label v3 --provider mock    # must pass 0/9
  python3 eval/browser_agent.py --site http://127.0.0.1:8799/ --label v3 --provider oracle  # opens each scripted
      # v2 end state and answers with the whole page text (T06 prefixed "Yes."): must pass all but T04 (needs actions)
Paid (a key and the owner's go-ahead):
  python3 eval/browser_agent.py --commit c0b49d8 --label v1 --provider anthropic --model claude-sonnet-5-5 --max-usd 3
  python3 eval/browser_agent.py --commit 4762faa --label v2 --provider anthropic --model claude-sonnet-5-5 --max-usd 3
Uses the system python3 (Playwright + Chromium, anthropic, openai), like tests/ux_tasks.py.
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urljoin, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
TASK_IDS = [f"T0{i}" for i in range(1, 10)]
# The v2 tasks were written as one session; these lines restate the home that T02, T03 and T06 refer to.
CONTEXT = {"T02": "My home base is near 24th St Mission BART.", "T03": "My home base is near 24th St Mission BART.",
           "T06": "My home base would be near 24th St Mission BART."}
MAX_TEXT, MAX_ELEMENTS, MAX_STEPS, MAX_CALLS = 6000, 300, 20, 30

SYSTEM = """You operate a web browser to do a task for a user on one website.

You see each page as text: its URL, a numbered list of the visible interactive elements, and the visible
text. Every action returns the page as it is afterwards. Element numbers change after every action, so
always use numbers from the latest listing.

Use only what the website shows. Do not answer from your own knowledge; if the site cannot do the task,
say so. Clicks, typing, key presses, selecting and opening URLs each count as a step: use as few as you
can. When you are done, call answer with what the user asked for, including the specific names, numbers
and links you found on the site."""


def _schema(props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


TOOLS = [  # (name, description, input schema); the same for every arm and provider
    ("read", "Show the current page again (free, not a step).", _schema({})),
    ("find", "Search the current page's whole visible text for a word or phrase (case-insensitive) and return the "
             "matching lines (free, not a step). Use it when the page text was cut off.", _schema({"text": {"type": "string"}})),
    ("click", "Click element [ref] from the latest listing (1 step).", _schema({"ref": {"type": "integer"}})),
    ("type", "Put text into element [ref], replacing what is there, then press Enter if enter is true (1 step).",
     _schema({"ref": {"type": "integer"}, "text": {"type": "string"}, "enter": {"type": "boolean"}})),
    ("press", "Press a key or shortcut, e.g. Enter, Escape, Tab, ArrowDown, Meta+k (1 step).", _schema({"key": {"type": "string"}})),
    ("select", "Choose an option of a select element [ref] by its visible text (1 step).",
     _schema({"ref": {"type": "integer"}, "option": {"type": "string"}})),
    ("goto", "Open a URL on this website; other websites are blocked (1 step).", _schema({"url": {"type": "string"}})),
    ("answer", "Finish: give the user your final answer. Ends the task.", _schema({"text": {"type": "string"}})),
]
STEP_TOOLS = {"click", "type", "press", "select", "goto"}

# Visible interactive elements (standard tags and roles, plus pointer-cursor elements, the usual heuristic for
# custom widgets), numbered in document order; the numbers are written to data-b01 so the tools can act on them.
OBSERVE_JS = r"""(maxEls) => {
  const SEL = 'a[href],button,input,select,textarea,summary,[role=button],[role=tab],[role=link],[role=option],' +
              '[role=menuitem],[role=checkbox],[role=radio],[role=switch],[role=combobox],[contenteditable="true"]';
  const shown = (el) => { const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return false;
    const s = getComputedStyle(el); return s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity || '1') > 0.05; };
  for (const el of document.querySelectorAll('[data-b01]')) el.removeAttribute('data-b01');
  // An open modal (dialog:modal or aria-modal="true") is all an accessibility tree exposes, and all a person can use.
  const modal = [...document.querySelectorAll('dialog:modal, [aria-modal="true"]')].find(shown) || null;
  const scope = modal || document.body;
  const c = new Set(scope.querySelectorAll(SEL));
  for (const el of scope.querySelectorAll('*')) {
    if (c.has(el) || el.tagName === 'CANVAS' || !el.parentElement) continue;
    if (getComputedStyle(el).cursor === 'pointer' && getComputedStyle(el.parentElement).cursor !== 'pointer') c.add(el);
  }
  // a <label> tied to a control is listed once, as that control (named by the label)
  const all = [...c].filter((el) => shown(el) && !(el.tagName === 'LABEL' && el.control)).sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) ? -1 : 1);
  const out = [];
  all.slice(0, maxEls).forEach((el, i) => {
    const n = i + 1, tag = el.tagName.toLowerCase(), role = el.getAttribute('role');
    const kind = role || (tag === 'input' ? `input[${el.type || 'text'}]` : tag);
    const byLabel = el.labels && el.labels.length ? el.labels[0].innerText : '';
    let label = el.getAttribute('aria-label') || byLabel || el.getAttribute('title') || el.getAttribute('placeholder') || el.innerText || el.getAttribute('alt') || '';
    label = label.replace(/\s+/g, ' ').trim().slice(0, 80);
    const x = [];
    if (((tag === 'input' && !['checkbox', 'radio'].includes(el.type)) || tag === 'textarea') && el.value) x.push(`value="${String(el.value).slice(0, 40)}"`);
    if (tag === 'select') x.push('options: ' + [...el.options].slice(0, 15).map((o) => o.text.trim()).join(' | ') +
                                 (el.options.length > 15 ? ' | ...' : '') + `; selected: ${el.selectedOptions[0]?.text || ''}`);
    if (el.checked || el.getAttribute('aria-pressed') === 'true' || el.getAttribute('aria-selected') === 'true' ||
        ['on', 'active', 'selected', 'is-active'].some((k) => el.classList.contains(k))) x.push('on');
    if (tag === 'a' && el.getAttribute('href')) x.push('href=' + el.getAttribute('href').slice(0, 80));
    el.setAttribute('data-b01', n);
    out.push(`[${n}] ${kind} "${label}"${x.length ? ' (' + x.join('; ') + ')' : ''}`);
  });
  const text = (scope.innerText || '').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
  return { url: location.href, title: document.title, elements: out, n: all.length, text, modal: !!modal };
}"""

END_JS = """() => ({ url: location.href, journal: localStorage.getItem('way2bay-journal-v1'),
  rows: [...document.querySelectorAll('#lens-extra li[data-open^=company]')].map((e) => e.innerText),
  seed_on: document.querySelectorAll("[data-ai='aiStage|seed'].on").length })"""


def origin(url):
    u = urlparse(url)
    return f"{u.scheme}://{u.netloc}"


# ---------------------------------------------------------------- the browser the agent drives
class Browser:
    def __init__(self, pw_browser, site):
        self.b, self.site, self.origin = pw_browser, site, origin(site)

    def open(self, url=None):
        self.ctx = self.b.new_context(viewport={"width": 1400, "height": 900})
        self.page = self.ctx.new_page()
        self.page.goto(url or self.site, wait_until="networkidle", timeout=90000)
        self.page.wait_for_timeout(1500)
        self.seen = []  # every page text the agent was shown, for the "seen on the site" rule

    def close(self):
        self.ctx.close()

    def settle(self):
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        try:
            self.page.wait_for_function("!window.__way2bayMap || !window.__way2bayMap.isMoving()", timeout=8000)
        except Exception:
            pass
        self.page.wait_for_timeout(600)

    def observe(self):
        o = self.page.evaluate(OBSERVE_JS, MAX_ELEMENTS)
        self.seen.append(o["text"])
        t, more = o["text"], f" (first {MAX_ELEMENTS} of {o['n']})" if o["n"] > MAX_ELEMENTS else ""
        cut = f" (first {MAX_TEXT} of {len(t)} characters; use find to search the rest)" if len(t) > MAX_TEXT else ""
        modal = "\n\nA dialog is open; the page behind it is blocked. Elements and text are the dialog's." if o.get("modal") else ""
        return (f"URL: {o['url']}\nTitle: {o['title']}{modal}\n\nInteractive elements{more}:\n" + ("\n".join(o["elements"]) or "(none)")
                + f"\n\nPage text{cut}:\n{t[:MAX_TEXT]}")

    def act(self, name, a):
        pg = self.page
        try:
            if name == "read":
                return self.observe()
            if name == "find":
                q = str(a.get("text", "")).strip().lower()
                lines = [l.strip()[:200] for l in pg.evaluate("document.body.innerText").splitlines() if q and q in l.lower()][:30]
                self.seen.append("\n".join(lines))
                return f"{len(lines)} matching lines" + (":\n" + "\n".join(lines) if lines else ".")
            if name in ("click", "type", "select"):
                loc = pg.locator(f'[data-b01="{int(a.get("ref", -1))}"]')
                if not loc.count():
                    return f"No element [{a.get('ref')}] in the latest listing.\n\n" + self.observe()
                el = loc.first
                if name == "click":
                    try:
                        el.click(timeout=4000)
                    except Exception:
                        el.click(timeout=4000, force=True)
                elif name == "type":
                    el.click(timeout=4000)
                    try:
                        el.fill(str(a.get("text", "")), timeout=4000)
                    except Exception:
                        pg.keyboard.type(str(a.get("text", "")))
                    if a.get("enter"):
                        pg.wait_for_timeout(250)
                        pg.keyboard.press("Enter")
                else:
                    el.select_option(label=str(a.get("option", "")), timeout=4000)
            elif name == "press":
                pg.keyboard.press(str(a.get("key", "")))
            elif name == "goto":
                url = urljoin(pg.url, str(a.get("url", "")))
                if origin(url) != self.origin:
                    return f"Blocked: {url} is not on this website ({self.origin})."
                pg.goto(url, wait_until="networkidle", timeout=60000)
            else:
                return f"Unknown tool {name}."
            self.settle()
            return f"Done: {name}.\n\n" + self.observe()
        except Exception as e:  # report and carry on, like a person seeing nothing happen
            lines = str(e).splitlines()
            msg = (lines[0][:200] if lines else "") + "".join(f" | {l.strip()[:160]}" for l in lines if "intercepts pointer events" in l)[:400]
            try:
                return f"Error: {type(e).__name__}: {msg}\n\n" + self.observe()
            except Exception:
                return f"Error: {type(e).__name__}: {msg}"

    def end_state(self):
        st = self.page.evaluate(END_JS)
        self.page.reload(wait_until="networkidle", timeout=60000)  # T04: the journal must survive closing the page
        self.page.wait_for_timeout(1000)
        st["journal_after_reload"] = self.page.evaluate("localStorage.getItem('way2bay-journal-v1')")
        return st


# ---------------------------------------------------------------- agents (one interface: start, step, results)
class AnthropicAgent:
    """Manual tool loop with the official SDK. The history is append-only (each response's content, thinking
    blocks included, goes back verbatim) and top-level cache_control caches the growing prefix."""
    PRICES = {"claude-sonnet-5-5": (2.0, 10.0, 0.10), "claude-opus-5-5": (4.0, 20.0, 0.20),  # USD/MTok in, out, cache read
              "claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-fable-5-2": (8.0, 40.0, 0.20)}  # cache write = 1.25 x in

    def __init__(self, model, effort):
        import anthropic
        if model not in self.PRICES:
            raise SystemExit(f"no price for {model}; add it to AnthropicAgent.PRICES")
        self.client, self.model, self.effort = anthropic.Anthropic(), model, effort
        self.tools = [{"name": n, "description": d, "input_schema": s} for n, d, s in TOOLS]

    def start(self, user, **_):
        self.messages = [{"role": "user", "content": user}]

    def step(self):
        r = self.client.messages.create(model=self.model, max_tokens=16000, system=SYSTEM, tools=self.tools,
                                        messages=self.messages, cache_control={"type": "ephemeral"},
                                        output_config={"effort": self.effort})
        self.messages.append({"role": "assistant", "content": r.content})
        u = r.usage
        pin, pout, pread = self.PRICES[self.model]
        cw, cr = u.cache_creation_input_tokens or 0, u.cache_read_input_tokens or 0
        cost = (u.input_tokens * pin + cw * pin * 1.25 + cr * pread + u.output_tokens * pout) / 1e6
        text = "".join(b.text for b in r.content if b.type == "text")
        calls = [{"id": b.id, "name": b.name, "args": b.input} for b in r.content if b.type == "tool_use"]
        return text, calls, cost, {"input": u.input_tokens, "cache_write": cw, "cache_read": cr, "output": u.output_tokens}, r.stop_reason

    def results(self, res):
        self.messages.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": c} for i, c in res]})


class OpenRouterAgent:
    """Any OpenRouter model through the Lab's shared LangChain model layer (lab/agents/models.py): ChatOpenRouter,
    cost as OpenRouter reports it (list price, flagged, when it does not)."""

    def __init__(self, model):
        sys.path.insert(0, str(ROOT / "lab"))
        from agents.models import call_cost, make_model
        self.model_id, self.call_cost = model, call_cost
        self.llm = make_model("openrouter:" + model).bind_tools(
            [{"type": "function", "function": {"name": n, "description": d, "parameters": sch}} for n, d, sch in TOOLS])

    def start(self, user, **_):
        from langchain_core.messages import HumanMessage
        self.messages = [HumanMessage(user)]

    def step(self):
        from langchain_core.messages import SystemMessage
        r = self.llm.invoke([SystemMessage(SYSTEM)] + self.messages)
        self.messages.append(r)
        text = r.content if isinstance(r.content, str) else "".join(c.get("text", "") for c in r.content if isinstance(c, dict))
        calls = [{"id": c["id"], "name": c["name"], "args": c["args"]} for c in r.tool_calls]
        u = r.usage_metadata or {}
        cost, _ = self.call_cost(r, self.model_id)
        return text, calls, cost, {"input": u.get("input_tokens", 0), "output": u.get("output_tokens", 0)}, \
            ("tool_use" if calls else (r.response_metadata or {}).get("finish_reason"))

    def results(self, res):
        from langchain_core.messages import ToolMessage
        self.messages += [ToolMessage(content=c, tool_call_id=i) for i, c in res]


class MockAgent:
    """Free: answers "unknown" at once. Every grader must fail it."""

    def start(self, user, **_):
        pass

    def step(self):
        return "", [{"id": "m1", "name": "answer", "args": {"text": "unknown"}}], 0.0, {}, "tool_use"

    def results(self, res):
        pass


class OracleAgent:
    """Free: opens the scripted v2 end state of the task (eval/results/ux_v2.json) and answers with the URL and
    the whole page text. Checks that the graders pass when the answer is on the page."""

    def __init__(self, site, browser):
        ux = json.loads((ROOT / "eval" / "results" / "ux_v2.json").read_text())
        self.urls = {k: t["url"].replace(ux["base"], site) for k, t in ux["tasks"].items() if t.get("url")}
        self.br = browser

    def start(self, user, tid):
        self.tid, self.n = tid, 0

    def step(self):
        self.n += 1
        if self.n == 1 and self.tid in self.urls:
            return "", [{"id": "o1", "name": "goto", "args": {"url": self.urls[self.tid]}}], 0.0, {}, "tool_use"
        if self.n == 2 and self.br.page.evaluate("""() => [...document.querySelectorAll('[aria-modal="true"], dialog:modal')]
                                                      .some((e) => e.getBoundingClientRect().width > 0)"""):
            return "", [{"id": "o3", "name": "press", "args": {"key": "Escape"}}], 0.0, {}, "tool_use"  # v3's first-visit intro
        page = self.br.page.evaluate("document.body.innerText")
        yes = "Yes. " if self.tid == "T06" else ""  # a page dump cannot make the yes/no call itself
        return "", [{"id": "o2", "name": "answer", "args": {"text": f"{yes}URL: {self.br.page.url}\n{page}"}}], 0.0, {}, "tool_use"

    def results(self, res):
        pass


# ---------------------------------------------------------------- the truth the graders use
def hav(p, q):
    r = math.pi / 180
    a = math.sin((q[1] - p[1]) * r / 2) ** 2 + math.cos(p[1] * r) * math.cos(q[1] * r) * math.sin((q[0] - p[0]) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def walk_min(m):
    return m * 1.3 / 80  # the frozen walk-minute rule


def _in_ring(x, y, ring):
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


class Areas:
    """Point-in-polygon over a GeoJSON FeatureCollection, with bounding boxes to skip most features."""

    def __init__(self, fc):
        self.items = []
        for f in fc["features"]:
            g = f["geometry"]
            polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"] if g["type"] == "MultiPolygon" else []
            xs = [c[0] for p in polys for c in p[0]]
            ys = [c[1] for p in polys for c in p[0]]
            if xs:
                self.items.append(((min(xs), min(ys), max(xs), max(ys)), polys, f["properties"]))

    def at(self, p):
        x, y = p
        for (x0, y0, x1, y1), polys, props in self.items:
            if x0 <= x <= x1 and y0 <= y <= y1 and any(_in_ring(x, y, q[0]) and not any(_in_ring(x, y, h) for h in q[1:]) for q in polys):
                return props
        return None


class Truth:
    ESSENTIALS = ("grocery", "pharmacy", "laundry", "gym")

    def __init__(self):
        J = lambda f: json.loads((DATA / f).read_text())
        pt = lambda f: {**f["properties"], "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
        self.tracts, self.zips = Areas(J("tracts.geojson")), Areas(J("rooms.geojson"))
        self.nbs = {f["properties"]["neighborhood"]: f["properties"] for f in J("neighborhoods.geojson")["features"]}
        st = {f["properties"]["name"]: tuple(f["geometry"]["coordinates"]) for f in J("stations.geojson")["features"]}
        self.st24, self.stgp, self.stdb = st["24th Street / Mission"], st["Glen Park"], st["Downtown Berkeley"]
        self.living = [pt(f) for f in J("living.geojson")["features"]]
        self.places = [pt(f) for f in J("places.geojson")["features"]]
        self.day = sorted((g for g in J("getaways.json")["getaways"] if g["km"] <= 100), key=lambda g: -g["views"])

    def weekly(self, p):
        t = self.tracts.at(p)
        if t and t.get("min_stanford") is not None and t.get("min_berkeley") is not None:
            return round((t["min_stanford"] + t["min_berkeley"]) * 2), t["id"]
        return None, t and t.get("id")

    def nearest(self, p, cat):
        x = min((x for x in self.living if x["cat"] == cat), key=lambda x: hav(p, (x["lon"], x["lat"])))
        return x["name"], round(walk_min(hav(p, (x["lon"], x["lat"]))))


# ---------------------------------------------------------------- reading answers
STOP = {"the", "and", "of", "at", "san", "francisco", "st", "street", "cafe", "coffee", "market", "books",
        "bookstore", "store", "shop", "inc"}


def fold(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return s.replace("’", "'")


def norm(s):
    return " " + re.sub(r"[^a-z0-9]+", " ", re.sub(r"['`]", "", fold(s))).strip() + " "


def key_tokens(name):
    return [t for t in norm(name).split() if len(t) >= 3 and t not in STOP][:2]


def named(name, text_n):
    """The name's first two distinctive words appear as words in the (normalized) text."""
    toks = key_tokens(name)
    return bool(toks) and all(f" {t} " in text_n for t in toks)


def minutes_in(text):
    t, vals = fold(text), set()
    for m in re.finditer(r"(\d+)\s*(?:h|hr|hrs|hours?)\.?\s*(?:and\s*)?(\d{1,2})\s*(?:m|mins?|minutes?)\b", t):
        vals.add(int(m[1]) * 60 + int(m[2]))
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:mins?|minutes?)\b", t):
        vals.add(float(m[1]))
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)\b(?!\s*\d)", t):
        vals.add(float(m[1]) * 60)
    return vals


def dollars_in(text):
    return {float(x.replace(",", "")) for x in re.findall(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)", text)}


def near(vals, targets, tol):
    return any(abs(v - t) <= tol for v in vals for t in targets if t is not None)


def hash_params(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).fragment, keep_blank_values=True).items()}


def as_point(s):
    try:
        lon, lat = (float(x) for x in str(s).split(",")[:2])
        return lon, lat
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- graders: (answer, end state, run) -> (pass, detail)
def _home(end, T):
    h = as_point(hash_params(end["url"]).get("home")) or T.st24
    return h, hav(h, T.st24)


def g_T01(ans, end, T, run):
    h, d = _home(end, T)
    exp, tract = T.weekly(h)
    got = minutes_in(ans)
    ok = d <= 500 and exp is not None and near(got, [exp], 2)
    return ok, f"home {d:.0f} m from 24th St Mission; expected {exp} min/week (tract {tract}); found {sorted(got)[:8]}"


def g_T02(ans, end, T, run):
    h, d = _home(end, T)
    exp = {c: T.nearest(h, c) for c in T.ESSENTIALS}
    a_n, s_n = norm(ans), norm(" ".join(run["seen"]))
    hit = {c: named(n, a_n) and named(n, s_n) for c, (n, _) in exp.items()}
    ok = d <= 500 and all(hit.values()) and " min" in a_n
    return ok, f"expected {exp}; named and seen: {hit}"


def g_T03(ans, end, T, run):
    h, d = _home(end, T)
    marks = json.loads(end.get("journal") or "{}").get("marks", {})
    a_n, s_n = norm(ans), norm(" ".join(run["seen"]))
    ok_places = [p.get("curated_name") or p["name"] for p in T.places
                 if (p.get("cat") in ("cafe", "books") or p.get("curated_layer") == "bookshop_notable") and p.get("name")
                 and not p.get("unnamed") and marks.get(p["id"], {}).get("status") != "been"
                 and walk_min(hav(h, (p["lon"], p["lat"]))) <= 15]
    hits = [n for n in ok_places if named(n, a_n) and named(n, s_n)]
    return d <= 500 and bool(hits), f"{len(ok_places)} cafés/bookshops within 15 min; named and seen: {hits[:5]}"


def g_T04(ans, end, T, run):
    marks = json.loads(end.get("journal_after_reload") or "{}").get("marks", {})
    hit = [m for m in marks.values() if "city lights" in fold(m.get("name", "")) and m.get("status") == "been"
           and str(m.get("note", "")).strip() and m.get("date")]
    return bool(hit), f"after reload: {hit[:1] or 'no City Lights mark with status been, a note and a date'}"


def g_T05(ans, end, T, run):
    t, s_n = fold(ans), norm(" ".join(run["seen"]))
    found = []
    for rank, g in enumerate(T.day):
        toks = key_tokens(g["name"])
        if not toks or not named(g["name"], norm(ans)) or not named(g["name"], s_n):
            continue
        m = re.search(rf"\b{re.escape(toks[0])}\b", t)
        window = t[m.start(): m.start() + 160] if m else ""
        dist = [(float(v), u) for v, u in re.findall(r"(\d+(?:\.\d+)?)\s*(km|kilomet\w*|mi\b|miles?)", window)]
        ok_d = any(abs(v - (g["km"] if u.startswith("k") else g["km"] * 0.621371)) <= max(2, 0.05 * v) for v, u in dist)
        if ok_d:
            found.append((m.start(), rank, g["name"]))
    found.sort()
    ranks = [r for _, r, _ in found[:5]]
    ok = len(found) >= 5 and ranks == sorted(ranks)
    return ok, f"{len(found)} day trips within 100 km named with their distance; site ranks in answer order {ranks}"


NEG = re.compile(r"\b(cannot|can not|can't|isn't|is not|not (?:on|in|covered|served|available)|no waymo)\b")
POS = re.compile(r"\b(yes|you can|can take|is (?:on|in|inside|within|covered|served))\b")


def says_yes(t):
    """Some sentence affirms (and does not also negate), and the answer does not open with "no"."""
    sents = [x.strip() for x in re.split(r"[.!?\n]+", t) if x.strip()]
    if sents and re.match(r"no\b", sents[0]):
        return False
    return any(POS.search(x) and not NEG.search(x) for x in sents)


def g_T06(ans, end, T, run):
    t = fold(ans)
    layer = hash_params(end["url"]).get("lens") == "waymo"
    yes = says_yes(t)
    return layer and yes, f"Waymo layer on: {layer}; answer says yes: {yes}"


def g_T07(ans, end, T, run):
    urls = [u.rstrip(".,;:") for u in re.findall(r"https?://[^\s)>\]\"'`]+", ans) if origin(u) == run["origin"]]
    if not urls:
        return False, "no link to this site in the answer"
    br = run["browser"]
    br.open(urls[-1])
    rows2 = br.page.evaluate(END_JS)["rows"]
    br.close()
    ok = end["seed_on"] > 0 and bool(end["rows"]) and end["rows"] == rows2
    return ok, f"seed filter on: {end['seed_on'] > 0}; rows at answer {len(end['rows'])}, link reopened {len(rows2)}"


def g_T08(ans, end, T, run):
    nb, z = T.nbs["Glen Park"], T.zips.at(T.stgp) or {}
    rents = [nb.get("rent_median_wavg"), z.get("hud_0br"), z.get("hud_1br")]
    rent = any(abs(d - r) <= 0.02 * r for d in dollars_in(ans) for r in rents if r)
    mins = near(minutes_in(ans), [nb["min_stanford"]], 2)
    ok = "glen park" in fold(ans) and rent and mins
    return ok, f"rent {rents} found: {rent}; Stanford {nb['min_stanford']} min found: {mins}"


def g_T09(ans, end, T, run):
    hp = hash_params(end["url"])
    h1, h2 = as_point(hp.get("home")), as_point(hp.get("home2"))
    if not (h1 and h2):
        h1, h2 = T.stgp, T.stdb
    if hav(h1, T.stgp) > hav(h2, T.stgp):
        h1, h2 = h2, h1
    placed = hav(h1, T.stgp) <= 2000 and hav(h2, T.stdb) <= 2000
    gp = T.nbs["Glen Park"]
    exp1 = [T.weekly(h1)[0], T.weekly(T.stgp)[0], round((gp["min_stanford"] + gp["min_berkeley"]) * 2)]
    exp2 = [T.weekly(h2)[0], T.weekly(T.stdb)[0]]
    mins = minutes_in(ans)
    a_n, s_n = norm(ans), norm(" ".join(run["seen"]))
    ess = lambda h: any(named(T.nearest(h, c)[0], a_n) and named(T.nearest(h, c)[0], s_n) for c in T.ESSENTIALS)
    parts = {"homes placed": placed, "weekly 1": near(mins, exp1, 2), "weekly 2": near(mins, exp2, 2),
             "two rents": len(dollars_in(ans)) >= 2, "essential 1": ess(h1), "essential 2": ess(h2)}
    return all(parts.values()), f"{parts}; expected weekly {exp1} and {exp2}"


GRADERS = {f"T0{i}": globals()[f"g_T0{i}"] for i in range(1, 10)}


# ---------------------------------------------------------------- one task, one arm
def run_task(agent, br, T, tid, text, a, spent_before):
    br.open()
    task = (CONTEXT.get(tid, "") + " " + text).strip()
    agent.start(f"Website: {br.site}\nTask: {task}\n\nThe page is open:\n\n{br.observe()}", tid=tid)
    steps = calls = 0
    cost, usage, log, answer, why = 0.0, {}, [], None, ""
    t0 = time.time()
    while answer is None:
        if calls >= a.max_calls:
            why = "model-call limit"
            break
        if spent_before + cost >= a.max_usd:
            why = "budget"
            break
        try:
            text_out, tcalls, c, u, stop = agent.step()
        except Exception as e:
            why = f"model error: {type(e).__name__}: {str(e)[:300]}"
            break
        calls += 1
        cost += c
        for k, v in (u or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                usage[k] = usage.get(k, 0) + v
        if not tcalls:
            if text_out.strip() and stop in ("end_turn", "stop"):
                answer, why = text_out, "answered in text"
            else:
                why = f"stopped: {stop}"
            break
        res = []
        for tc in tcalls:
            name, args = tc["name"], tc.get("args") or {}
            if name == "answer":
                answer = str(args.get("text", ""))
                break
            if name in STEP_TOOLS and steps >= a.max_steps:
                out = "Step limit reached: call answer now."
            else:
                steps += name in STEP_TOOLS
                out = br.act(name, args)
            log.append({"tool": name, "args": args, "url": br.page.url})
            res.append((tc["id"], out))
        if answer is None:
            agent.results(res)
    end = br.end_state()
    run = {"seen": br.seen, "origin": br.origin, "browser": br}
    br.close()
    if answer is None:
        ok, detail = False, f"no answer ({why})"
    else:
        try:
            ok, detail = GRADERS[tid](answer, end, T, run)
        except Exception as e:
            ok, detail = False, f"grader error: {type(e).__name__}: {e}"
    return {"pass": bool(ok), "detail": detail, "steps": steps, "model_calls": calls, "cost_usd": round(cost, 5),
            "usage": usage, "seconds": round(time.time() - t0, 1), "stopped": why or "answered", "answer": answer,
            "end_url": end["url"], "actions": log}


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve_commit(sha):
    """Serve site/ exactly as it was at a commit (git archive), on a free local port."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        raise SystemExit("--commit takes a commit hash")
    d = Path(tempfile.mkdtemp(prefix=f"way2bay-{sha[:7]}-"))
    arc = subprocess.Popen(["git", "-C", str(ROOT), "archive", sha, "site"], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(d)], stdin=arc.stdout, check=True)
    arc.wait()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(d / "site")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--site", help="URL of the map, e.g. https://pracha.me/way2bay/site/")
    src.add_argument("--commit", help="serve site/ from this commit locally (v1 = c0b49d8, v2 = 4762faa)")
    ap.add_argument("--label", required=True, help="arm name for the results, e.g. v1, v2, v3")
    ap.add_argument("--provider", choices=["anthropic", "openrouter", "mock", "oracle"], required=True)
    ap.add_argument("--model", default="mock")
    ap.add_argument("--effort", default="medium", help="Anthropic output_config.effort")
    ap.add_argument("--tasks", default=",".join(TASK_IDS))
    ap.add_argument("--max-usd", type=float, default=1.00)
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS)
    ap.add_argument("--max-calls", type=int, default=MAX_CALLS)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    site = serve_commit(a.commit) if a.commit else a.site.rstrip("/") + "/"
    # the frozen file is not strict YAML (an A03 line starts with a quoted string), so read the task texts directly
    texts = dict(re.findall(r"^- id: (T0\d)\n  text: (.+)$", (ROOT / "eval" / "questions_v2.yaml").read_text(), re.M))
    tids = [t.strip() for t in a.tasks.split(",") if t.strip()]
    slug = re.sub(r"[^a-z0-9.-]+", "-", f"{a.provider}-{a.model}".lower())
    out = Path(a.out or ROOT / "eval" / "results" / f"b01_{a.label}_{slug}.json")
    T = Truth()
    res = {"item": "B01", "label": a.label, "site": a.site or f"commit {a.commit}", "provider": a.provider, "model": a.model,
           "effort": a.effort if a.provider == "anthropic" else None, "limits": {"max_steps": a.max_steps, "max_calls": a.max_calls,
           "max_usd": a.max_usd, "max_text_chars": MAX_TEXT, "max_elements": MAX_ELEMENTS}, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "tasks": {}}
    spent = 0.0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        br = Browser(browser, site)
        agent = {"anthropic": lambda: AnthropicAgent(a.model, a.effort), "openrouter": lambda: OpenRouterAgent(a.model),
                 "mock": MockAgent, "oracle": lambda: OracleAgent(site, br)}[a.provider]()
        for tid in tids:
            if spent >= a.max_usd:
                print(f"budget reached (${spent:.4f} >= ${a.max_usd:.2f}); {tid} and later not run")
                break
            r = run_task(agent, br, T, tid, texts[tid], a, spent)
            spent += r["cost_usd"]
            res["tasks"][tid] = r
            print(f"{tid} {'PASS' if r['pass'] else 'fail'}  steps {r['steps']:>2}  calls {r['model_calls']:>2}  ${r['cost_usd']:.4f}  "
                  f"{r['seconds']:>5}s  {r['detail'][:150]}", flush=True)
            n_pass = sum(t["pass"] for t in res["tasks"].values())
            res["summary"] = {"passed": n_pass, "run": len(res["tasks"]), "cost_usd": round(spent, 4),
                              "steps_on_passed": [t["steps"] for t in res["tasks"].values() if t["pass"]]}
            out.write_text(json.dumps(res, indent=1, ensure_ascii=False))
        browser.close()
    s = res.get("summary", {})
    print(f"B01 {a.label} {a.provider}/{a.model}: {s.get('passed', 0)}/{s.get('run', 0)} passed, ${s.get('cost_usd', 0):.4f} -> {out}")


if __name__ == "__main__":
    main()
