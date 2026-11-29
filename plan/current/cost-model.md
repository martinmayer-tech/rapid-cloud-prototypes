---
title: "Cost Model - da-brain memory capture"
summary: "The running cost of release 2: Haiku 5.5 extraction and Opus 5.5 CLI answers from the Max API credit, plus release 1 embeddings."
status: "draft"
version: "0.2.0"
---
# Cost Model - da-brain memory capture

**Feature:** 0000037-da-brain-memory-capture

## Spend

Claude list prices from the Claude API reference, cached on 2026-11-03. Token counts per call are estimates.

| Item | Unit price | Basis | Monthly estimate |
|------|-----------|-------|------------------|
| `claude-haiku-5-5` extraction | $0.10 per 1M input, $0.50 per 1M output | 9,000 interactions, about 2,500 input and 600 output tokens each | About $5 |
| Haiku extraction, one-off upgrade backlog | Same | Every release 1 interaction once, at the same size per call | About $0.50 per 1,000 interactions |
| `claude-opus-5-5` CLI answers | $4 per 1M input, $20 per 1M output | 100 asks, about 4,000 input and 2,000 output tokens each, thinking included | About $5.60 |
| Azure OpenAI embeddings | Release 1 rate | Release 1 volume, plus candidate memories | Under $0.50 |
| Local compute and GitHub Actions | £0 | As release 1 | £0 |

## Cost boundary

- All Claude spend comes from the Claude Max monthly API credit, in a Console organisation with auto-reload off and no purchased credits.
- When the credit runs out, the API returns a credit error. The extractor pauses and retries once an hour. The CLI exits 3. Spend stops at the credit.
- The plan sets the credit amount. This model does not assume a figure. If the estimate above exceeds the credit, extraction pauses until it renews.

## Notes

- A server-side refusal fallback on the CLI bills the fallback model's tokens. The refusal itself costs nothing.
- The extractor makes at most 3 requests per interaction, through `max_retries` 2.
- Check the Claude pricing page before relying on the unit prices.
