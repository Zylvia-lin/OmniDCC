"""Curated upstream action tools; OmniDCC owns memory and cross-DCC feedback."""

import argparse
import asyncio
import logging
import os
import re
import subprocess
import sys
import threading
import time
from contextlib import suppress
from pathlib import Path
from types import SimpleNamespace

from mcp.server.fastmcp import FastMCP

from omnidcc.config import data_root, session_root
from omnidcc.nuke_graph_tools import register as register_graph_tools
from omnidcc.nuke_pipeline_tools import register as register_pipeline_tools
from omnidcc.nuke_sessions import get_session_token, list_sessions
from omnidcc.nuke_viewer_tools import register as register_viewer_tools
from omnidcc.task_tools import install_task_gates
from omnidcc.tool_profiles import apply_tool_profile
from omnidcc.workflow import HOST_STARTUP_INSTRUCTIONS


class SerializedConnection:
    """The upstream wire protocol lacks request IDs: never overlap commands."""

    def __init__(self, port: int = 8187):
        from nukemcp.connection import NukeConnection

        if not 1 <= port <= 65535:
            raise ValueError("Invalid Nuke port")
        self.port = port
        self._connection = NukeConnection("127.0.0.1", port)
        self._lock = threading.RLock()
        self.failed = False
        self.handshake = None

    def _authenticate(self, connection, port: int, handshake: dict | None) -> None:
        if not isinstance(handshake, dict):
            return
        token = get_session_token(
            session_root(),
            port=port,
            pid=handshake.get("pid") if isinstance(handshake.get("pid"), int) else None,
            session_id=handshake.get("session_id")
            if isinstance(handshake.get("session_id"), str)
            else None,
        )
        if not token:
            if handshake.get("auth_required"):
                raise RuntimeError("Missing local Nuke session authentication token")
            return
        connection.send_command("omnidcc_auth", {"token": token})

    def connect(self) -> dict:
        with self._lock:
            handshake = self._connection.connect(retries=1)
            try:
                self._authenticate(self._connection, self.port, handshake)
            except Exception:
                self.disconnect()
                raise
            self.handshake = handshake
            return self.handshake

    def disconnect(self) -> None:
        with self._lock:
            sock = getattr(self._connection, "sock", None) or getattr(
                self._connection, "_sock", None
            )
            if sock is not None:
                with suppress(OSError):
                    sock.shutdown(2)
                with suppress(OSError):
                    sock.close()
            self._connection.disconnect()
            self.handshake = None

    def select(self, port: int, pid: int, session_id: str, expected_script: str) -> dict:
        from nukemcp.connection import NukeConnection
        from nukemcp.version import parse_version

        if not 1 <= port <= 65535:
            raise ValueError("Invalid Nuke port")
        with self._lock:
            same_session = (
                bool(self.handshake)
                and self.port == port
                and not self.failed
                and self.handshake.get("pid") == pid
                and self.handshake.get("session_id") == session_id
                and getattr(self._connection, "is_connected", True)
            )
            if same_session:
                candidate = self._connection
                handshake = self.handshake
            else:
                candidate = NukeConnection("127.0.0.1", port)
                handshake = None
            try:
                handshake = handshake or candidate.connect(retries=1)
                if handshake.get("pid") != pid or handshake.get("session_id") != session_id:
                    raise ValueError("Nuke session identity changed; refresh list_nuke_sessions")
                if not parse_version(handshake).at_least(11, 0):
                    raise ValueError("OmniDCC Nuke adapter requires Nuke 11.0 or newer")
                if candidate is not self._connection:
                    self._authenticate(candidate, port, handshake)
                info = (
                    self.send_command("get_script_info")
                    if candidate is self._connection
                    else candidate.send_command("get_script_info")
                )
                if info["name"] != expected_script:
                    raise ValueError("Nuke script changed; refresh list_nuke_sessions")
            except Exception:
                if candidate is not self._connection:
                    candidate.disconnect()
                raise
            old = self._connection
            self._connection, self.port, self.handshake = candidate, port, handshake
            self.failed = False
            if old is not candidate:
                old.disconnect()
            return {"connected": True, "port": port, "handshake": handshake, "script": info}

    def send_command(self, command: str, params: dict | None = None, timeout: float = 10.0):
        from nukemcp.connection import NukeConnectionError

        with self._lock:
            if self.failed:
                raise RuntimeError(
                    "Nuke connection requires restart; check whether the previous operation completed before retrying"
                )
            try:
                return self._connection.send_command(command, params, timeout=timeout)
            except NukeConnectionError:
                self.failed = True
                self.disconnect()
                raise


def build_server(connection: SerializedConnection, handshake: dict | None = None) -> FastMCP:
    """Register tested compositing modules without upstream memory or plugin loading."""
    from nukemcp.connection import NukeConnectionError
    from nukemcp.tools import batch, comp, graph, render, script
    from nukemcp.version import parse_version

    version = parse_version(handshake or {"nuke_version": "11.0v1"})
    if not version.at_least(11, 0):
        raise ValueError(
            "OmniDCC Nuke adapter requires Nuke 11.0 or newer"
        )
    mcp = FastMCP(
        "OmniDCCNuke",
        instructions=HOST_STARTUP_INSTRUCTIONS + "通过 omnidcc 读取工作流和共享经验，指定 software=nuke。素材问题可登记渲染问题单。",
    )
    state = SimpleNamespace(mcp=mcp, connection=connection, version=version, event_log=None)
    for module in (graph, script, comp, render, batch):
        module.register(state)
    mcp.remove_tool("execute_python")
    mcp.remove_tool("auto_layout")
    register_viewer_tools(mcp, connection)
    mcp.remove_tool("create_node")
    register_graph_tools(mcp, connection)
    register_pipeline_tools(mcp, connection)

    @mcp.tool()
    def reload_nuke_tools() -> dict:
        """Reload only this installation's fixed Viewer/graph adapter modules in the selected Nuke.

        No arbitrary paths or code. Preserves the running bridge, session identity and scene.
        """
        return connection.send_command("reload_nuke_tools")

    @mcp.tool()
    def get_nuke_connection_status() -> dict:
        """Verify the selected Nuke bridge and read its actual current script."""
        if connection.handshake is None:
            sessions = list_nuke_sessions()["sessions"]
            if connection.failed:
                return {"connected": False, "sessions": sessions, "reselect_required": True}
            if len(sessions) != 1:
                return {"connected": False, "sessions": sessions}
            try:
                info = _select_advertised_session(connection, sessions[0])["script"]
            except (NukeConnectionError, OSError, RuntimeError, ValueError) as error:
                return {"connected": False, "sessions": sessions, "connection_error": str(error)}
        else:
            try:
                info = connection.send_command("get_script_info")
            except NukeConnectionError as error:
                return {
                    "connected": False,
                    "sessions": list_nuke_sessions()["sessions"],
                    "connection_error": str(error),
                    "reselect_required": True,
                }
        return {
            "connected": True,
            "host": "127.0.0.1",
            "port": connection.port,
            "handshake": connection.handshake,
            "script": info,
            "sessions": list_nuke_sessions()["sessions"],
        }

    @mcp.tool(annotations={"readOnlyHint": True})
    def list_nuke_sessions() -> dict:
        """List local window snapshots; connect_nuke verifies PID, ID and script live."""
        current = connection.handshake or {}
        return {"sessions": list_sessions(session_root(), connection.port, current.get("session_id"))}

    @mcp.tool()
    def connect_nuke(port: int, pid: int, session_id: str, expected_script: str) -> dict:
        """Explicitly select a listed window. Copy all identity fields from its snapshot.

        Failure preserves the previous target. Does not open or save a script.
        """
        return connection.select(port, pid, session_id, expected_script)

    @mcp.tool()
    def start_nuke(
        version: str = "",
        variant: str = "nukex",
        script_path: str = "",
        wait_seconds: float = 30.0,
    ) -> dict:
        """Launch a visible Nuke GUI window (never headless) and wait for its bridge session.

        Args:
            version: Optional version filter (e.g. '15.2'). Defaults to newest installed Nuke.
            variant: 'nukex' (default, passes --nukex) or 'nuke'.
            script_path: Optional .nk script path to open on launch.
            wait_seconds: Max seconds to wait for the OmniDCC Nuke bridge to advertise.
        """
        exe = _find_nuke_executable(version)
        if not exe:
            raise FileNotFoundError(
                f"No Nuke executable found matching version={version!r}. "
                "Install Nuke 11.0+ or set NUKE_EXE."
            )
        variant_norm = (variant or "nukex").strip().lower()
        if variant_norm not in ("nukex", "nuke"):
            raise ValueError("variant must be 'nukex' or 'nuke'")
        cmd = [str(exe)]
        if variant_norm == "nukex":
            cmd.append("--nukex")
        if script_path:
            cmd.append(script_path)

        before = {
            (s.get("pid"), s.get("session_id"))
            for s in list_sessions(session_root(), connection.port, None)
        }
        popen_kwargs: dict = {"close_fds": True}
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 1  # SW_SHOWNORMAL
            popen_kwargs["startupinfo"] = startupinfo
            popen_kwargs["creationflags"] = (
                subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(cmd, **popen_kwargs)
        deadline = time.monotonic() + max(1.0, float(wait_seconds))
        matched = None
        while time.monotonic() < deadline:
            sessions = list_sessions(session_root(), connection.port, None)
            for sess in sessions:
                key = (sess.get("pid"), sess.get("session_id"))
                if sess.get("pid") == proc.pid or key not in before:
                    matched = sess
                    break
            if matched:
                break
            if proc.poll() is not None:
                raise RuntimeError(
                    f"Nuke exited prematurely with code {proc.returncode} (cmd={cmd})"
                )
            time.sleep(0.5)

        if not matched:
            return {
                "launched": True,
                "connected": False,
                "pid": proc.pid,
                "executable": str(exe),
                "command": cmd,
                "warning": f"Nuke launched (pid={proc.pid}) but bridge did not appear within {wait_seconds}s; call list_nuke_sessions to connect once ready.",
            }
        selected = _select_advertised_session(connection, matched)
        return {
            "launched": True,
            "executable": str(exe),
            "command": cmd,
            **selected,
        }

    async def live_target(_context):
        if connection.handshake is None:
            raise RuntimeError("No Nuke session selected; call list_nuke_sessions and connect_nuke first")
        info = connection.send_command("get_script_info")
        if info.get("status") == "ok" and isinstance(info.get("result"), dict):
            info = info["result"]
        settings = {
            key: info[key] for key in ("fps", "frame_range", "format", "colorspace") if key in info
        }
        session = connection.handshake or {}
        settings.update({key: session[key] for key in ("pid", "session_id") if key in session})
        return f"127.0.0.1:{connection.port}", info["name"], settings

    install_task_gates(mcp, "nuke", data_root, live_target)
    # Keep target selection, task validation and node dispatch in one critical section.
    manager = mcp._tool_manager
    original_call = manager.call_tool
    call_lock = asyncio.Lock()

    async def serialized_call(*args, **kwargs):
        async with call_lock:
            return await original_call(*args, **kwargs)

    manager.call_tool = serialized_call
    apply_tool_profile(mcp, software="nuke")
    return mcp


def _select_advertised_session(connection: SerializedConnection, target: dict) -> dict:
    return connection.select(target["port"], target["pid"], target["session_id"], target["script"])


def _find_nuke_executable(version: str = "") -> Path | None:
    env_exe = os.environ.get("NUKE_EXE", "").strip()
    if env_exe and Path(env_exe).is_file():
        return Path(env_exe)

    candidates: list[tuple[tuple[int, ...], Path]] = []
    roots = [Path(r"C:\Program Files")] if sys.platform == "win32" else [Path("/usr/local"), Path("/opt")]
    for root in roots:
        if not root.is_dir():
            continue
        for entry in root.iterdir():
            if not entry.is_dir() or not entry.name.lower().startswith("nuke"):
                continue
            if version and version not in entry.name:
                continue
            ver_nums = tuple(int(n) for n in re.findall(r"\d+", entry.name))
            exe_pattern = "Nuke*.exe" if sys.platform == "win32" else "Nuke*"
            for exe in entry.glob(exe_pattern):
                if exe.is_file() and re.fullmatch(r"Nuke\d+\.\d+(\.exe)?", exe.name, re.IGNORECASE):
                    candidates.append((ver_nums, exe))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def main() -> None:
    from omnidcc.shared_knowledge import prepare_local_data

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8187)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    prepare_local_data()
    connection = SerializedConnection(args.port)
    try:
        server = build_server(connection)
        server.run(transport="stdio")
    finally:
        connection.disconnect()


if __name__ == "__main__":
    main()
