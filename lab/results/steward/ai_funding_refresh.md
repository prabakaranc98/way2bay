# AI company funding refresh: steward cycle, 2026-12-07

- Owner's request: "companies and valuation, and fundings are not up to date".
- The cycle card and outcome are in `DECISIONS.md` (2026-12-07). The row-level detail is in `data/curated/ai_companies_log.md`, section "Refresh 2026-12-07 (gis-steward)".
- **Result: failed on its main prediction, change kept.**

## What changed

`data/curated/ai_companies.csv` still has 150 rows. It has 3 new columns at the end: `valuation_usd`, `valuation_date` and `valuation_source_url`. 25 rows were touched: 13 have changed figures, dates, sources or a valuation, and 12 got notes only. The other 125 rows are unchanged in their first 23 fields.

| Company | Total: old → new | Total as of: old → new | Last round: old → new | Valuation (post-money) |
|-|-|-|-|-|
| Anthropic | $60B → same | 2026-04-16 → same | Series H $65B, 2026-05-28 (source now the company page) | $965B, 2026-05-28 |
| Crusoe | $2.9B → same | 2026-04-16 → same | same | $30.9B, 2026-09-17 |
| Mistral AI | $3.1B → same | 2026-04-16 → same | none → Series D, about $3.58B (€3B), 2026-09-08 | about $24.39B (more than €21B), 2026-09-08 |
| Cyera | $1.7B → $2.3B ("more than") | 2026-04-16 → 2026-06-10 | none → $600M, 2026-06-10 | — (basis not stated) |
| Nuro | $2.3B → same | 2025-08 → 2025-08-21 | Series E $203M, 2025-08 → 2025-08-21 | $6B, 2025-08-21 |
| Dexterity | $291M → same | 2025-03 → 2025-03-12 | same | $1.65B, 2025-03-11 (per Bloomberg) |
| Uniphore | $870M → same | 2025-10 → 2025-10-22 | same | — |
| Hedra | $44M → same | 2025-05 → 2025-05-16 | same | — |
| Safe Superintelligence | $3B → same | same | $1B, 2024-09-04 → $2B, 2025-04-12 (FT report, not confirmed) | — |
| Cohere | $1.6B → same | same | $500M, 2025-08 → Series E initial close, 2026-10-29, amount not disclosed | — |
| Perplexity | $1.7B → same | same | $200M "Series E", 2025-09 → $200M unlabeled, 2025-09-10 (TechCrunch replaces LinkedIn) | — |
| Baseten | same | same | date 2026-06 → 2026-06-22 | — |
| Fireworks AI | same | same | source changed to the company page | — |

**Notes only:** OpenAI, Databricks, Cognition, Sierra, Fal, SambaNova, Ayar Labs, Viz.ai, Mercor, Reflection AI, Skild AI, Thinking Machines Lab.

**Valuations.**
- 5 rows got a valuation.
- 16 more have a valuation stated without a pre- or post-money basis. They are kept in notes and listed in the log. Cohere's CAD 35.7B target is not counted.

## Measures

The scorer reads `site/data`, which was not rebuilt. So the CSV was re-scored with a scratch copy of the scorer, mapping the CSV the same way as `pipeline/build_site_data.py`.

| Measure | Before | After | Predicted |
|-|-|-|-|
| Total dated before the last round | 16 | 15 | 10 or fewer |
| Fresh total within 90 days | 3.3% | 3.3% | 6–10% |
| Has valuation (columns passed through) | 0% | 3.3% (5) | 10–15% |
| Has valuation (pipeline as it is) | 0% | 0% | — |
| Has last round | 86.7% | 88.0% | — |
| Dated / sourced / verified | 60 / 62 / 58.7% | unchanged | unchanged |
| Funding total undated | 10 | 6 | — |
| All listed problems | 569 | 563 | — |

**Why the stale count barely moved.**
- 3 of the 16 were fixed: Uniphore, Dexterity and Hedra. Each had a month-only date and now has a full date from its source.
- 2 rows newly show as stale: Mistral AI and Cohere. They now carry their 2026 rounds, but their Forbes totals predate those rounds.
- 13 of the 16 have no fetched page that states a cumulative total after the round. Under the no-summing rule, search alone cannot fix them.

## Web calls

- 48 calls against a cap of 60: 21 WebSearch and 27 WebFetch. One fetch failed: Reuters cannot be fetched.
- No Firecrawl calls. Company names only in queries. No model spend.

## Could not find

- **No stated total after the latest round:** OpenAI, Anthropic, Databricks, Crusoe, Cognition, Sierra, Baseten, Mercor, Fal, Fireworks AI, SambaNova, Ayar Labs (a 2026-only figure) and Viz.ai.
- **OpenAI:** no fetchable preferred page on the $11B tranche.
- **Mercor:** no fetchable preferred page.
- **Reflection AI:** the 2026 round appears on aggregator pages only.
- **Thinking Machines Lab and Perplexity:** 2026 talks only.
- **Cohere:** the amount closed was not disclosed.

## Doubtful

- **Inconsistent `stage`:** the column was not edited. Mistral AI and Cohere should be growth by the log's rule, and Perplexity unknown.
- **Stale `notable_investors`:** SSI and Cohere still list the investors of their earlier rounds.
- **Not company-confirmed:** the rounds for SSI and Perplexity, and the valuation for Dexterity.
- **Mistral AI:** the USD figures are TechCrunch's conversions.
- **Cyera:** sourced to SecurityWeek (trade press).
- **WebFetch quotes:** they are a model's reading of each page and were not checked against the raw HTML.
- **Scorer:** a month-only date such as "2025-10" counts as dated but escapes the age checks. Fixing four such dates raised "funding total N days old" from 71 to 74.

## Owner decisions this cycle surfaced

1. **Publish the valuations.**
   - `funding()` in `pipeline/build_site_data.py` does not pass `valuation_*` through, and `meta.json` has no entry for those fields.
   - Until both change, the published "has valuation" stays at 0%.
2. **Valuation basis.** Accept "valued at $X" with no stated basis as a valuation, flagged as "basis not stated"? That would fill 16 more rows from URLs fetched in this cycle (3.3% → 14%).
3. **Stale totals.** Choose one:
   - allow a derived total (last stated total plus later stated rounds), marked as derived;
   - keep the totals and show "total as of <date>; later rounds: …" on the card.

## Remaining stale companies (next cycle)

**Total still dated before the last round (15):** OpenAI, Anthropic, Databricks, Mistral AI, Crusoe, Cohere, SambaNova, Cognition, Ayar Labs, Sierra, Baseten, Mercor, Fal, Fireworks AI, Viz.ai.

**Not checked this cycle, last round over 365 days old (40, largest totals first):**
- **With a stated total:** Lambda, Xaira Therapeutics, Lightmatter, Applied Intuition, Abridge, Glean, d-Matrix, Hippocratic AI, EvenUp, Periodic Labs, Genesis Therapeutics, Augment Code, Turing, Typeface, EnCharge AI, Invisible Technologies, Eudia, Gamma, Krea, Essential AI, E2B, Virtue AI, Moonlake AI, LlamaIndex.
- **With no total:** Ambience Healthcare, Browser Use, Distyl AI, Dyna Robotics, Ellipsis Health, Figure AI, Harmonic, Imbue, Luma AI, Pika, Reka AI, Sesame, The Bot Company, You.com, Scale AI, Writer.

**Undated total, not checked this cycle:** Eudia, Cresta (2024-11), 1X Technologies, Listen Labs (2026), Creatify AI.
