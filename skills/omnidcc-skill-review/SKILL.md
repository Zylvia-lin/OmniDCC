---
name: omnidcc-skill-review
description: Post-task failure review and skill improvement loop for OmniDCC. Turns sanitized tool-call failures and recurring friction into actionable troubleshooting memory or SKILL.md refinements.
---

# Post-Task Failure Review & Skill Improvement

While `omnidcc-learning` distills **production craft**, this skill closes the **tooling reliability loop**: whenever a task hits repeated tool errors, parameter mismatches, or ambiguous workflow steps, review the bounded evidence and improve either the local memory or the skill instructions.

> **Privacy & Sanitization Red Line**: Never store client names, shot codes, absolute local/UNC paths, or raw scene dumps in review summaries. Keep only tool names, sanitized parameter shapes, error classes, and verified fixes.

## 1. When to Trigger a Review

Run a brief post-task review only when at least one of the following occurred during the session:
- A typed MCP tool failed 2+ times due to parameter format, node-path ambiguity, or DCC version differences (e.g., Nuke 11 `Shuffle` vs Nuke 12+ `Shuffle2`, Maya Python 2 vs 3).
- A workflow required unexpected fallback steps not documented in the current `SKILL.md`.
- The user corrected the agent's tool selection or execution order.

Skip this skill for smooth, routine deliveries with no tooling friction.

## 2. Bounded Evidence Collection

Gather only minimal, sanitized evidence from the current task (`omnidcc_task_id`):
1. **Failed Call Pattern**: Tool name, sanitized argument types/keys, and exact error class/message.
2. **Root Cause**: Classify as one of:
   - `schema_mismatch` (wrong parameter type, missing required field, invalid enum)
   - `dcc_version_gap` (API difference across Houdini / Maya / Nuke versions)
   - `missing_precondition` (plugin not loaded, wrong context, unsaved scene, active render lock)
   - `ambiguous_instruction` (skill wording led to wrong tool order)
3. **Verified Fix**: The exact corrected call sequence that succeeded and passed verification.

## 3. Route the Improvement

Choose the lowest-friction target that prevents recurrence:
- **DCC/Pipeline Pitfall** → Record via `omnidcc_submit_experience(kind="troubleshooting", ...)` following `omnidcc-learning` sanitization rules, then let `omnidcc_dream_memory` (`preview` → `apply`) consolidate duplicates.
- **Repeated Skill Ambiguity** → Propose a concise, surgical edit to the relevant `skills/<name>/SKILL.md` (1–3 bullet rules, no bloated prose) and ask the user before modifying repository skill files.
- **Missing or Broken MCP Interface** → Summarize the missing typed capability and reproduction steps so it can be added to the corresponding OmniDCC server/bridge.
