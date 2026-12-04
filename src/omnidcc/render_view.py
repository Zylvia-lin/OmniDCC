"""Native Render View MCP helpers using the upstream main-thread bridge."""

import json
from pathlib import Path


def _resolve_script() -> Path:
    repo_script = Path(__file__).resolve().parents[2] / "integrations/houdini/omnidcc_render_view.py"
    if repo_script.is_file():
        return repo_script
    packaged = Path(__file__).resolve().parent / "_houdini_scripts/omnidcc_render_view.py"
    if packaged.is_file():
        return packaged
    raise FileNotFoundError(f"Houdini render_view script not found: {repo_script}")


async def render_view_command(bridge, operation: str, **arguments) -> dict:
    if operation not in {"start", "status", "save", "stop"}:
        raise ValueError("Unknown Render View operation")
    # Serialize arguments as strict JSON (rejecting NaN/Inf) instead of Python repr().
    encoded_args = json.dumps(arguments, allow_nan=False)
    module = _resolve_script()
    code = (
        "import json, runpy\n"
        f"_omnidcc_render_view_api = runpy.run_path({str(module)!r})\n"
        f"_omnidcc_render_view_args = json.loads({encoded_args!r})\n"
        f"_omnidcc_render_view_result = _omnidcc_render_view_api[{operation!r}](**_omnidcc_render_view_args)\n"
    )
    payload = await bridge.execute(
        "code.execute_python",
        {"code": code, "return_expression": "_omnidcc_render_view_result"},
    )
    if not isinstance(payload, dict) or not payload.get("success"):
        raise RuntimeError(f"Render View operation failed: {payload}")
    return payload["return_value"]
