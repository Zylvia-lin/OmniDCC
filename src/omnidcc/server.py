"""Extend the pinned upstream server, preserving its tools and request context."""

import os
from contextlib import asynccontextmanager
from functools import lru_cache
from importlib.metadata import version

from omnidcc import __version__
from omnidcc.config import DEFAULT_HOUDINI_PORT, data_root
from omnidcc.data_api import shared_functions
from omnidcc.modules import TAXONOMY_VERSION
from omnidcc.production import ProductionBridge, check_path, production_rules
from omnidcc.task_tools import install_task_gates
from omnidcc.tool_profiles import apply_tool_profile, resolve_tool_profile
from omnidcc.vfx_catalog import (
    omnidcc_download_template_preview,
    omnidcc_search_published_templates,
)
from omnidcc.workflow import HOST_STARTUP_INSTRUCTIONS


@asynccontextmanager
async def houdini_lifespan(_server):
    """Provide the bridge to tools and resources without a startup probe."""
    from fxhoudinimcp import server as upstream_server

    plugin_timeout = float(os.getenv("FXHOUDINIMCP_TIMEOUT", "120"))
    bridge = ProductionBridge(
        host=os.getenv("HOUDINI_HOST", "localhost"),
        port=int(os.getenv("HOUDINI_PORT") or DEFAULT_HOUDINI_PORT),
        timeout=float(os.getenv("HOUDINI_TIMEOUT", str(plugin_timeout + 15))),
    )
    upstream_server._bridge = bridge
    try:
        yield {"bridge": bridge}
    finally:
        upstream_server._bridge = None
        await bridge.close()


@lru_cache(maxsize=1)
def get_server():
    """Register workstation tools once on the upstream server singleton.

    Progress reporting, resources, prompts, validation and tool signatures
    remain upstream-owned. The wire server identity stays FXHoudini
    during this initial integration; the installed plugin identity is omnidcc.
    """
    os.environ.setdefault("HOUDINI_PORT", str(DEFAULT_HOUDINI_PORT))
    from fxhoudinimcp import prompts, resources, tools  # noqa: F401
    from fxhoudinimcp import server as upstream_server
    from fxhoudinimcp.server import mcp

    # MCP clients may repeat initialization instructions on every advertised tool.
    mcp._mcp_server.instructions = HOST_STARTUP_INSTRUCTIONS

    mcp._mcp_server.lifespan = houdini_lifespan
    for function in shared_functions():
        mcp.tool()(function)
    mcp.tool()(omnidcc_search_published_templates)
    mcp.tool()(omnidcc_download_template_preview)

    from fxhoudinimcp._sdk import Context

    from omnidcc.houdini_extra import houdini_extra_command
    from omnidcc.render_view import render_view_command

    @mcp.tool()
    async def omnidcc_render_view_start(ctx: Context, node_path: str, pane_name: str = "OmniDCC_Render_View", frame: float | None = None, preview: bool = False) -> dict:
        """Start a single frame in native Houdini Render View; leaves ROP parameters unchanged. Requires GUI. Poll omnidcc_render_view_status, then save only after rendering stops."""
        return await render_view_command(upstream_server._get_bridge(ctx), "start", node_path=node_path, pane_name=pane_name, frame=frame, preview=preview)

    @mcp.tool()
    async def omnidcc_render_view_status(ctx: Context, pane_name: str = "OmniDCC_Render_View") -> dict:
        """Read native Render View progress, requested ROP/frame/token, image resolution and planes."""
        return await render_view_command(upstream_server._get_bridge(ctx), "status", pane_name=pane_name)

    @mcp.tool()
    async def omnidcc_render_view_save(ctx: Context, output_path: str, pane_name: str = "OmniDCC_Render_View", token: str | None = None, overwrite: bool = False) -> dict:
        """Save a completed Render View frame and measure RGB plus Alpha pixels. Rejects running renders, stale tokens, changed frames and unapproved overwrites. Does not treat nonzero RGB as valid Alpha."""
        return await render_view_command(upstream_server._get_bridge(ctx), "save", output_path=output_path, pane_name=pane_name, token=token, overwrite=overwrite)

    @mcp.tool()
    async def omnidcc_render_view_stop(ctx: Context, pane_name: str = "OmniDCC_Render_View", token: str | None = None) -> dict:
        """Stop only the named Render View; an optional token guards against cancelling a newer render."""
        return await render_view_command(upstream_server._get_bridge(ctx), "stop", pane_name=pane_name, token=token)

    @mcp.tool()
    async def omnidcc_houdini_create_camera(
        ctx: Context,
        name: str = "cam1",
        parent_path: str = "/obj",
        translate: list[float] | None = None,
        rotate: list[float] | None = None,
        focal_length: float = 50.0,
        resolution: list[int] | None = None,
    ) -> dict:
        """Create and configure a Houdini camera node with transform, focal length, and resolution."""
        return await houdini_extra_command(
            upstream_server._get_bridge(ctx),
            "create_camera",
            name=name,
            parent_path=parent_path,
            translate=translate,
            rotate=rotate,
            focal_length=focal_length,
            resolution=resolution,
        )

    @mcp.tool()
    async def omnidcc_houdini_flipbook(
        ctx: Context,
        output_path: str,
        start_frame: int | None = None,
        end_frame: int | None = None,
        resolution: list[int] | None = None,
    ) -> dict:
        """Capture a native Houdini SceneViewer flipbook sequence to an absolute output path."""
        return await houdini_extra_command(
            upstream_server._get_bridge(ctx),
            "flipbook",
            output_path=output_path,
            start_frame=start_frame,
            end_frame=end_frame,
            resolution=resolution,
        )

    @mcp.tool()
    async def omnidcc_houdini_configure_karma(
        ctx: Context,
        lop_path: str = "/stage",
        camera_path: str = "",
        resolution: list[int] | None = None,
        samples: int | None = None,
        engine: str = "xpu",
        output_picture: str = "",
    ) -> dict:
        """Create or update a Solaris Karma LOP render node with camera, engine, samples, and output picture."""
        return await houdini_extra_command(
            upstream_server._get_bridge(ctx),
            "configure_karma",
            lop_path=lop_path,
            camera_path=camera_path,
            resolution=resolution,
            samples=samples,
            engine=engine,
            output_picture=output_picture,
        )

    @mcp.tool(annotations={"readOnlyHint": True})
    async def omnidcc_houdini_collect_dependencies(
        ctx: Context,
        include_missing_only: bool = False,
    ) -> dict:
        """Audit all external file references in the current Houdini .hip scene and report missing files."""
        return await houdini_extra_command(
            upstream_server._get_bridge(ctx),
            "collect_dependencies",
            include_missing_only=include_missing_only,
        )

    @mcp.tool()
    async def omnidcc_houdini_build_materialx_pbr(
        ctx: Context,
        name: str,
        parent_path: str = "/stage/materiallibrary",
        base_color: list[float] | None = None,
        roughness: float = 0.5,
        metallic: float = 0.0,
        textures: dict[str, str] | None = None,
    ) -> dict:
        """Build a standard MaterialX PBR shader subnet in a Solaris Material Library."""
        return await houdini_extra_command(
            upstream_server._get_bridge(ctx),
            "build_materialx_pbr",
            name=name,
            parent_path=parent_path,
            base_color=base_color,
            roughness=roughness,
            metallic=metallic,
            textures=textures,
        )

    @mcp.tool()
    async def omnidcc_status() -> dict:
        """Get workstation version and data location; does not inspect a live scene."""
        return {
            "version": __version__,
            "upstream_version": version("fxhoudinimcp"),
            "data_root": str(data_root()),
            "houdini_status_tool": "get_houdini_connection_status",
            "nuke": {
                "mcp_name": "omnidcc-nuke",
                "target_version": "11.0",
                "connection_status_tool": "get_nuke_connection_status",
            },
            "maya": {
                "mcp_name": "omnidcc-maya",
                "connection_status_tool": "get_maya_scene_info",
                "session_tool": "list_maya_sessions",
            },
            "production_rules_version": production_rules()["version"],
            "knowledge_mode": "text_only",
            "tool_profile": resolve_tool_profile(),
            "template_library_tool": "omnidcc_search_published_templates",
            "module_taxonomy_version": TAXONOMY_VERSION,
            "module_baseline_sync_tool": "omnidcc_sync_module_baselines",
            "maintenance_tools_require_profile": "full",
            "task_gate_version": 2,
            "task_gate_entry": "omnidcc_begin_task",
        }


    @mcp.tool()
    async def omnidcc_check_production_path(value: str, purpose: str = "read") -> dict:
        """Validate a proposed raw file path; not a live scene or dependency audit."""
        return check_path(value, purpose)


    async def live_target(context):
        bridge = upstream_server._get_bridge(context)
        info = await bridge.execute("scene.get_scene_info", {})
        if not isinstance(info, dict) or not info.get("hip_file"):
            raise RuntimeError("Houdini scene info missing hip_file")
        settings = {"fps": info["fps"]} if "fps" in info else {}
        return f"127.0.0.1:{bridge.port}", info["hip_file"], settings

    install_task_gates(mcp, "houdini", data_root, live_target)
    apply_tool_profile(mcp, software="houdini")
    return mcp
