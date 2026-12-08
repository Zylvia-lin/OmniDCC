"""Preview/install OmniDCC Maya .mod and independent stdio MCP, preserving other DCCs."""

import argparse
import json
import os
import sys
import tomllib
from datetime import datetime
from pathlib import Path

from omnidcc.config import configured_data_root, data_root
from omnidcc.install_config import install_junction, replace_servers
from omnidcc.maya.client import DEFAULT_PORTS, validate_port

ROOT = Path(__file__).resolve().parents[1]
MAYA_RUNTIMES = [(version, "shared") for version in (2017, 2018, 2019, 2020, 2022, 2023, 2024, 2025, 2026, 2027)]


def maya_config(original, root, data, ports):
    for port in ports:
        validate_port(port)
    config = tomllib.loads(original)
    for name in ("omnidcc-houdini", "omnidcc-nuke"):
        server = config.get("mcp_servers", {}).get(name, {})
        configured = server.get("env", {}).get("OMNIDCC_DATA_ROOT")
        if configured and Path(configured).resolve() != data.resolve():
            raise ValueError("Maya must share OMNIDCC_DATA_ROOT with " + name)
        args = server.get("args", [])
        for index, arg in enumerate(args):
            existing = args[index + 1] if arg == "--port" and index + 1 < len(args) else (
                arg.split("=", 1)[1] if isinstance(arg, str) and arg.startswith("--port=") else None)
            if existing is not None and str(existing).isdigit() and int(existing) in ports:
                raise ValueError("Maya discovery port conflicts with " + name)
        existing = server.get("env", {}).get("HOUDINI_PORT")
        if existing is not None and str(existing).isdigit() and int(existing) in ports:
            raise ValueError("Maya discovery port conflicts with Houdini")
    block = f'''[mcp_servers.omnidcc-maya]
command = {json.dumps(str(root / ".venv/Scripts/python.exe"))}
args = {json.dumps(["-m", "omnidcc.maya.server", "--ports", *map(str, ports)])}
startup_timeout_sec = 30
tool_timeout_sec = 3600

[mcp_servers.omnidcc-maya.env]
OMNIDCC_DATA_ROOT = {json.dumps(str(data), ensure_ascii=False)}
PYTHONUTF8 = "1"
'''
    return replace_servers(original, {"fx-maya", "omnidcc-maya"}, block)


def module_content(root, data, port=None):
    if port is not None:
        validate_port(port)
    module = (root / "integrations/maya").resolve()
    if any("\n" in str(value) or "\r" in str(value) for value in (module, data)):
        raise ValueError("Module paths cannot contain newlines")
    return "\n".join(
        f"+ MAYAVERSION:{version} PLATFORM:win64 omnidcc_maya any {(module / runtime).as_posix()}\n"
        "scripts: scripts\nPYTHONPATH +:= .\nPYTHONPATH +:= scripts\nMAYA_PLUG_IN_PATH +:= plug-ins\n"
        f"OMNIDCC_DATA_ROOT = {data.as_posix()}\n"
        + (f"OMNIDCC_MAYA_PORT = {port}\n" if port is not None else "")
        for version, runtime in MAYA_RUNTIMES
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modules-dir", type=Path, required=True,
                        help="Maya user modules directory (global or version-specific)")
    parser.add_argument("--data-root", type=Path)
    parser.add_argument("--ports", type=int, nargs="+", default=list(DEFAULT_PORTS))
    parser.add_argument("--bridge-port", type=int, help="Optional fixed port; omit for multi-session free bind")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument(
        "--force-reinstall",
        action="store_true",
        help="Force overwrite existing Maya MCP module (.mod); by default existing installations are reused",
    )
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Maya installer only supports Windows")
    if Path(sys.executable).resolve() != (ROOT / ".venv/Scripts/python.exe").resolve():
        parser.error("Run this installer with the repository .venv/Scripts/python.exe")
    config = Path.home() / ".codex/config.toml"
    original = config.read_text(encoding="utf-8") if config.exists() else ""
    shared = tomllib.loads(original).get("mcp_servers", {}).get("omnidcc-houdini", {}).get("env", {}).get("OMNIDCC_DATA_ROOT")
    configured = str(args.data_root) if args.data_root else shared
    if (configured and not Path(configured).is_absolute()) or not args.modules_dir.is_absolute():
        parser.error("data root and modules directory must be absolute")
    data = configured_data_root(configured) if configured else data_root()
    if args.bridge_port is not None and args.bridge_port not in args.ports:
        parser.error("Fixed bridge port must be included in discovery ports")
    old_module = args.modules_dir / "fx_maya.mod"
    module = args.modules_dir / "omnidcc_maya.mod"
    existing_module = next((p for p in (module, old_module) if p.exists()), None)
    skip_existing = []
    writes = {config: maya_config(original, ROOT, data, args.ports)}
    if existing_module is not None and not args.force_reinstall:
        skip_existing.append(existing_module)
        has_old_module = False
    else:
        if module.exists():
            headers = [line.split() for line in module.read_text(encoding="utf-8").splitlines() if line.startswith("+")]
            if not headers or any("omnidcc_maya" not in header for header in headers):
                parser.error("Existing omnidcc_maya.mod is not managed by this installer")
        writes[module] = module_content(ROOT, data, args.bridge_port)
        has_old_module = old_module.exists()
    pending_writes = {
        path: content
        for path, content in writes.items()
        if not (path.exists() and path.read_text(encoding="utf-8") == content)
    }
    skipped_writes = [path for path in writes if path not in pending_writes]
    skill = Path.home() / ".agents/skills/maya-workflow"
    skill_target = ROOT / "skills/maya-workflow"
    if os.path.lexists(skill) and skill.resolve() != skill_target.resolve():
        parser.error("Maya workflow skill path is occupied by another installation")
    need_skill = not os.path.lexists(skill)
    print(json.dumps({"apply": args.apply, "write": [str(p) for p in pending_writes],
                      "skip_unchanged": [str(p) for p in skipped_writes],
                      "skip_existing": [str(p) for p in skip_existing],
                      "skill": str(skill),
                      "data_root": str(data), "ports": args.ports,
                      "next": "Start any Maya version normally; the shared module userSetup loads the FX bridge and menu"}, ensure_ascii=False, indent=2))
    if not args.apply:
        return
    if skip_existing:
        print(f"检测到 Maya MCP 模块已安装（{skip_existing[0]}），直接复用，跳过覆盖。如需覆盖重装请传入 --force-reinstall。")
    if not pending_writes and not need_skill and not has_old_module:
        print("Maya module and config are already up to date; skipped.")
        return
    backup = Path.home() / ".omnidcc-install-backups" / datetime.now().strftime("maya-%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True)
    touched = [*pending_writes, *([old_module] if has_old_module else [])]
    snapshots = {path: path.read_bytes() if path.exists() else None for path in touched}
    for index, (path, content) in enumerate(snapshots.items()):
        if content is not None:
            (backup / (str(index) + "-" + path.name)).write_bytes(content)
    (backup / "manifest.json").write_text(json.dumps([str(p) for p in touched]), encoding="utf-8")
    created_skill = False
    try:
        if need_skill:
            install_junction(skill, skill_target)
            created_skill = True
        for path, content in pending_writes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + ".omnidcc-maya.tmp")
            try:
                with temporary.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(content)
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
        old_module.unlink(missing_ok=True)
    except BaseException:
        for path, content in snapshots.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(content)
        if created_skill and skill.is_junction() and skill.resolve() == skill_target.resolve():
            os.rmdir(skill)  # Remove only this installer-created junction, never its target.
        raise
    print("Installed; backup: " + str(backup))


if __name__ == "__main__":
    main()
