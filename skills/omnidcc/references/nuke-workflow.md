---
name: nuke-workflow
description: Nuke compositing consultation, troubleshooting, live script inspection, and gated production via OmniDCC MCP. Queries internal compositing knowledge first, supports multi-frame visual critique, and tracks upstream render issues.
---

# Nuke Compositing & Knowledge Workflow

The host agent owns planning, execution, and judgment; `omnidcc-nuke` provides deterministic Nuke tools without a separate decision model. Respond in the user's language. Arbitrary Python execution is intentionally not exposed.

> **Architecture Split**: `omnidcc/data` stores only **reusable rules and compositing knowledge**—never `.nk` scripts, EXR sequences, or screenshot archives.

For Nuke consulting, call `omnidcc_search_memory(software="nuke")` first, then inspect applicable entries with `omnidcc_get_memory` or manuals with `omnidcc_get_module_knowledge`. Applicable internal memory takes priority over external search results. Answer general Q&A directly. Stay on the knowledge-only path for advice-only requests; inspect live Nuke sessions only when asked to check the current script, and enter the gate below for edits.

## Task Gate Sequence

> Parameter naming: Task management tools take `task_id`; gated read, edit, verification, save, and render tools take `omnidcc_task_id`.

1. **Read-Only Check & Register Task**: Clarify target look, motion, plates/references, acceptance criteria, and budget. Call `omnidcc_status`, `list_nuke_sessions` / `get_nuke_connection_status`, `get_script_info`, and `omnidcc_get_module_catalog(software="nuke")` read-only, then register via `omnidcc_begin_task` with `software="nuke"`, real `scene_path`, `endpoint`, `modules`, and `input_paths` (`kind="production"` for full comp builds; `kind="quick_tweak"` for local grade/knob tweaks—keeps port & script locks, max 15 edits, upgradeable to `production` via `omnidcc_update_task`).
   - Select modules by work type (`lighting` for relighting, `layers` for AOVs/channels, `color` for grading). Write wrap-up notes only to the matching module manual.
2. **Collect Evidence & Check Templates First (Prefer `omnidcc_prepare_task_brief`)**:
   - Call `omnidcc_prepare_task_brief(task_id=...)` to fetch `production_rules(software="nuke")` (software-specific rules—never write Houdini `$HIP` expressions into Nuke knobs), `context`, module manuals, compositing memory, and the **automatic `template_library` status & candidate probe** in one call while recording gate credentials. Follow up on `deferred_reads`, `task_state.missing`, and `next_offset`. Pass `omnidcc_task_id` to `omnidcc_get_memory` / `omnidcc_get_user_rule` when full entries are needed.
   - **Template / ToolSet First**: If the user directly provides a local `.nk` template script or template directory, register it in `input_paths` (auto-detected as `local_template_inputs`), save an iterative shot copy (never overwrite the source template), and adapt from its existing nodes first; otherwise check `template_library` or existing Nuke ToolSets via `import_nuke_toolset` before building from scratch. If no local template exists and `template_library.available` is `false`, report the reason explicitly instead of silently skipping.
3. **Capture Knob Baseline & Save Plan (Required for `production`: `omnidcc_set_task_plan`)**:
   - **Baseline-First & Shot Adaptation (Template ≠ Final)**: Before modifying any existing Grade/Glow/Keyer/Merge chain, read current knob values via `get_node_info` and capture a reference Viewer frame. Anchor tweaks to the existing baseline with small proportional deltas (recording before → after values); never wipe working branches, **and never copy-paste template knob values blindly**—adapt format/resolution, frame range, OCIO colorspace, black/white levels, grain, motion blur, perspective/masks, and effect intensity to the current plate and shot look.
   - `quick_tweak` unlocks local edits after reading the brief; `production` requires `method`, `applies_when`, `changes`, actually read `selected_sources` (`memory:` IDs), per-source `source_adaptations`, or a real `no_match_reason`.
4. **Gated Stage-by-Stage Execution**: Pass the same `omnidcc_task_id` to node edits, batch updates, saves, and renders. Verify visually at each stage (plate/integration → FX/glow/keying → grade/polish) rather than stacking many blind knob changes before viewing. If inputs, target `.nk`, frame range, FPS, format, or color management change, call `omnidcc_update_task`, re-check evidence, and update the plan. Read-only inspection requires no gate.
5. **Verification, Visual Review & Hand-Off (No Script Archiving)**:
   - Call `save_script` (passing `confirm` per existing user authorization; preserve the major version and append a two-digit iteration suffix such as `v02_01.nk`).
   - Run `find_broken_reads` with `omnidcc_task_id`, then **review against the user's requirements and references following `omnidcc-visual-critique` and `references/nuke_comp_critique.md`**: inspect a single representative frame by default (or start/mid/end 3 frames for final sequence delivery) via `set_nuke_viewer_state` + `capture_nuke_viewer` with the same `omnidcc_task_id`, compare against the user's reference (B input) where provided, and judge **composition, overall visual appeal, focal hierarchy, and FX form/detail integrity first** (explicitly calling out weak upstream FX shape instead of masking it with glow/exposure) before checking exposure, black levels, edges, and grain; reset the Viewer afterward (single A input, preserving the user's B reference).
   - On `Continue Iterating`, apply the suggestions under the same task and review again (max 3 rounds); on `Ready for User Review`, hand off.
   - **Do not archive `.nk` scripts or previews into `data/`**; call `omnidcc_finish_task` on `omnidcc-nuke` with the current `revision` and a real `verification_note` (the review summary; `case_id` left empty), then present previews and the per-criterion assessment to the user for review.
   - Only when the user approves and new reusable cross-project lessons were distilled, submit `accepted` feedback and `omnidcc_finalize_learning` or `omnidcc_submit_experience` via `omnidcc-learning` (stripped of drive paths and one-off shot values).
6. **Open Questions**: Log unresolved ambiguities via `omnidcc_task_question` and ask the user in a consolidated prompt; resolve only with real answers. Always re-verify live state and update the task after restarts or resumes.

## Nuke Connection & Tools

1. **Multi-Session Connection (Read-Only, No Gate Required)**:
   - Call `list_nuke_sessions` for PID, port, `session_id`, and script path, then pass all fields to `connect_nuke(port, pid, session_id, expected_script)`. Default base port is `8187`; never guess across windows.
   - Use `start_nuke(version="15.2", variant="nukex")` to launch a visible Nuke GUI window (never headless) when no session is running; it waits for the OmniDCC Nuke bridge and auto-connects.
   - After bridge updates, call `reload_nuke_tools` to hot-reload Nuke-side custom tool modules.
2. **Read-Only Inspection & Node Graph Tools**:
   - Inspection: `get_script_info`, `get_node_info`, `find_nodes_by_type`, `find_broken_reads`, `get_selected_nodes`.
   - Graph editing: `create_node`, `duplicate_nuke_node`, `modify_node`, `connect_nodes`, `delete_node`, `position_node`, `batch_set_knob`, `batch_reconnect`, `import_nuke_toolset`, plus helpers `setup_keyer`, `setup_despill`, `setup_basic_comp`, `setup_grade_chain`, `setup_light_wrap`, `setup_edge_blur`, `setup_write_node`.
   - Graph conventions: For encapsulated gizmos/groups (e.g., `L_RealGlow`), adjust exposed knobs only without expanding internals; prefer Sapphire nodes for distortion where available; keep default node names and avoid per-node labels; use clear titles on major Backdrops; only reorganize effect blocks specified by the user while maintaining a central vertical B-pipe spine, BG on top, and staggered left/right effect branches merging downward from their Read nodes.
3. **Viewer Control & Visual Inspection**:
   - Use `get_nuke_viewer_state`, `set_nuke_viewer_state`, `connect_nuke_viewer`, `fit_nuke_viewer`, and `capture_nuke_viewer` without interfering with desktop mouse/keyboard input.
4. **Progress & Learning**:
   - Use `omnidcc_save_checkpoint(..., software="nuke")` for milestone tracking (does not replace `save_script`).
   - Always specify `software="nuke"` and the target module ID for sanitized rules, feedback, and experiences.

## Upstream Render Issue Reporting

1. First rule out comp-side issues (Read config, proxy mode, colorspace/premult). When evidence points to source renders, call `omnidcc_report_render_issue` with project, shot, footage path, frame range, expected vs. actual appearance, and inspection evidence.
2. Switch to Houdini to inspect the live scene and render settings, mark `investigating` via `omnidcc_update_render_issue(actor="houdini")`, and mark `awaiting_nuke_review` once fixed.
3. Back in Nuke, reload and verify the new renders: mark `closed` with `actor="nuke"` if resolved, or revert to `open` if issues persist. Issue records store diagnostic evidence only—never copy scenes or sequences into `data/`.
