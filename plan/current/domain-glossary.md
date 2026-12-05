---
title: "Domain Glossary - da-brain memory capture"
summary: "Definitions of domain terms used within this feature."
status: "active"
version: "0.2.0"
---
# Domain Glossary - da-brain memory capture

**Skill:** [plan](../skills/ravintio-plan/SKILL.md) (updated by any agent that introduces a new domain term)
**Feature:** 0000037-da-brain-memory-capture
**Version:** 0.2.0

Release 1 terms stay in force, as recorded in `plan/_archive/0000007-da-brain-core-2026-11-29/domain-glossary.md`. This glossary adds release 2 terms.

## Terms

| Term | Definition | Aliases | Used In |
|------|-----------|---------|---------|
| Extraction | One call to `claude-haiku-5-5` that turns one interaction into candidate memories, entities, and relations | | da-brain |
| Extractor | The core thread that runs extractions for `pending` interactions | | da-brain |
| Extraction status | The state of an interaction's extraction: `pending`, `done`, `paused`, or `failed` | `extraction_status` | da-brain |
| Candidate | A memory from an extraction that has not passed deduplication yet | | da-brain |
| Duplicate | A candidate at cosine similarity 0.92 or more to a stored memory or an earlier candidate | | da-brain |
| Entity | A named person, project, tool, organisation, place, or other thing that memories mention | | da-brain |
| Normalised name | An entity name in lower case, with edge whitespace removed and inner whitespace collapsed | `normalized_name` | da-brain |
| Relation | A subject entity, a short predicate, and an object entity, from one memory | | da-brain |
| Graph | The entities, memory links, and relations in `brain.db` | entity graph | da-brain |
| Expansion | Following memory to entity to memory links from search hits, up to a number of hops | expanded search | da-brain |
| Hop | One step from a memory through a shared entity to another memory | | da-brain |
| Credit error | An API response that says the account has no credit or hit its spend limit | | da-brain |
| Pause | The extractor state after a missing key, a rejected key (401 or 403), or a credit error, with no API call for one hour | | da-brain |
| Key provider | The function that reads the Claude API key from the Keychain, else the environment | | da-brain |
| Max API credit | The monthly Claude API credit that comes with the human's Claude Max plan | | da-brain |
| CLI | The `da-brain` command with `ask` and `status` | | da-brain |
| Origin | The label on a search result that says where it came from: `saved` for a memory that a person or Claude saved, `extracted` for a memory that the extractor stored, `logged` for an interaction. An extracted memory reads as unverified (S-015) | | da-brain |
