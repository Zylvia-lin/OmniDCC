---
name: omnidcc-learning
description: Distills reusable cross-project production knowledge, conventions, troubleshooting fixes, and read-only scene breakdowns into OmniDCC memory and module manuals—without storing scenes, textures, or screenshots.
---

# Persistent Production Knowledge Guide

Users do not need to explicitly say "remember this," and you must **not wait for `omnidcc_finish_task`**. Whenever a DCC turn reveals a reusable user correction, pitfall, or craft preference, **default to capturing it in the same turn via `omnidcc_submit_experience(source_type="user", ...)` under the exact `software` + `module`** (retrieved on demand and periodically consolidated via `dream`, keeping rule payloads lean) and add a brief one-line confirmation at the end of your reply (e.g., `已自动记录经验（houdini/pyro）：...（如需修改或撤销请告知）`). Keep `omnidcc_record_user_rule` strictly reserved for a small set of global hard conventions so the rule list never bloats. Skip one-off single-shot value tweaks (e.g., "make this frame slightly darker") to keep signal-to-noise high.

> **Core Boundary**: **Knowledge belongs in OmniDCC (optional FX scene assets belong in the external FX Template library).**
> Scenes, textures, render sequences, and previews stay in production directories. Distill portable rules, recipes, node skeletons, and troubleshooting steps. Raw user quotes and provenance stay in the local cache; Git tracks only reviewed general summaries.

## Quality Red Lines (Sanitization & High Signal-to-Noise)

Sanitize and refine before writing any entry:
1. **No Project-Specific Secrets**: Strip client/project names, shot codes, local/UNC absolute paths (`C:/...`, `F:/...`, `//Desktop-...`), and concrete scene filenames; use `$HIP/...` or generic node/role descriptions instead.
2. **No Single-Shot Magic Numbers**: Record tuning principles, balancing trade-offs, and verification methods rather than hard-coding one shot's exact gain, transform, or birth rate as a global preset.
3. **Keep Entries Concise**: Target 150–600 words with clear `applies_when` (in-scope and out-of-scope boundaries), `method` (core steps / node skeleton / expressions), and `reason` (underlying mechanism and caveats).
4. **No Filler Entries**: If a turn is routine shot delivery with no new cross-project insight, do not force a write. If a finished FX scene is worth reusing as-is, suggest publishing it to the external FX Template library.

## 1. Long-Term User Conventions (Rule — Keep Strictly Lean)

1. Because `user_rules` are loaded at the start of every task, **do not dump routine corrections or module-specific tips into `user_rules`**. Reserve `omnidcc_record_user_rule` strictly for a small number of global hard conventions (e.g., path, naming, versioning, or pipeline invariants); route normal corrections and preferences to module-scoped `memories` instead.
2. Read `omnidcc_get_production_rules` first (paginate `omitted_rules` via `next_offset`, expand `detail_required` via `omnidcc_get_user_rule`).
3. Call `omnidcc_record_user_rule` with the refined rule, real `user_quote`, source, scope (default `global`), target software (`all` / `houdini` / `nuke` / `maya`), and `expected_revision`.
4. Never overwrite a newer requirement, and never fabricate a `user_quote` from model suggestions.

## 2. Resolved Troubleshooting or Verified Craft (Recipe / Pitfall)

First read `omnidcc_get_module_catalog(software=...)` and assign modules by where the method actually applies. A task may span multiple modules, but each memory entry should only tag the modules it genuinely belongs to. Split independent methods into separate entries. Reserve `general` for software-wide knowledge and `unclassified` for legacy records only.

| Software | Module Classification |
| --- | --- |
| Houdini | Geometry & attributes `sop`, VOPs `vop`, DOP solvers `dop`, `particles`, `pyro` |
| Nuke | Relighting `lighting`, channels & AOVs `layers`, grading & color management `color`, general `compositing` |
| Maya | Modeling & topology `modeling`, `animation`, `rigging`, `lighting` |

Each module compiles into local `modules/global/<software>/<module>.md`. For example, Pyro look-dev goes into `houdini/pyro.md`; tag `dop` too only if the method also covers reusable DOP solver design.

When a general problem is solved or a portable recipe is verified in a live DCC session:
1. Call `omnidcc_submit_experience` (default `project_dependent=False`, `project_id="__global__"`, `case_id=""`, `reuse_scope="global"`):
   - Set `software` (`houdini` / `nuke` / `maya`) and `modules` (1–4 valid IDs from `omnidcc_get_module_catalog`, never `unclassified`).
   - Pick the right `kind`: `workflow` (general recipe), `troubleshooting` (pitfall/fix), `compositing` / `lighting` / `render` (visual balance & pipeline strategy), or `preference`.
   - Set `source_type` truthfully: `user` for explicit user statements, `observed` for live session findings. Once a formal task passes `omnidcc_finish_task` and is accepted by the user, record `accepted` feedback with the same `omnidcc_task_id` first, then submit the observed experience with that ID to refresh module manuals. Other observations and `inferred` hypotheses enter as `candidate` and can be promoted once verified.
2. Check the returned `module_guides.state`; if `pending_rebuild` appears, report it and call `omnidcc_refresh_module_guides`.

## 3. Iterative Corrections & Final Acceptance

1. **In-Progress Corrections (Same-Turn Capture → Default to Module Memory)**:
   - If the user provides a **reusable correction, pitfall, or craft preference** during an unfinished task → call `omnidcc_submit_experience(source_type="user", ...)` **in the same turn** under the matching `software` + `module` (do not wait for task completion, and do not bloat `user_rules`) and echo a one-line note at the end of your reply.
   - Only if the user explicitly establishes a **global hard pipeline invariant** (path/naming/versioning) → call `omnidcc_record_user_rule` in the same turn and echo a one-line note.
   - For **shot-specific iterative attempts** still being verified → call `omnidcc_record_feedback` with `effect_type`, `attempt_id`, `software`, `modules`, issue, adjustment, reason, result, and `user_quote`; keep `outcome` as `pending` / `improved` / `failed` until confirmed.
2. **Explicit User Acceptance**:
   - Confirm the task has passed `omnidcc_finish_task` (via save, structural check, and live visual verification—no scene archiving).
   - Update feedback to `outcome="accepted"` using the same `omnidcc_task_id` (`case_id` empty, no scene or screenshot saved).
   - Call `omnidcc_finalize_learning` to distill cross-project `method`, `reason`, and `applies_when`. Pass narrower `modules` if the distilled technique applies to a subset of the task's modules so only the right manuals refresh.
3. Editing older feedback automatically deactivates experiences derived from its previous version to prevent repeating past mistakes.

## 4. Read-Only Breakdown of Existing Scenes

When the user asks to extract reusable lessons from an existing scene (`.hip` / `.nk` / `.ma` / `.mb`), strictly follow **Ask Permission → Read-Only Inspect → Confirm Before Writing**:

1. **Request Explicit Permission (Never Switch Scenes Unprompted)**:
   - Inspect the target scene path and current DCC session state; warn the user if another scene is open or has unsaved changes.
   - Explain that the target scene will be opened **read-only for knowledge extraction (no node edits, no renders, no saves/overwrites)** and wait for explicit approval.
   - For plain-text scenes (`.nk` / `.ma`) that do not require live evaluation, analyze the file offline directly to avoid interrupting active DCC windows.
2. **Auto-Open and Inspect Read-Only After Approval**:
   - If the target scene is not yet open, register it under the gate (`omnidcc_begin_task(kind="quick_tweak", scene_path=<target_path>, ...)` + `omnidcc_prepare_task_brief`), then load it with `load_scene` (Houdini / Maya) or `load_script` (Nuke) using `omnidcc_task_id`. Use read-only tools exclusively—never modify or save the original scene.
   - Inspect node skeletons, parameter logic, and defensive patterns:
     - **Houdini**: `get_scene_summary`, `get_network_overview`, `get_node_info`, `get_wrangle_code`, `get_parameters`, etc.
     - **Nuke**: `get_script_info`, `get_node_info`, `find_nodes_by_type`, etc. (or parse `.nk` directly).
     - **Maya**: `get_maya_scene_info`, `list_maya_lights`, `inspect_maya_light`, etc. (or parse `.ma` directly).
3. **Sanitize, Present Draft & Persist on Confirmation**:
   - Strip project names, shot codes, local/UNC paths, and one-off magic numbers per the Quality Red Lines, then show the user a structured draft (`software`, `modules`, `kind`, `applies_when`, `method`, `reason`).
   - **After explicit user confirmation**: persist general recipes/pitfalls via `omnidcc_submit_experience(source_type="user", ...)` (active, refreshing module manuals) and long-term conventions via `omnidcc_record_user_rule`; fix any `pending_rebuild` state.
   - Unconfirmed findings may only be staged as `candidate` (`source_type="observed"` or `"inferred"`) without writing to active manuals. If the scene itself is worth reusing as-is, remind the user to publish it to FX Template.
4. **Close Temporary DCC Processes Spawned for Learning**:
   - Once extraction and wrap-up finish, **automatically terminate every DCC process launched specifically for this breakdown** (e.g., headless `hython` or temporary Houdini/Maya/Nuke instances) to free memory and licenses.
   - Prefer dedicated stop tools (e.g., `stop_houdini`); if an unmanaged PID was spawned by this session (e.g., after a startup timeout), verify the process name before terminating. Never close the user's pre-existing working windows.

## 5. Recalling Knowledge & Searching Templates

- **Knowledge Recall**: Start tasks with `omnidcc_prepare_task_brief(task_id=...)` to pull `production_rules`, `module_knowledge`, and `memory_matches` in one call. When `reference_hint.has_matches=true`, inspect candidate references with `include_candidates=true` under the same filters.
- **FX Template Search (FX Only)**: When FX work can reuse an existing scene, HDA, or node asset, call `omnidcc_search_published_templates` against the external FX Template library instead of storing heavy asset cards in `omnidcc/data`.
  - **Auto-Preview Rule (`<= 3` results)**: When a search returns **1 to 3 templates**, immediately download each template's preview `.mov` (`omnidcc_download_template_preview` or `download_mov=True`), convert it to a looping animated WebP (~800px wide, native FPS) in the conversation artifact directory, and embed it inline in the chat response alongside a clickable link to the original `.mov` (if video conversion is unavailable, fall back to inspecting key frames and providing the local `.mov` link). When **more than 3 templates** match, present the summary table first and let the user choose which previews to download.

## 6. Periodic Memory Consolidation (Dream)

> **Trigger Note**: Dream never runs automatically in the background. Users trigger it **manually in chat** or via a **user-configured scheduled task** in their host or OS.

Run consolidation when new memory accumulates or duplicates/conflicts appear:
1. Paginate with `omnidcc_dream_memory(mode="preview", software=..., module=..., cursor=...)` and inspect full entries/conflicts via `omnidcc_get_memory`.
2. Apply `merge` / `refine` / `split` / `conflict` / `supersede` actions with the current `snapshot` and `mode="apply"`, setting accurate `modules` for every resulting entry.
3. Verify `module_guides.state` is synced; roll back via `omnidcc_undo_dream(run_id)` if needed.
