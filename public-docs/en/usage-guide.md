# OmniDCC Usage Guide

In OmniDCC, your MCP host agent (Claude, Codex, Antigravity, etc.) owns planning, execution, and visual judgment, while OmniDCC supplies the Houdini / Nuke / Maya bridges, task gates, and **persistent general production knowledge**.

---

## 1. Core Principle: Knowledge Base vs. External FX Template Library

1. **Local Knowledge Base & Reviewed Shared Summaries**:
   - **Starts Empty by Design**: All learned conventions, recipes, and module manuals are stored strictly locally (`data/`), and OmniDCC does not bundle pre-populated knowledge data. Out of the box it behaves much like any standard DCC MCP tool and improves as you accumulate your own experience over time (consolidated with Dream).
   - Stores only **cross-project reusable** conventions (`user_rules`), general recipes (`workflow` / `compositing` / `lighting` / `render`), and troubleshooting lessons (`troubleshooting`).
   - **Never stores**: client scene files (`.hip`/`.nk`/`.ma`), textures, render sequences, preview images/videos, local/UNC absolute paths (`C:/...`, `//Desktop-...`), or single-shot hard-coded parameter presets.
   - Active global entries compile into local `data/modules/global/<software>/<module>.md` (gitignored). Git tracks only baseline rules and optional reviewed shared summaries (`src/omnidcc/shared_experiences.json`, empty by default).
2. **FX Scene Assets (Optional, FX Only — External FX Template)**:
   - When an FX task needs a concrete scene, HDA, or node template, call `omnidcc_search_published_templates` to query a locally running [FX Template](https://github.com/Zylvia-lin/FX-Template) desktop app without copying or parsing scenes into `omnidcc/data`.

---

## 2. Standard Gated Production Workflow

General Q&A is answered directly. For DCC consulting, query `omnidcc_search_memory` first, expand applicable matches with `omnidcc_get_memory`, and consult `omnidcc_get_module_knowledge` as needed. Applicable internal memory takes priority over external search results. Advice-only questions never require connecting to a live DCC or opening a task. Connect read-only when inspecting live scenes, and enter the task gate below for writes or renders.

Task management tools take `task_id`; gated DCC and knowledge tools take `omnidcc_task_id`:

1. **Read-Only Check & Register Task**:
   - Inspect `omnidcc_status`, live DCC sessions, and scene path, then call `omnidcc_begin_task` with `software`, `project_id`, `shot_id`, `scene_path`, `endpoint`, `goal`, `acceptance`, `budget`, and `modules`.
   - Use `kind="production"` for full builds; use `kind="quick_tweak"` for local parameter tweaks in the same scene (retains port & scene path locks, capped at 15 edits, upgradeable to `production` via `omnidcc_update_task`).
2. **One-Call Knowledge Brief**:
   - Call `omnidcc_prepare_task_brief(task_id=...)` to pull `production_rules`, progress context, `module_knowledge`, `memory_matches`, and required Houdini upstream guides in one step while recording gate credentials for returned items. Follow up on `deferred_reads`, `task_state.missing`, and `next_offset`.
   - Call `omnidcc_search_published_templates` only when FX production can reuse an existing FX template.
3. **Save Plan & Execute Under Gate**:
   - `production` tasks unlock after submitting a plan and cited sources via `omnidcc_set_task_plan`; `quick_tweak` unlocks once the brief is read.
   - Call `omnidcc_update_task` whenever requirements, inputs, or target paths change; log unresolved ambiguities via `omnidcc_task_question` and ask the user in a consolidated prompt.
4. **Save, Structural Check & Archive-Free Sign-Off**:
   - Save an iterative scene version (preserving the major version + two-digit suffix, e.g., `v02_01.hip` / `v02_01.nk`) and run `verify_network` (Houdini/Maya) or `find_broken_reads` (Nuke).
   - Capture and inspect frame-stamped previews using the same `omnidcc_task_id` (check multiple frames for dynamic FX and apply `skills/omnidcc-visual-critique`), then call `omnidcc_finish_task` with the current `revision` and real `verification_note` (**no scene or screenshot archiving**, leave `case_id` empty).

---

## 3. Knowledge Distillation & Dream Consolidation

Agents pick modules from `omnidcc_get_module_catalog` based on the actual work. A task may span multiple modules, while each distilled memory entry tags only the modules it applies to (e.g., Nuke AOV layering → `nuke/layers.md`, grading → `nuke/color.md`; `general.md` is reserved for software-wide knowledge).

- **Long-Term Rules**: Record explicit user conventions via `omnidcc_record_user_rule` (versioned rule, target software, real quote).
- **Troubleshooting & Craft Recipes**: Submit via `omnidcc_submit_experience` (default `project_dependent=False`, `reuse_scope="global"`):
  - `source_type="user"` enters `active` directly. Live findings use `source_type="observed"`: once a task passes `omnidcc_finish_task` and is accepted by the user, log `outcome="accepted"` feedback with the same `omnidcc_task_id` first, then submit the observation to enter `active` and refresh module manuals. Other observations remain `candidate` until verified.
  - Unverified hypotheses use `source_type="inferred"` and remain `candidate`.
  - Residual local/UNC absolute paths in memory bodies are automatically rejected to keep entries portable.
- **Correction History & Finalization**: Track iterative tweaks with `omnidcc_record_feedback`; after user confirmation and `omnidcc_finish_task`, mark `outcome="accepted"` and run `omnidcc_finalize_learning` to distill reusable methods.
- **Periodic Consolidation (Dream)**:
  - Run `omnidcc_dream_memory(mode="preview")` → `mode="apply"` to merge duplicates, resolve conflicts, and rebuild manuals (roll back via `omnidcc_undo_dream` in the `full` tool profile if needed).
  - **Manual / Scheduled Trigger**: OmniDCC **never** runs Dream automatically in the background. Trigger it manually in chat (e.g., `"Run OmniDCC Dream consolidation"`) or configure a scheduled task in your MCP host or OS.

**Sharing Knowledge via Git**: Export a sanitized summary for a global memory entry via `uv run python scripts/export_shared_experiences.py <memory_id>`. Audit the title, method, reason, and `applies_when` to confirm zero client/project/personal info before merging into `src/omnidcc/shared_experiences.json`. Raw quotes, source references, tasks, feedback, and scene paths stay in local SQLite.

---

## 4. Default Tool Profiles & Environment Variables

| Environment Variable | Default | Description |
| --- | --- | --- |
| `OMNIDCC_DATA_ROOT` | `<repo>/data` | Absolute path to the local data directory |
| `OMNIDCC_LOCAL_ROOT` | Same as `OMNIDCC_DATA_ROOT` | Directory for local DCC session registration files |
| `OMNIDCC_TOOL_PROFILE` | `text_only` | Hides low-frequency maintenance tools (`omnidcc_sync_module_baselines`, `omnidcc_refresh_module_guides`, `omnidcc_undo_dream`, `omnidcc_get_dream_runs`); `production` also hides `omnidcc_dream_memory`; `full` exposes all tools |
| `OMNIDCC_HOUDINI_HIDE_GROUPS` | Empty | Optional comma-separated Houdini subgroups to hide: `chop,cop,top,hda,usd,takes,shelf` |
| `OMNIDCC_EMBEDDING_URL` | Empty | Optional OpenAI-compatible embedding endpoint for hybrid semantic memory recall |

---

## 5. Quick Convention Reference

- **Houdini**: Use `$HIP/...` relative paths for external files; standardize File Cache to `$HIP/geo/$OS/$OS.$F4.bgeo.sc`; name only nodes where `$OS` matters; expose shape/falloff controls as named parameters and editable Ramps; prefer VEX for clean graphs.
- **Nuke**: Keep default single-A Viewer state and preserve the user's B reference; tune only exposed knobs on encapsulated gizmos (e.g., `L_RealGlow`); prefer Sapphire nodes for distortion; keep default node names and clear Backdrop titles; maintain a central vertical B-pipe spine with BG at top and staggered left/right effect branches merging downward from their Read nodes; inspect start/mid/end + peak frames.
- **Maya**: Launch `maya.exe` cleanly without extra script flags so the shared `.mod` loads the bridge; bind sessions explicitly without guessing windows or auto-retrying timed-out renders.
