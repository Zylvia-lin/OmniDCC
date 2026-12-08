"""Prepare the pinned Nuke bridge, then optionally register it in Windows Codex."""

import argparse
import ast
import hashlib
import importlib.util
import io
import json
import shutil
import socket
import sys
import tokenize
import tomllib
import urllib.request
from datetime import datetime
from pathlib import Path

from omnidcc.config import configured_data_root
from omnidcc.config import data_root as default_data_root
from omnidcc.install_config import DEFAULT_NUKE_PORT, RESERVED_DCC_PORTS, replace_servers

ROOT = Path(__file__).resolve().parents[1]
REVISION = "6cbed80a2f35b997263fc51c988c5bb1405657fd"
DOWNLOADS = {
    "omnidcc_nuke_addon.py": (
        "nuke_addon/nuke_mcp_addon.py",
        "ad84dd6183ae39bef86b5183d639809bef0c2b4af59a0ab33963eb20e85b5135",
    ),
    "LICENSE.nuke-mcp": (
        "LICENSE",
        "6cf746c3c041c73a92088e454f55cccef08060f56ec67cc9cdc5e019394530a1",
    ),
}
BEGIN, END = "# BEGIN OMNIDCC NUKE", "# END OMNIDCC NUKE"
LEGACY_MARKERS = (("# BEGIN FX AGENT NUKE", "# END FX AGENT NUKE"),)


def port_available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def nuke_config(
    original: str, root: Path, port: int, enabled: bool = True, data_root: Path | None = None
) -> str:
    data = data_root or default_data_root()
    block = f'''[mcp_servers.omnidcc-nuke]
command = {json.dumps(str(root / ".venv/Scripts/python.exe"))}
args = ["-m", "omnidcc.nuke_server", "--port", "{port}"]
startup_timeout_sec = 30
tool_timeout_sec = 3600
enabled = {str(enabled).lower()}

[mcp_servers.omnidcc-nuke.env]
OMNIDCC_DATA_ROOT = {json.dumps(str(data))}
PYTHONUTF8 = "1"
'''
    return replace_servers(original, {"fx-nuke", "omnidcc-nuke"}, block)


def _strip_marker_block(text: str, begin: str, end: str) -> str:
    markers = [
        (token.string, token.start[0], token.end[0])
        for token in tokenize.generate_tokens(io.StringIO(text).readline)
        if token.type == tokenize.COMMENT and token.start[1] == 0 and token.string in (begin, end)
    ]
    if markers and [marker[0] for marker in markers] != [begin, end]:
        raise ValueError("Existing Nuke startup marker is invalid")
    if not markers:
        return text
    lines = text.splitlines(keepends=True)
    return "".join(lines[: markers[0][1] - 1] + lines[markers[1][2] :])


def menu_content(
    original: str,
    root: Path,
    port: int,
    data_root: Path | None = None,
    local_root: Path | None = None,
) -> str:
    for begin, end in (*LEGACY_MARKERS, (BEGIN, END)):
        original = _strip_marker_block(original, begin, end)
    env_lines = [
        f"    _omnidcc_os.environ.setdefault('OMNIDCC_DATA_ROOT', {str(data_root or default_data_root())!r})",
    ]
    if local_root is not None:
        env_lines.append(
            f"    _omnidcc_os.environ.setdefault('OMNIDCC_LOCAL_ROOT', {str(local_root)!r})"
        )
    env_block = "\n".join(env_lines)
    block = f"""{BEGIN}
import nuke as _omnidcc_host
if (_omnidcc_host.NUKE_VERSION_MAJOR, _omnidcc_host.NUKE_VERSION_MINOR) >= (11, 0):
    import os as _omnidcc_os
    import sys as _omnidcc_sys
{env_block}
    _omnidcc_path = {str(root / "integrations/nuke")!r}
    if _omnidcc_path not in _omnidcc_sys.path:
        _omnidcc_sys.path.insert(0, _omnidcc_path)
    import omnidcc_nuke as _omnidcc_nuke
    _omnidcc_nuke.start(port={port})
{END}
"""
    result = original.rstrip() + "\n\n" + block
    compile(result, "menu.py", "exec")
    return result


def python27_vendor(content: bytes) -> bytes:
    """Lower the verified upstream add-on to the syntax of Nuke 11 and 12."""
    class LegacySyntax(ast.NodeTransformer):
        def visit_arg(self, node):
            node.annotation = None
            return node

        def visit_FunctionDef(self, node):
            node.returns = None
            return self.generic_visit(node)

        def visit_AnnAssign(self, node):
            return ast.Assign(targets=[node.target], value=node.value)

        def visit_JoinedStr(self, node):
            template, arguments = [], []
            for part in node.values:
                if isinstance(part, ast.Constant):
                    template.append(part.value.replace("{", "{{").replace("}", "}}"))
                else:
                    if part.conversion != -1 or part.format_spec is not None:
                        raise ValueError("Unsupported format in pinned Nuke add-on")
                    template.append("{}")
                    arguments.append(part.value)
            return ast.Call(
                func=ast.Attribute(value=ast.Constant("".join(template)), attr="format", ctx=ast.Load()),
                args=arguments, keywords=[],
            )

    source = content.decode("utf-8")
    source = source.replace("import queue", "import Queue as queue")
    source = source.replace("class NukeMCPServer:", "class NukeMCPServer(object):")
    source = source.replace("super().__init__(parent)", "super(NukeMCPPanel, self).__init__(parent)")
    source = source.replace(
        "self._thread = threading.Thread(target=self._serve, daemon=True)",
        "self._thread = threading.Thread(target=self._serve)\n        self._thread.daemon = True",
    )
    source = source.replace("except OSError:", "except (OSError, socket.error):")
    source = source.replace("except json.JSONDecodeError", "except ValueError")
    tree = LegacySyntax().visit(ast.parse(source))
    return ("# -*- coding: utf-8 -*-\n"
            "# Generated from the verified NukeMCP add-on; see ../LICENSE.nuke-mcp.\n"
            + ast.unparse(ast.fix_missing_locations(tree)) + "\n").encode("utf-8")


def prepare_vendor(destination: Path) -> None:
    """Download only immutable files with checked bytes and include the MIT license."""
    pending = {}
    for name, (source, checksum) in DOWNLOADS.items():
        path = destination / name
        if path.exists():
            content = path.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/kleer001/nuke-mcp/{REVISION}/{source}"
            with urllib.request.urlopen(url, timeout=30) as response:
                content = response.read(1024 * 1024 + 1)
        if hashlib.sha256(content).hexdigest() != checksum:
            raise ValueError(f"Pinned bridge checksum mismatch: {name}")
        pending[path] = content
    legacy = destination / "python27/omnidcc_nuke_addon.py"
    pending[legacy] = python27_vendor(pending[destination / "omnidcc_nuke_addon.py"])
    destination.mkdir(parents=True, exist_ok=True)
    for path, content in pending.items():
        if path.exists() and path.read_bytes() == content:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=DEFAULT_NUKE_PORT)
    parser.add_argument("--data-root", type=Path)
    parser.add_argument(
        "--require-shared-agent",
        action="store_true",
        help="仅更新Nuke时，要求当前工程共享记忆入口已安装",
    )
    parser.add_argument("--prepare", action="store_true", help="仅下载并校验桥接，不修改用户配置")
    parser.add_argument("--apply", action="store_true", help="下载桥接并注册当前工程和Nuke启动脚本")
    parser.add_argument(
        "--register-disabled", action="store_true", help="预注册禁用的MCP入口，不修改Nuke启动配置"
    )
    parser.add_argument(
        "--force-reinstall",
        action="store_true",
        help="强制覆盖已安装的 Nuke MCP 启动插件配置（默认检测到已安装时直接复用，不覆盖）",
    )
    args = parser.parse_args()
    if sum((args.prepare, args.apply, args.register_disabled)) > 1:
        parser.error("--prepare、--apply和--register-disabled只能选择一个。")
    if not 1 <= args.port <= 65535 or args.port in RESERVED_DCC_PORTS:
        parser.error("Nuke端口必须独立，不能使用Houdini的18186、旧8186或原MCP默认8100、54321。")
    if Path(sys.executable).resolve() != (ROOT / ".venv/Scripts/python.exe").resolve():
        parser.error("请使用当前工程的.venv/Scripts/python.exe运行。")
    config, menu = Path.home() / ".codex/config.toml", Path.home() / ".nuke/menu.py"
    original = config.read_text(encoding="utf-8") if config.exists() else ""
    parsed_config = tomllib.loads(original) if original.strip() else {}
    shared = parsed_config.get("mcp_servers", {}).get("omnidcc-houdini", {})
    shared_env = shared.get("env", {})
    if args.require_shared_agent:
        configured = shared_env.get("OMNIDCC_DATA_ROOT", "")
        data_root_mismatch = (
            args.data_root is not None
            and configured
            and Path(configured).is_absolute()
            and configured_data_root(configured) != args.data_root.resolve()
        )
        if (
            not configured
            or not Path(configured).is_absolute()
            or data_root_mismatch
            or shared.get("enabled", True) is not True
            or not Path(shared.get("command", "")).is_absolute()
            or Path(shared.get("command", "")).resolve()
            != (ROOT / ".venv/Scripts/python.exe").resolve()
            or shared.get("args") != ["-m", "omnidcc"]
        ):
            parser.error("请先使用 Both 或 Houdini 安装当前工程的共享 Agent 入口。")
    if args.prepare:
        print(
            json.dumps(
                {
                    "port": args.port,
                    "root": str(ROOT),
                    "apply": False,
                    "prepare": True,
                    "registered_disabled": False,
                    "paths": [],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        if not importlib.util.find_spec("nukemcp"):
            parser.error("请先运行 uv sync --frozen --group nuke")
        prepare_vendor(ROOT / "integrations/nuke/vendor")
        return
    houdini_port = shared_env.get("HOUDINI_PORT", "18186")
    if str(args.port) == str(houdini_port):
        parser.error("Nuke端口与当前Houdini配置冲突。")
    if not port_available(args.port):
        parser.error("端口已占用；请选择其他端口或先停止已有桥接，不会自动切换。")
    configured_data = str(args.data_root) if args.data_root else shared_env.get("OMNIDCC_DATA_ROOT")
    if configured_data and not Path(configured_data).is_absolute():
        parser.error("数据目录必须为绝对路径。")
    data = configured_data_root(configured_data) if configured_data else default_data_root()
    configured_local = shared_env.get("OMNIDCC_LOCAL_ROOT", "")
    local_root = Path(configured_local) if configured_local else None
    writes = {
        config: nuke_config(
            original, ROOT, args.port, enabled=not args.register_disabled, data_root=data
        )
    }
    skip_existing: list[Path] = []
    if not args.register_disabled:
        existing_menu = menu.read_text(encoding="utf-8") if menu.exists() else ""
        has_existing_nuke_plugin = any(
            begin in existing_menu for begin, _ in (*LEGACY_MARKERS, (BEGIN, END))
        )
        if has_existing_nuke_plugin and not args.force_reinstall:
            skip_existing.append(menu)
        else:
            writes[menu] = menu_content(
                existing_menu,
                ROOT,
                args.port,
                data_root=data,
                local_root=local_root,
            )
    pending_writes = {
        path: content
        for path, content in writes.items()
        if not (path.exists() and path.read_text(encoding="utf-8") == content)
    }
    skipped_writes = [path for path in writes if path not in pending_writes]
    print(
        json.dumps(
            {
                "port": args.port,
                "root": str(ROOT),
                "apply": args.apply,
                "prepare": args.prepare,
                "registered_disabled": args.register_disabled,
                "paths": [str(path) for path in pending_writes],
                "skip_unchanged": [str(path) for path in skipped_writes],
                "skip_existing": [str(path) for path in skip_existing],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if not args.apply and not args.register_disabled:
        return
    if not importlib.util.find_spec("nukemcp"):
        parser.error("请先运行 uv sync --frozen --group nuke")
    if skip_existing:
        print(
            f"检测到 Nuke MCP 插件已安装（{menu}），直接复用，跳过覆盖。"
            "如需覆盖重装请传入 --force-reinstall。"
        )
    else:
        prepare_vendor(ROOT / "integrations/nuke/vendor")
    if not pending_writes:
        print("检测到 Nuke 插件与配置已安装且无更新，跳过覆盖。")
        return
    backup = (
        Path.home() / ".omnidcc-install-backups" / datetime.now().strftime("nuke-%Y%m%d-%H%M%S-%f")
    )
    backup.mkdir(parents=True)
    snapshots = {}
    for index, path in enumerate(pending_writes):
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
    except BaseException as error:
        for path, saved in snapshots.items():
            try:
                if saved:
                    shutil.copy2(saved, path)
                else:
                    path.unlink(missing_ok=True)
            except OSError as recovery_error:
                error.add_note(f"回退失败 {path}: {recovery_error}")
        error.add_note(f"备份：{backup}")
        raise
    if args.register_disabled:
        print(f"已预注册禁用的omnidcc-nuke，未修改Nuke启动配置；备份：{backup}")
    else:
        print(f"已注册omnidcc-nuke，备份：{backup}。启动Nuke并新建Codex聊天后验证。")


if __name__ == "__main__":
    main()
