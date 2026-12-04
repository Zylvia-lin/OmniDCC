"""Unit tests for the newly added Maya, Nuke, and Houdini MCP tools."""

import asyncio
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_module(name: str, relative_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class _FakeMayaCmds:
    def __init__(self):
        self.nodes = {
            "|pCube1": {"type": "transform", "attrs": {"translate": [(0.0, 0.0, 0.0)], "rotate": [(0.0, 0.0, 0.0)], "scale": [(1.0, 1.0, 1.0)]}},
            "|persp": {"type": "transform", "attrs": {}},
            "|persp|perspShape": {"type": "camera", "attrs": {"focalLength": 35.0, "renderable": True}},
            "lambert1": {"type": "lambert", "attrs": {"color": [(0.5, 0.5, 0.5)]}},
        }
        self.selected = ["|pCube1"]
        self.connections = set()
        self.current_frame = 1.0
        self.min_time = 1.0
        self.max_time = 100.0

    def objExists(self, name):
        if "." in name:
            node, attr = name.split(".", 1)
            return node in self.nodes and attr in self.nodes[node]["attrs"]
        return name in self.nodes

    def ls(self, pattern="*", **kwargs):
        if kwargs.get("selection"):
            return list(self.selected)
        if kwargs.get("materials"):
            return [k for k, v in self.nodes.items() if v["type"] in ("lambert", "standardSurface")]
        node_type = kwargs.get("type")
        if node_type:
            return [k for k, v in self.nodes.items() if v["type"] == node_type]
        return list(self.nodes.keys())

    def nodeType(self, name):
        return self.nodes[name]["type"]

    def select(self, nodes=None, replace=True, clear=False):
        if clear:
            self.selected = []
        elif replace:
            self.selected = list(nodes)
        else:
            self.selected.extend(nodes)

    def getAttr(self, plug, type=False):
        node, attr = plug.split(".", 1)
        val = self.nodes[node]["attrs"][attr]
        if type:
            if isinstance(val, str):
                return "string"
            if isinstance(val, list) and val and isinstance(val[0], tuple) and len(val[0]) == 3:
                return "double3"
            return "double"
        return val

    def setAttr(self, plug, *values, **kwargs):
        node, attr = plug.split(".", 1)
        if kwargs.get("type") == "double3":
            self.nodes[node]["attrs"][attr] = [tuple(values)]
        else:
            self.nodes[node]["attrs"][attr] = values[0] if len(values) == 1 else list(values)

    def connectAttr(self, src, dst, force=True):
        self.connections.add((src, dst))

    def isConnected(self, src, dst):
        return (src, dst) in self.connections

    def disconnectAttr(self, src, dst):
        self.connections.discard((src, dst))

    def listConnections(self, node, type=None):
        return ["initialShadingGroup"] if node == "lambert1" else []

    def sets(self, *args, **kwargs):
        if kwargs.get("query"):
            return ["|pCube1"]
        if kwargs.get("empty"):
            sg = kwargs["name"]
            self.nodes[sg] = {"type": "shadingEngine", "attrs": {"surfaceShader": ""}}
            return sg
        return args[0] if args else kwargs.get("name")

    def shadingNode(self, shader_type, asShader=True, name="mat1"):
        self.nodes[name] = {"type": shader_type, "attrs": {"outColor": [(0.0, 0.0, 0.0)], "base": 1.0}}
        return name

    def listRelatives(self, shape, parent=True, fullPath=True):
        return ["|persp"] if shape == "|persp|perspShape" else []

    def currentTime(self, value=None, query=False):
        if query:
            return self.current_frame
        self.current_frame = value

    def playbackOptions(self, query=False, **kwargs):
        if query:
            if kwargs.get("minTime") or kwargs.get("animationStartTime"):
                return self.min_time
            if kwargs.get("maxTime") or kwargs.get("animationEndTime"):
                return self.max_time
        if "minTime" in kwargs:
            self.min_time = kwargs["minTime"]
        if "maxTime" in kwargs:
            self.max_time = kwargs["maxTime"]


def test_maya_scene_tools_handlers():
    mod = _load_module("omnidcc_maya_scene_tools_test", "integrations/maya/shared/omnidcc_maya_bridge/scene_tools.py")
    mod.cmds = _FakeMayaCmds()

    listed = mod.dispatch("list_nodes", {"node_type": "camera"})
    assert listed["total"] == 1
    assert listed["nodes"][0]["name"] == "|persp|perspShape"

    sel = mod.dispatch("set_selection", {"nodes": ["|persp"]})
    assert sel["count"] == 1 and sel["nodes"][0]["name"] == "|persp"

    tr = mod.dispatch("set_transform", {"node": "|pCube1", "translate": [1, 2, 3]})
    assert tr["translate"] == [1.0, 2.0, 3.0]

    mat = mod.dispatch("create_material", {"shader_type": "standardSurface", "name": "heroMat", "assign_to": ["|pCube1"], "parameters": {"base": 0.8}})
    assert mat["name"] == "heroMat"
    assert mat["assigned"] == ["|pCube1"]

    cams = mod.dispatch("list_cameras", {})
    assert cams["count"] == 1 and cams["cameras"][0]["focal_length"] == 35.0

    tl = mod.dispatch("set_timeline", {"current_frame": 24, "start_frame": 10, "end_frame": 120})
    assert tl["current_frame"] == 24.0
    assert tl["start_frame"] == 10.0
    assert tl["end_frame"] == 120.0


def test_maya_server_registers_new_tools():
    from omnidcc.maya.server import build_server

    server = build_server()
    names = {tool.name for tool in server._tool_manager.list_tools()}
    expected = {
        "list_maya_nodes",
        "get_maya_selection",
        "set_maya_selection",
        "get_maya_attribute",
        "set_maya_attribute",
        "connect_maya_attributes",
        "disconnect_maya_attributes",
        "set_maya_transform",
        "list_maya_materials",
        "create_maya_material",
        "list_maya_cameras",
        "get_maya_timeline",
        "set_maya_timeline",
    }
    assert expected.issubset(names)


class _FakeKnob:
    def __init__(self, value="", animated=False, expr=""):
        self._value = value
        self._animated = animated
        self._expr = expr

    def value(self):
        return self._value

    def setValue(self, val):
        self._value = val

    def isAnimated(self):
        return self._animated

    def hasExpression(self):
        return bool(self._expr)

    def toScript(self):
        return self._expr

    def animations(self):
        return []

    def setExpression(self, expr, channel=-1):
        self._expr = expr
        return True

    def clearAnimated(self, channel=-1):
        self._animated = False
        self._expr = ""


class _FakeNukeNode:
    def __init__(self, name, cls="Read", channels=None, xpos=100, ypos=200):
        self._name = name
        self._cls = cls
        self._channels = channels or ["rgba.red", "rgba.green", "diffuse.red"]
        self._xpos = xpos
        self._ypos = ypos
        self._inputs = {}
        self._knobs = {
            "in1": _FakeKnob(),
            "mix": _FakeKnob(1.0),
            "xpos": _FakeKnob(xpos),
            "ypos": _FakeKnob(ypos),
            "bdwidth": _FakeKnob(200),
            "bdheight": _FakeKnob(150),
            "label": _FakeKnob(""),
            "tile_color": _FakeKnob(0),
            "colorManagement": _FakeKnob("OCIO"),
            "OCIO_config": _FakeKnob("aces_1.2"),
        }

    def fullName(self):
        return self._name

    def Class(self):
        return self._cls

    def channels(self):
        return self._channels

    def knob(self, name):
        return self._knobs.get(name)

    def __getitem__(self, name):
        return self._knobs[name]

    def setName(self, name):
        self._name = name

    def setInput(self, idx, node):
        self._inputs[idx] = node

    def setXYpos(self, x, y):
        self._xpos, self._ypos = x, y

    def xpos(self):
        return self._xpos

    def ypos(self):
        return self._ypos

    def screenWidth(self):
        return 80

    def screenHeight(self):
        return 24


def test_nuke_pipeline_handlers():
    mod = _load_module("omnidcc_nuke_pipeline_test", "integrations/nuke/omnidcc_nuke_pipeline.py")
    read_node = _FakeNukeNode("Read1")
    root_node = _FakeNukeNode("root", cls="Root")
    nodes = {"Read1": read_node}

    def create_node(cls, inpanel=False):
        n = _FakeNukeNode(f"{cls}1", cls=cls)
        nodes[n.fullName()] = n
        return n

    fake_nuke = SimpleNamespace(
        toNode=lambda name: nodes.get(name),
        createNode=create_node,
        root=lambda: root_node,
    )
    addon = SimpleNamespace(COMMANDS={}, _get_nuke=lambda: fake_nuke)
    mod.install(addon)

    ch = addon.COMMANDS["list_nuke_channels"]({"node_name": "Read1"})["result"]
    assert ch["layer_count"] == 2

    sh = addon.COMMANDS["create_nuke_shuffle_aov"]({"source_node": "Read1", "layer": "diffuse", "name": "Sh_Diff"})["result"]
    assert sh["name"] == "Sh_Diff" and sh["layer"] == "diffuse"

    expr = addon.COMMANDS["set_nuke_knob_expression"]({"node_name": "Read1", "knob_name": "mix", "expression": "frame/10"})["result"]
    assert expr["applied"] is True

    anim = addon.COMMANDS["get_nuke_knob_animation"]({"node_name": "Read1", "knob_name": "mix"})["result"]
    assert anim["has_expression"] is True and anim["expression"] == "frame/10"

    bd = addon.COMMANDS["create_nuke_backdrop"]({"node_names": ["Read1"], "label": "Plate"})["result"]
    assert bd["label"] == "Plate" and bd["node_count"] == 1

    cm = addon.COMMANDS["get_nuke_color_management"]({})["result"]
    assert cm["colorManagement"] == "OCIO"


def test_houdini_extra_command_dispatch():
    from omnidcc.houdini_extra import houdini_extra_command

    captured = {}

    class _FakeBridge:
        async def execute(self, method, params):
            captured["method"] = method
            captured["params"] = params
            return {"success": True, "return_value": {"path": "/obj/shotCam"}}

    res = asyncio.run(
        houdini_extra_command(_FakeBridge(), "create_camera", name="shotCam", focal_length=35.0)
    )
    assert res["path"] == "/obj/shotCam"
    assert captured["method"] == "code.execute_python"
    assert "create_camera" in captured["params"]["code"]

    with pytest.raises(ValueError):
        asyncio.run(houdini_extra_command(_FakeBridge(), "unknown_op"))
