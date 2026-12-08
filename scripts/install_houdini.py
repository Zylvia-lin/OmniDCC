"""Install the Houdini bridge package for the current checkout; preview unless --apply."""

import argparse
import json
import os
import shutil
import sys
import tomllib
from datetime import datetime
from pathlib import Path

from omnidcc.config import DEFAULT_HOUDINI_PORT, configured_data_root, data_root
from omnidcc.houdini_runtime import prepare_runtime, runtime_path, upstream_plugin
from omnidcc.install_config import mcp_servers_json, replace_servers

ROOT = Path(__file__).resolve().parents[1]


def houdini_config(original: str, root: Path, port: int) -> str:
    """Register the host independently of an already installed DCC bridge."""
    servers = tomllib.loads(original).get("mcp_servers", {})
    roots = {
        configured_data_root(server["env"]["OMNIDCC_DATA_ROOT"])
        for name, server in servers.items()
        if name in {"omnidcc-houdini", "omnidcc-nuke", "omnidcc-maya"}
        and server.get("env", {}).get("OMNIDCC_DATA_ROOT")
    }
    if len(roots) > 1:
        raise ValueError("Existing OmniDCC servers use different data roots")
    data = next(iter(roots), data_root())
    server = mcp_servers_json(root, data, houdini_port=port)["mcpServers"]["omnidcc-houdini"]
    block = '[mcp_servers.omnidcc-houdini]\n'
    block += 'command = ' + json.dumps(server["command"]) + '\n'
    block += 'args = ' + json.dumps(server["args"]) + '\n'
    block += 'startup_timeout_sec = 30\ntool_timeout_sec = 3600\n'
    block += '\n[mcp_servers.omnidcc-houdini.env]\n'
    block += ''.join(key + ' = ' + json.dumps(value) + '\n' for key, value in server["env"].items())
    return replace_servers(original, {"omnidcc-houdini"}, block)


def houdini_package(port: int, existing: Path | None = None) -> str:
    """Use the dependency bundled in this checkout, preserving loopback binding."""
    from fxhoudinimcp.houdini_package import package_json

    package = json.loads(existing.read_text(encoding="utf-8")) if existing else {}
    if not isinstance(package, dict) or not isinstance(package.get("env", []), list):
        raise ValueError("Houdini 包格式无效，停止安装。")
    env = {}
    for item in package.get("env", []):
        if not isinstance(item, dict) or not all(
            isinstance(key, str) and isinstance(value, str) for key, value in item.items()
        ):
            raise ValueError("Houdini 包含无法安全迁移的 env 格式，停止安装。")
        env.update(item)
    env.update(
        FXHOUDINIMCP_PORT=str(port),
        FXHOUDINIMCP_BIND="127.0.0.1",
        FXHOUDINIMCP_AUTOSTART="1",
        FXHOUDINIMCP_AUTO_LAYOUT="0",
    )
    generated = json.loads(package_json(existing=env))
    for item in generated["env"]:
        env.update(item)
    env["FXHOUDINIMCP"] = str(runtime_path(ROOT, Path(env["FXHOUDINIMCP"]))).replace("\\", "/")
    package.update(generated)
    package["env"] = [{key: value} for key, value in env.items()]
    return json.dumps(package, ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--houdini-pref", type=Path, required=True)
    parser.add_argument("--port", type=int, default=DEFAULT_HOUDINI_PORT)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument(
        "--force-reinstall",
        action="store_true",
        help="强制覆盖已安装的 Houdini MCP 插件配置（默认检测到已安装时直接复用，不覆盖）",
    )
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("此安装器当前只支持 Windows。")
    if not 1 <= args.port <= 65535:
        parser.error("端口必须为 1..65535。")
    pref = args.houdini_pref.resolve(strict=True)
    if not pref.is_dir():
        parser.error("Houdini 偏好路径必须是目录。")
    python = ROOT / ".venv/Scripts/python.exe"
    if Path(sys.executable).resolve() != python.resolve():
        parser.error("请使用当前工程 .venv/Scripts/python.exe 执行安装器。")
    old_packages = [
        pref / "packages/fxhoudinimcp.json",
        pref / "packages/fx-agent.json",
    ]
    package = pref / "packages/omnidcc.json"
    existing_package = next((p for p in (package, *old_packages) if p.exists()), None)
    reuse_plugin = existing_package is not None and not args.force_reinstall
    config = Path.home() / ".codex/config.toml"
    original = config.read_text(encoding="utf-8") if config.exists() else ""
    writes = {config: houdini_config(original, ROOT, args.port)}
    if not reuse_plugin:
        writes[package] = houdini_package(args.port, existing_package)
    pending_writes = {
        path: content for path, content in writes.items()
        if not (path.exists() and path.read_text(encoding="utf-8") == content)
    }
    skipped_writes = [path for path in writes if path not in pending_writes]
    retire_packages = [] if reuse_plugin else [p for p in old_packages if p.exists()]
    print(
        json.dumps(
            {
                "root": str(ROOT),
                "port": args.port,
                "write": [str(p) for p in pending_writes],
                "skip_unchanged": [str(p) for p in skipped_writes],
                "skip_existing": [str(existing_package)] if reuse_plugin else [],
                "retire": [str(p) for p in retire_packages],
                "apply": args.apply,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if not args.apply:
        return
    # Publish a complete immutable plugin before updating profile references.
    # Reinstalling never edits the dependency or an already-running runtime.
    if not reuse_plugin:
        prepare_runtime(ROOT, upstream_plugin())
    if not pending_writes and not retire_packages:
        print("检测到 Houdini 插件已安装且无更新，跳过覆盖。")
        return
    backup = Path.home() / ".omnidcc-install-backups" / datetime.now().strftime("houdini-%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True)
    touched = [*pending_writes, *retire_packages]
    snapshots = {}
    for index, path in enumerate(touched):
        saved = backup / f"{index}-{path.name}"
        snapshots[path] = saved if path.exists() else None
        if path.exists():
            shutil.copy2(path, saved)
    (backup / "manifest.json").write_text(
        json.dumps({str(p): str(s) if s else None for p, s in snapshots.items()}, indent=2),
        encoding="utf-8",
    )
    try:
        for path, content in pending_writes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        for old_package in retire_packages:
            old_package.unlink(missing_ok=True)
    except BaseException as error:
        recovery_errors = []
        for path, saved in snapshots.items():
            try:
                if saved:
                    shutil.copy2(saved, path)
                else:
                    path.unlink(missing_ok=True)
            except OSError as recovery_error:
                recovery_errors.append(f"{path}: {recovery_error}")
        error.add_note(f"原配置备份：{backup}")
        if recovery_errors:
            error.add_note("部分回退失败，请根据备份恢复：\n" + "\n".join(recovery_errors))
        raise
    print(f"Houdini 插件安装完成，原配置备份：{backup}")
    print("请重启 Houdini，再运行 scripts/check_houdini.py 验证。")


if __name__ == "__main__":
    main()
