"""Free scripted chat models for plumbing checks through the real agent, middleware and MCP server.

oracle  makes the item's reference tool calls (lab/evals/reference.py), then answers from their output.
        Through MCP it must score what the direct tools oracle scores (148/148).
mock    calls one tool with a harmless argument, then answers "unknown". It must score 0.
"""
from __future__ import annotations

import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from agents.middleware import text_of
from evals.reference import answer_from, reference_calls


class ScriptedChat(BaseChatModel):
    policy: str
    item: dict
    tool_names: list = []

    @property
    def _llm_type(self) -> str:
        return f"scripted-{self.policy}"

    def bind_tools(self, tools, **kwargs: Any):
        return self.model_copy(update={"tool_names": [getattr(t, "name", None) or t.get("name") for t in tools]})

    def _reply(self, messages) -> AIMessage:
        results = [m for m in messages if isinstance(m, ToolMessage)]
        if self.policy == "oracle" and "reference" in self.item:  # life tasks: answer with the generator's reference solution
            return AIMessage(content=json.dumps({"answer": self.item["reference"], "confidence": 1}))
        if self.policy == "oracle":
            calls = reference_calls(self.item)
            if not results and calls and all(n in self.tool_names for n, _ in calls):
                return AIMessage(content="", tool_calls=[{"name": n, "args": a, "id": f"oracle-{i}", "type": "tool_call"}
                                                         for i, (n, a) in enumerate(calls)])
            if results:
                ans = answer_from(self.item, [text_of(m.content).split("\n[meter]")[0] for m in results])
                return AIMessage(content=json.dumps({"answer": ans, "confidence": 1}))
            return AIMessage(content='{"answer": "unknown", "confidence": 0}')
        # mock
        if self.tool_names and not results:
            name = "find_place" if "find_place" in self.tool_names else self.tool_names[0]
            args = {"name": "San Francisco"} if name == "find_place" else {"query": "SELECT count(*) AS n FROM places"}
            return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "mock-0", "type": "tool_call"}])
        return AIMessage(content='{"answer": "unknown", "confidence": 0}')

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        msg = self._reply(messages)
        msg.usage_metadata = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        return ChatResult(generations=[ChatGeneration(message=msg)])
