# Contributing to OmniDCC

Thank you for helping improve OmniDCC. Please submit bug reports and feature requests via [GitHub Issues](https://github.com/Zylvia-lin/OmniDCC/issues), and search existing discussions before opening a new one.

## Reporting Issues

Please include:
- DCC software and renderer versions (Houdini / Nuke / Maya / Arnold / Redshift)
- OmniDCC version or commit hash
- Minimal reproduction steps, expected vs. actual behavior, and sanitized logs
- Publicly shareable reference and output renders for visual/look-dev issues

Do not upload client projects, proprietary assets, credentials, or private production memories. For security vulnerabilities, please follow [SECURITY.md](SECURITY.md).

## Local Development

Requires Python 3.12+, Git, and `uv`. Run from the repository root:

```powershell
uv sync --frozen
uv run ruff check src tests scripts
uv run pytest --basetemp=.tmp/pytest
```

To include optional Nuke dependencies, run `uv sync --frozen --group nuke`. Live DCC verification requires your own legally licensed DCC installations; unit tests do not replace live software or visual verification. Only perform write operations against explicitly authorized test scenes.

## Submitting a Pull Request

1. Branch off `main` and keep each PR focused on a single, minimal change.
2. Add reproduction tests for behavioral changes and update relevant documentation.
3. Describe the trigger conditions, updated behavior, verification performed, and any unverified scope in the PR description.
4. Before submitting shared experiences, review every entry in `src/omnidcc/shared_experiences.json` to strip project names, identities, local paths, and raw chat transcripts. Keep SQLite databases, generated module manuals, local sessions, client scenes, textures, and local configs on your machine.

## Third-Party Code & Licenses

You must hold the rights to any code you submit, or ensure it carries a compatible license permitting redistribution. Original OmniDCC code is licensed under [MIT](LICENSE); third-party components retain their original licenses.

When introducing, copying, or adapting third-party code, update [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the [dependency license inventory](public-docs/en/license-inventory.md) with the repository URL, version/commit, source files, scope of modifications, and full license text location. Preserve all original copyright headers and `NOTICE` files.

Public links, stars, acknowledgments, or informal attribution do not substitute for a valid license. Do not submit unlicensed code, source files extracted from commercial software installations, or unauthorized tutorials and assets.
