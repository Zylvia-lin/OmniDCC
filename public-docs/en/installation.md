# Windows One-Click Installation

This installer sets up the Houdini/Nuke bridge plugins, Python environment, and local MCP/workflow configuration. It does not install Houdini, Nuke, or your AI host application itself.

## Plugin Bundle Setup (Antigravity, etc.)

In hosts that support plugin bundles (such as Antigravity), configure OmniDCC as a single global plugin under `~/.gemini/config/plugins/omnidcc/` bundling the `houdini`, `nuke`, and `maya` MCP servers together:

1. Prepare the repo `.venv` and DCC bridge plugins (via `Install-OmniDCC.bat` or `uv sync --frozen --group nuke`).
2. Create `~/.gemini/config/plugins/omnidcc/` with two files:

**`plugin.json`**:

```json
{
  "name": "omnidcc",
  "displayName": "OmniDCC",
  "version": "0.1.0",
  "description": "Unified AI production workbench for Houdini, Nuke, and Maya with persistent knowledge and optional FX Template search.",
  "author": {
    "name": "Zylvia-lin"
  },
  "repository": "https://github.com/Zylvia-lin/OmniDCC"
}
```

**`mcp_config.json`** (replace placeholders with your local repo and cache paths):

```json
{
  "mcpServers": {
    "houdini": {
      "command": "<REPO_PATH>\\.venv\\Scripts\\python.exe",
      "args": ["-m", "omnidcc"],
      "env": {
        "HOUDINI_HOST": "127.0.0.1",
        "HOUDINI_PORT": "18186",
        "OMNIDCC_DATA_ROOT": "<USER_HOME>\\.omnidcc\\cache",
        "FXHOUDINIMCP_AUTO_LAYOUT": "0",
        "NO_PROXY": "localhost,127.0.0.1,::1",
        "PYTHONUTF8": "1"
      }
    },
    "nuke": {
      "command": "<REPO_PATH>\\.venv\\Scripts\\python.exe",
      "args": ["-m", "omnidcc.nuke_server", "--port", "8187"],
      "env": {
        "OMNIDCC_DATA_ROOT": "<USER_HOME>\\.omnidcc\\cache",
        "PYTHONUTF8": "1"
      }
    },
    "maya": {
      "command": "<REPO_PATH>\\.venv\\Scripts\\python.exe",
      "args": [
        "-m", "omnidcc.maya.server",
        "--ports", "18770", "18771", "18772", "18773", "18774",
        "18775", "18776", "18777", "18778", "18779"
      ],
      "env": {
        "OMNIDCC_DATA_ROOT": "<USER_HOME>\\.omnidcc\\cache",
        "PYTHONUTF8": "1"
      }
    }
  }
}
```

3. Restart your host and enable **OmniDCC** in the Plugins / Customizations panel.

## Double-Click Install

1. Place the cloned repository in its permanent location—do not copy only the `.bat` file.
2. Install Houdini and Nuke 11.0+ beforehand, and launch Houdini at least once so its user preference directory exists. Save your scenes, close the target DCCs/bridges, and stop any tasks writing to the knowledge base.
3. Double-click **`Install-OmniDCC.bat`** in the repo root and wait for the completion message. If an error occurs, the window stays open and stops subsequent steps.
4. Restart Houdini and Nuke, then restart Codex (or open a new chat) to reload MCP tools and skills.

Default bridge ports are Houdini `18186` and Nuke `8187` (avoiding common upstream defaults `8100`/`54321`). If a port is occupied, installation halts rather than killing processes or silently reassigning ports. Both MCP servers communicate with the host over stdio; the ports above are for local DCC bridges only.

The script locates the repo relative to itself regardless of the working directory. It auto-detects the highest installed Houdini preference directory and highest Nuke 11.0+ executable in `Program Files`. When multiple versions or non-standard paths exist, run `-Plan` first and pass explicit paths. Read-only live verification has been performed on Nuke 15.2v1.

## PowerShell & BAT Commands

Run the BAT wrapper from the repo root (same as double-clicking):

```bat
Install-OmniDCC.bat
```

Preview detected paths and planned changes without downloading or writing configs:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1 -Plan
```

Run the PowerShell installer directly:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1
```

Specify explicit DCC paths or custom free ports:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1 `
  -HoudiniPrefDir "D:\Documents\houdini22.0" `
  -NukeExe "D:\Apps\Nuke15.2v1\Nuke15.2.exe" `
  -HoudiniPort 18186 -NukePort 18187
```

Install only Houdini, or update only the Nuke entrypoint for an existing shared installation:

```bat
Install-OmniDCC.bat -Components Houdini
Install-OmniDCC.bat -Components Nuke
```

Use the default `Both` for initial setup. Nuke-only mode requires that the shared `omnidcc` entrypoint is already installed and points to the same local cache directory (default `~/.omnidcc/cache/`), preventing an isolated Nuke install without shared memory. Single-component mode does not uninstall dependencies belonging to the other component.

`-ExecutionPolicy Bypass` applies only to the current PowerShell process and never changes persistent system policy (domain policies may still restrict execution). The BAT wrapper pauses at the end; for unattended runs, invoke the PowerShell script directly and check its exit code.

## What the Installer Automates

- Validates repo layout, DCC paths, free ports, and component selection; `-Plan` exits before any install or config write.
- If Git or `uv` is missing, installs `Git.Git` / `astral-sh.uv` via WinGet following [Git's official guide](https://git-scm.com/install/windows) and [uv's official guide](https://docs.astral.sh/uv/getting-started/installation/). Existing installations are reused; if WinGet is unavailable, the script stops cleanly for manual install. No remote PowerShell scripts are piped from the internet.
- Syncs `.venv` from `uv.lock` using Python 3.12 (downloaded by `uv` if needed), including the `nuke` group on full installs. Never modifies Git identity, remotes, commits, or pushes.
- Checks Houdini config, prepares and verifies the pinned Nuke bridge, and invokes the Python installers without launching or terminating DCC apps.
- Initializes the local cache at `~/.omnidcc/cache/`. On first run, migrates legacy in-repo SQLite databases or `~/.omnidcc/memory.sqlite3` while preserving originals. Close hosts writing to legacy databases before upgrading.
- Backs up existing client and startup configs to `~/.omnidcc-install-backups/`. Each Python installer rolls back on failure; multi-stage failures do not undo earlier completed stages and can be safely re-run after fixing the cause.

Houdini preference detection respects `hou.getenv("HOUDINI_USER_PREF_DIR")`. If not found automatically, the installer will not guess a version folder—launch Houdini once or pass `-HoudiniPrefDir`.

## Upgrading After Pulling Updates

After running `git pull`:

1. **Pure Python code updates**: `.venv` uses an editable install—simply restart your MCP host and DCC apps. Reviewed shared summaries (`shared_experiences.json`) auto-sync into `~/.omnidcc/cache/` and refresh local module manuals on startup.
2. **Dependency, skill, bridge, or config changes**: Save scenes, close Houdini / Nuke / Maya, and re-run **`Install-OmniDCC.bat`** (or `.\scripts\Install-OmniDCC.ps1`):
   - Re-syncs `.venv` and the Nuke bridge (including the Python 2.7 bridge for Nuke 11–12) from `uv.lock`.
   - Adds junctions for new skills under `~/.agents/skills/` and prunes dangling links for retired skills.
   - If `omnidcc-maya` is already registered in `~/.codex/config.toml`, re-running automatically refreshes the Maya module and config too without needing `-Components All`.
3. **Antigravity and other MCP hosts**: Register the repo's `skills/` folder directly in `~/.gemini/config/skills.json` (zero-copy, `git pull` takes effect immediately) and restart the host after dependency updates.

## Verification & Migration

Successful installation means configs are in place, not that live scenes are verified. After launching your DCCs, run:

```powershell
.venv\Scripts\python.exe scripts/check_houdini.py
.venv\Scripts\python.exe scripts/check_nuke.py
```

For custom ports, set `$env:HOUDINI_PORT` before checking Houdini and pass `--port` to `check_nuke.py`. See [Usage Guide](usage-guide.md) and [Nuke Integration](nuke-integration.md) for more details.

When moving to a new machine, clone and install to load baseline rules and shared summaries. To migrate private tasks or raw rule quotes, close all hosts and run `scripts/migrate_data.py` to copy the cache to the new machine's local directory with a freshly built `.venv`.
