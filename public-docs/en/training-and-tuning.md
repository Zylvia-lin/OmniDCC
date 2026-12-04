# OmniDCC Training & Tuning Guide

**English** | [简体中文](../训练与调优方案.md)

"Training and tuning" in OmniDCC does **not** mean fine-tuning LLM weights. Instead, it is a structured, continuous optimization loop across the five layers of the OmniDCC architecture: **Production Rules**, **Local Memory & Module Manuals**, **Skills**, **Tool Surface & Retrieval Config**, and **Task Gates & Visual Critique**.

---

## 1. Five Tunable Layers in OmniDCC

| Layer | Project Location / Tools | Tuning Goal | Scope |
| --- | --- | --- | --- |
| **1. Production Rules** | `omnidcc_record_user_rule` / `omnidcc_get_production_rules` | Lock in long-term conventions (naming, paths, caches, layout, render defaults) | Local `data/` (global or per-DCC) |
| **2. Memory & Module Manuals** | `omnidcc_submit_experience` / `omnidcc_finalize_learning` / `omnidcc_dream_memory` | Distill reusable craft recipes & troubleshooting into `data/modules/global/<software>/<module>.md` | Local `data/`; optionally exported to `src/omnidcc/shared_experiences.json` |
| **3. Skill Instructions** | `skills/*/SKILL.md` (`houdini-workflow`, `nuke-workflow`, `maya-workflow`, `omnidcc-visual-critique`, `omnidcc-skill-review`) | Guide workflow order, aesthetic QA standards, and tool discipline | Repository-level (Git-tracked) |
| **4. Retrieval & Tool Surface** | `OMNIDCC_EMBEDDING_URL`, `OMNIDCC_TOOL_PROFILE`, `OMNIDCC_HOUDINI_HIDE_GROUPS` | Reduce schema bloat & misrouting; improve semantic memory recall | Local environment variables |
| **5. Assets & Codebase** | External [FX Template](https://github.com/Zylvia-lin/FX-Template) + `src/omnidcc/` + `tests/` | Reuse full FX scenes/HDAs; add or fix typed MCP tools | External desktop app / repo code |

---

## 2. Phased Training & Tuning Roadmap

### Phase 1: Cold Start & Baseline Seeding (Week 1)

OmniDCC ships with an empty local knowledge base by design. Start by establishing a clean baseline:

1. **Seed Long-Term Rules**: Record explicit studio/personal standards via `omnidcc_record_user_rule` (scoped to `all`, `houdini`, `nuke`, or `maya`).
2. **Read-Only Breakdown of Reference Scenes**: Pick 3–5 strong existing scenes (`.hip` / `.nk` / `.ma`) and follow `skills/omnidcc-learning/SKILL.md` (**Ask Permission → Read-Only Inspect → Review Draft → Confirm Before Writing**) to extract portable node skeletons and tuning logic. Parse plain-text `.nk` / `.ma` files offline when possible, and terminate any temporary DCC processes spawned for inspection.
3. **Separate Knowledge from Heavy Assets**: Keep portable recipes in OmniDCC; publish reusable FX scenes/HDAs to [FX Template](https://github.com/Zylvia-lin/FX-Template) and query them via `omnidcc_search_published_templates`.

### Phase 2: Supervised Interactive Training (Agent Builds → User Feedback → Refine)

This **Human-in-the-Loop** loop is the highest-leverage way to train OmniDCC. Having the agent build a scene from a clear brief and iterating on your critique directly exposes blind spots and captures high-signal *"symptom → adjustment → underlying principle"* trajectories:

1. **Define Scope & Lock Task Gates**: Pick a representative task and register it with `omnidcc_begin_task(kind="production", ...)` using **1–4 accurate modules** from `omnidcc_get_module_catalog`. Load rules/manuals via `omnidcc_prepare_task_brief` and submit a plan via `omnidcc_set_task_plan`.
2. **Agent Builds & Self-Critiques First**: Let the agent construct the initial graph, save an iterative version (e.g., `v01_01.hip` / `v01_01.nk`), run structural checks (`verify_network` / `find_broken_reads`), and perform structured visual QA per `skills/omnidcc-visual-critique/SKILL.md` (multi-exposure/channel checks in Nuke, onset/peak/tail frames in Houdini, value hierarchy/contact shadows in Maya).
3. **User Critique & Feedback Logging**: Give directional, principle-based feedback (explain *why* a frame feels off rather than only giving a magic number). The agent logs each correction via `omnidcc_record_feedback` (`pending` / `improved` / `failed`) before applying the next revision.
4. **Iterate Until Approved**: Fix 1–3 high-priority issues per round and visually verify each change. Editing older feedback automatically deactivates outdated derived experiences.
5. **Accept & Distill**: Once `omnidcc_finish_task` passes and you explicitly approve the result, mark feedback `outcome="accepted"` and run `omnidcc_finalize_learning` to distill portable `method`, `reason`, and `applies_when` into module manuals (and `omnidcc_record_user_rule` for any new long-term rules). Never store client/project names, shot codes, local/UNC paths, or single-shot magic numbers; keep unverified hypotheses as `source_type="inferred"` (`candidate`).

### Phase 3: Tool Reliability Review & Skill Refinement

When a typed MCP tool fails 2+ times, hits DCC version differences, or suffers from workflow ambiguity, run `skills/omnidcc-skill-review/SKILL.md`:

- **DCC/Pipeline Pitfall** → Record sanitized fix via `omnidcc_submit_experience(kind="troubleshooting", ...)`.
- **Repeated Skill Ambiguity** → Propose a surgical 1–3 bullet edit to `skills/<name>/SKILL.md`.
- **Missing/Broken MCP Interface** → Capture reproduction steps, fix/add the typed tool in `src/omnidcc/`, and verify with `uv run ruff check src tests scripts` and `uv run pytest --basetemp=.tmp/pytest`.

### Phase 4: Periodic Dream Consolidation, Tool Surface & Semantic Recall

1. **Run Dream Consolidation**: OmniDCC never runs Dream automatically in the background. Periodically trigger `omnidcc_dream_memory(mode="preview")` → `mode="apply"` in chat (or via a host/OS schedule) to `merge`, `refine`, `split`, resolve `conflict`, or `supersede` entries and keep module manuals synced (`omnidcc_undo_dream` is available under `OMNIDCC_TOOL_PROFILE=full`).
2. **Tighten the Tool Surface**: Keep `OMNIDCC_TOOL_PROFILE=text_only` (default) or `production` for daily work, and use `OMNIDCC_HOUDINI_HIDE_GROUPS` (e.g., `chop,cop,top,hda,shelf`) to hide unused Houdini sub-domains.
3. **Enable Semantic Hybrid Recall**: Once local memory grows, set `OMNIDCC_EMBEDDING_URL` to an OpenAI-compatible embedding endpoint to improve recall accuracy in `omnidcc_search_memory` and `omnidcc_prepare_task_brief`.

### Phase 5: Team Knowledge Sharing

To share vetted craft summaries across a team via Git:

```powershell
uv run python scripts/export_shared_experiences.py <memory_id>
```

Review the exported summary to ensure zero client/project/path leakage, then merge it into `src/omnidcc/shared_experiences.json`. Raw user quotes, tasks, and local paths remain strictly in each user's local SQLite database.
