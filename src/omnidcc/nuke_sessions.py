"""Read local Nuke bridge advertisements; selection must verify them on the wire."""

import json
import time
from pathlib import Path


def list_sessions(root: Path, current_port=None, current_id=None) -> list[dict]:
    sessions = []
    for path in (root / "nuke_sessions").glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if (
                not isinstance(record["pid"], int)
                or record["pid"] <= 0
                or not isinstance(record["port"], int)
                or not 1 <= record["port"] <= 65535
                or not isinstance(record["session_id"], str)
                or not record["session_id"]
                or not isinstance(record["script"], str)
                or not 0 <= time.time() - record["updated_at"] < 30
            ):
                continue
        except (OSError, ValueError, KeyError, TypeError):
            continue
        record.pop("token", None)
        record["current"] = record["port"] == current_port and record["session_id"] == current_id
        record["identity_verified"] = False
        sessions.append(record)
    return sorted(sessions, key=lambda record: (record["port"], record["pid"]))


def get_session_token(
    root: Path,
    port: int | None = None,
    pid: int | None = None,
    session_id: str | None = None,
) -> str | None:
    """Read the freshest non-stale local auth token for a matching Nuke session."""
    now = time.time()
    matches: list[tuple[float, str]] = []
    for path in (root / "nuke_sessions").glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict):
                continue
            token = record.get("token")
            if not isinstance(token, str) or not token:
                continue
            updated_at = record.get("updated_at")
            if not isinstance(updated_at, (int, float)) or not 0 <= now - updated_at < 30:
                continue
            if port is not None and record.get("port") != port:
                continue
            if pid is not None and record.get("pid") != pid:
                continue
            if session_id is not None and record.get("session_id") != session_id:
                continue
            matches.append((float(updated_at), token))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if not matches:
        return None
    matches.sort(key=lambda item: item[0], reverse=True)
    return matches[0][1]
