"""TraceMiddleware: records every model call and tool call of one agent run, and adds the FreeHand meter.

Per model call: turn, the model's reasoning text (when it returns one) and its answer text, tokens in/out and
reasoning tokens (usage_metadata), cost (OpenRouter's, or list price flagged `estimated`), the model that served
it, finish reason, the tool calls it asked for, and seconds.
Per tool call: name, arguments, the full output text, error flag, and seconds.
With `meter=True`, each tool result ends with the running totals, as in FreeHand.
"""
from __future__ import annotations

import time

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import AIMessage, ToolMessage

from agents.models import call_cost


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return str(content)


def reasoning_of(msg) -> str | None:
    """Reasoning text from OpenRouter models (additional_kwargs.reasoning_content) or reasoning content blocks."""
    if msg is None:
        return None
    r = (msg.additional_kwargs or {}).get("reasoning_content")
    if not r and isinstance(msg.content, list):
        r = "".join(c.get("reasoning", "") or c.get("text", "") for c in msg.content if isinstance(c, dict) and c.get("type") == "reasoning")
    return r or None


def transcript(messages) -> list[dict]:
    """The conversation exactly as the model saw it (tool results include the meter where one was added)."""
    out = []
    for m in messages:
        d = {"role": {"human": "user", "ai": "assistant"}.get(m.type, m.type), "content": text_of(m.content)}
        if m.type == "ai":
            if reasoning_of(m):
                d["reasoning"] = reasoning_of(m)
            if m.tool_calls:
                d["tool_calls"] = [{"id": c.get("id"), "name": c["name"], "args": c["args"]} for c in m.tool_calls]
        if m.type == "tool":
            d.update({"tool_call_id": m.tool_call_id, "name": m.name, "status": m.status})
        out.append(d)
    return out


class TraceMiddleware(AgentMiddleware):
    def __init__(self, model_id: str, max_turns: int, meter: bool = False):
        super().__init__()
        self.model_id, self.max_turns, self.meter = model_id, max_turns, meter
        self.events: list[dict] = []
        self.turns = 0
        self.cost = 0.0
        self.tokens = [0, 0]
        self.estimated = False
        self.t0 = time.time()

    async def awrap_model_call(self, request, handler):
        t = time.time()
        resp = await handler(request)
        msg = next((m for m in reversed(resp.result) if isinstance(m, AIMessage)), None)
        cost, est = call_cost(msg, self.model_id) if msg is not None else (0.0, False)
        u = (msg.usage_metadata or {}) if msg is not None else {}
        self.turns += 1
        self.cost += cost
        self.estimated |= est
        self.tokens[0] += u.get("input_tokens", 0)
        self.tokens[1] += u.get("output_tokens", 0)
        meta = (msg.response_metadata or {}) if msg is not None else {}
        self.events.append({
            "type": "model", "turn": self.turns, "seconds": round(time.time() - t, 2),
            "tokens_in": u.get("input_tokens", 0), "tokens_out": u.get("output_tokens", 0),
            "reasoning_tokens": (u.get("output_token_details") or {}).get("reasoning", 0),
            "cost_usd": round(cost, 8), "cost_estimated": est,
            "served_by": meta.get("model_name") or meta.get("model"), "provider": meta.get("provider"),
            "finish_reason": meta.get("finish_reason"),
            "reasoning": reasoning_of(msg),
            "text": text_of(msg.content) if msg is not None else "",
            "tool_calls": [{"name": c["name"], "args": c["args"]} for c in (msg.tool_calls if msg is not None else [])],
        })
        return resp

    async def awrap_tool_call(self, request, handler):
        t = time.time()
        call = request.tool_call
        out = await handler(request)
        if isinstance(out, ToolMessage):
            body = text_of(out.content)
            self.events.append({"type": "tool", "turn": self.turns, "name": call["name"], "args": call.get("args", {}),
                                "output": body, "error": out.status == "error" or body.startswith("error:") or body.lstrip().startswith('{"error"'),
                                "seconds": round(time.time() - t, 2)})
            if self.meter:
                body += (f"\n[meter] turn {self.turns}/{self.max_turns} · tokens in {self.tokens[0]:,} / out {self.tokens[1]:,}"
                         f" · cost ${self.cost:.4f} · {time.time() - self.t0:.1f}s")
                out = ToolMessage(content=body, tool_call_id=out.tool_call_id, name=out.name, status=out.status)
        return out


class FinalAnswerMiddleware(AgentMiddleware):
    """Harness v2: at the last allowed model call, the model gets no tools and one line asking it to answer from what it
    has. Without it, the call limit ended the run right after the model's last tool round, so everything it had gathered
    was lost (293 items; harness review, 2026-12-08). It adds no tool rounds: the information budget is unchanged."""

    NOTE = ("You have no more tool calls. Answer now from what the tools returned, in exactly the answer format the request "
            "asks for.")

    def __init__(self, limit: int, note: str | None = None):
        super().__init__()
        self.limit, self.calls, self.forced = limit, 0, False
        self.note = note or self.NOTE

    async def awrap_model_call(self, request, handler):
        from langchain_core.messages import HumanMessage
        self.calls += 1
        if self.calls >= self.limit:
            self.forced = True
            request = request.override(tools=[], messages=[*request.messages, HumanMessage(self.note)])
        return await handler(request)
