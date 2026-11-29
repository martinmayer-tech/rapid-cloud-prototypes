---
title: "ADR 0004: da-brain embeddings on Azure OpenAI"
summary: "da-brain embeds text with Azure OpenAI text-embedding-3-small everywhere, signed in with Entra ID, behind an embedder interface."
status: "accepted"
component: "da-brain"
version: "0.1.0"
---
# ADR-0004 - da-brain embeddings on Azure OpenAI

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Component:** da-brain
**File:** `docs/adr/0004-da-brain-embeddings-azure-openai.md`
**Date:** 2026-11-28

## Context

Hybrid search needs an embedding for each chunk of text. Anthropic offers no embeddings API. The human doubted that a local model runs well inside a small cloud container. They chose a cloud embedding service (option C in discovery) for the Mac and the cloud alike. Release 3 hosts da-brain on Azure, so the human chose Azure OpenAI. The human also chose an Entra ID login over an API key.

## Decision

- An `Embedder` interface with two backends: `azure` and `fake`.
- The `azure` backend calls Azure OpenAI `text-embedding-3-small` through the official `openai` Python SDK. It gets tokens from `azure-identity` with the human's `az login` on the Mac. Release 3 uses a managed identity.
- The endpoint and deployment name come from `DA_BRAIN_AZURE_ENDPOINT` and `DA_BRAIN_AZURE_DEPLOYMENT`. No API key exists anywhere.
- Each vector has 1,536 numbers and stores its model name.
- Text longer than about 400 tokens splits into overlapping chunks.
- If the embedder fails, the row stores with no vector and the writer fills it later.
- The `fake` backend hashes word tokens into a vector, so tests run offline.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| A. Local model with `fastembed` (`BAAI/bge-small-en-v1.5`) | Free per call, works offline | About 1 GB of memory and a slower cold start in a cloud container. A second vector space if the cloud differs. | The human doubted it runs well in the cloud |
| B. Hosted embedding API (Voyage AI) | Small container | A new vendor, an API key, and text sent to a third party | A cloud-native service needs no extra key |
| C on Amazon Bedrock (Titan Text Embeddings V2) | Same shape and similar price | Release 3 hosts on Azure | The human chose Azure |
| D. A separate embedding container | Full control of the model | Two containers to pay for and run | Too many moving parts for one person |
| An API key in the environment | No extra library | A secret on disk | The human chose Entra ID |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | The writer and search call the embedder. Setup needs Azure. |

## Consequences

**Positive:**
- The Mac and the cloud share one vector space, so data moves with no re-embedding.
- No model files or extra memory on the Mac or in the container.
- No API key to leak.

**Negative:**
- Semantic search needs the network. Offline, keyword search still works.
- A small cost, estimated under $2 a month at heavy use, from unverified list prices.
- Text leaves the Mac for embedding.

**Risks:**
- R-004: Azure is unreachable or the login expires. Rows store without vectors and fill in later.
- R-011: Azure processing terms apply to the embedded text.

## Related ADRs

- 0003 - related-to: the writer calls the embedder
- 0005 - related-to: search embeds each query

## Supersedes

- None

## Superseded By

- None
