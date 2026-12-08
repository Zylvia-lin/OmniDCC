<div align="center">
  <img src="public-docs/assets/omnidcc-icon.png" alt="OmniDCC" width="120" height="120" />
  <h1>OmniDCC</h1>
  <p><strong>English</strong> | <a href="README.zh-CN.md">简体中文</a></p>
  <p>
    A local <strong>Model Context Protocol (MCP) server</strong> and AI production workbench for <strong>SideFX Houdini, Foundry Nuke, and Autodesk Maya</strong>. Connect Claude, Codex, Antigravity, or any MCP-compatible AI coding agent directly to your local DCC apps for VFX, compositing, lighting, and rendering—while continuously distilling reusable production rules and studio knowledge.
  </p>
  <p>
    <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12%2B-blue" alt="Python 3.12+" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
    <a href="https://github.com/Zylvia-lin/OmniDCC/stargazers"><img src="https://img.shields.io/github/stars/Zylvia-lin/OmniDCC?style=flat" alt="GitHub stars" /></a>
  </p>
  <p>
    <a href="#key-features">Key Features</a> ·
    <a href="#workflow">Workflow</a> ·
    <a href="#quick-start">Quick Start</a> ·
    <a href="#documentation">Documentation</a> ·
    <a href="CONTRIBUTING.md">Contributing</a> ·
    <a href="#contact">Contact</a>
  </p>
</div>

> [!NOTE]
> **Local Knowledge Base & Cold-Start Expectation**: All learned conventions, production recipes, and compiled module manuals live **strictly on your local machine** (`data/`). **OmniDCC itself does not ship with pre-populated knowledge data.** Out of the box, it behaves much like any standard DCC MCP tool—it gets progressively better only as you use it over time, provide feedback, and build up your own local knowledge base (periodically consolidated with Dream).

## Key Features

- **Houdini FX (`omnidcc-houdini`)**: Powered by `fxhoudinimcp` for SOP/DOP/VEX node graph construction, parameter tuning, `$HIP` path & File Cache guardrails, and native single-frame Render View inspection.
- **Nuke Compositing (`omnidcc-nuke`)**: Standalone MCP server with multi-window session discovery and switching, node graph & tree layout automation, multi-exposure Viewer capture, and cross-DCC upstream render issue reporting.
- **Maya Lighting & Rendering (`omnidcc-maya`)**: Explicit session binding for Arnold and Redshift lights, HDRI setup, light linking, and single-frame rendering, compatible with both Python 2 and Python 3 bridges.
- **Gated Production Workflow**: Task gates lock the target scene path and session port, require reading studio rules and submitting a plan before scene modifications, and enforce structural + visual verification before sign-off.
- **Persistent Production Knowledge**: Distills personal conventions, reusable look-dev/FX recipes, and troubleshooting lessons into lightweight memory and auto-compiled module manuals—without storing project files, textures, or screenshots.
- **Optional FX Template Integration (FX only)**: Connects to [FX Template](https://github.com/Zylvia-lin/FX-Template) to search published Houdini FX scenes and HDA templates by keyword or tag directly in chat.

## Workflow

OmniDCC uses your **MCP host agent** for planning and visual judgment, pairing **task gates, three DCC bridges, and a local knowledge base** into a closed loop: *Intent Triage → Gated Production & Visual Critique → Knowledge Feedback*.

![OmniDCC End-to-End Workflow](public-docs/assets/agent-workflow-en.svg)

## Supported Software

Primary installation targets **Windows + MCP hosts**. Prerequisites: Python 3.12+, Git, `uv`, and licensed copies of the target DCC applications:

| Software / Entrypoint | Default Bridge Port | Notes |
| --- | --- | --- |
| Houdini / `omnidcc-houdini` | `18186` | Requires Houdini launched at least once (verified on 20.0.751 / 22.0.466) |
| Nuke / `omnidcc-nuke` | `8187` | Requires Nuke 11.0+; auto-assigns ports across multiple windows |
| Maya / `omnidcc-maya` | `18770..18789` | Optional standalone install; supports Arnold / Redshift and Python 2 / 3 — see [Maya Integration](public-docs/en/maya.md) |

## Quick Start

> [!IMPORTANT]
> **Single Supported Installation Entrypoint (For Humans & AI Agents)**
> - **ONLY** install OmniDCC via **`Install-OmniDCC.bat`** or `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1` (run with `-Plan` first to preview).
> - **DO NOT** bypass the installer with `pip install`, standalone `uv sync`, manual MCP config edits, or manual copying of DCC bridge files.
> - **DO NOT overwrite existing DCC MCP plugins**: If a Houdini, Nuke, or Maya MCP bridge plugin is already installed, the installer automatically detects and reuses it without overwriting (pass `-ForceReinstallPlugins` only when explicitly requested).

### 1. Clone the repository and preview the install plan

```powershell
git clone https://github.com/Zylvia-lin/OmniDCC.git
cd OmniDCC

# Optional: preview target paths and changes without modifying local configs
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1 -Plan
```

### 2. One-click install

Save your current scenes and close Houdini / Nuke, then double-click **`Install-OmniDCC.bat`** in the repo root (or run `.\scripts\Install-OmniDCC.ps1` in PowerShell). For hosts that support plugin bundles (such as Antigravity), see [Plugin Bundle Setup](public-docs/en/installation.md#plugin-bundle-setup-antigravity-etc) to configure all DCC MCP servers under the `OmniDCC` plugin.

### 3. Launch and start collaborating

Restart your DCC software and MCP host, then open a new chat and prompt:

> Use omnidcc. First check the Houdini and Nuke connections and read production rules and existing memory. Project: "DemoProject", shot: sh010.

OmniDCC runs from your local clone. To upgrade after pulling new commits, re-run **`Install-OmniDCC.bat`** as needed and restart your MCP host and DCCs. See [Upgrading After Pulling Updates](public-docs/en/installation.md#upgrading-after-pulling-updates).

### Optional: Pair with FX Template (FX only)

For VFX workflows that reuse existing FX scenes, HDAs, textures, and video previews, pair OmniDCC with [FX Template](https://github.com/Zylvia-lin/FX-Template). Once its local desktop app is running, you can search published FX templates by name or tag right inside your agent chat.

### Knowledge Consolidation (Dream) & Tuning

As knowledge accumulates, run the **Dream** consolidation workflow (`omnidcc_dream_memory`, `preview` then `apply`) to merge duplicates, resolve conflicts, and rebuild module manuals. **OmniDCC never runs Dream automatically in the background**—trigger it manually in chat (e.g., `"Run OmniDCC Dream consolidation"`) or configure a scheduled task in your MCP host or OS.

For a structured roadmap on seeding production rules, read-only scene breakdowns, feedback distillation, skill reviews, Dream consolidation, and tool-surface/embedding tuning, see the [Training & Tuning Guide](public-docs/en/training-and-tuning.md).

## Local Development

> [!NOTE]
> The commands below are **for local development and running tests only—NOT an installation method**. To install OmniDCC, always use the single entrypoint in [Quick Start](#quick-start).

The runtime SQLite database, session files, and generated module manuals live locally in `data/` (gitignored). Each user starts from an empty personal knowledge base and builds their own module manuals over time; Git tracks only baseline rules and optional reviewed summaries (`src/omnidcc/shared_experiences.json`, empty by default). See [Usage Guide](public-docs/en/usage-guide.md).

```powershell
uv sync --frozen
uv run omnidcc --version
uv run ruff check src tests scripts
uv run pytest --basetemp=.tmp/pytest
```

To install optional Nuke dependencies as well, run `uv sync --frozen --group nuke`. See [CONTRIBUTING.md](CONTRIBUTING.md) for coding standards and contribution guidelines.

## Documentation

- [Documentation Index](public-docs/en/README.md) ([中文文档索引](public-docs/README.md))
- [Usage Guide](public-docs/en/usage-guide.md)
- [Training & Tuning Guide](public-docs/en/training-and-tuning.md)
- [Windows One-Click Installation](public-docs/en/installation.md)
- [Nuke Integration & Standalone Learning](public-docs/en/nuke-integration.md)
- [Maya Integration](public-docs/en/maya.md)
- [Render View Single-Frame Verification API](public-docs/en/render-view-verification.md)
- [Upstream Dependency Baselines](public-docs/en/upstream-dependencies.md) · [Dependency License Inventory](public-docs/en/license-inventory.md)

## License & Acknowledgments

Original OmniDCC code is released under the [MIT License](LICENSE). Integrated or referenced third-party code retains its original copyrights, licenses, and notices—see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Special thanks to these open-source projects:
[fxhoudinimcp](https://github.com/healkeiser/fxhoudinimcp), [JTCHE/houdini-mcp](https://github.com/JTCHE/houdini-mcp), [kleer001/houdini-mcp](https://github.com/kleer001/houdini-mcp), [kleer001/nuke-mcp](https://github.com/kleer001/nuke-mcp), [AutoMaya](https://github.com/CallMeParams/automaya-mcp), [chadrik Maya MCP](https://github.com/chadrik/maya-mcp-server), and [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).

## Contact

- Author: [Zylvia-lin](https://github.com/Zylvia-lin)
- WeChat: `718422052`
- Email: [mlinchun@icloud.com](mailto:mlinchun@icloud.com)
- Issues & Feedback: [GitHub Issues](https://github.com/Zylvia-lin/OmniDCC/issues)
