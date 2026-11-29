# da-brain risk

**Component:** da-brain
**Feature:** 0000007-da-brain-core
**Overall level:** medium

The full register is `plan/_archive/0000007-da-brain-core-2026-11-29/risk-register.md`. This table records how each risk stands in the code.

| ID | Risk | Status in the code |
|----|------|--------------------|
| R-001 | `sqlite-vec` fails to load | The core falls back to the table `chunk_vec_py` and computes cosine distance in Python. Tests cover the fallback. The fallback scans every vector, so it slows as the brain grows. The core logs `event=vector_backend_fallback` when it falls back. |
| R-002 | A replay stores a write twice | A unique index on `request_id`. The writer skips a stored id and removes its journal file. The durability test queues 1,000 writes, sends `SIGKILL`, and counts 1,000 rows. |
| R-003 | The release overruns its budget | The release shipped streamable HTTP and dropped the optional `launchd` file. |
| R-004 | Azure OpenAI is unreachable or the login expired | Rows store without vectors. Keyword search works. The repair thread fills vectors at start and every 10 minutes. After a sign-in failure, the core log warns with `event=azure_sign_in_failed`, and the hint names `az login`. |
| R-005 | Another local user reads the brain | The data folder is `0700`, the socket is `0600`, and no TCP port opens. Tests check the modes and the listeners. The optional `--http` adapter mode opens an unauthenticated port on 127.0.0.1 (finding S-001, entry 0000026). |
| R-006 | Personal text reaches git, logs, or a third party | Logs hold event names, ids, and counts. A test writes a sentinel and searches the log. `.gitignore` excludes the data files. |
| R-007 | Vault files sync off the Mac | The run guide warns about iCloud and Obsidian Sync. The default folder sits outside iCloud Drive. |
| R-008 | Chat capture depends on Claude calling `log_interaction` | Claude Code hooks log every turn. Chat instructions steer Claude Desktop. The risk stays accepted for chat. |
| R-009 | Two adapters start the core at once | The `fcntl` lock lets one core win. The other exits with code 3. A test starts two adapters. |
| R-010 | The hook payload or transcript format changes | The hook exits 0 on any error. Tests pin a sample payload. |
| R-011 | Azure OpenAI terms apply to embedded text | Accepted. The human owns the subscription. The run guide names the data flow. |

## Residual risks

- An adapter does not restart a core that dies after the adapter starts (backlog entry 0000021).
- The vault files hold personal text in plain Markdown. Disk encryption on the Mac protects them at rest.
- `brain.db` and the vault have no backup (backlog entry 0000012).
- A vault file edited by hand can differ from the database. Repair writes only missing files, so it never overwrites a hand edit.
