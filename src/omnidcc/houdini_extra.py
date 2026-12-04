"""Extra Houdini MCP helpers using the upstream main-thread bridge."""

import json
from pathlib import Path

ALLOWED_OPERATIONS = frozenset(
    {
        "create_camera",
        "flipbook",
        "configure_karma",
        "collect_dependencies",
        "build_materialx_pbr",
    }
)


def _resolve_script() -> Path:
    repo_script = Path(__file__).resolve().parents[2] / "integrations/houdini/omnidcc_houdini_extra.py"
    if repo_script.is_file():
        return repo_script
    packaged = Path(__file__).resolve().parent / "_houdini_scripts/omnidcc_houdini_extra.py"
    if packaged.is_file():
        return packaged
    raise FileNotFoundError(f"Houdini extra script not found: {repo_script}")


async def houdini_extra_command(bridge, operation: str, **arguments) -> dict:
    if operation not in ALLOWED_OPERATIONS:
        raise ValueError(f"Unknown Houdini extra operation: {operation}")
    encoded_args = json.dumps(arguments, allow_nan=False)
    module = _resolve_script()
    code = (
        "import json, runpy\n"
        f"_omnidcc_extra_api = runpy.run_path({str(module)!r})\n"
        f"_omnidcc_extra_args = json.loads({encoded_args!r})\n"
        f"_omnidcc_extra_result = _omnidcc_extra_api[{operation!r}](**_omnidcc_extra_args)\n"
    )
    payload = await bridge.execute(
        "code.execute_python",
        {"code": code, "return_expression": "_omnidcc_extra_result"},
    )
    if not isinstance(payload, dict) or not payload.get("success"):
        raise RuntimeError(f"Houdini operation '{operation}' failed: {payload}")
    return payload["return_value"]
