# -*- coding: utf-8 -*-
"""General Maya scene, DAG, attribute, material, camera and timeline tools.

Python 2.7/3 compatible; stdlib plus maya.cmds only.
"""
from __future__ import print_function

try:
    _TEXT_TYPE = unicode  # noqa: F821
except NameError:
    _TEXT_TYPE = str


def text_value(value):
    if isinstance(value, _TEXT_TYPE):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return _TEXT_TYPE(value)

try:
    from maya import cmds
except ImportError:  # pragma: no cover - outside Maya
    cmds = None


READ_ONLY_COMMANDS = frozenset((
    "list_nodes",
    "get_selection",
    "get_attribute",
    "list_materials",
    "list_cameras",
    "get_timeline",
))


def _ensure_exists(node):
    if not node or not cmds.objExists(node):
        raise ValueError(u"Maya node does not exist: " + text_value(node))


def _json_safe(value):
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, (bytes, type(u""))):
        return value.decode("utf-8", "replace") if isinstance(value, bytes) else value
    if isinstance(value, (list, tuple)):
        if len(value) == 1 and isinstance(value[0], (list, tuple)):
            return [_json_safe(item) for item in value[0]]
        return [_json_safe(item) for item in value]
    return text_value(value)


def list_nodes(node_type="", pattern="*", dag_only=False, limit=200):
    kwargs = {"long": True}
    if node_type:
        kwargs["type"] = node_type
    if dag_only:
        kwargs["dagObjects"] = True
    nodes = cmds.ls(pattern or "*", **kwargs) or []
    total = len(nodes)
    cap = max(1, min(int(limit), 2000))
    items = []
    for path in nodes[:cap]:
        items.append({"name": path, "type": cmds.nodeType(path)})
    return {"total": total, "returned": len(items), "nodes": items}


def get_selection():
    nodes = cmds.ls(selection=True, long=True) or []
    return {
        "count": len(nodes),
        "nodes": [{"name": n, "type": cmds.nodeType(n)} for n in nodes],
    }


def set_selection(nodes, replace=True):
    if not isinstance(nodes, (list, tuple)):
        raise ValueError("nodes must be a list of node names")
    for node in nodes:
        _ensure_exists(node)
    if not nodes:
        cmds.select(clear=True)
    else:
        cmds.select(list(nodes), replace=bool(replace))
    return get_selection()


def get_attribute(node, attribute):
    _ensure_exists(node)
    plug = "%s.%s" % (node, attribute)
    if not cmds.objExists(plug):
        raise ValueError("Maya attribute does not exist: " + plug)
    value = cmds.getAttr(plug)
    attr_type = cmds.getAttr(plug, type=True)
    return {"plug": plug, "type": attr_type, "value": _json_safe(value)}


def set_attribute(node, attribute, value):
    _ensure_exists(node)
    plug = "%s.%s" % (node, attribute)
    if not cmds.objExists(plug):
        raise ValueError("Maya attribute does not exist: " + plug)
    attr_type = cmds.getAttr(plug, type=True)
    if attr_type == "string":
        cmds.setAttr(plug, text_value(value), type="string")
    elif isinstance(value, (list, tuple)):
        if len(value) == 3 and attr_type in ("double3", "float3", "short3", "long3"):
            cmds.setAttr(plug, value[0], value[1], value[2], type=attr_type)
        elif len(value) == 2 and attr_type in ("double2", "float2", "short2", "long2"):
            cmds.setAttr(plug, value[0], value[1], type=attr_type)
        else:
            cmds.setAttr(plug, *value)
    else:
        cmds.setAttr(plug, value)
    return get_attribute(node, attribute)


def connect_attributes(source, target, force=True):
    if not cmds.objExists(source):
        raise ValueError(u"Source plug does not exist: " + text_value(source))
    if not cmds.objExists(target):
        raise ValueError(u"Target plug does not exist: " + text_value(target))
    cmds.connectAttr(source, target, force=bool(force))
    return {"connected": True, "source": source, "target": target}


def disconnect_attributes(source, target):
    if not cmds.objExists(source):
        raise ValueError(u"Source plug does not exist: " + text_value(source))
    if not cmds.objExists(target):
        raise ValueError(u"Target plug does not exist: " + text_value(target))
    if cmds.isConnected(source, target):
        cmds.disconnectAttr(source, target)
        return {"disconnected": True, "source": source, "target": target}
    return {"disconnected": False, "source": source, "target": target}


def set_transform(node, translate=None, rotate=None, scale=None):
    _ensure_exists(node)
    if translate is not None:
        if len(translate) != 3:
            raise ValueError("translate requires 3 floats [x, y, z]")
        cmds.setAttr(node + ".translate", float(translate[0]), float(translate[1]), float(translate[2]), type="double3")
    if rotate is not None:
        if len(rotate) != 3:
            raise ValueError("rotate requires 3 floats [x, y, z]")
        cmds.setAttr(node + ".rotate", float(rotate[0]), float(rotate[1]), float(rotate[2]), type="double3")
    if scale is not None:
        if len(scale) != 3:
            raise ValueError("scale requires 3 floats [x, y, z]")
        cmds.setAttr(node + ".scale", float(scale[0]), float(scale[1]), float(scale[2]), type="double3")
    return {
        "node": node,
        "translate": _json_safe(cmds.getAttr(node + ".translate")),
        "rotate": _json_safe(cmds.getAttr(node + ".rotate")),
        "scale": _json_safe(cmds.getAttr(node + ".scale")),
    }


def list_materials():
    materials = cmds.ls(materials=True) or []
    result = []
    for mat in materials:
        shading_groups = cmds.listConnections(mat, type="shadingEngine") or []
        members = []
        for sg in shading_groups:
            members.extend(cmds.sets(sg, query=True) or [])
        result.append({
            "name": mat,
            "type": cmds.nodeType(mat),
            "shading_groups": list(dict.fromkeys(shading_groups)),
            "assigned_count": len(members),
        })
    return {"count": len(result), "materials": result}


def create_material(shader_type, name, assign_to=None, parameters=None):
    if not shader_type or not name:
        raise ValueError("shader_type and name are required")
    shader = cmds.shadingNode(shader_type, asShader=True, name=name)
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name=shader + "SG")
    if cmds.objExists(shader + ".outColor"):
        cmds.connectAttr(shader + ".outColor", sg + ".surfaceShader", force=True)
    if parameters:
        for attr, val in parameters.items():
            set_attribute(shader, attr, val)
    assigned = []
    if assign_to:
        for obj in assign_to:
            _ensure_exists(obj)
        cmds.sets(list(assign_to), edit=True, forceElement=sg)
        assigned = list(assign_to)
    return {
        "name": shader,
        "type": cmds.nodeType(shader),
        "shading_group": sg,
        "assigned": assigned,
    }


def list_cameras():
    shapes = cmds.ls(type="camera", long=True) or []
    cameras = []
    for shape in shapes:
        parents = cmds.listRelatives(shape, parent=True, fullPath=True) or []
        transform = parents[0] if parents else shape
        focal = cmds.getAttr(shape + ".focalLength") if cmds.objExists(shape + ".focalLength") else None
        cameras.append({
            "transform": transform,
            "shape": shape,
            "focal_length": _json_safe(focal),
            "renderable": bool(cmds.getAttr(shape + ".renderable")) if cmds.objExists(shape + ".renderable") else False,
        })
    return {"count": len(cameras), "cameras": cameras}


def get_timeline():
    return {
        "current_frame": float(cmds.currentTime(query=True)),
        "start_frame": float(cmds.playbackOptions(query=True, minTime=True)),
        "end_frame": float(cmds.playbackOptions(query=True, maxTime=True)),
        "animation_start": float(cmds.playbackOptions(query=True, animationStartTime=True)),
        "animation_end": float(cmds.playbackOptions(query=True, animationEndTime=True)),
    }


def set_timeline(current_frame=None, start_frame=None, end_frame=None):
    if start_frame is not None:
        cmds.playbackOptions(minTime=float(start_frame))
    if end_frame is not None:
        cmds.playbackOptions(maxTime=float(end_frame))
    if current_frame is not None:
        cmds.currentTime(float(current_frame))
    return get_timeline()


HANDLERS = {
    "list_nodes": list_nodes,
    "get_selection": get_selection,
    "set_selection": set_selection,
    "get_attribute": get_attribute,
    "set_attribute": set_attribute,
    "connect_attributes": connect_attributes,
    "disconnect_attributes": disconnect_attributes,
    "set_transform": set_transform,
    "list_materials": list_materials,
    "create_material": create_material,
    "list_cameras": list_cameras,
    "get_timeline": get_timeline,
    "set_timeline": set_timeline,
}


def dispatch(command, params):
    if command not in HANDLERS:
        raise ValueError("Unknown Maya command: " + str(command))
    return HANDLERS[command](**params)
