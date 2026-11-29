# Dependency Graph

> Living document. Shows which components and services depend on which. Updated after every pipeline run.

Last updated: 0000007-da-brain-core

```mermaid
flowchart LR
    CD[Claude Desktop] -->|MCP over stdio| B[da-brain]
    CC[Claude Code] -->|MCP over stdio and hooks| B
    B -->|HTTPS, Entra ID| A[Azure OpenAI]
```

## Edges

| From | To | Mechanism | Per-component list |
|------|----|-----------|--------------------|
| Claude Desktop | da-brain | Starts `da-brain-mcp` and calls its tools | [interface contract](da-brain/interface-contract.md) |
| Claude Code | da-brain | Starts `da-brain-mcp` and runs `da-brain-hook` | [interface contract](da-brain/interface-contract.md) |
| da-brain | Azure OpenAI | Embeds text with `text-embedding-3-small` | [dependencies](da-brain/dependencies.md) |

Claude Desktop, Claude Code, and Azure OpenAI sit outside this repository. da-brain depends on no other component.
