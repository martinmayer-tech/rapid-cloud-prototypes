# da-brain

A local second brain for Claude. It stores requests, answers, and memories, and serves them over MCP and the `da-brain` command. The core extracts memories and an entity graph in the background. See `docs/da-brain/` for the run guide and the design.

| Script | Use |
|--------|-----|
| `da-brain-core` | The core service. It owns the data and runs the extractor. |
| `da-brain-mcp` | The MCP adapter for Claude Desktop and Claude Code |
| `da-brain-hook` | The Claude Code hook client |
| `da-brain` | `ask QUESTION` answers from the brain on Claude Opus 5.5. `status` shows the extraction counts and key state. |

Store the Claude key in the macOS Keychain with `security add-generic-password -s da-brain -a anthropic -w`. The command prompts for the key. Set `DA_BRAIN_EXTRACTOR=off` to stop the extractor.
