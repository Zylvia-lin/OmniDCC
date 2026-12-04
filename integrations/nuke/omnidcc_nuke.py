"""Load the pinned bridge in Nuke. This module has no external dependencies."""

import binascii
import errno
import hmac
import io
import json
import os
import socket
import sys
import threading
import time
import uuid
from importlib import import_module

from omnidcc_nuke_compat import (
    make_directory,
    reload_module,
    remove_file,
    replace_file,
    suppress,
    text_type,
)

_CLIENT_AUTH = threading.local()
_EVENT_SOCKET_LOCK = threading.Lock()
_MAX_CONCURRENT_CLIENTS = 16


def _new_auth_token():
    return binascii.hexlify(os.urandom(32)).decode("ascii")


def _tokens_match(provided, expected):
    if not isinstance(provided, (str, text_type)) or not isinstance(expected, (str, text_type)):
        return False
    try:
        a = provided.encode("utf-8") if isinstance(provided, text_type) else provided
        b = expected.encode("utf-8") if isinstance(expected, text_type) else expected
    except UnicodeError:
        return False
    return bool(hmac.compare_digest(a, b))


def _authenticate_client(params, server=None):
    expected = getattr(server, "_omnidcc_auth_token", None) if server is not None else None
    if not expected:
        _CLIENT_AUTH.authenticated = True
        return {"status": "ok", "result": {"authenticated": True}}
    token = params.get("token") if isinstance(params, dict) else None
    if _tokens_match(token, expected):
        _CLIENT_AUTH.authenticated = True
        return {"status": "ok", "result": {"authenticated": True}}
    _CLIENT_AUTH.authenticated = False
    return {"status": "error", "error": "Invalid authentication token"}


def _dispatch_with_result(self, callback, *args):
    if not getattr(self, "_running", True):
        raise RuntimeError("Nuke MCP server has stopped")
    if callback is _authenticate_client:
        params = args[0] if args else {}
        return _authenticate_client(params, server=self)

    import omnidcc_nuke_addon

    is_handshake = callback is _session_handshake or callback is getattr(
        omnidcc_nuke_addon, "_handshake_data", None
    )
    expected_token = getattr(self, "_omnidcc_auth_token", None)
    if expected_token and not is_handshake and not getattr(_CLIENT_AUTH, "authenticated", False):
        return {"status": "error", "error": "Authentication required"}

    nuke = omnidcc_nuke_addon._get_nuke()
    if not nuke.GUI:
        return self._omnidcc_original_dispatch(callback, *args)

    def invoke():
        try:
            if not getattr(self, "_running", True):
                raise RuntimeError("Nuke MCP server has stopped")
            value = callback(*args)
            return {"ok": True, "value": json.loads(json.dumps(value, default=text_type))}
        except Exception as error:
            return {"ok": False, "error": u'{}: {}'.format(type(error).__name__, error)}

    result = nuke.executeInMainThreadWithResult(invoke, args=())
    if not isinstance(result, dict) or "ok" not in result:
        raise RuntimeError("Nuke main-thread dispatch returned no result")
    if not result["ok"]:
        raise RuntimeError(result["error"])
    return result["value"]


def _write_console_log(message):
    stream = sys.__stdout__ or sys.__stderr__
    if stream is not None:
        stream.write('[OmniDCC Nuke] {}\n'.format(message))
        stream.flush()


def _install_dispatch(addon):
    bridge = addon.NukeMCPServer
    if not hasattr(bridge, "_omnidcc_original_dispatch"):
        bridge._omnidcc_original_dispatch = bridge._run_in_nuke
    bridge._run_in_nuke = _dispatch_with_result


_SESSION_IO_LOCK = threading.Lock()


def _open_listener(port):
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Windows SO_REUSEADDR permits competing Nuke instances to share a port.
        if sys.platform == "win32":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.settimeout(0.25)
        listener.bind(("127.0.0.1", port))
        listener.listen(8)
        return listener
    except Exception:
        listener.close()
        raise


def _close_active_clients(server):
    lock = getattr(server, "_omnidcc_clients_lock", None)
    clients = getattr(server, "_omnidcc_clients", None)
    if lock is None or clients is None:
        return
    with lock:
        active = list(clients)
        clients.clear()
    for client in active:
        with suppress(OSError, socket.error):
            client.shutdown(socket.SHUT_RDWR)
        with suppress(OSError, socket.error):
            client.close()


def _serve_exclusive(self):
    for port in range(self.port, min(self.port + (16 if getattr(self, "_omnidcc_auto_port", False) else 1), 65536)):
        if port in (8100, 8186, 18186, 54321):
            continue
        try:
            listener = _open_listener(port)
            self.port = port
            break
        except (OSError, socket.error) as error:
            if error.errno not in (errno.EADDRINUSE, errno.EACCES, 10048, 10013):
                raise
    else:
        raise OSError("No free Nuke session port in the configured 16-port range")
    self._server_sock = listener
    self._omnidcc_clients_lock = threading.Lock()
    self._omnidcc_clients = set()
    worker_slots = threading.BoundedSemaphore(_MAX_CONCURRENT_CLIENTS)
    worker_threads = []
    self._emit_log('Listening exclusively on 127.0.0.1:{}'.format(self.port))

    def _run_client(client_sock, peer_addr):
        try:
            self._emit_log('Client connected from {}:{}'.format(peer_addr[0], peer_addr[1]))
            self._handle_client(client_sock)
            self._emit_log("Client disconnected")
        finally:
            with self._omnidcc_clients_lock:
                self._omnidcc_clients.discard(client_sock)
            with suppress(OSError, socket.error):
                client_sock.close()
            worker_slots.release()

    try:
        while self._running:
            _refresh_session_heartbeat(self)
            try:
                client, addr = listener.accept()
            except socket.timeout:
                worker_threads = [t for t in worker_threads if t.is_alive()]
                continue
            except (OSError, socket.error):
                break
            if not worker_slots.acquire(False):
                with suppress(OSError, socket.error):
                    client.close()
                continue
            with self._omnidcc_clients_lock:
                self._omnidcc_clients.add(client)
            worker = threading.Thread(target=_run_client, args=(client, addr))
            worker.daemon = True
            try:
                worker.start()
            except Exception:
                with self._omnidcc_clients_lock:
                    self._omnidcc_clients.discard(client)
                with suppress(OSError, socket.error):
                    client.close()
                worker_slots.release()
                continue
            worker_threads.append(worker)
            worker_threads = [t for t in worker_threads if t.is_alive()]
    finally:
        _close_active_clients(self)
        for worker in worker_threads:
            worker.join(2.0)


def _serve_with_cleanup(self):
    try:
        return self._omnidcc_original_serve()
    except Exception as error:
        if self._running:
            self._omnidcc_error = True
            _write_console_log('Server error: {}: {}'.format(type(error).__name__, error))
    finally:
        self._running = False
        _close_active_clients(self)
        listener = self._server_sock
        if listener is not None:
            with suppress(OSError, socket.error):
                listener.close()
        self._server_sock = None


_MAX_FRAME_BYTES = 16 * 1024 * 1024
_PARTIAL_FRAME_TIMEOUT = 30.0


class _BoundedClientSocket(object):
    """Keep upstream's long-lived NDJSON loop responsive to stop() and bounded against stalls/OOM."""

    def __init__(self, client, server):
        self._client = client
        self._server = server
        self._pending_bytes = 0
        self._partial_since = None

    def settimeout(self, timeout):
        # Upstream _handle_client calls settimeout(None); keep a 1s poll timeout so stop()
        # and partial-frame deadlines are enforced without dropping idle connections.
        effective = 1.0 if timeout is None else min(float(timeout), 1.0)
        return self._client.settimeout(effective)

    def recv(self, bufsize, *args):
        while self._server._running:
            try:
                chunk = self._client.recv(bufsize, *args)
            except socket.timeout:
                if (
                    self._partial_since is not None
                    and (time.time() - self._partial_since) >= _PARTIAL_FRAME_TIMEOUT
                ):
                    return b""
                continue
            if not chunk:
                return chunk
            if b"\n" in chunk:
                tail = chunk.rsplit(b"\n", 1)[1]
                self._pending_bytes = len(tail)
                self._partial_since = time.time() if tail else None
            else:
                self._pending_bytes += len(chunk)
                if self._partial_since is None:
                    self._partial_since = time.time()
            if self._pending_bytes > _MAX_FRAME_BYTES:
                return b""
            return chunk
        return b""

    def __getattr__(self, name):
        return getattr(self._client, name)


def _handle_client_with_cleanup(self, client):
    import omnidcc_nuke_addon as addon

    _CLIENT_AUTH.authenticated = False
    proxy = _BoundedClientSocket(client, self)
    try:
        if self._running:
            with suppress(OSError, socket.error):
                proxy.settimeout(1.0)
            return self._omnidcc_original_handle_client(proxy)
    finally:
        _CLIENT_AUTH.authenticated = False
        with suppress(OSError, socket.error):
            client.shutdown(socket.SHUT_RDWR)
        with suppress(OSError, socket.error):
            client.close()
        with _EVENT_SOCKET_LOCK:
            if getattr(addon, "_event_client_socket", None) in (client, proxy):
                addon._event_client_socket = None


def _install_lifecycle(addon):
    bridge = addon.NukeMCPServer
    for name, replacement in (
        ("_serve", _serve_with_cleanup),
        ("_handle_client", _handle_client_with_cleanup),
    ):
        original = "_omnidcc_original" + name
        if not hasattr(bridge, original):
            setattr(bridge, original, getattr(bridge, name))
        setattr(bridge, name, replacement)


def _listener_state(server):
    if server is None:
        return "Stopped"
    alive = bool(server._thread and server._thread.is_alive())
    if not alive and getattr(server, "_omnidcc_error", False):
        return "Error"
    if not server._running:
        return "Stopping" if alive else "Stopped"
    if not alive:
        return "Error"
    listener = server._server_sock
    if listener is None:
        return "Starting"
    try:
        return "Running" if listener.getsockname()[1] == server.port else "Starting"
    except (OSError, socket.error):
        return "Error"


def _refresh_menu():
    import omnidcc_nuke_addon as addon

    server = getattr(addon, "_omnidcc_server", None)
    state = _listener_state(server)
    if server is not None:
        addon._omnidcc_port = server.port
    port = addon._omnidcc_port
    _publish_session(addon, server, state)
    if not getattr(addon, "_omnidcc_menu", None):
        root = addon._get_nuke().menu("Nuke")
        existing = root.findItem("MCP Server")
        if existing and hasattr(existing, "addMenu"):
            addon._omnidcc_menu = existing.addMenu("OmniDCC")
        else:
            addon._omnidcc_menu = root.addMenu(
                "MCP Server" if not existing else "OmniDCC MCP Server"
            )
    if getattr(addon, "_omnidcc_menu_state", None) == (state, port):
        return
    menu = addon._omnidcc_menu
    menu.clearMenu()
    menu.addCommand('Status: {} | 127.0.0.1:{}'.format(state, port), lambda: None).setEnabled(False)
    menu.addSeparator()
    base = getattr(server, "_omnidcc_base_port", port)
    auto = getattr(server, "_omnidcc_auto_port", True)
    menu.addCommand("Start", lambda: start(base, auto_port=auto)).setEnabled(state in ("Stopped", "Error"))
    menu.addCommand("Stop", stop).setEnabled(state in ("Running", "Starting", "Error"))
    addon._omnidcc_menu_state = (state, port)


def _session_directory():
    default_root = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "data",
    )
    root = os.getenv("OMNIDCC_LOCAL_ROOT") or os.getenv("OMNIDCC_DATA_ROOT")
    return os.path.join(root or default_root, 'nuke_sessions')


def _write_session_record(path, record):
    make_directory(os.path.dirname(path))
    temporary = os.path.splitext(path)[0] + '.tmp'
    with io.open(temporary, 'w', encoding='utf-8') as stream:
        stream.write(text_type(json.dumps(record, ensure_ascii=True)))
    if sys.platform != "win32":
        with suppress(OSError):
            os.chmod(temporary, 0o600)
    replace_file(temporary, path)


def _refresh_session_heartbeat(server):
    """Keep the session file fresh from the socket thread even if Nuke's GUI thread is busy."""
    if not getattr(server, "_running", False) or getattr(server, "_server_sock", None) is None:
        return
    session_id = getattr(server, "_omnidcc_session_id", None)
    script = getattr(server, "_omnidcc_last_script", None)
    nuke_version = getattr(server, "_omnidcc_last_version", None)
    if not session_id or script is None or nuke_version is None:
        return
    path = os.path.join(_session_directory(), '{}.json'.format(os.getpid()))
    now = time.time()
    with _SESSION_IO_LOCK:
        if not getattr(server, "_running", False) or getattr(server, "_server_sock", None) is None:
            return
        last_time = getattr(server, "_omnidcc_last_heartbeat", 0.0)
        if (now - last_time) < 5.0 and os.path.isfile(path):
            return
        record = {
            "pid": os.getpid(),
            "port": server.port,
            "session_id": session_id,
            "script": script,
            "nuke_version": nuke_version,
            "updated_at": now,
            "token": getattr(server, "_omnidcc_auth_token", ""),
        }
        try:
            _write_session_record(path, record)
            server._omnidcc_last_heartbeat = now
        except (OSError, socket.error):
            pass


def _publish_session(addon, server, state):
    path = os.path.join(_session_directory(), '{}.json'.format(os.getpid()))
    try:
        with _SESSION_IO_LOCK:
            if state != "Running":
                addon._omnidcc_last_session_pub = None
                if server is not None:
                    server._omnidcc_last_heartbeat = 0.0
                remove_file(path)
                return
            nuke = addon._get_nuke()
            script = nuke.root().name()
            nuke_version = nuke.NUKE_VERSION_STRING
            server._omnidcc_last_script = script
            server._omnidcc_last_version = nuke_version
            now = time.time()
            last = getattr(addon, "_omnidcc_last_session_pub", None)
            sig = (state, server.port, server._omnidcc_session_id, script)
            # Avoid 1Hz disk churn: rewrite immediately on state/script change or every 5s heartbeat.
            if last is not None and last[0] == sig and (now - last[1]) < 5.0 and os.path.isfile(path):
                return
            record = {
                "pid": os.getpid(),
                "port": server.port,
                "session_id": server._omnidcc_session_id,
                "script": script,
                "nuke_version": nuke_version,
                "updated_at": now,
                "token": getattr(server, "_omnidcc_auth_token", ""),
            }
            _write_session_record(path, record)
            addon._omnidcc_last_session_pub = (sig, now)
            server._omnidcc_last_heartbeat = now
    except (OSError, socket.error) as error:
        _write_console_log('Cannot publish Nuke session: {}'.format(error))


def _session_handshake():
    import omnidcc_nuke_addon as addon

    result = addon._omnidcc_original_handshake()
    result["session_id"] = addon._omnidcc_server._omnidcc_session_id
    result["auth_required"] = bool(getattr(addon._omnidcc_server, "_omnidcc_auth_token", None))
    return result


def _reload_tool_modules(params):
    import omnidcc_nuke_addon as addon

    modules = ("omnidcc_nuke_viewer", "omnidcc_nuke_graph", "omnidcc_nuke_pipeline")
    for name in modules:
        reload_module(import_module(name)).install(addon)
    return {"status": "ok", "result": {
        "reloaded": list(modules),
        "pid": os.getpid(), "session_id": addon._omnidcc_server._omnidcc_session_id,
    }}


def _install_timer(addon):
    timer = getattr(addon, "_omnidcc_timer", None)
    if timer is None:
        timer = import_module(addon.QObject.__module__).QTimer()
        timer.setInterval(1000)
        addon._omnidcc_timer = timer
    else:
        # Reload replaces function objects; the old callback lacks new registry logic.
        with suppress(RuntimeError):
            timer.timeout.disconnect()
    timer.timeout.connect(_refresh_menu)
    timer.start()


def _stop_bridge(addon, server):
    if server is not None:
        server.stop()
        server._omnidcc_error = False
        _close_active_clients(server)
    client = getattr(addon, "_event_client_socket", None)
    if client is not None:
        with suppress(OSError, socket.error):
            client.shutdown(socket.SHUT_RDWR)
        with suppress(OSError, socket.error):
            client.close()
        addon._event_client_socket = None


def _attach_console(addon, server):
    previous = getattr(server, "_omnidcc_console_callback", None)
    if previous is _write_console_log:
        return
    if previous is not None:
        with suppress(RuntimeError, TypeError):
            server.on_log.disconnect(previous)
    server.on_log.connect(_write_console_log, addon.Qt.QueuedConnection)
    server._omnidcc_console_callback = _write_console_log


def stop():
    """Stop listening and close the active MCP client, preserving the Nuke script."""
    import omnidcc_nuke_addon as addon

    _stop_bridge(addon, getattr(addon, "_omnidcc_server", None))
    _write_console_log("Server stopped")
    _refresh_menu()


def start(port=8187, auto_port=True):
    """Auto-start the bridge, install menu controls, and never create a popup."""
    if not 1 <= port <= 65535 or port in (8100, 8186, 18186, 54321):
        raise ValueError("Choose a separate Nuke MCP port")
    vendor = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'vendor')
    if sys.version_info[0] == 2:
        vendor = os.path.join(vendor, 'python27')
    if vendor not in sys.path:
        sys.path.insert(0, vendor)
    import omnidcc_nuke_addon as addon

    if not hasattr(addon, "_omnidcc_original_handshake"):
        addon._omnidcc_original_handshake = addon._handshake_data
    addon._handshake_data = _session_handshake
    reload_module(import_module("omnidcc_nuke_viewer")).install(addon)
    reload_module(import_module("omnidcc_nuke_graph")).install(addon)
    reload_module(import_module("omnidcc_nuke_pipeline")).install(addon)
    # Remove disabled commands at the Nuke TCP bridge layer as well as MCP surface.
    addon.COMMANDS.pop("execute_python", None)
    addon.COMMANDS.pop("auto_layout", None)
    addon.COMMANDS["omnidcc_auth"] = _authenticate_client
    addon.COMMANDS["reload_nuke_tools"] = _reload_tool_modules
    _install_dispatch(addon)
    _install_lifecycle(addon)
    addon.NukeMCPServer._omnidcc_original_serve = _serve_exclusive
    server = getattr(addon, "_omnidcc_server", None)
    panel = addon._panel  # Upgrade a running old bridge without restarting the scene.
    if panel is not None:
        if server is not None and panel._server is not None and server is not panel._server:
            raise RuntimeError("Multiple OmniDCC Nuke bridges exist; stop them before upgrading")
        server = server or panel._server
    if server is not None and getattr(server, "_omnidcc_base_port", server.port) != port:
        raise ValueError("Restart Nuke before changing its bridge port")
    addon._omnidcc_port = port
    if panel is not None:
        if panel._server is not None:
            with suppress(RuntimeError, TypeError):
                panel._server.on_log.disconnect(panel._append_log)
        panel._server = None
        panel.hide()
        panel.deleteLater()
        addon._panel = None
    addon._omnidcc_server = server
    if server is not None and not hasattr(server, "_omnidcc_session_id"):
        server._omnidcc_session_id = uuid.uuid4().hex
    if server is not None and not getattr(server, "_omnidcc_auth_token", None):
        server._omnidcc_auth_token = _new_auth_token()
    state = _listener_state(server)
    if state == "Stopping":
        _write_console_log("Previous connection is stopping; wait before starting again")
    elif state not in ("Running", "Starting"):
        _stop_bridge(addon, server)
        server = addon.NukeMCPServer(port=port)
        server._omnidcc_base_port = port
        server._omnidcc_auto_port = auto_port
        server._omnidcc_session_id = uuid.uuid4().hex
        server._omnidcc_auth_token = _new_auth_token()
        addon._omnidcc_server = server
        _attach_console(addon, server)
        server.start()
        _write_console_log('Server starting on 127.0.0.1:{}'.format(port))
    elif server is not None:
        _attach_console(addon, server)
    _refresh_menu()
    _install_timer(addon)
