"""Model providers behind one small interface.

    step(system, messages, tools) -> Step(text, tool_calls, usage, cost_usd, model)

messages use a neutral shape: {"role": "user"|"assistant"|"tool", ...}; each provider converts.
- AnthropicProvider: official `anthropic` SDK, Messages API (Claude models directly).
- OpenRouterProvider: OpenRouter's OpenAI-compatible Chat Completions via the `openai` SDK
  (base_url https://openrouter.ai/api/v1, key in OPENROUTER_API_KEY). OpenRouter returns usage
  with `cost` automatically (credits); we record it as reported.
- MockProvider: free, deterministic plumbing check (one tool call, then "unknown").
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

# USD per million tokens (input, output) for direct Anthropic calls; OpenRouter reports cost itself.
ANTHROPIC_PRICES = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50),
                    "claude-fable-5-2": (8.0, 40.0)}


@dataclass
class Step:
    text: str = ""
    tool_calls: list = field(default_factory=list)  # [{"id", "name", "args"}]
    usage: dict = field(default_factory=dict)        # {"input", "output", "cached"}
    cost_usd: float = 0.0
    model: str = ""
    stop: str = ""


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str, effort: str = "medium"):
        import anthropic
        self.client, self.model, self.effort = anthropic.Anthropic(), model, effort

    def _messages(self, messages):
        out = []
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["content"]})
            elif m["role"] == "assistant":
                blocks = ([{"type": "text", "text": m["content"]}] if m.get("content") else []) + \
                         [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["args"]} for c in m.get("tool_calls", [])]
                out.append({"role": "assistant", "content": blocks})
            elif m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                    out[-1]["content"].append(block)  # all results of one turn in a single user message
                else:
                    out.append({"role": "user", "content": [block]})
        return out

    def step(self, system, messages, tools):
        kw = dict(model=self.model, max_tokens=16000, system=system, messages=self._messages(messages),
                  output_config={"effort": self.effort})
        if tools:
            kw["tools"] = [{"name": t.name, "description": t.description, "input_schema": t.schema, "strict": True} for t in tools]
        # Server-side refusal fallbacks on (default routing); a fallback answer is flagged by the runner.
        r = self.client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
        pin, pout = ANTHROPIC_PRICES.get(self.model, (0, 0))
        text = "".join(b.text for b in r.content if b.type == "text")
        calls = [{"id": b.id, "name": b.name, "args": b.input} for b in r.content if b.type == "tool_use"]
        fallback = any(getattr(i, "type", "") == "fallback_message" for i in (r.usage.iterations or []))
        return Step(text, calls, {"input": r.usage.input_tokens, "output": r.usage.output_tokens,
                                  "cached": getattr(r.usage, "cache_read_input_tokens", 0) or 0, "fallback": fallback},
                    (r.usage.input_tokens * pin + r.usage.output_tokens * pout) / 1e6, r.model, r.stop_reason)


class OpenRouterProvider:
    name = "openrouter"

    def __init__(self, model: str):
        from openai import OpenAI
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise SystemExit("Set OPENROUTER_API_KEY (an OpenRouter key) to use --provider openrouter.")
        self.client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key,
                             default_headers={"X-Title": "way2bay lab"})
        self.model = model

    def _messages(self, system, messages):
        out = [{"role": "system", "content": system}]
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["content"]})
            elif m["role"] == "assistant":
                msg = {"role": "assistant", "content": m.get("content") or ""}
                if m.get("tool_calls"):
                    msg["tool_calls"] = [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["args"])}}
                                         for c in m["tool_calls"]]
                out.append(msg)
            elif m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
        return out

    def step(self, system, messages, tools):
        kw = dict(model=self.model, messages=self._messages(system, messages), max_tokens=8000)
        if tools:
            kw["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.schema}} for t in tools]
        r = self.client.chat.completions.create(**kw)
        ch = r.choices[0]
        calls = []
        for c in ch.message.tool_calls or []:
            try:
                args = json.loads(c.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {"_invalid_json": c.function.arguments}
            calls.append({"id": c.id, "name": c.function.name, "args": args})
        u = r.usage
        cost = getattr(u, "cost", None)
        if cost is None and getattr(u, "model_extra", None):
            cost = u.model_extra.get("cost")
        cached = 0
        if getattr(u, "prompt_tokens_details", None):
            cached = getattr(u.prompt_tokens_details, "cached_tokens", 0) or 0
        return Step(ch.message.content or "", calls, {"input": u.prompt_tokens, "output": u.completion_tokens, "cached": cached},
                    float(cost or 0.0), r.model or self.model, ch.finish_reason)


class MockProvider:
    """Free plumbing check: calls the first tool once with a harmless argument, then answers 'unknown'."""
    name = "mock"

    def __init__(self, model: str = "mock"):
        self.model = model

    def step(self, system, messages, tools):
        called = any(m["role"] == "tool" for m in messages)
        if tools and not called:
            t = tools[0]
            args = {"query": "SELECT count(*) AS n FROM places"} if t.name == "sql" else {k: "San Francisco" for k in t.schema.get("required", [])}
            return Step("", [{"id": "mock-1", "name": t.name, "args": args}], {"input": 0, "output": 0}, 0.0, "mock", "tool_use")
        return Step('{"answer": "unknown", "confidence": 0}', [], {"input": 0, "output": 0}, 0.0, "mock", "end_turn")


def make(provider: str, model: str, effort: str = "medium"):
    if provider == "anthropic":
        return AnthropicProvider(model, effort)
    if provider == "openrouter":
        return OpenRouterProvider(model)
    if provider == "mock":
        return MockProvider(model)
    raise SystemExit(f"unknown provider {provider}")
