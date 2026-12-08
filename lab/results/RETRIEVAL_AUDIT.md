# Retrieval audit: each retriever on its own (C08)

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->


No LLM. The query is the persona's curiosity and liked kinds; top 10 results per request, 25 requests; the checker decides. *Fit* = real, a liked kind, within the walk of a station the request allows. *Discovered* = fit, not known, not what the keyword search returns for the request.

| retriever | results | fit the request | discovered |
|---|---|---|---|
| bm25 | 250 | 1% | 1% |
| bm25 + kinds filter | 250 | 1% | 1% |
| dense | 250 | 1% | 1% |
| dense + kinds filter | 250 | 3% | 2% |
| hybrid | 250 | 4% | 4% |
| hybrid + kinds filter | 250 | 5% | 5% |
| keyword | 250 | 11% | 10% |
| knowledge-graph RAG | 250 | 70% | 62% |
| hybrid near every allowed station | 236 | 100% | 87% |
| graph program (reference) | 206 | 100% | 100% |
