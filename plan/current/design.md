# Design - 0000037-da-brain-memory-capture

## Feature
- Problem: release 1 stores whole interactions, but nothing turns them into memories, links them, or answers from them outside Claude apps.
- Adoption mode: standard-iterative
- Feature ID: 0000037-da-brain-memory-capture
- Version: 0.2.0, a minor bump from 0.1.0
- Discovery: see `plan/current/discovery.md`

## Product Layer
- User stories:
  - US-001: As a Claude user, I have my interactions turned into memories in the background, so that the brain learns from every session.
  - US-002: As the human, I rely on extraction to stop when the Max API credit runs out, so that I pay nothing extra.
  - US-003: As a Claude user, I let Claude find memories linked through shared entities, so that related context surfaces.
  - US-004: As the human, I ask a question from the terminal and get an answer that uses my brain.
  - US-005: As the human, I run lint in development and CI, so that style defects never reach validation.
  - US-006: As the human, I get a version check that ignores the vendored pack, and PR checks that re-run on description edits.
- Acceptance criteria confirmed: 12 (AC-1 to AC-12 in `plan/current/feature-brief.md`)
- Constraints: no spend beyond the Max API credit. The API key never reaches a file, a log, or a test. Release 1 ADRs stay in force.
- Integrations: Claude API (`claude-haiku-5-5` for extraction, `claude-opus-5-5` for the CLI), macOS Keychain, the release 1 integrations

## Architecture Layer
- Latency target: deferred, as in release 1
- Availability target: not applicable, a local process
- Scalability target: one person, about 10,000 interactions
- Durability target: logging never waits for extraction. A failed or paused extraction loses no interaction. Each extracted memory lands once.
- Cost boundary: the Claude Max monthly API credit. The extractor pauses on a credit error and retries at most once an hour.
- Security: the key comes from `security find-generic-password -s da-brain -a anthropic -w`, else `ANTHROPIC_API_KEY`. No log, error message, or test holds it. Data classification unchanged: personal and confidential.
- Data privacy: each interaction now also goes to the Claude API for extraction. The run guide states this data flow.
- Observability: log events `extraction_done`, `extraction_paused`, `extraction_failed` with ids and counts only.

## Engineering Layer
- Stack: release 1 stack, plus `anthropic` (runtime) and `ruff` (dev). Build target: local.
- Components: da-brain only.
- New layers inside da-brain:
  - Key provider: Keychain through the `security` command, then the environment. Returns None when neither holds a key.
  - Extractor thread in the core: takes interactions with status `pending`, calls Haiku 5.5 with structured output and effort `low`. It deduplicates candidates by embedding at cosine 0.92, or by normalised text when embeddings fail. It then journals one `extraction` entry per interaction.
  - Writer: stores an `extraction` entry in one transaction: the memories, their entities and relations, and the interaction's status `done`. Vault files follow, as for any memory.
  - Credit and key handling: no key or a credit error sets status `paused`. A refusal or bad output sets `failed`. A paused interaction retries at most once an hour.
  - Graph: storage methods for entities, memory links, relations, and a recursive expansion up to 3 hops. `search_brain` gains `expand` and `hops`.
  - CLI `da-brain`: `ask` retrieves the top 5 results and calls Opus 5.5 with adaptive thinking and server-side refusal fallbacks. It prints the answer and logs the pair tagged `cli`. `status` shows pending, paused, and failed counts and whether a key exists.
- Data ownership: unchanged. The core service owns every table, including the graph.
- Schema: migration v1 to v2, approved at `docs/da-brain/migrations/proposed-schema-v2-extraction-and-graph.md`. The core backs up `brain.db` to `brain.db.v1.bak` before it upgrades.
- Pipeline fixes: remove `ravintio-zero/component.yml` from `ravintio-zero/version-files.txt`. Add `edited` to the `pull_request` types in `.github/workflows/ravintio.yml`. Add `uv run ruff check` to `.github/workflows/da-brain.yml`.
- API versioning: new routes stay under `/v1/`.

## Component Paths
- src/da-brain/
- docs/da-brain/
- docs/adr/
- ./docs/
- .github/workflows/
- ravintio-zero/version-files.txt
- plan/state/
- ./product.yml

## Scope
- In: AC-1 to AC-12.
- Out: medium security findings (0000026 to 0000028), remote brain (0000006), backup (0000012), memory update and delete (0000022).
- Deferred: latency target. Blocks nothing.

## Assumptions
- The human links a Console organisation to the Max plan and stores its key in the Keychain. Impact if wrong: extraction stays paused, and everything else works.
- Haiku 5.5 supports structured output - impact if wrong: use a strict tool definition with `tool_choice` `auto`.
- The `security` command exists on the Mac - impact if wrong: the environment fallback applies.

## Risks
- Extraction sends every interaction to the Claude API a second time - likelihood: high, impact: medium. Mitigation: the run guide names the data flow. Hooks stay opt-in.
- Haiku returns duplicates or noise - likelihood: medium, impact: medium. Mitigation: cosine 0.92 dedupe and a cap of 10 memories per interaction.
- A credit error is misread as a fatal error - likelihood: medium, impact: medium. Mitigation: a test simulates the exact credit error text.
- The pack's setup refresh restores `version-files.txt` - likelihood: low, impact: low. Mitigation: AC-9 runs after the fix, and entry 0000036's text goes to Zero.
- The release is about 9 points, over the 8-point budget - likelihood: high, impact: medium. Mitigation: the CLI is the first item to trim if P2 overruns.

## Dependencies
- Upstream: Claude API, Azure OpenAI, macOS Keychain
- Downstream: release 3 (0000006) reuses the extractor and the graph
- Approved dependencies: release 1 list, plus `anthropic` and `ruff`

## Active Skills
None

## Skill Map
| Requirement | Best-fit Skill | Rationale |
|-------------|----------------|-----------|
| US-001 extractor | ravintio-test-writer, ravintio-implementer | New background behaviour, tests with a stubbed client |
| US-002 credit safety | ravintio-test-writer, ravintio-implementer | Error paths need exact failing tests |
| US-003 graph | ravintio-test-writer, ravintio-implementer | Storage and search changes with fixed data |
| US-004 CLI | ravintio-test-writer, ravintio-implementer | Command with a stubbed client |
| US-005 lint | ravintio-implement | Config plus a CI step |
| US-006 fixes | ravintio-implement | Two one-line config edits with checks |

## Repo Instructions
`ravintio-overrides/instructions/prototype-layout.md`: code in `src/{id}/`, docs in `docs/{id}/`, migration proposals in `docs/{id}/migrations/`.

## Confirmation
Human confirmed this design before proceeding: yes // Date and Time confirmed: 29 NOV 2026 @ 09:36 PM UTC
