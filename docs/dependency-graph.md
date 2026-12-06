# Dependency Graph

> Living document. Shows which components and services depend on which. Updated after every pipeline run.

Last updated: 0000037-da-brain-memory-capture

```mermaid
flowchart LR
    CD[Claude Desktop] -->|MCP over stdio| B[da-brain]
    CC[Claude Code] -->|MCP over stdio and hooks| B
    T[Terminal] -->|da-brain CLI| B
    B -->|HTTPS, Entra ID| A[Azure OpenAI]
    B -->|HTTPS, API key| API[Claude API]
    B -->|security command| K[macOS Keychain]
```

## Edges

| From | To | Mechanism | Per-component list |
|------|----|-----------|--------------------|
| Claude Desktop | da-brain | Starts `da-brain-mcp` and calls its tools | [interface contract](da-brain/interface-contract.md) |
| Claude Code | da-brain | Starts `da-brain-mcp` and runs `da-brain-hook` | [interface contract](da-brain/interface-contract.md) |
| Terminal | da-brain | Runs the `da-brain` CLI with `ask` and `status` | [interface contract](da-brain/interface-contract.md) |
| da-brain | Azure OpenAI | Embeds text with `text-embedding-3-small` | [dependencies](da-brain/dependencies.md) |
| da-brain | Claude API | The extractor thread calls `claude-haiku-5-5`. The `da-brain ask` command calls `claude-opus-5-5`. Both use the `anthropic` SDK. | [dependencies](da-brain/dependencies.md) |
| da-brain | macOS Keychain | Reads the API key with `security find-generic-password`, then falls back to `ANTHROPIC_API_KEY` | [dependencies](da-brain/dependencies.md) |

Claude Desktop, Claude Code, the terminal, Azure OpenAI, the Claude API, and the Keychain sit outside this repository. da-brain depends on no other component.
