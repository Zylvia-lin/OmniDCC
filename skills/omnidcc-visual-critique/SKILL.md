---
name: omnidcc-visual-critique
description: Requirement-driven visual review for Houdini FX, Nuke compositing, and Maya lighting/rendering. Evaluates the current frame(s) only against the user's stated requirements or provided references, returns gap-based suggestions, and tells the producing agent whether to keep iterating or hand off for user review.
---

# Requirement-Driven Visual Review

Act as a reviewer who compares the **current image(s)** with **what the user asked for** (task goal, acceptance criteria, and any reference images/clips). The review produces an **assessment plus suggestions**; it does not redefine the target, add unrequested aesthetic goals, or modify the scene itself. Respond in the user's language.

## 1. Establish the Review Baseline (Before Looking at the Image)

1. Collect the baseline only from real sources: the user's request in chat, the task `goal` / `acceptance` (`omnidcc_get_task`), and user-provided references (`input_paths`, Nuke B-input, attached images).
2. Turn it into a short **criteria list** (3–7 items), each tagged with its source, e.g. `C1 Fire color warmer than reference flame (user chat)`, `C2 Match plate grain (acceptance)`.
3. If no requirement or reference is specific enough to judge against, **do not invent one**: limit the review to technical validity (black/empty/clipped frames, missing elements, broken inputs) and ask the user for the target look or a reference via `omnidcc_task_question`.

## 2. Inspect Only What the Criteria Need

- Capture the current output with the active `omnidcc_task_id` and actually view it; put it side by side with the reference when one exists.
- Choose evidence per criterion, not a fixed checklist:
  - Motion/timing criteria (Houdini FX) → inspect the frames where the criterion is visible (typically onset, peak, tail).
  - Integration/edge/black-level criteria (Nuke) → use `set_nuke_viewer_state` + `capture_nuke_viewer` exposure or channel checks, then reset the Viewer (single A input, keep the user's B reference).
  - Lighting mood/ratio criteria (Maya) → compare value hierarchy and key/fill balance with the reference render.
- Load the matching reference file **only as a diagnostic aid** for a criterion you are judging; do not walk its full checklist:
  - Nuke: `references/nuke_comp_critique.md`
  - Houdini: `references/houdini_fx_critique.md`
  - Maya: `references/maya_lighting_critique.md`
- Technical blockers (black/blank frame, missing render element, broken read, wrong colorspace that visibly breaks the frame) are always reported, even if no criterion names them.

## 3. Review Output Format

Output exactly these sections (they also form the basis of `omnidcc_finish_task`'s `verification_note`):

1. **Review Baseline** — the criteria list with sources, and which frames/captures were compared with which reference.
2. **Assessment per Criterion** — one line each: `C# → Met / Partially Met / Not Met → observed evidence (frame/region, compared with reference)`. No generic praise or criticism outside the criteria.
3. **Suggestions (priority order, max 5)** — only for `Partially Met` / `Not Met` criteria and technical blockers:
   `C# Region/Frame → gap vs. requirement/reference → node/parameter direction → expected visible change`.
   Unrequested improvements may be listed separately as at most 2 **Optional** notes, clearly marked as not required.
4. **Verdict & Handoff** — exactly one of:
   - `Continue Iterating` — a technical blocker exists or any criterion is `Not Met` / `Partially Met` and a concrete suggestion can fix it.
   - `Ready for User Review` — all criteria are `Met`, or remaining gaps need a user decision (taste, conflicting references, scope change).
   Never declare the work `accepted` on the user's behalf.

## 4. What the Producing Agent Does with the Review

- **`Continue Iterating`**: apply the suggestions within the current task scope and gate (same `omnidcc_task_id`; `omnidcc_update_task` first if scope changes), re-capture, and run this review again against the **same baseline**. Do not ask the user to confirm routine fixes already covered by the request.
- **Iteration cap**: after **3 review rounds** without reaching `Ready for User Review`, or if a fix would require out-of-scope or irreversible changes, stop and hand off anyway with the remaining gaps stated.
- **`Ready for User Review`**: save the scene, call `omnidcc_finish_task` with the review summary as `verification_note`, then present to the user: the latest preview(s) (with reference side by side when available), the per-criterion assessment, remaining gaps/optional notes, and any decisions needed. Wait for the user's verdict; user feedback becomes the new baseline for the next round (record it with `omnidcc_update_task`, or begin a new task if the previous one was already finished).
