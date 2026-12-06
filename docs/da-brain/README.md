# da-brain docs

A local second brain for Claude. Release 0.2.0 extracts memories and an entity graph in the background, and adds the `da-brain` command. Code lives in `src/da-brain/`.

| File | What it holds |
|------|---------------|
| [purpose.md](purpose.md) | What da-brain does, who uses it, and what it leaves out |
| [run-guide.md](run-guide.md) | Mac steps from Azure setup to a verified memory, the Claude key, the `da-brain` command, upgrade, tests, and troubleshooting |
| [interface-contract.md](interface-contract.md) | MCP tools, the resource, the core API summary, the hook input, the CLI, scripts, and environment variables |
| [c4-architecture.md](c4-architecture.md) | Context, container, and component diagrams |
| [data-contract.md](data-contract.md) | The SQLite schema and the data folder files |
| [dependencies.md](dependencies.md) | Libraries with versions, Azure OpenAI, the Claude API, and the macOS Keychain |
| [risk.md](risk.md) | How each planned risk stands in the code |
| [scope.md](scope.md) | What releases 0.1.0 and 0.2.0 deliver, leave out, and defer |
| [quirks.md](quirks.md) | Surprises in the libraries and the code |
| [tech-debt.md](tech-debt.md) | Known debt, with backlog entries |
| [test-coverage.md](test-coverage.md) | Test counts by file and by requirement |
| [chat-instructions.md](chat-instructions.md) | Project instructions to paste into Claude Desktop |
| [claude_desktop_config.json](claude_desktop_config.json) | The `mcpServers` snippet for Claude Desktop |
| [claude-code-hooks.json](claude-code-hooks.json) | The hooks snippet for Claude Code |

The Claude Code config is `src/da-brain/.mcp.json`. The Claude Code instructions are `src/da-brain/CLAUDE.md`.
