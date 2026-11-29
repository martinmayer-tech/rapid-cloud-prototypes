# da-brain instructions for Claude

This file belongs to the da-brain prototype. It is separate from the `CLAUDE.md` at the repository root, which governs the RAVINTIO pipeline.

da-brain is the human's second brain. You reach it through the MCP server `da-brain`.

## Before you answer

Call `search_brain` when earlier context may help. Examples are the human's projects, preferences, and past decisions. Use a short query with the key words. Cite what you use by its date and type.

## After you answer

- If the human installed the Claude Code hooks, do nothing. The hooks log every turn.
- If the hooks are absent, call `log_interaction` with the human's request and your answer.

## What to save

Call `save_memory` for a durable fact that a later session should know. Pick one category:

| Category | Use for |
|----------|---------|
| `fact` | A lasting fact about the human, their work, or their setup |
| `preference` | How the human likes things done |
| `project` | A project the human works on, with its goal and state |
| `decision` | A choice the human made, with the reason |

- Write one idea in each memory, as a full sentence.
- Add a few lower-case tags, such as `python` or `da-brain`.
- Do not save passing chat, guesses, or anything the human did not confirm.

## Never save secrets

Never put a password, an API key, a token, or any credential in the brain. Do not save personal data that the human has not asked you to keep. If a message holds a secret, leave it out of every tool call.

## Working in this folder

- The code lives in `da_brain/` and the tests in `tests/`. Run the tests with `uv run pytest -q`.
- Only the core service writes `brain.db`, `journal/`, and `vault/`. If the core runs, never edit `~/.da-brain/` by hand.
- Docs live in `docs/da-brain/` at the repository root, not in this folder.
