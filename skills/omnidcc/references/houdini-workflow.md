---
name: houdini-workflow
description: Houdini FX consulting, troubleshooting, scene inspection, and gated production via OmniDCC MCP. Queries internal OmniDCC knowledge first, then connects to local Houdini only when needed.
---

# Houdini FX Production Workflow

The host agent plans, reasons, and drives Houdini through OmniDCC MCP tools. Respond in the user's language.

> **Architecture Split**: Production records and auto-compiled manuals are stored in the local cache, while Git tracks reviewed general craft summaries and baseline rules. When reusable scene assets are needed, call `omnidcc_search_published_templates` to search the external FX Template library.

## Determine User Intent First

- **General Q&A**: Answer directly if no FX production memory or live scene context is needed.
- **FX Consulting or Troubleshooting**: First call `omnidcc_search_memory(software="houdini", module=<module>, query=<symptom_or_term>)`. Use `omnidcc_get_memory` to inspect applicable methods, conditions, and evidence. If the first query misses, retry with concise node, parameter, or symptom keywords, and call `omnidcc_get_module_knowledge` as needed. When the user only wants advice, stay on this knowledge-only path without connecting to Houdini or opening a task.
- **FX Template Search**: Call `omnidcc_search_published_templates` directly (no DCC connection or task gate needed for read-only browsing). **If 1–3 templates are returned (`<= 3`)**, immediately download their preview `.mov` files (`omnidcc_download_template_preview` or `download_mov=True`), convert them to looping animated WebP (e.g. ~800px wide at native FPS via `cv2` + `PIL`) inside the conversation artifact directory, and **embed them directly inline in the chat** (`![title](<artifact_dir>/<name>.webp)`) together with clickable links to the original `.mov` files (fall back gracefully to keyframe/local `.mov` link if conversion is unavailable). **If more than 3 templates are returned (`> 3`)**, list the catalog summary first and ask which ones to preview.
- **Read-Only Scene Inspection**: Connect to the target Houdini session only when the user asks to inspect the current scene or verify live parameters. Report findings directly after read-only checks. Enter the production gate below only when modifying, saving, or rendering.

**Applicable internal production memory takes priority over external search results.** Complete internal lookup first; consult external docs only if essential details are still missing or the user explicitly requests official documentation. State applicability conditions and differences if sources conflict. If knowledge tools are unavailable, say so transparently and give conditional advice. Use template tools when ready-made scene assets are needed.

When the user invokes this skill to execute production work on a shot, that request authorizes routine in-scope actions—including fixing identified upstream issues, saving an iterative scene version, and re-submitting affected render layers. Proceed directly under the task gate below without asking for redundant confirmation or logging authorized steps as open questions. Respect explicit user restrictions (read-only, advice-only, or limited scope). Always obtain explicit approval before expanding scope, overwriting source scenes, or performing irreversible actions.

## Task Gate Sequence

> Parameter naming: Task management tools (`omnidcc_begin_task`, `omnidcc_get_task`, `omnidcc_update_task`, `omnidcc_set_task_plan`, `omnidcc_task_question`, `omnidcc_finish_task`) take `task_id`; gated read/write, verification, and render tools take `omnidcc_task_id`.

1. **Read-Only Verification & Task Registration (`omnidcc_begin_task`)**
   - Clarify target look, motion, inputs/references, acceptance criteria, and budget; inspect `omnidcc_status`, live session/scene (never guess across multiple sessions), and `omnidcc_get_module_catalog` read-only.
   - Select modules matching the work (e.g., `sop` for SOP attributes, `vop` for VOPs, `dop` for DOP solvers, `particles`, `pyro`). Re-verify module classification per method during wrap-up.
   - Call `omnidcc_begin_task(spec)` with `software="houdini"`, `project_id`, `shot_id`, real `scene_path`, `endpoint` (`127.0.0.1:<port>`), `goal`, `acceptance`, `budget`, `modules`, and `input_paths`:
     - **Full production / new setups**: `kind="production"`.
     - **Local parameter tweaks / debugging in the same scene**: `kind="quick_tweak"` (keeps port lock, scene path lock, and `$HIP`/File Cache guardrails; blocks heavy builds; capped at 15 edits; upgrade to `production` via `omnidcc_update_task` if scope grows).

2. **Gather Knowledge & Check Templates First (Prefer `omnidcc_prepare_task_brief`)**
   - **Call `omnidcc_prepare_task_brief(task_id=...)` first**: fetches `production_rules` (auto-expanding `detail_required`), `context`, selected `module_knowledge`, `memory_matches` (with automatic `reference_hint` follow-up), **automatic `template_library` status & candidate probe**, plus Houdini's required `get_workflow_guide("discipline")` and module upstream guides in one call while recording gate credentials. Follow up on any `deferred_reads`, `task_state.missing`, and `next_offset`.
   - Pass the same `omnidcc_task_id` to `omnidcc_get_memory` / `omnidcc_get_user_rule` when full entries are needed.
   - **Template-First Priority (3 Tiers)**:
     1. **User-Supplied Local Template Scene or Directory (Highest Priority)**: When the user directly provides a `.hip`/`.hda` file or a template folder, register it in `input_paths` (`omnidcc_prepare_task_brief` auto-lists it under `local_template_inputs`). Inspect it read-only first, **save an iterative working copy for the shot (never overwrite the source template)**, and adapt directly from its existing network and parameters.
     2. **External FX Template Library**: If no local template was provided, review `template_library` from the brief. If `available` is `true` and returns 1–3 matches, immediately download their preview `.mov` files and embed animated WebP previews inline in chat (with links to the original `.mov`); if the long goal query returned 0 matches, retry `omnidcc_search_published_templates` once with 1–2 concise core FX keywords (e.g., `fire`, `smoke`, `explosion`, `spark`, `火焰`, `烟雾`). If `available` is `false`, explicitly report `reason` and `hint` (e.g., desktop client not running or not logged in) to the user instead of silently skipping.
     3. **Current Scene Baseline**: If neither local nor library templates apply, anchor all edits to the existing scene's parameters.

3. **Capture Parameter Baseline & Save Production Plan (Required for `production`: `omnidcc_set_task_plan`)**
   - **Baseline-First Inspection (Read-Only)**: Before editing any template or existing scene, inspect and record the current baseline—key node parameters (`get_parameters`), Ramp/curve values, real-world scene scale (`get_bounding_box`), and geometry/volume/attribute stats (`get_geometry_info`, `get_attrib_stats` on `v`/`pscale`/`age`, `get_volume_info`). Never overwrite coupled sim/shader parameters with blind textbook guesses.
   - `quick_tweak` unlocks local edits once the brief is read; `production` requires `method`, `applies_when`, `changes` (explicitly noting template reuse vs. existing-scene baseline), actually read `selected_sources` (`memory:` IDs), and corresponding `source_adaptations` (or a genuine `no_match_reason` if none apply).
   - While `missing` is non-empty, open questions remain, or the gate is locked, only read-only inspection or logging questions is allowed—no scene edits, caching, rendering, or saving.

4. **Gated Stage-by-Stage Execution (Baseline-Anchored Iteration)**
   - Once unlocked, pass the same `omnidcc_task_id` to node edits, parameter updates, caches, renders, and saves; batch operations reuse the active task's credentials.
   - **Adjust Relative to Baseline & Adapt to the Shot (Template ≠ Final)**:
     - Make proportional, incremental edits anchored to the captured baseline (e.g., 0.5×–2× steps, keeping a clear before → after diff). Do not tear down working networks or batch-randomize all parameters at once.
     - **Templates are a starting point, never a drop-in final**: Explicitly adapt the template to the current shot's specifics—**real-world scale/bbox**, **camera framing & perspective**, **hero emitter geometry & animation**, **colliders/occluders**, **frame range & timing/pacing (onset/peak/decay)**, **wind/gravity/force direction**, and **target silhouette/look differences** (adding or modifying forces, secondary emitters, VEX, Ramps, or shaders as needed instead of shipping untouched template defaults).
   - **Stage-by-Stage Short Loops**: Progress in short verified stages—**① Emitter / macro framing → ② Low-res motion & pacing (multi-frame check + `v`/`age`/`density` stats) → ③ Secondary breakup & detail → ④ Shading, lighting & render**—inspecting visuals and stats at each stage before moving on.
   - Prefer dedicated tools and native nodes; never bypass the gate with arbitrary Python, shell commands, or external MCP tools.
   - If requirements, inputs, `scene_path`, port, or FPS change, call `omnidcc_update_task` (with current `revision`) first, refresh affected evidence, and update the plan; update `scene_path` before saving to a new file.
   - If ambiguities remain after investigation, call `omnidcc_task_question` to log concrete questions, ask the user in chat, and resolve only with genuine answers.

5. **Verification, Visual Review & Hand-Off (`omnidcc_finish_task`, No Scene Archiving)**
   - Run `verify_network` with `omnidcc_task_id`; save the live `.hip` file; capture and inspect the representative single frame (or start/mid/end 3 frames for final sequence delivery) via viewport screenshots or Render View outputs with the same `omnidcc_task_id`.
   - **Review against the user's requirements and references following `omnidcc-visual-critique` and `references/houdini_fx_critique.md`**: judge **composition, overall visual appeal, and FX form first** (focal placement, negative space, silhouette, primary/secondary/tertiary scale breakup, density/luminance gradation, and start/mid/end pacing for final sequences), not just exposure or brightness. On `Continue Iterating`, apply the prioritized composition/form suggestions under the same task and review again (max 3 rounds); on `Ready for User Review`, hand off.
   - **Do not archive scenes or previews into `data/`**; call `omnidcc_finish_task` with the current `revision` and a real `verification_note` (the review summary; leave `case_id` empty), then present previews and the per-criterion assessment to the user for review. `omnidcc_save_checkpoint` only records milestone progress and does not replace saving.

6. **Knowledge Write-Back (with `omnidcc-learning`)**
   - Long-term user conventions → call `omnidcc_record_user_rule` promptly.
   - Resolved troubleshooting or reusable cross-project recipes → call `omnidcc_submit_experience` with sanitized general knowledge (no absolute drive paths, no one-off shot magic numbers, no scene files).
   - After user acceptance and `omnidcc_finish_task`, if new general methods were distilled, submit `accepted` feedback and `omnidcc_finalize_learning` with the same `omnidcc_task_id` to refresh local module manuals.

## Houdini Production & Path Rules

- **Paths & Caching**: Reference external files with `$HIP/...`; copy external assets into the project directory first. Standardize File Cache paths to `$HIP/geo/$OS/$OS.$F4.bgeo.sc` (Explicit/file mode, do not override derived `sopoutput`). Pre-check paths with `omnidcc_check_production_path`.
- **Versioning & Naming**: Preserve the user's major version and append a two-digit iteration suffix when saving (e.g., `v02_01.hip`). Keep default node names generally, naming nodes meaningfully where `$OS` matters (such as File Cache and render outputs).
- **Editable Controls**: Expose core shape and falloff controls as named parameters and editable Ramps/curves rather than hard-coding values; prefer VEX to keep graphs clean.
- **Render View Preview**: Use gated `omnidcc_render_view_start` / `status` / `save` / `stop` (with `omnidcc_task_id`) and inspect the saved image file.
- **Coarse-to-Fine Iteration**: Validate macro silhouette, motion, continuity, and hierarchy at low cost before adding detail and samples; stop immediately when the user asks to stop.

## Milestone Reporting

Each milestone report must list: `task_id` / `revision`, **template library check** (query, available status, selected template or fallback reason), **baseline parameter diff** (key parameters before → after), rules/modules/source IDs read, plan approval state, scene save and network/visual verification evidence, rule/experience write results, and remaining items (explicitly stating `"Not executed / Pending"` and the reason for anything skipped).
