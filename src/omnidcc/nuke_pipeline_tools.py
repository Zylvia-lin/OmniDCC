"""Nuke AOV/channel, animation/expression, backdrop, and color management MCP tools."""


def register(mcp, connection):
    @mcp.tool(annotations={"readOnlyHint": True})
    def list_nuke_channels(node_name: str) -> dict:
        """List all EXR layers and channels available on a Nuke node."""
        return connection.send_command("list_nuke_channels", {"node_name": node_name})

    @mcp.tool()
    def create_nuke_shuffle_aov(
        source_node: str,
        layer: str,
        name: str | None = None,
        position: list[int] | None = None,
    ) -> dict:
        """Create a Shuffle2/Shuffle node extracting the named AOV layer from source_node."""
        params = {"source_node": source_node, "layer": layer, "name": name, "position": position}
        return connection.send_command("create_nuke_shuffle_aov", {k: v for k, v in params.items() if v is not None})

    @mcp.tool(annotations={"readOnlyHint": True})
    def get_nuke_knob_animation(node_name: str, knob_name: str) -> dict:
        """Read animation status, keyframes, and expression from a Nuke node knob."""
        return connection.send_command("get_nuke_knob_animation", {"node_name": node_name, "knob_name": knob_name})

    @mcp.tool()
    def set_nuke_knob_expression(
        node_name: str,
        knob_name: str,
        expression: str,
        channel: int = -1,
    ) -> dict:
        """Set a Nuke knob expression (pass empty string to clear animation/expression)."""
        return connection.send_command(
            "set_nuke_knob_expression",
            {"node_name": node_name, "knob_name": knob_name, "expression": expression, "channel": channel},
        )

    @mcp.tool()
    def create_nuke_backdrop(
        node_names: list[str],
        label: str = "",
        tile_color: int | None = None,
        padding: int = 40,
    ) -> dict:
        """Create a BackdropNode sized to enclose the specified nodes."""
        params = {"node_names": node_names, "label": label, "tile_color": tile_color, "padding": padding}
        return connection.send_command("create_nuke_backdrop", {k: v for k, v in params.items() if v is not None})

    @mcp.tool(annotations={"readOnlyHint": True})
    def get_nuke_color_management() -> dict:
        """Read current Nuke script OCIO / color management settings and default LUTs."""
        return connection.send_command("get_nuke_color_management")
