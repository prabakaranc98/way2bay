# Traces

Every run of the baygeo agent writes one file here: `<provider>__<model>__<arm>.jsonl`.
- `lab/evals/run.py` writes them.
- `lab/evals/analyze.py` reads them.
- `lab/evals/export.py` flattens them into `items.parquet` and `steps.parquet`.
- Free scripted runs (`oracle__*`, `mock__*`) are not committed.
- `pilot-2026-12-07/` holds the first runs, made before the traces recorded reasoning and transcripts.
  Their rows and costs are valid.

## Lines

**`{"type": "manifest", ...}`**, once per run session, before its items:
- **Code and data:** `git`, `git_dirty`, `bench` (name, version, frozen), `data_build_date`,
  `served_mcp_sha256`.
- **Run settings:** `model`, `arm`, `server` (repo, served or url), `limits` (model calls, meter, timeout).
- **Prompt and tools:** `system_prompt` (the exact text) and `system_prompt_sha256`; `tools` (name,
  description and schema, as the MCP server listed them).
- **Environment:** `packages` (langchain, langgraph, mcp, fastmcp, …), `python`.

**`{"type": "item", ...}`**, once per benchmark item:

| Field | Meaning |
|---|---|
| `id`, `skill`, `arm`, `model` | which item, under which configuration |
| `question`, `gold` | the prompt as sent (choices included) and the deterministic gold answer |
| `answer`, `confidence`, `stop` | the parsed final answer; `stop` is one of `answer`, `format`, `length` (the output budget ran out while reasoning), `turn_limit`, `error` |
| `checks` | life tasks only: each checker's result (`check`, `ok`, `note`) |
| `correct`, `correct_lenient` | scored by `lab/score.py`; lenient differs only for compass directions |
| `cost_usd`, `tokens` [in, out], `reasoning_tokens`, `seconds` | totals for the item |
| `events` | every model call and tool call, in order (below) |
| `messages` | the conversation exactly as the model saw it, with reasoning on assistant turns and the meter in tool results |

A **model event** has:
- `turn` and `seconds`
- `reasoning`: the model's reasoning text, when the provider returns one
- `text`: the visible answer text
- `tool_calls`: name and arguments
- `tokens_in`, `tokens_out`, `reasoning_tokens`
- `cost_usd`, with `cost_estimated` true when it was priced from the list
- `served_by` and `finish_reason`

A **tool event** has `name`, `args`, `output` (the full text, before any meter), `error` and `seconds`.

The API key is never written. Tool outputs are public data.

## Uses

- **Failure analysis:** the taxonomy in `analyze.py`. It covers no look-up, had the evidence but misread,
  never got the evidence, turn limit and format.
- **Reasoning against outcome:** does reasoning length, or hedging in the reasoning, predict a wrong answer?
  Join `steps.reasoning` to `items.correct`.
- **Tool-use patterns:** first tool chosen, repeated or failed look-ups, and calls per skill.
  `items.tools_used` is the sequence.
- **Benchmark validity:** items where every model is "wrong" with the same answer are candidates for a bad
  gold. That is how the five freshness items in v0.1 were found.
- **Training and distillation data:** correct trajectories with their reasoning are ready-made examples of
  grounded geospatial tool use. Filter on `correct` and `stop = 'answer'`.
- **Replay:** `messages` plus the manifest's prompt and tool schemas reproduce what the model was given.

```sql
-- DuckDB, after `make lab-export`
SELECT model, arm, skill, avg(correct::int) AS acc, avg(reasoning_tokens) AS think
FROM 'lab/traces/items.parquet' GROUP BY ALL ORDER BY model, arm, skill;
```
