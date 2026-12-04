"""Extra Houdini MCP helpers executed on Houdini's main thread via runpy."""

import glob
import os
import re

try:
    import hou
except ImportError:  # pragma: no cover - outside Houdini
    hou = None


def create_camera(
    name="cam1",
    parent_path="/obj",
    translate=None,
    rotate=None,
    focal_length=50.0,
    resolution=None,
):
    parent = hou.node(parent_path)
    if parent is None:
        raise ValueError(f"Parent node not found: {parent_path}")
    cam = parent.createNode("cam", name)
    if translate is not None:
        if len(translate) != 3:
            raise ValueError("translate requires 3 floats [x, y, z]")
        cam.parmTuple("t").set(tuple(float(v) for v in translate))
    if rotate is not None:
        if len(rotate) != 3:
            raise ValueError("rotate requires 3 floats [x, y, z]")
        cam.parmTuple("r").set(tuple(float(v) for v in rotate))
    if focal_length is not None and cam.parm("focal") is not None:
        cam.parm("focal").set(float(focal_length))
    if resolution is not None:
        if len(resolution) != 2:
            raise ValueError("resolution requires 2 ints [width, height]")
        cam.parmTuple("res").set((int(resolution[0]), int(resolution[1])))
    return {
        "path": cam.path(),
        "name": cam.name(),
        "translate": list(cam.parmTuple("t").eval()),
        "rotate": list(cam.parmTuple("r").eval()),
        "focal_length": float(cam.parm("focal").eval()) if cam.parm("focal") is not None else None,
        "resolution": list(cam.parmTuple("res").eval()) if cam.parmTuple("res") is not None else None,
    }


def flipbook(output_path, start_frame=None, end_frame=None, resolution=None):
    if not output_path or not os.path.isabs(output_path):
        raise ValueError("output_path must be an absolute file path")
    if not hou.isUIAvailable():
        raise RuntimeError("Flipbook requires an interactive Houdini GUI session")
    desktop = hou.ui.curDesktop()
    viewer = desktop.paneTabOfType(hou.paneTabType.SceneViewer)
    if viewer is None:
        raise RuntimeError("No active SceneViewer pane found")
    settings = viewer.flipbookSettings().stash()
    settings.output(output_path)
    if start_frame is not None or end_frame is not None:
        f_start = int(start_frame if start_frame is not None else hou.playbar.frameRange()[0])
        f_end = int(end_frame if end_frame is not None else hou.playbar.frameRange()[1])
        settings.frameRange((f_start, f_end))
    if resolution is not None:
        if len(resolution) != 2:
            raise ValueError("resolution requires 2 ints [width, height]")
        settings.useResolution(True)
        settings.resolution((int(resolution[0]), int(resolution[1])))
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    viewer.flipbook(viewer.curViewport(), settings)
    return {
        "output_path": output_path,
        "frame_range": list(settings.frameRange()),
        "resolution": list(settings.resolution()) if settings.useResolution() else None,
    }


def configure_karma(
    lop_path="/stage",
    camera_path="",
    resolution=None,
    samples=None,
    engine="xpu",
    output_picture="",
):
    parent = hou.node(lop_path)
    if parent is None:
        raise ValueError(f"LOP network not found: {lop_path}")
    karma = parent.node("karma") or parent.createNode("karma", "karma")
    if camera_path and karma.parm("camera") is not None:
        karma.parm("camera").set(camera_path)
    if resolution is not None:
        if len(resolution) != 2:
            raise ValueError("resolution requires 2 ints [width, height]")
        if karma.parmTuple("resolution") is not None:
            karma.parmTuple("resolution").set((int(resolution[0]), int(resolution[1])))
    if samples is not None and karma.parm("pathtracedsamples") is not None:
        karma.parm("pathtracedsamples").set(int(samples))
    if engine and karma.parm("engine") is not None:
        karma.parm("engine").set(str(engine))
    if output_picture and karma.parm("picture") is not None:
        karma.parm("picture").set(str(output_picture))
    return {
        "path": karma.path(),
        "camera": karma.parm("camera").eval() if karma.parm("camera") is not None else None,
        "engine": karma.parm("engine").eval() if karma.parm("engine") is not None else None,
        "samples": karma.parm("pathtracedsamples").eval() if karma.parm("pathtracedsamples") is not None else None,
        "output_picture": karma.parm("picture").eval() if karma.parm("picture") is not None else None,
    }


_UDIM_PATTERN = re.compile(r"<UDIM>|%\(UDIM\)d", re.IGNORECASE)


def _dependency_exists(expanded):
    if not expanded:
        return False
    if expanded.startswith("op:"):
        return hou.node(expanded[3:]) is not None
    if _UDIM_PATTERN.search(expanded):
        pattern = _UDIM_PATTERN.sub("[0-9][0-9][0-9][0-9]", expanded)
        return bool(glob.glob(pattern))
    return os.path.exists(expanded)


def collect_dependencies(include_missing_only=False):
    refs = hou.fileReferences()
    items = []
    missing_count = 0
    for parm, raw_path in refs:
        expanded = hou.text.expandString(raw_path) if raw_path else ""
        exists = _dependency_exists(expanded)
        if not exists:
            missing_count += 1
        if include_missing_only and exists:
            continue
        items.append({
            "parm": parm.path() if parm is not None else "",
            "raw_path": raw_path,
            "expanded_path": expanded,
            "exists": exists,
        })
    return {
        "total_references": len(refs),
        "missing_count": missing_count,
        "returned": len(items),
        "dependencies": items,
    }


def build_materialx_pbr(
    name,
    parent_path="/stage/materiallibrary",
    base_color=None,
    roughness=0.5,
    metallic=0.0,
    textures=None,
):
    if not name:
        raise ValueError("Material name is required")
    parent = hou.node(parent_path)
    if parent is None:
        raise ValueError(f"Material library not found: {parent_path}")
    subnet = parent.createNode("subnet", name)
    surface = subnet.createNode("mtlxstandard_surface", "mtlxstandard_surface")
    if base_color is not None:
        if len(base_color) != 3:
            raise ValueError("base_color requires 3 floats [r, g, b]")
        surface.parmTuple("base_color").set(tuple(float(v) for v in base_color))
    if surface.parm("specular_roughness") is not None:
        surface.parm("specular_roughness").set(float(roughness))
    if surface.parm("metalness") is not None:
        surface.parm("metalness").set(float(metallic))
    created_textures = []
    for channel, tex_path in (textures or {}).items():
        tex_node = subnet.createNode("mtlximage", f"tex_{channel}")
        if tex_node.parm("file") is not None:
            tex_node.parm("file").set(str(tex_path))
        input_idx = surface.inputIndex(channel)
        if input_idx >= 0:
            surface.setInput(input_idx, tex_node, 0)
        created_textures.append({"channel": channel, "node": tex_node.path(), "file": tex_path})
    suboutput = subnet.node("suboutput1") or subnet.createNode("suboutput", "suboutput1")
    out_idx = suboutput.inputIndex("surface") if hasattr(suboutput, "inputIndex") else 0
    if out_idx < 0:
        out_idx = 0
    suboutput.setInput(out_idx, surface, 0)
    return {
        "material_path": subnet.path(),
        "surface_node": surface.path(),
        "suboutput_node": suboutput.path(),
        "textures": created_textures,
    }
