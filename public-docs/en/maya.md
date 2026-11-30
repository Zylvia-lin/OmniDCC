# Maya Integration

An external Python 3.12 process runs the `omnidcc-maya` stdio MCP server; `integrations/maya/shared` maintains a unified Python 2 / 3 compatible Maya runtime containing `scripts`, `plug-ins`, and `omnidcc_maya_bridge`.

## Install as a Shared `.mod`

```powershell
.venv/Scripts/python.exe scripts/install_maya.py --modules-dir <YourDocuments>/maya/modules
.venv/Scripts/python.exe scripts/install_maya.py --modules-dir <YourDocuments>/maya/modules --apply
```

Installing the shared `.mod` once routes Maya 2017–2027 (via `MAYAVERSION`/`PLATFORM` blocks) to the unified `integrations/maya/shared` directory. It registers its bundled `userSetup.py` via `scripts: scripts` and `PYTHONPATH`, lazy-loading the plugin and building the GUI menu after Maya starts—without editing per-version `pluginPrefs.mel` or overwriting existing user/plugin startup scripts. Maya's native `executeUserSetup` walks the search path and runs each `userSetup.py`.

The installer previews changes by default; `--apply` registers the `omnidcc-maya` MCP server and shared `omnidcc_maya.mod`, backing up existing files while preserving other DCC configs. The module points to the absolute path of `integrations/maya/shared`—re-run the installer if you move the repo. Arnold (MtoA) and Redshift are not installed or modified.

Launching Maya normally loads `omnidcc_maya_plugin.py`, starting the bridge and creating the **OmniDCC Maya MCP** menu; unloading the plugin stops the bridge. Startup errors print tracebacks and warnings to the Script Editor rather than failing silently. `omnidccMayaBridgeStatus` returns the live session identity. The installer also links the `maya-workflow` skill.

In GUI Maya, the **OmniDCC Maya MCP** top menu displays live status, port, and PID, with controls to start/stop the bridge or inspect session details. Menu items enable/disable dynamically; unloading removes the menu, and batch Maya skips menu creation. Start/stop affects only the current Maya window. Restarting the bridge may pick a different free port—re-discover and explicitly re-select the session in your client.

After pulling source updates, reload existing Maya windows via MEL:
`unloadPlugin "omnidcc_maya_plugin.py"; loadPlugin "omnidcc_maya_plugin.py";`

`--data-root` must share the same local absolute directory as the existing OmniDCC server (default `~/.omnidcc/cache/`). Each Maya bridge writes session registration metadata under `maya_sessions/`. Set `OMNIDCC_MAYA_ENABLE_PYTHON=1` on both Maya and the MCP host environment to enable the gated Python fallback tool.

By default, bridges bind a free loopback port in `18770..18789`. Setting `OMNIDCC_MAYA_PORT` or `--bridge-port` fails immediately on conflict. Use `--ports` on the MCP server to configure discovery ports. No HTTP server is exposed. Houdini (`18186`) and Nuke (`8187`) remain untouched.

## Sessions & Safe Execution

### Launching Maya via Agent

`start_maya(executable="C:/Program Files/Autodesk/Maya2020/bin/maya.exe")` launches `maya.exe` with no `-command` or `-script` flags, no environment overrides, and no UI automation—the shared `.mod` loads the plugin automatically.

It launches once and returns `status=launched`, PID, and `bridge_ready=false` without claiming readiness. Follow up with `list_maya_sessions` and explicit `connect_maya`. Session identity includes `menu_exists` and `user_pref_dir` for read-only verification. Never auto-relaunch on failure.

Each MCP process maintains its own target without auto-selecting windows. Session listings include software/service tags, protocol version, port, PID, stable `session_id`, Maya/Python versions, active scene, and loaded renderer versions. `connect_maya` verifies every identity field live, preserving the previous target on failure; every subsequent operation re-checks identity and scene on Maya's main thread.

All Maya API calls run on the main thread (GUI Maya event loop, or a main-thread pump for batch/standalone). Wrong-thread calls are rejected cleanly. The bridge is intended strictly for trusted local workstations—the MCP task gate enforces production workflow rules and is not an OS security sandbox.

Wire protocol: 4-byte big-endian length + UTF-8 JSON with request IDs and an 8 MiB payload limit. Auto-replay is forbidden; timed-out queued requests expire and are rejected, while already-running renders cannot be rolled back by client timeouts. After a transport failure, the target locks until re-selected—always inspect live state first.

## Tools & Scope

See [maya-workflow](../../skills/maya-workflow/SKILL.md). Arnold and Redshift each have dedicated native node/attribute mappings supporting creation, attribute inspection, editing, HDRI setup, light linking, and single-frame rendering (area, point, spot, directional, and dome/environment lights). Modeling/rigging/asset servers from upstream projects are intentionally excluded.

`parameters` accepts native scalar attributes plus `position`, `rotation`, `scale`, and node-specific `exposure`. On Redshift Dome lights, `intensity` aliases `multiplier`; on PhysicalLight it maps to `intensity`. Units and visual output are not equivalent across renderers. Missing plugins, attributes, or node types return explicit errors; inspect the scene if a partial modification occurred before failure.

Arnold renders via `arnoldRender(batch=True, seq=...)`; Redshift uses batch mode in batch Maya and a single-frame-clamped native animation path in GUI Maya with a temporary post-render MEL receipt hook (preserving existing callbacks). After native completion restores settings, Maya `MImage` decodes the actual output image (EXR/IFF/PNG/TIFF/JPEG/TGA/BMP) before the MCP server reports success—never relying on file-size heuristics.

Waiting happens out-of-process without blocking Maya cleanup or re-submitting renders. While a render is pending, the bridge blocks all scene writes (even from other clients). On timeout or monitor errors, re-select the session and inspect `get_maya_render_status` (listing jobs or polling `job_id`). If a pre-existing post-render MEL error blocks the completion hook, writes remain locked until manually inspected in Maya.

Shared SQLite memory, rules, feedback, checkpoints, tasks, Dream consolidation, and module manuals are isolated by `software=maya` and module ID (never archiving `.ma`/`.mb` or renders into `data/`). Static Maya template parsing is not supported.

## Verification

Unit tests: `python -m pytest tests/test_maya_client.py tests/test_maya_knowledge.py`. Mock tests do not prove live Maya or renderer compatibility.

`integrations/maya/verify_runtime.py` is a standalone `mayapy` verifier that creates a fresh empty scene, loads installed renderers, tests lights/HDRI/linking and a 64x64 frame render, and writes results to a caller-specified directory. Never run it inside a production scene.

Upstream sources and licenses are documented in [THIRD_PARTY.md](../../integrations/maya/THIRD_PARTY.md).
