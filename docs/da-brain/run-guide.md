# da-brain run guide for the Mac

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

This guide takes you from a clean Mac to a brain that stores a memory. Each step gives the command to run or the file to edit.

> **Privacy warning.** The brain holds personal text in `~/.da-brain/`. Do not sync `~/.da-brain/vault/` to iCloud Drive or Obsidian Sync. A sync sends your memories off the Mac. The data folder sits outside iCloud Drive by default, so leave it there.

> **Data flow.** The core sends the text of each memory and interaction to your Azure OpenAI resource to make embeddings. From release 0.2.0 the core also sends each logged interaction to the Claude API, so Claude Haiku 5.5 can extract memories. `da-brain ask` sends your question and the matching results to Claude Opus 5.5. No other text leaves the Mac. Set `DA_BRAIN_EXTRACTOR=off` to stop the extractor.

> **HTTP mode.** `da-brain-mcp --http` opens a TCP port on 127.0.0.1 with no authentication. Any process on the Mac can then read the brain. Use it only for a local test on a single-user Mac, and stop it afterwards.

## 1. Prerequisites

- macOS.
- `uv`. Install it from the [uv documentation](https://docs.astral.sh/uv/).
- The Azure CLI (`az`). Install it from the [Azure CLI documentation](https://learn.microsoft.com/cli/azure/).
- An Azure subscription that allows Azure OpenAI.
- `git`, to clone the repository in step 5.
- Claude Desktop, Claude Code, or both.
- A Claude API key from a Console organisation linked to your Claude Max plan, with auto-reload off. Extraction and `da-brain ask` need it. Step 12 stores it.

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

## 12. Store the Claude API key

Extraction and `da-brain ask` read the key from the macOS Keychain. Store it with this command. Do not type the key after `-w`. With `-w` last, the command prompts for the key, so the key never enters your shell history or a file.

```bash
security add-generic-password -s da-brain -a anthropic -w
```

Paste the key at the prompt and press Return. The service name `da-brain` and the account name `anthropic` must match, because the code reads exactly that entry.

- To replace a stored key, add `-U` before `-w`.
- To check that the entry exists, run `uv run da-brain status` and look for `key: present`.
- The fallback is the environment variable `ANTHROPIC_API_KEY`. The code uses it only when the Keychain gives no key. Set it for a single terminal session and never write it in a profile file that git tracks.
- The Keychain lookup times out after 5 seconds. The first lookup can show a Keychain access prompt. Choose "Always Allow" so the core does not wait.

Restart the core after you store the key. A restart resumes paused work at once. Without a restart, the extractor waits out the hour.

```bash
pkill -f da_brain.core
```

## 13. Check extraction

The extractor starts with the core. It works through interactions with the status `pending`, oldest first, one at a time. Set `DA_BRAIN_EXTRACTOR=off` before the core starts to turn it off. The value `claude` is the default. Any other value, including `Claude` or `OFF`, makes the core exit with code 2.

Read the counts with the CLI or the health route.

```bash
uv run da-brain status
curl --unix-socket ~/.da-brain/core.sock http://localhost/v1/health
```

The health body holds `extraction` with four counts.

| Count | Meaning |
|-------|---------|
| `pending` | Waiting for extraction, or retrying after a network error or a 5xx |
| `done` | Extracted, with its memories stored |
| `paused` | Held back by a missing key, a bad key, or a credit error |
| `failed` | Claude refused, the output was invalid, or the API rejected the request. The interaction stays searchable. Extraction does not retry it (backlog entry 0000046). |

### The pause

The extractor pauses in three cases.

- No key exists in the Keychain or the environment.
- The API answers 401 or 403, which means a bad or revoked key.
- The API reports a credit error. That means any 402, a 429 that names a spend limit, or a 400 that says the credit balance is too low.

On a pause, the extractor marks every pending interaction `paused` and makes no call for 1 hour. After the hour it moves every paused interaction back to `pending` and reads the key again. A restart of the core also moves paused interactions back to `pending` once. Logging and search keep working during a pause. The log line is `event=extraction_paused` with the reason `no_key`, `auth`, or `credit`.

To resume sooner, fix the cause, then restart the core.

## 14. Ask from the terminal

`da-brain ask` searches the brain, sends the question and the top 5 results to Claude Opus 5.5, and prints the answer.

```bash
cd rapid-cloud-prototypes/src/da-brain
uv run da-brain ask "What stack does da-brain use?"
```

The output holds the answer, a `Sources:` line with result ids, and a `Model:` line. The command logs the pair as an interaction tagged `cli`, so the extractor learns from your questions too. Each `ask` spends Opus credit.

| Exit code | Meaning and fix |
|-----------|-----------------|
| 0 | An answer |
| 1 | Another error, such as a usage error or a failed request. Read the stderr line. |
| 2 | No key. Store one as in step 12. |
| 3 | The credit is used up. Wait for the credit to renew. |
| 4 | Claude refused after fallbacks. Rephrase the question. |
| 5 | The core is unavailable. Run `uv run da-brain-core` by hand to read the cause. |

## Upgrade from release 0.1.0

The first start of the release 0.2.0 core upgrades a schema version 1 brain to version 2 without a command from you.

1. The core copies `brain.db` to `~/.da-brain/brain.db.v1.bak` at mode `0600`. It never overwrites an existing backup.
2. The core applies version 2 in one transaction. A failure rolls back, and the core exits non-zero.
3. Every existing interaction gets the status `pending`, so the extractor works through the whole backlog, oldest first. Each call spends Claude credit, about $0.50 for 1,000 interactions.

To roll back, stop the core, move `brain.db.v1.bak` over `brain.db`, and start release 0.1.0. A new brain gets no backup. Delete the backup by hand when you no longer need it.

## Run the tests

The suite runs offline with a fake embedder and takes under a minute. It sets `DA_BRAIN_EXTRACTOR=off`, so no test reads the Keychain or calls the Claude API.

```bash
cd rapid-cloud-prototypes/src/da-brain
uv run ruff check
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
| A core process exits with code 2 | `DA_BRAIN_EMBEDDER` holds a value other than `azure` or `fake`, or `DA_BRAIN_EXTRACTOR` holds a value other than `claude` or `off`. The match is exact. Unset it. |
| `paused` grows in `da-brain status` | The key is missing or wrong, or the credit ran out. Read `core.log` for `event=extraction_paused` and its reason. Fix the cause and restart the core. |
| `failed` grows in `da-brain status` | Claude refused or returned invalid output. Read `core.log` for `event=extraction_failed` and its reason. Nothing retries these interactions. |
| `pending` never falls | The extractor is off, the core is down, or a network error keeps retrying. Check `DA_BRAIN_EXTRACTOR` and `core.log`. |
| `da-brain ask` exits 2 | No key. Store one as in step 12. |
| You changed an Azure setting | Stop the core with `pkill -f da_brain.core`. The next client starts it with the new settings. |

## Where the data lives

| Path | Content |
|------|---------|
| `~/.da-brain/brain.db` | The database |
| `~/.da-brain/brain.db.v1.bak` | The copy taken before the upgrade to schema version 2 |
| `~/.da-brain/vault/memories/` | One Markdown file for each memory |
| `~/.da-brain/journal/` | Writes the writer has not stored yet |
| `~/.da-brain/core.log` | The core log |

Set `DA_BRAIN_HOME` to use another folder. Keep its path short, because a Unix socket path has a length limit. Nothing backs up this folder yet, apart from the upgrade copy (backlog entry 0000012).
