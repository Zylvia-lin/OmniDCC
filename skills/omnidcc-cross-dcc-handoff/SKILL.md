---
name: omnidcc-cross-dcc-handoff
description: Cross-DCC asset handoff, dependency audit, frame-range sync, AOV channel verification, and OCIO color-management QA across Houdini, Maya, and Nuke under OmniDCC task gates.
---

# Cross-DCC Handoff & Color QA Protocol

Use this skill whenever an asset, cache, camera, or render sequence moves between **Houdini**, **Maya**, and **Nuke**. The goal is to catch missing textures, frame-range mismatches, broken AOVs, and OCIO color-space drift **before** downstream rendering or compositing begins.

> **OmniDCC Alignment**: Never modify a target scene before registering the task (`omnidcc_begin_task` + `omnidcc_prepare_task_brief`). All pre-handoff checks are strictly read-only.

## 1. Upstream Export Gate (Houdini / Maya)

Before handing off an asset or render from Houdini or Maya, verify four contracts:

1. **External Dependencies & Path Hygiene**:
   - **Houdini**: Run `omnidcc_houdini_collect_dependencies(include_missing_only=True)` and verify zero missing references. Check raw paths with `omnidcc_check_production_path` so `$HIP` / project-relative conventions are respected.
   - **Maya**: Inspect `get_maya_scene_info`, `list_maya_materials`, and `list_maya_cameras`. Confirm no unexpected `unknown` nodes (`verify_network`) and that renderable cameras match the shot spec.
2. **Timeline & FPS Contract**:
   - **Houdini**: Confirm `fps` and playback range via `get_scene_info`.
   - **Maya**: Confirm `start_frame`, `end_frame`, and `current_frame` via `get_maya_timeline`.
   - Record the exact `[start_frame, end_frame]` and `fps` in the handoff summary.
3. **Shader & LookDev Portability**:
   - Prefer portable MaterialX PBR (`omnidcc_houdini_build_materialx_pbr`) or explicit Arnold/Redshift shader parameters (`list_maya_materials`, `create_maya_material`).
   - Flag any renderer-specific nodes or color-space overrides (`sRGB` for albedo/base color, `Raw` / `Utility - Raw` for roughness, metallic, normal, displacement).

## 2. Downstream Ingest Gate (Maya / Nuke)

When receiving upstream caches, USD/Alembic assets, or EXR sequences:

1. **Maya Ingest**:
   - Verify scene identity (`get_maya_scene_info`) and match timeline (`set_maya_timeline`) to the upstream contract.
   - Verify imported DAG hierarchy (`list_maya_nodes(dag_only=True)`), camera focal length (`list_maya_cameras`), and shader assignments (`list_maya_materials`).
2. **Nuke Ingest & AOV Verification**:
   - Run `get_nuke_color_management` first and confirm OCIO config and working space match the upstream render space (e.g., ACEScg / linear).
   - Run `find_broken_reads` to catch missing frames or broken paths immediately.
   - Run `list_nuke_channels(node_name=...)` on each CG `Read` node to verify expected beauty + AOV layers (`diffuse`, `specular`, `cryptomatte`, `Z`, etc.).
   - Use `create_nuke_shuffle_aov` to break out required AOVs cleanly and `create_nuke_backdrop` to label each CG pass block.

## 3. Cross-DCC Issue Escalation

If downstream verification finds an upstream defect (missing AOV, NaN/Inf pixels, wrong frame range, clipped alpha, or color-space mismatch):
1. Do **not** hide upstream defects with destructive comp hacks unless the user explicitly approves a workaround.
2. Log the defect with `omnidcc_report_render_issue` (including shot, frame, node/layer evidence, and expected fix).
3. After the issue is resolved and accepted, distill any reusable cross-DCC rule into OmniDCC memory via `omnidcc-learning`.
