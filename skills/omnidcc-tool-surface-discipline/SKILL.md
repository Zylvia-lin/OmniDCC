---
name: omnidcc-tool-surface-discipline
description: Progressive tool-surface discipline for OmniDCC sessions. Minimizes schema bloat and wrong-tool calls by scoping active modules, profiles, and typed tools before scene writes.
---

# Progressive Tool-Surface Discipline

Houdini, Maya, and Nuke expose large tool surfaces. Calling tools indiscriminately wastes context tokens and increases parameter/routing mistakes. Follow this staged discipline on every OmniDCC task.

## 1. Stage-Gated Tool Progression

Progress through five narrow stages instead of jumping straight to heavy authoring or raw scripting:

| Stage | Goal | Preferred OmniDCC Tools |
| --- | --- | --- |
| **1. Bootstrap & Brief** | Lock session, scene, and rules | `omnidcc_begin_task`, `omnidcc_prepare_task_brief`, `get_*_scene_info` / `get_script_info` |
| **2. Read-Only Inspect** | Verify nodes, channels, timeline, dependencies | `list_maya_nodes`, `list_nuke_channels`, `get_network_overview`, `omnidcc_houdini_collect_dependencies` |
| **3. Scoped Authoring** | Use typed, domain-specific tools first | `create_maya_material`, `set_maya_transform`, `create_nuke_shuffle_aov`, `omnidcc_houdini_configure_karma` |
| **4. Escape Hatch (Last Resort)** | Only when no typed tool exists | Houdini `execute_python` (or Maya `execute_maya_python` when `OMNIDCC_MAYA_ENABLE_PYTHON=1`) |
| **5. Verify & Close** | Structural + visual check before finishing | `verify_network`, Render View / Viewer capture, `omnidcc_finish_task` |

## 2. Profile & Sub-Domain Hygiene

- Keep `OMNIDCC_TOOL_PROFILE=text_only` (default) or `production` during daily shot work; only switch to `full` for manual Dream rollbacks or baseline repairs.
- For focused Houdini sessions, narrow unused sub-domains via `OMNIDCC_HOUDINI_HIDE_GROUPS` (e.g., `chop,cop,top,hda,shelf` when doing pure SOP/Pyro or Karma LookDev).
- Always declare the minimal accurate `modules` list (1–4 items) in `omnidcc_begin_task` so `omnidcc_prepare_task_brief` loads only relevant rules and manuals.

## 3. Typed-First Rule

1. Never use raw `execute_python` to perform an operation already covered by a typed MCP tool (e.g., node creation, attribute edits, camera setup, AOV shuffle, or timeline changes).
2. Before calling any unfamiliar tool, verify its required parameters and return contract.
3. For Nuke, respect the disabled `execute_python` boundary—compose tasks strictly from typed graph, viewer, and pipeline tools.
