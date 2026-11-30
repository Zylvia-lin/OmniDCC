# Upstream Dependency Baselines

For complete cross-software provenance, third-party copyrights, and license paths, see [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) and the [Dependency License Inventory](license-inventory.md). This document focuses on integration boundaries and verification baselines.

## Houdini Execution Baseline

- **Upstream**: [healkeiser/fxhoudinimcp](https://github.com/healkeiser/fxhoudinimcp)
- **Pinned release**: `2.25.0` (tag `v2.25.0`, commit `2278840713996159333df75b8202dc3fc1c35fe2`).
- **Integration**: Installed cleanly in the project environment; OmniDCC attaches workbench tools to the existing server object without patching installed upstream packages. `integrations/houdini/startup/startup.py` is adapted from that release's startup module and retains the original `LICENSE` and `NOTICE`.
- **Preserved capabilities**: All registered tools, resources, prompts, bridge lifecycle, progress reporting, parameter validation, and workflow rules.
- **MCP Python SDK**: Constrained to `>=1.14,<2` (exact version locked in `uv.lock`); 2.x will be evaluated separately.
- **Protocol naming**: Keeps `FXHoudini` as the internal bridge service name and `omnidcc` as the plugin name to avoid patching upstream internals.
- **Licensing**: Upstream `LICENSE` (MIT) and `NOTICE` verified, including MIT attribution for `JTCHE/houdini-mcp` geometry/volume code (Capoom, John Chedeville).

Reusing the package does not imply all 215 upstream tools have been live-tested in every Houdini version. Verified 36 Markdown files and 31 module workflow guides remain intact alongside OmniDCC's local compiled module manuals—see [Usage Guide](usage-guide.md).

## Optional Nuke Dependency

- **Upstream**: [kleer001/nuke-mcp](https://github.com/kleer001/nuke-mcp), pinned at commit `6cbed80a2f35b997263fc51c988c5bb1405657fd` (MIT, Copyright 2026 kleer001).
- **Integration**: The optional `nuke` dependency group reuses its connection layer, version parser, and five compositing tool modules while disabling upstream memory, RAG, and auto-plugin loading.
- **Bridge verification**: The installer downloads the Nuke-side bridge from the immutable commit, verifies raw Git SHA-256 hashes, and saves the MIT `LICENSE` alongside it (`integrations/nuke/vendor/`, gitignored).
- **Compatibility shim**: Fixes GUI main-thread return values via `executeInMainThreadWithResult` without modifying the downloaded upstream file. See [Nuke Integration](nuke-integration.md) for trade-offs and test boundaries.
