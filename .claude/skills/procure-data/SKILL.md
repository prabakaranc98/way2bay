---
name: procure-data
description: Refresh or extend way2bay's data with a budget-capped Firecrawl workflow - discover providers (free), get (capped, sequential), extract compact records, clean, verify (rules + independent page fetch), propose a diff, apply only accepted rows, re-score data quality. Use for "update the AI company funding/valuations", "procure more data", "refresh a layer", or as the data step of a gis-steward cycle.
---

# procure-data

**get → extract → clean → verify → propose → apply → measure**, with every Firecrawl call counted against a cap stated
before the first call.

## Budget rules (owner's, from memory: firecrawl-budget)
- State a **hard cap** in credits and calls before the first call. Check it after every call:
  `python3 lab/procure/ledger.py check --cap-credits <cap>`.
- **Sequential only:** no parallel workers or sub-agents making Firecrawl calls.
- Free first: Alexandria discovery (`alexandria_library_search`, `firecrawl_find_tools` with `includeCosts`), official
  open-data portals, Wikidata, and plain HTTP fetches.
- Prefer **bulk provider calls**, where one call covers many records (for example Fireround `rounds/search`, 5 credits
  for up to 50 rounds), over per-entity calls.
- Never run a web search that names one company: it can attach a billed provider record.
- Record every call: `python3 lab/procure/ledger.py add --tool <tool> --what "<provider capability page>" --credits <n>`.
  Report the totals at the end.

## Steps
1. **Plan.** Pick the target table and fields, read the current quality score (`lab/evals/data_quality.py`), choose
   the provider and capability (free discovery), and set the cap.
2. **Get.** Call the provider through `alexandria_library_read`. For each record, append one compact JSON line to
   `data/raw/firecrawl/<date>/<provider>-<capability>.jsonl`, copying only the fields you need, exactly as returned.
   For funding rounds:
   - `id`, `company{name, domain, headquarters}`, `stage`, `stage_as_written`
   - `amount{usd_millions, as_written}`, `valuation{usd_millions}`, `total_as_written`
   - `announced_on`, `certainty`, `evidence`
   - `primary_source{url, kind}`, `sources[{url, publisher}]` (at most 3)
3. **Extract, clean and verify** (deterministic): `.venv/bin/python lab/procure/rounds.py propose --fetch`.
   - It matches records to our rows and keeps only newer rounds or missing valuations.
   - It drops certainty "expected" or "unconfirmed", and flags "reported".
   - It requires the evidence sentence to state the amount, and a company or tier-1 source.
   - With `--fetch`, it opens the cited page over plain HTTP and requires the amount and the company name on it.
     That check is independent of Firecrawl and of the LLM that copied the record.
4. **Propose.** Read `lab/results/procure/rounds_proposals.md`, a diff with evidence. No data changes at this step.
5. **Apply** (owner's go, or the steward's cycle card):
   `.venv/bin/python lab/procure/rounds.py apply --ids <ids>`. It writes only accepted rows and appends to
   `data/curated/ai_companies_log.md`.
6. **Measure.** Rebuild the layer (`make build` or the one `pipeline/build_*.py`, then `make mcp`). Then
   `lab/evals/data_quality.py` (before and after), `make test`, and `lab/evals/gaps.py`.

## Never
- Write a figure that no fetched page states.
- Apply while another run (an eval, or a steward cycle) is reading or writing the same file.
- Change frozen benchmarks because the data moved. Data changes go in DECISIONS.md, and benchmarks get new versions.
