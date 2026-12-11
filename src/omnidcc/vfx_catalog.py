"""Read the published catalog and download MOV previews from VFX Template Library."""

import asyncio
import http.client
import json
import logging
import os
import re
import ssl
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode, urlparse

from omnidcc.config import data_root

_SOURCE = "vfx-template-library"
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_MAX_PREVIEW_BYTES = 512 * 1024 * 1024
_DEFAULT_MAX_CHARS = 12000
_MIN_MAX_CHARS = 256
_MAX_MAX_CHARS = 60000
_UUID_RE = re.compile(r"^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$")
_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class _Connection:
    scheme: str
    host: str
    port: int
    base_path: str
    headers: dict[str, str]
    api_prefix: str
    insecure: bool = False

    def origin(self) -> str:
        default_port = (self.scheme == "http" and self.port == 80) or (
            self.scheme == "https" and self.port == 443
        )
        host_part = f"[{self.host}]" if ":" in self.host else self.host
        port_part = "" if default_port else f":{self.port}"
        return f"{self.scheme}://{host_part}{port_part}{self.base_path}"


def _catalog_dir() -> Path | None:
    state = os.environ.get("VFX_USER_DATA")
    if state:
        return Path(state)
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / _SOURCE
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / _SOURCE
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / _SOURCE
    return Path.home() / ".config" / _SOURCE


def _parse_url_connection(
    url: str,
    token: str | None = None,
    cookie: str | None = None,
    insecure: bool = False,
) -> _Connection | None:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if not 1 <= port <= 65535:
        return None
    headers: dict[str, str] = {}
    if token and token.strip():
        headers["Authorization"] = f"Bearer {token.strip()}"
    elif cookie and cookie.strip():
        headers["Cookie"] = cookie.strip()
    else:
        return None
    return _Connection(
        scheme=parsed.scheme,
        host=parsed.hostname,
        port=port,
        base_path=parsed.path.rstrip("/"),
        headers=headers,
        api_prefix="/api/integrations/fx-agent",
        insecure=insecure,
    )


def _load_connection_file(path: Path) -> _Connection | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    insecure = bool(data.get("insecure", False)) or os.environ.get("VFX_LIBRARY_INSECURE") == "1"
    url = data.get("url")
    token = data.get("token") if isinstance(data.get("token"), str) else None
    cookie = data.get("cookie") if isinstance(data.get("cookie"), str) else None
    if isinstance(url, str) and url.strip():
        return _parse_url_connection(url, token=token, cookie=cookie, insecure=insecure)
    port = data.get("port")
    if type(port) is int and 1 <= port <= 65535 and token and token.strip():
        return _Connection(
            scheme="http",
            host="127.0.0.1",
            port=port,
            base_path="",
            headers={"Authorization": f"Bearer {token.strip()}"},
            api_prefix="/integrations/fx-agent",
            insecure=False,
        )
    _log.debug("Ignoring malformed catalog connection metadata in %s", path)
    return None


def _catalog_connection() -> _Connection | None:
    env_url = os.environ.get("VFX_LIBRARY_URL", "").strip()
    env_token = os.environ.get("VFX_LIBRARY_TOKEN", "").strip() or None
    env_cookie = os.environ.get("VFX_LIBRARY_COOKIE", "").strip() or None
    env_insecure = os.environ.get("VFX_LIBRARY_INSECURE") == "1"
    if env_url and (env_token or env_cookie):
        conn = _parse_url_connection(env_url, token=env_token, cookie=env_cookie, insecure=env_insecure)
        if conn is not None:
            return conn

    candidates: list[Path] = []
    explicit = os.environ.get("VFX_LIBRARY_CONFIG", "").strip()
    if explicit:
        candidates.append(Path(explicit))
    directory = _catalog_dir()
    if directory is not None:
        candidates.append(directory / "fx-agent-catalog.json")
        candidates.append(directory / "omnidcc-catalog.json")

    for candidate in candidates:
        conn = _load_connection_file(candidate)
        if conn is not None:
            return conn
    return None


def _open_client(conn: _Connection, timeout: float = 10.0) -> http.client.HTTPConnection:
    if conn.scheme == "https":
        context = ssl._create_unverified_context() if conn.insecure else ssl.create_default_context()
        return http.client.HTTPSConnection(conn.host, conn.port, timeout=timeout, context=context)
    return http.client.HTTPConnection(conn.host, conn.port, timeout=timeout)


def _request_json(client: http.client.HTTPConnection, route: str, headers: dict[str, str]) -> dict:
    client.request("GET", route, headers=headers)
    response = client.getresponse()
    raw = response.read(_MAX_RESPONSE_BYTES + 1)
    if response.status != 200 or len(raw) > _MAX_RESPONSE_BYTES:
        return {}
    result = json.loads(raw)
    if isinstance(result, dict) and result.get("source") == _SOURCE:
        return result
    return {}


def _trim_budget(payload: dict, max_chars: int) -> dict:
    trimmed = dict(payload)
    items = list(trimmed.get("items") or []) if isinstance(trimmed.get("items"), list) else None
    if items is None:
        return trimmed
    trimmed["items"] = items
    truncated = bool(trimmed.get("truncated", False))
    while len(json.dumps(trimmed, ensure_ascii=False)) > max_chars and len(items) > 1:
        items.pop()
        truncated = True
    if truncated:
        trimmed["truncated"] = True
        trimmed["returned_count"] = len(items)
    return trimmed


def _default_preview_dir() -> Path:
    return (data_root() / "tmp").resolve()


def _resolve_safe_preview_dir(download_dir: str) -> Path:
    base_dir = _default_preview_dir()
    raw = download_dir.strip()
    if not raw:
        return base_dir
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    resolved = candidate.resolve()
    if not resolved.is_relative_to(base_dir):
        raise ValueError(f"下载目录必须位于受控临时目录内: {base_dir}")
    return resolved


def _resolve_safe_preview_file(output_path: str, template_id: str) -> Path:
    base_dir = _default_preview_dir()
    raw = output_path.strip()
    if not raw:
        return base_dir / f"{template_id}.mov"
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    resolved = candidate.resolve()
    if not resolved.is_relative_to(base_dir):
        raise ValueError(f"下载路径必须位于受控临时目录内: {base_dir}")
    if resolved.suffix.lower() != ".mov":
        raise ValueError("预览文件扩展名必须为 .mov")
    return resolved


def _safe_filename(title: str, template_id: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", title).strip(" .")
    stem = cleaned[:60] if cleaned else template_id
    return f"{stem}_{template_id[:8]}.mov"


def _download_preview_sync(
    conn: _Connection,
    template_id: str,
    destination: Path,
) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.part")
    route = f"{conn.base_path}{conn.api_prefix}/templates/{template_id}/preview"
    client = _open_client(conn, timeout=30.0)
    try:
        client.request("GET", route, headers=conn.headers)
        response = client.getresponse()
        if response.status != 200:
            response.read()
            return {"ok": False, "status": response.status}
        total = 0
        with tmp_path.open("wb") as handle:
            while True:
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > _MAX_PREVIEW_BYTES:
                    raise ValueError("预览文件超过大小限制")
                handle.write(chunk)
        os.replace(tmp_path, destination)
        return {"ok": True, "path": str(destination), "bytes": total}
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    finally:
        client.close()


def _unavailable(reason: str, hint: str, *, origin: str = "") -> dict:
    payload = {
        "source": _SOURCE,
        "available": False,
        "reason": reason,
        "hint": hint,
    }
    if origin:
        payload["origin"] = origin
    return payload


def _search(
    query: str,
    offset: int,
    limit: int,
    max_chars: int = _DEFAULT_MAX_CHARS,
    download_mov: bool = False,
    download_dir: str = "",
    timeout: float = 10.0,
) -> dict:
    conn = _catalog_connection()
    if conn is None:
        return _unavailable(
            "not_configured",
            "未检测到特效模板库配置或客户端登录态；请先启动并登录 VFX Template Library 客户端，或配置 VFX_LIBRARY_URL 与 VFX_LIBRARY_TOKEN。",
        )

    origin = conn.origin()
    client = _open_client(conn, timeout=timeout)
    try:
        status = _request_json(client, f"{conn.base_path}{conn.api_prefix}/status", conn.headers)
        if status.get("ready") is not True:
            return _unavailable(
                "not_ready",
                "特效模板库服务已连接但尚未就绪；请检查客户端登录状态与目录同步状态。",
                origin=origin,
            )
        params = urlencode({"query": query, "offset": offset, "limit": limit})
        result = _request_json(
            client,
            f"{conn.base_path}{conn.api_prefix}/templates?{params}",
            conn.headers,
        )
        if not result:
            return _unavailable(
                "empty_response",
                "特效模板库未返回有效目录数据；请检查客户端服务状态后重试。",
                origin=origin,
            )
    except (OSError, ValueError, http.client.HTTPException):
        return _unavailable(
            "connection_failed",
            "无法连接到特效模板库服务；请确认 VFX Template Library 客户端已启动且本地服务正常监听。",
            origin=origin,
        )
    finally:
        client.close()

    items = result.get("items")
    if isinstance(items, list):
        target_dir = _resolve_safe_preview_dir(download_dir) if download_mov else _default_preview_dir()
        for item in items:
            if not isinstance(item, dict):
                continue
            tid = item.get("id")
            if isinstance(tid, str) and _UUID_RE.fullmatch(tid):
                item["preview_url"] = f"{origin}{conn.api_prefix}/templates/{tid}/preview"
                if download_mov:
                    dest = target_dir / _safe_filename(str(item.get("title", "")), tid)
                    try:
                        dl = _download_preview_sync(conn, tid, dest)
                        if dl.get("ok"):
                            item["preview_file"] = dl["path"]
                    except (OSError, ValueError, http.client.HTTPException) as exc:
                        _log.debug("Failed to download preview for %s: %s", tid, exc)

    return _trim_budget({**result, "available": True}, max_chars)


def search_published_templates_brief(
    query: str = "",
    *,
    limit: int = 5,
    max_chars: int = 2400,
    timeout: float = 2.0,
) -> dict:
    """Fast non-blocking template library probe used inside omnidcc_prepare_task_brief."""
    trimmed_query = " ".join(query.strip().split())[:100]
    safe_limit = max(1, min(limit, 10))
    safe_budget = max(_MIN_MAX_CHARS, min(max_chars, _MAX_MAX_CHARS))
    result = _search(
        trimmed_query,
        0,
        safe_limit,
        max_chars=safe_budget,
        download_mov=False,
        timeout=timeout,
    )
    if not result.get("available"):
        return {
            **result,
            "query": trimmed_query,
            "guidance": (
                "模板库当前不可用，请向用户明确说明原因；若暂不使用模板，请先读取当前场景已有节点参数与几何/体素尺度作为基线，再做小步增量调整，避免从零盲猜参数。"
            ),
        }

    items = result.get("items") if isinstance(result.get("items"), list) else []
    payload = {**result, "query": trimmed_query}
    if items:
        payload["guidance"] = (
            "优先检查并预览上述模板（1–3 个命中时立即下载预览 MOV 转 WebP 展示）；"
            "优先以模板工程/HDA 的既有参数为基准做镜头化调整，不要从零重搭。"
        )
        return _trim_budget(payload, safe_budget)

    if trimmed_query:
        # Check whether the catalog has published templates under broader terms.
        catalog_probe = _search(
            "",
            0,
            min(safe_limit, 5),
            max_chars=min(safe_budget, 1200),
            download_mov=False,
            timeout=timeout,
        )
        if catalog_probe.get("available"):
            payload["catalog_total"] = catalog_probe.get(
                "total", len(catalog_probe.get("items") or [])
            )
    payload["guidance"] = (
        "模板库在线但当前长句关键词未命中；请提取 1–2 个核心效果词（如 火焰/烟雾/爆炸/粒子/闪电/glow）"
        "再调用 omnidcc_search_published_templates 复查一次；若仍无匹配，则以当前场景既有参数为基准进行小步增量调整。"
    )
    return _trim_budget(payload, safe_budget)


def _download_single(template_id: str, output_path: str = "") -> dict:
    dest = _resolve_safe_preview_file(output_path, template_id)
    conn = _catalog_connection()
    if conn is None:
        return {"source": _SOURCE, "available": False, "ok": False}
    try:
        result = _download_preview_sync(conn, template_id, dest)
        return {"source": _SOURCE, "available": True, **result}
    except (OSError, ValueError, http.client.HTTPException) as exc:
        return {"source": _SOURCE, "available": False, "ok": False, "error": str(exc)}


async def omnidcc_search_published_templates(
    query: str = "",
    offset: int = 0,
    limit: int = 10,
    max_chars: int = _DEFAULT_MAX_CHARS,
    download_mov: bool = False,
    download_dir: str = "",
) -> dict:
    """按名称或标签查询特效模板库发布目录。支持指定返回数量 limit（1-100），并可通过 download_mov=True 下载对应预览 MOV 到本地。自动读取本机客户端登录态或 VFX_LIBRARY_URL/VFX_LIBRARY_TOKEN 配置；available=false 表示模板库当前不可用。"""
    query = query.strip()
    if (
        len(query) > 100
        or not 0 <= offset <= 2147483647
        or not 1 <= limit <= 100
        or not _MIN_MAX_CHARS <= max_chars <= _MAX_MAX_CHARS
    ):
        raise ValueError(
            "查询最多 100 字符，offset 必须为非负整数，limit 必须在 1 到 100 之间，max_chars 必须在 256 到 60000 之间。"
        )
    return await asyncio.to_thread(_search, query, offset, limit, max_chars, download_mov, download_dir)


async def omnidcc_download_template_preview(
    template_id: str,
    output_path: str = "",
) -> dict:
    """按模板 ID 下载特效模板库的预览 MOV 文件到本地。未指定 output_path 时保存到默认缓存目录并返回本地路径。"""
    tid = template_id.strip()
    if not _UUID_RE.fullmatch(tid):
        raise ValueError("模板 ID 必须是有效的 UUID。")
    return await asyncio.to_thread(_download_single, tid, output_path)
