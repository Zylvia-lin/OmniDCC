# -*- coding: utf-8 -*-
"""Nuke AOV/channel, animation/expression, backdrop, and color management tools.

Python 2.7/3 compatible; stdlib plus Nuke only.
"""
from __future__ import print_function


def _require_node(nuke, name):
    node = nuke.toNode(name) if name else None
    if node is None:
        raise ValueError(u"Nuke node not found: {}".format(name))
    return node


def _list_nuke_channels(nuke, params):
    node = _require_node(nuke, params.get("node_name"))
    channels = list(node.channels())
    layers = {}
    for ch in channels:
        if "." in ch:
            layer, comp = ch.split(".", 1)
        else:
            layer, comp = "other", ch
        layers.setdefault(layer, []).append(comp)
    return {
        "node": node.fullName(),
        "channel_count": len(channels),
        "layer_count": len(layers),
        "layers": [{"name": k, "channels": layers[k]} for k in sorted(layers.keys())],
    }


def _create_nuke_shuffle_aov(nuke, params):
    source = _require_node(nuke, params.get("source_node"))
    layer = params.get("layer")
    if not layer:
        raise ValueError("layer is required")
    available = {ch.split(".", 1)[0] for ch in source.channels() if "." in ch}
    if available and layer not in available:
        raise ValueError("Layer '%s' not present on node '%s'" % (layer, source.fullName()))
    try:
        shuffle = nuke.createNode("Shuffle2", inpanel=False)
        if shuffle.knob("in1") is not None:
            shuffle["in1"].setValue(layer)
    except Exception:
        shuffle = nuke.createNode("Shuffle", inpanel=False)
        if shuffle.knob("in") is not None:
            shuffle["in"].setValue(layer)
    name = params.get("name")
    if name:
        shuffle.setName(name)
    shuffle.setInput(0, source)
    pos = params.get("position")
    if pos and len(pos) == 2:
        shuffle.setXYpos(int(pos[0]), int(pos[1]))
    else:
        shuffle.setXYpos(int(source.xpos()), int(source.ypos()) + 80)
    return {
        "name": shuffle.fullName(),
        "class": shuffle.Class(),
        "source": source.fullName(),
        "layer": layer,
        "xpos": int(shuffle.xpos()),
        "ypos": int(shuffle.ypos()),
    }


def _get_nuke_knob_animation(nuke, params):
    node = _require_node(nuke, params.get("node_name"))
    knob_name = params.get("knob_name")
    knob = node.knob(knob_name) if knob_name else None
    if knob is None:
        raise ValueError("Knob '%s' not found on node '%s'" % (knob_name, node.fullName()))
    is_animated = bool(knob.isAnimated()) if hasattr(knob, "isAnimated") else False
    has_expr = bool(knob.hasExpression()) if hasattr(knob, "hasExpression") else False
    expression = knob.toScript() if has_expr and hasattr(knob, "toScript") else ""
    keyframes = []
    if is_animated and hasattr(knob, "animations"):
        for idx, curve in enumerate(knob.animations() or []):
            keys = [{"x": float(k.x), "y": float(k.y)} for k in (curve.keys() or [])]
            keyframes.append({"channel": idx, "keys": keys})
    return {
        "node": node.fullName(),
        "knob": knob_name,
        "animated": is_animated,
        "has_expression": has_expr,
        "expression": expression,
        "keyframes": keyframes,
    }


def _set_nuke_knob_expression(nuke, params):
    node = _require_node(nuke, params.get("node_name"))
    knob_name = params.get("knob_name")
    knob = node.knob(knob_name) if knob_name else None
    if knob is None:
        raise ValueError("Knob '%s' not found on node '%s'" % (knob_name, node.fullName()))
    expression = params.get("expression", "")
    channel = int(params.get("channel", -1))
    if not expression:
        if channel >= 0:
            knob.clearAnimated(channel)
        else:
            knob.clearAnimated()
        return {"node": node.fullName(), "knob": knob_name, "cleared": True}
    ok = knob.setExpression(expression, channel) if channel >= 0 else knob.setExpression(expression)
    return {
        "node": node.fullName(),
        "knob": knob_name,
        "expression": expression,
        "channel": channel,
        "applied": bool(ok),
    }


def _create_nuke_backdrop(nuke, params):
    node_names = params.get("node_names") or []
    if not node_names:
        raise ValueError("node_names must be a non-empty list")
    nodes = [_require_node(nuke, name) for name in node_names]
    padding = int(params.get("padding", 40))
    left = min(int(n.xpos()) for n in nodes) - padding
    top = min(int(n.ypos()) for n in nodes) - padding - 40
    right = max(int(n.xpos()) + int(n.screenWidth() or 80) for n in nodes) + padding
    bottom = max(int(n.ypos()) + int(n.screenHeight() or 24) for n in nodes) + padding
    bd = nuke.createNode("BackdropNode", inpanel=False)
    bd["xpos"].setValue(left)
    bd["ypos"].setValue(top)
    bd["bdwidth"].setValue(max(120, right - left))
    bd["bdheight"].setValue(max(100, bottom - top))
    label = params.get("label", "")
    if label:
        bd["label"].setValue(label)
    tile_color = params.get("tile_color")
    if tile_color is not None:
        bd["tile_color"].setValue(int(tile_color))
    return {
        "name": bd.fullName(),
        "label": label,
        "xpos": left,
        "ypos": top,
        "bdwidth": int(bd["bdwidth"].value()),
        "bdheight": int(bd["bdheight"].value()),
        "node_count": len(nodes),
    }


def _get_nuke_color_management(nuke, params):
    root = nuke.root()
    fields = (
        "colorManagement",
        "OCIO_config",
        "customOCIOConfigPath",
        "workingSpaceLUT",
        "monitorLut",
        "int8Lut",
        "int16Lut",
        "logLut",
        "floatLut",
    )
    info = {}
    for field in fields:
        knob = root.knob(field)
        if knob is not None:
            info[field] = knob.value()
    return info


def install(addon):
    def _wrap(handler):
        def _cmd(params):
            nuke = addon._get_nuke()
            return {"status": "ok", "result": handler(nuke, params or {})}
        return _cmd

    addon.COMMANDS["list_nuke_channels"] = _wrap(_list_nuke_channels)
    addon.COMMANDS["create_nuke_shuffle_aov"] = _wrap(_create_nuke_shuffle_aov)
    addon.COMMANDS["get_nuke_knob_animation"] = _wrap(_get_nuke_knob_animation)
    addon.COMMANDS["set_nuke_knob_expression"] = _wrap(_set_nuke_knob_expression)
    addon.COMMANDS["create_nuke_backdrop"] = _wrap(_create_nuke_backdrop)
    addon.COMMANDS["get_nuke_color_management"] = _wrap(_get_nuke_color_management)
