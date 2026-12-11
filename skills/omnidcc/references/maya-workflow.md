---
name: maya-workflow
description: Maya Arnold and Redshift lighting, look-dev, and single-frame rendering consultation, troubleshooting, and gated production via OmniDCC MCP. Queries internal OmniDCC knowledge first and inspects live Maya sessions on demand.
---

# Maya Lighting & Rendering Workflow

Standalone Maya workflow entrypoint invoking `omnidcc-maya` production, knowledge, and task tools directly. Respond in the user's language. Shares `OMNIDCC_DATA_ROOT` with Houdini and Nuke; never saves `.ma`/`.mb` scenes, textures, or renders into `data/`.

For Maya consulting, call `omnidcc_search_memory(software="maya")` first, then read applicable entries with `omnidcc_get_memory` or manuals with `omnidcc_get_module_knowledge`. Applicable internal memory takes priority over external search results. Answer general Q&A directly. Stay on the knowledge-only path for advice-only requests; inspect live Maya sessions only when the user asks to check the current scene, and enter the gate below for actual production edits.

## Architecture & Startup

- **Unified Module & Bridge**: Maya loads the Python 2/3 compatible bridge and plugin under `integrations/maya/shared` via `Documents/maya/modules/omnidcc_maya.mod` (lazy-loaded without overwriting existing user scripts).
- **GUI Menu**: Use the **OmniDCC Maya MCP** menu in Maya to check status and start/stop the window's bridge. Restarting the bridge may assign a new port—always re-discover and explicitly select the session.
- **Launch on Demand**: When no session is running and a new Maya instance is needed, call `start_maya(executable="<verified absolute path to maya.exe>")` without extra `-command`/`-script` flags (the shared module loads automatically). Wait until ready, then re-run `list_maya_sessions` and connect with full identity fields via `connect_maya`.

## Task Gate & Execution Steps

> Parameter naming: Task management tools take `task_id`; gated read, edit, verification, save, render, and Python tools take `omnidcc_task_id`.

1. **Discover Sessions & Inspect Scene (Read-Only)**
   - Call `list_maya_sessions` to show version, PID, `session_id`, port, scene, and plugin status; ask the user to confirm if multiple sessions are ambiguous.
   - Call `connect_maya` with full identity fields, then read `get_maya_scene_info` and `get_maya_renderer_status`. If a renderer plugin is unloaded, report it clearly and ask the user to enable it rather than loading it silently.
2. **Register Task, Check Templates & Capture Parameter Baseline**
   - Call `omnidcc_begin_task` with `software="maya"`, real `endpoint`, `scene_path`, `modules`, and `input_paths` (`kind="production"` for full lighting/rendering; `kind="quick_tweak"` for single-light tweaks). Pick modules from `omnidcc_get_module_catalog` (e.g., `modeling`, `animation`, `rigging`, `lighting`). Map each method to the right manual during wrap-up.
   - **Call `omnidcc_prepare_task_brief(task_id=...)` first** to fetch `production_rules(software="maya")`, `context`, module manuals, memory, and the **automatic `template_library` status & candidate probe** in one call while recording gate credentials; call `omnidcc_get_memory` / `omnidcc_get_user_rule` with `omnidcc_task_id` when full entries are needed. If the user directly provides a local `.ma`/`.mb` lighting/lookdev template or template directory, register it in `input_paths` (auto-detected as `local_template_inputs`), save an iterative shot copy (never overwrite the source template), and adapt from it first; otherwise review `template_library` (and report `reason` explicitly if `available` is `false`).
   - **Baseline-First & Shot Adaptation (Template ≠ Final)**: Before editing lights or shaders, inspect existing lights (`list_maya_lights`, `inspect_maya_light`), materials (`list_maya_materials`), and camera/render settings to establish the current parameter baseline. Make proportional, incremental adjustments anchored to existing exposure/intensity/color values (recording before → after diffs)—**never blindly keep template rig positions or exposure**; adapt light direction, scale/distance, color temperature, shadow softness, light linking, and shader response to the current shot's camera, asset scale, and mood.
   - For `production`, call `omnidcc_set_task_plan` with `method`, `applies_when`, `changes`, `selected_sources` (`memory:` IDs), and `source_adaptations` (or `no_match_reason`); `quick_tweak` unlocks edits after reading the brief.
3. **Scene Loading, Lighting & Rendering (All with `omnidcc_task_id`)**
   - **Open Scene**: Prefer `load_scene` to switch scenes; immediately call `omnidcc_update_task` with the new `scene_path` and refresh the plan.
   - **Light Inspection & Editing**: Use `list_maya_lights` / `inspect_maya_light` to retrieve true node types and readable attributes (full DAG paths); `create_maya_light` / `update_maya_light` preserve native renderer units.
   - **HDRI Binding**: `set_maya_hdri` accepts existing absolute paths only; verify the color space name first.
   - **Light Linking**: After calling `set_maya_light_link`, verify the returned links and confirm with a render.
   - **Single-Frame Render & Visual Review**: Call `render_maya_frame` with the same `omnidcc_task_id`, accept only a returned non-empty image file, and **review it against the user's requirements and references following `omnidcc-visual-critique` and `references/maya_lighting_critique.md`**: review a single representative frame by default (or start/mid/end 3 frames for final sequence delivery), judging **composition, overall visual appeal, value hierarchy, form sculpting, and mood first** (not just brightness/exposure). On `Continue Iterating`, apply the prioritized suggestions and re-render (max 3 rounds); on `Ready for User Review`, proceed to save and hand off.
   - **Disconnects & Timeouts**: Never auto-retry after a timeout or disconnect; inspect live state first, reconnect, and poll `job_id` via `get_maya_render_status`.
   - **Python Fallback**: Treat `execute_maya_python` strictly as a last resort and never use it to bypass the gate.
4. **Save, Verify & Distill Knowledge (No Scene Archiving)**
   - Call `save_scene` to save the active scene and `verify_network` to check for unknown nodes.
   - Record milestone progress with `omnidcc_save_checkpoint(..., software="maya")`; re-verify live state before resuming and call `omnidcc_update_task` when conditions change.
   - **Do not archive `.ma`/`.mb` files or renders into `data/`**; call `omnidcc_finish_task` with the current `revision` and a real `verification_note` (the review summary; `case_id` left empty), then present the render and per-criterion assessment to the user for review.
   - If reusable cross-project lighting/shader/render lessons emerge, sanitize and submit via `omnidcc-learning` (`omnidcc_submit_experience`, or `accepted` feedback + `omnidcc_finalize_learning` after user approval).

## Current Scope Boundaries

- Covers lighting and single-frame rendering; interactive Render View window control is not yet implemented.
- Unverified plugins/versions, license errors, and missing attributes must be reported accurately.
