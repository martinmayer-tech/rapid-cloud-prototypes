---
title: "Cost Model - da-brain core"
summary: "The running cost of release 1: Azure OpenAI embeddings only."
status: "draft"
version: "0.1.0"
---
# Cost Model - da-brain core

**Feature:** 0000007-da-brain-core

## Spend

| Item | Unit price | Basis | Monthly estimate |
|------|-----------|-------|------------------|
| Azure OpenAI `text-embedding-3-small` | About $0.02 per 1M tokens (unverified list price) | Heavy use: 9,000 turns of about 1,000 tokens, plus queries | About $0.18 |
| Azure OpenAI, extreme use | Same | 90,000 turns | About $1.80 |
| Local compute on the Mac | £0 | The core service and SQLite | £0 |
| GitHub Actions | £0 within the free minutes of the plan | One workflow run per PR | £0 |

## Notes

- Release 1 makes no Claude API call. The Haiku extractor arrives in release 2, paid from the Claude Max monthly API credit.
- The unit price comes from a third-party calculator. Check the Azure OpenAI pricing page before relying on it.
- No fixed monthly fee applies to a pay-as-you-go Azure OpenAI deployment.
