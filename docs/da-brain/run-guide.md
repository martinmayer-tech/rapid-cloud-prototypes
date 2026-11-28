# da-brain run guide for the Mac

**Component:** da-brain
**Feature:** 0000007-da-brain-core

This guide takes you from a clean Mac to a brain that stores a memory. Each step gives the command to run or the file to edit.

> **Privacy warning.** The brain holds personal text in `~/.da-brain/`. Do not sync `~/.da-brain/vault/` to iCloud Drive or Obsidian Sync. A sync sends your memories off the Mac. The data folder sits outside iCloud Drive by default, so leave it there.

> **Data flow.** The core sends the text of each memory and interaction to your Azure OpenAI resource to make embeddings. No other text leaves the Mac.

> **HTTP mode.** `da-brain-mcp --http` opens a TCP port on 127.0.0.1 with no authentication. Any process on the Mac can then read the brain. Use it only for a local test on a single-user Mac, and stop it afterwards.

## 1. Prerequisites

- macOS.
- `uv`. Install it from the [uv documentation](https://docs.astral.sh/uv/).
- The Azure CLI (`az`). Install it from the [Azure CLI documentation](https://learn.microsoft.com/cli/azure/).
- An Azure subscription that allows Azure OpenAI.
- `git`, to clone the repository in step 5.
- Claude Desktop, Claude Code, or both.

Claude Desktop starts commands without your shell `PATH`. Find the absolute path of `uv` now, because step 7 needs it.

```bash
which uv
```

## 2. Create an Azure OpenAI resource

Use the Azure portal, or run the commands below. Replace the names in capitals.

```bash
az login
az group create --name da-brain-rg --location YOUR-REGION
az cognitiveservices account create \
  --name YOUR-RESOURCE-NAME --resource-group da-brain-rg \
  --kind OpenAI --sku S0 --location YOUR-REGION \
  --custom-domain YOUR-RESOURCE-NAME
```

Entra ID sign-in needs the custom domain, so keep that flag. Choose a region where `text-embedding-3-small` is available.

## 3. Deploy text-embedding-3-small

```bash
az cognitiveservices account deployment create \
  --name YOUR-RESOURCE-NAME --resource-group da-brain-rg \
  --deployment-name text-embedding-3-small \
  --model-name text-embedding-3-small --model-version "1" \
  --model-format OpenAI --sku-name Standard --sku-capacity 10
```

The deployment name becomes `DA_BRAIN_AZURE_DEPLOYMENT` in step 6. Read the endpoint, which becomes `DA_BRAIN_AZURE_ENDPOINT`, with this command.

```bash
az cognitiveservices account show \
  --name YOUR-RESOURCE-NAME --resource-group da-brain-rg \
  --query properties.endpoint --output tsv
```

## 4. Grant your account the role

da-brain signs in with your Azure account and uses no API key. Give your account the role "Cognitive Services OpenAI User" on the resource.

```bash
az role assignment create \
  --assignee "$(az ad signed-in-user show --query id --output tsv)" \
  --role "Cognitive Services OpenAI User" \
  --scope "$(az cognitiveservices account show \
    --name YOUR-RESOURCE-NAME --resource-group da-brain-rg \
    --query id --output tsv)"
```

A new role can take a few minutes to take effect.

## 5. Sign in and install

```bash
az login
git clone <the repository URL> rapid-cloud-prototypes
cd rapid-cloud-prototypes/src/da-brain
uv sync
```

## 6. Set the Azure settings

Add both lines to your shell profile, such as `~/.zshrc`, and open a new terminal.

```bash
export DA_BRAIN_AZURE_ENDPOINT="https://YOUR-RESOURCE-NAME.openai.azure.com/"
export DA_BRAIN_AZURE_DEPLOYMENT="text-embedding-3-small"
```

The core inherits these from whichever process starts it first. Claude Code and its hooks inherit your shell environment. Claude Desktop reads the `env` block in step 7.

## 7. Connect Claude Desktop

1. Open `~/Library/Application Support/Claude/claude_desktop_config.json`. Create it if it does not exist.
2. Copy the `da-brain` entry from `docs/da-brain/claude_desktop_config.json` into the `mcpServers` object. If the file has other servers, keep them.
3. Replace `/ABSOLUTE/PATH/TO/uv` with the output of `which uv`.
4. Replace `/ABSOLUTE/PATH/TO/rapid-cloud-prototypes` with the absolute path of your clone.
5. Replace the endpoint and deployment placeholders with your values.
6. Quit Claude Desktop with Cmd+Q and open it again.

The tools `save_memory`, `log_interaction`, and `search_brain` now appear in a chat.

## 8. Connect Claude Code

Pick one option.

**Option A: the project config.** Start Claude Code in `src/da-brain/`. It reads `.mcp.json` there, and you approve the `da-brain` server on the first start.

```bash
cd rapid-cloud-prototypes/src/da-brain
claude
```

**Option B: any folder.** Register the server for your user.

```bash
claude mcp add --scope user da-brain -- \
  "$(which uv)" run --directory /ABSOLUTE/PATH/TO/rapid-cloud-prototypes/src/da-brain da-brain-mcp
```

Run `/mcp` inside Claude Code to check that `da-brain` shows as connected.

## 9. Add the Claude Code hooks

The hooks log every turn, so capture does not depend on Claude calling a tool.

1. Open `docs/da-brain/claude-code-hooks.json`.
2. Replace `/path/to/rapid-cloud-prototypes` with the absolute path of your clone. If `uv` is not on the hook `PATH`, use the output of `which uv` in place of `uv`.
3. Merge the `hooks` object into `~/.claude/settings.json`. If that file already has `UserPromptSubmit` or `Stop` hooks, add the new entries to the lists.
4. Restart Claude Code.

With the hooks on, Claude does not need to call `log_interaction`.

## 10. Add the chat instructions

Claude Desktop chat does not run hooks, so Claude must choose to log. Open a Claude Desktop project and paste the text from `docs/da-brain/chat-instructions.md` into its project instructions. Claude Code reads `src/da-brain/CLAUDE.md` in that folder.

## 11. Verify

1. In Claude Desktop or Claude Code, ask: "Save a memory in da-brain. Category preference: I like short answers."
2. Wait a few seconds. The writer embeds and stores each write in the background.
3. Count the stored memories.

```bash
sqlite3 ~/.da-brain/brain.db "select count(*) from memories"
```

4. Look for the vault file.

```bash
ls ~/.da-brain/vault/memories/preference/
```

5. Ask Claude to search da-brain for "short answers". The memory comes back with its date and category.

The count is at least 1 and a `.md` file exists. If a step fails, see "Troubleshooting" after the test steps.

## Run the tests

The suite runs offline with a fake embedder and takes under a minute.

```bash
cd rapid-cloud-prototypes/src/da-brain
uv run pytest -q
```

One test calls the real Azure service. It skips unless you set `DA_BRAIN_AZURE_ENDPOINT`. To run it, export both Azure variables, run `az login`, then run `uv run pytest -m azure`.

## Troubleshooting

| Symptom | Cause and fix |
|---------|---------------|
| A tool says "The da-brain is unavailable" | The core stopped after the adapter started. Restart Claude Desktop or Claude Code. See backlog entry 0000021. |
| The tools do not appear in Claude Desktop | Check the JSON syntax and the absolute paths in the config. Use the output of `which uv`. Quit with Cmd+Q and reopen. |
| Search returns `"vector": false`, or only keyword matches | The login expired, the role is missing, or the Azure variables are not set. A sign-in failure logs `event=azure_sign_in_failed` in `core.log`. Run `az login`, check steps 4 and 6, and restart the core. Rows keep storing, and the writer fills the vectors within 10 minutes of a good sign-in. |
| No row appears after a save | Read `~/.da-brain/core.log`. The lines name events such as `stored`, `embedding_failed`, and `store_failed`. They hold no request text. |
| A stale `core.sock` after a crash | The next client starts a new core, which removes the old socket. If it still fails, delete `~/.da-brain/core.sock` and retry. |
| A core process exits with code 3 | Another core already runs for this data folder. This is normal when two clients start together. The adapter does not show it. To read the message, run `uv run da-brain-core` by hand from `src/da-brain`. |
| A core process exits with code 2 | `DA_BRAIN_EMBEDDER` holds a value other than `azure` or `fake`. Unset it. |
| You changed an Azure setting | Stop the core with `pkill -f da_brain.core`. The next client starts it with the new settings. |

## Where the data lives

| Path | Content |
|------|---------|
| `~/.da-brain/brain.db` | The database |
| `~/.da-brain/vault/memories/` | One Markdown file for each memory |
| `~/.da-brain/journal/` | Writes the writer has not stored yet |
| `~/.da-brain/core.log` | The core log |

Set `DA_BRAIN_HOME` to use another folder. Keep its path short, because a Unix socket path has a length limit. Nothing backs up this folder yet (backlog entry 0000012).
