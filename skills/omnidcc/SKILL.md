---
name: omnidcc
description: Unified OmniDCC production workbench skill for SideFX Houdini, Foundry Nuke, and Autodesk Maya via MCP. Routes to the appropriate DCC workflow, visual critique, learning, cross-DCC handoff, and tool-surface references on demand.
---

# OmniDCC Unified Skill

This is the **single entrypoint** for all OmniDCC workflows. Do not register or expose separate sub-skills; read only the relevant reference file(s) below for the active task:

## DCC Workflows
- **Houdini FX** (SOP/DOP/VEX, `$HIP` / File Cache guardrails, Karma/Render View): read `references/houdini-workflow.md`
- **Nuke Compositing** (multi-window sessions, node layout, Viewer capture, upstream render issues): read `references/nuke-workflow.md`
- **Maya Lighting & Rendering** (Arnold / Redshift lights, HDRI, light linking, single-frame render): read `references/maya-workflow.md`

## Core Production Protocols (Load On Demand)
- **Visual Critique** (before `omnidcc_finish_task` on production tasks): read `references/omnidcc-visual-critique.md` and the matching DCC rubric in `references/visual-critique/` (`houdini_fx_critique.md`, `nuke_comp_critique.md`, `maya_lighting_critique.md`).
- **Knowledge Learning & Memory Distillation**: read `references/omnidcc-learning.md`
- **Cross-DCC Handoff** (dependency audit, frame-range sync, AOV & OCIO QA): read `references/omnidcc-cross-dcc-handoff.md`
- **Tool-Surface Discipline** (progressive tool scoping): read `references/omnidcc-tool-surface-discipline.md`
- **Post-Task Skill Review** (failure & friction review loop): read `references/omnidcc-skill-review.md`
- **Qt UI Boundary** (legacy DCC dialogs without Python API): read `references/omnidcc-qt-ui-boundary.md`
