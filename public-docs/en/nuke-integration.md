# Nuke Integration & Standalone Learning

## Multi-Window Sessions

A single `omnidcc-nuke` MCP server supports discovering and switching across multiple Nuke windows. On startup, each Nuke instance tries up to 16 ports starting from the base port (`8187`, `8188`, ...) so every instance owns a dedicated port, displayed in the menu. Passing `start(port=8187, auto_port=False)` enforces a strict fixed port and raises an error on conflict.

Each instance registers its PID, port, random `session_id`, active script path, and version under `data/nuke_sessions/`, updating every second and cleaning up on stop. Entries stale for >30 seconds are excluded from selection. Long renders or modal dialogs blocking the main thread may temporarily hide a window from discovery without dropping existing connections. Registration is a discovery snapshot—live handshake and script path are verified on selection.

- `list_nuke_sessions`: Lists window snapshots and highlights the active target without probing other windows' command sockets.
- `connect_nuke(port, pid, session_id, expected_script)`: Switches explicitly using exact identity fields from the list; rejects mismatches while keeping a healthy existing connection intact.
- `get_nuke_connection_status`: Returns live handshake state, active script, and session list. Starts disconnected; if exactly one valid session exists when queried, it attempts to verify and connect. With multiple windows, select explicitly.

Switching, task checks, and node edits share a serial lock. After a communication timeout on a connection without request IDs, the socket is discarded and must be re-selected. Switching windows never grants an existing task permission to edit a different script/port.

Read-only multi-window round-trip verification (does not modify or save `.nk` files):

```powershell
.venv\Scripts\python.exe scripts/check_nuke_sessions.py --final-script <target_script>.nk
```

The bridge supports Nuke 11.0+. Nuke 11–12 uses the installer-generated Python 2.7 bridge; Nuke 13+ uses Python 3.

## Architecture & Responsibilities

The host agent drives both toolsets; "Houdini Agent / Nuke Agent" refers to workflow protocols, not separate model schedulers:

- `omnidcc`: Houdini operations plus shared text-only memory, rules, learning, and render issue tracking.
- `omnidcc-nuke`: Dedicated Nuke stdio MCP entrypoint communicating with the local Nuke bridge.
- Clients on the same machine share the local SQLite database and module manuals (`~/.omnidcc/cache/nuke_sessions/` for Nuke registrations). Cross-machine sharing uses reviewed text summaries only; `.nk` scripts, EXR sequences, and screenshots stay in production directories.
- Experiences, feedback, and checkpoints are isolated by `software=houdini` vs. `nuke`. Dream never merges entries across different software.
- Software-specific rules declare their target software explicitly (never apply Houdini `$HIP` / File Cache rules to Nuke knobs).

## Upstream Reuse & Trade-Offs

OmniDCC pins [kleer001/nuke-mcp](https://github.com/kleer001/nuke-mcp) at commit `6cbed80a2f35b997263fc51c988c5bb1405657fd`, reusing its connection layer, version parser, and five comp tool modules (`graph`, `script`, `comp`, `render`, `batch`) wrapped in our own MCP Python SDK stdio server.

25 core tools are retained (nodes, connections, script I/O/settings, common comp chains, batch knob edits, broken Read detection, Write/render, and connection status). Upstream memory/RAG, auto-project memory, arbitrary Python execution, and auto-layout tools are intentionally excluded. Because the upstream socket protocol lacks request IDs, OmniDCC serializes calls and forbids automatic retry after timeouts.

Other evaluated candidates ([joshw051/nuke-mcp](https://github.com/joshw051/nuke-mcp), [dcc-mcp-nuke](https://github.com/dcc-mcp/dcc-mcp-nuke), [dughogan/nuke_mcp](https://github.com/dughogan/nuke_mcp), [linchpinhq/nuke-mcp](https://github.com/linchpinhq/nuke-mcp)) were reviewed as reference material without stacking multiple tool/memory servers.

## Installation & Ports

Default base ports: Houdini `18186`, Nuke `8187` (stdio MCP servers; bridge ports are local `127.0.0.1` only).

Initial preparation:

```powershell
Set-Location <omnidcc repo>
uv sync --frozen --group nuke
.venv\Scripts\python.exe scripts/install_nuke.py --prepare
```

`--prepare` downloads the pinned bridge and its MIT license into `integrations/nuke/vendor/` (gitignored) and verifies raw Git file SHA-256 hashes without touching Nuke startup files. Always pass `--group nuke` when running `uv sync` if you use Nuke.

Preview and apply installation:

```powershell
.venv\Scripts\python.exe scripts/install_nuke.py --port 8187
.venv\Scripts\python.exe scripts/install_nuke.py --port 8187 --apply
```

`--apply` registers `omnidcc-nuke` in `~/.codex/config.toml` and adds a managed block to `~/.nuke/menu.py` (backups saved in `~/.omnidcc-install-backups/`). If Nuke is not installed yet, `--register-disabled` pre-registers an `enabled=false` entry safely.

Verify after starting Nuke:

```powershell
.venv\Scripts\python.exe scripts/check_nuke.py
```

Offline protocol check: `scripts/check_nuke.py --mock` (explicitly marked `synthetic: true`, `live_verified: false`).

To uninstall: run `codex mcp remove omnidcc-nuke` and remove the `BEGIN OMNIDCC NUKE` … `END OMNIDCC NUKE` block from `~/.nuke/menu.py`. Knowledge data is preserved.

## Cross-DCC Upstream Render Issue Tracking

Daily workflows stay independent; handoff happens only when evidence points to upstream render defects:

1. Rule out Nuke-side Read, proxy, colorspace, and premult issues first.
2. Call `omnidcc_report_render_issue` with shot, path, frame range, expected vs. actual behavior, and evidence (`status=open`).
3. Switch to the Houdini workflow, verify the live scene, mark `investigating` (`actor=houdini`), and mark `awaiting_nuke_review` once fixed.
4. Reload and verify in Nuke, then mark `closed` (`actor=nuke`) or reopen if issues remain.

Issue records store plain-text facts and history only—never copying images, `.nk`, or `.hip` files into `data/`.

## Live Verification Notes

Verified on Nuke 15.2v1 (`127.0.0.1:8187`, 25 tools listed, read-only inspection of a 120-node script). Live testing uncovered that upstream GUI dispatch used `executeInMainThread` without returning results; OmniDCC's compatibility layer wraps `executeInMainThreadWithResult` with structured exception propagation without modifying the pinned upstream file.

Note that upstream `get_script_info` returns a format object string rather than parsed pixel dimensions—always verify resolution, AOV/Alpha channels, colorspace, and visual output before production delivery.

## `.nk` ToolSet Import & Menu Console

- **`create_node(node_class="L_RealGlow", omnidcc_task_id=...)`**: Attempts native/plugin class creation first; only on unknown-class errors with no node created does it recursively search Nuke's `pluginPath()` and `~/.nuke/ToolSets` for a matching `.nk` file (single top-level node required). Pass `toolset_path` when multiple matches exist.
- **`import_nuke_toolset(path="D:/tools/L_RealGlow.nk", omnidcc_task_id=...)`**: Imports one or more nodes without replacing the active script. Supports `name`, `knobs`, and `position`. Call `reload_nuke_tools` after bridge updates.
- **Menu & Logging**: Uses the top **MCP Server** menu (or an **OmniDCC** submenu if another plugin already owns it) showing status, port, and Start/Stop controls. Logs go to Nuke's startup console prefixed with `[OmniDCC Nuke]` without hijacking Script Editor streams.
