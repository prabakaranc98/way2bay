"""Chat models for the agent. One spec string per model:

    openrouter:<vendor/model>   any OpenRouter model (key: OPENROUTER_API_KEY, read from the environment or .env)
    oracle | mock               free scripted models for plumbing checks (lab/evals/scripted.py)

Cost: OpenRouter reports each call's cost in `response_metadata["cost"]`. When a call comes back without it,
`Pricing` prices the tokens from OpenRouter's public model list and the trace marks the cost as estimated.
"""
from __future__ import annotations

import json
import os
import urllib.request
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path = ROOT / ".env") -> None:
    """KEY=VALUE lines from .env into the environment, without overriding what is set. Values are never printed."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


MAX_TOKENS = 8000  # default output budget per model call (reasoning + answer); runs may override it (run.py --max-tokens)


def make_model(spec: str, max_tokens: int = MAX_TOKENS):
    if spec.startswith("openrouter:"):
        load_env()
        if not os.environ.get("OPENROUTER_API_KEY"):
            raise SystemExit("Set OPENROUTER_API_KEY (environment or .env) to use openrouter: models.")
        from langchain_openrouter import ChatOpenRouter
        # request_timeout goes to the OpenRouter SDK as `timeout_ms` (langchain-openrouter 0.3.0), so it is in
        # milliseconds here: 180 (meant as seconds) made every call time out and retry for minutes.
        return ChatOpenRouter(model=spec.split(":", 1)[1], max_tokens=max_tokens, app_title="way2bay lab",
                              max_retries=2, request_timeout=180_000)
    if spec in ("oracle", "mock"):
        return None  # built per item by lab/evals/scripted.py
    raise SystemExit(f"unknown model spec {spec!r}: use openrouter:<vendor/model>, oracle or mock")


@lru_cache(maxsize=1)
def _price_list() -> dict:
    req = urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": "way2bay-lab"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return {m["id"]: m.get("pricing", {}) for m in json.load(r)["data"]}


def price(model_id: str) -> tuple[float, float] | None:
    """USD per token (input, output) from OpenRouter's public list, or None."""
    p = _price_list().get(model_id)
    if not p:
        return None
    return float(p.get("prompt") or 0), float(p.get("completion") or 0)


def call_cost(msg, model_id: str) -> tuple[float, bool]:
    """(cost in USD, estimated?) for one AIMessage."""
    reported = (getattr(msg, "response_metadata", None) or {}).get("cost")
    if reported is not None:
        return float(reported), False
    u = getattr(msg, "usage_metadata", None) or {}
    if not (u.get("input_tokens") or u.get("output_tokens")):
        return 0.0, False  # scripted models, or a call that used no tokens
    p = price(model_id)
    if p is None:
        raise RuntimeError(f"no cost reported and no list price for {model_id}: refusing to run unmetered")
    return u.get("input_tokens", 0) * p[0] + u.get("output_tokens", 0) * p[1], True


def openrouter_key_usage() -> dict | None:
    """The key's spend so far, as OpenRouter reports it (no secret is returned or logged)."""
    load_env()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return None
    req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r).get("data", {})
    except OSError:
        return None
    return {k: d.get(k) for k in ("usage", "limit", "limit_remaining", "is_free_tier") if k in d}
