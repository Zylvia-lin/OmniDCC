"""Stable runtime paths, independent of plugin installation and current directory."""

import os
from pathlib import Path

DEFAULT_HOUDINI_PORT = 18186
CHECKOUT_DATA = Path(__file__).resolve().parents[2] / "data"


def local_data_root() -> Path:
    return CHECKOUT_DATA.resolve()


def data_root() -> Path:
    """Read the configured absolute data path without creating any files."""
    return configured_data_root(os.getenv("OMNIDCC_DATA_ROOT"))


def configured_data_root(configured: str | None) -> Path:
    if configured:
        path = Path(configured).expanduser()
        if not path.is_absolute():
            raise ValueError("OMNIDCC_DATA_ROOT must be an absolute path")
        return path.resolve()
    return local_data_root()


def database_path(root: Path) -> Path:
    """Return the local SQLite database path under the configured data root."""
    return Path(root) / "memory.sqlite3"


def session_root() -> Path:
    """Local DCC registries default to the active local data directory."""
    configured = os.getenv("OMNIDCC_LOCAL_ROOT")
    if configured:
        path = Path(configured).expanduser()
        if not path.is_absolute():
            raise ValueError("OMNIDCC_LOCAL_ROOT must be absolute")
        return path.resolve()
    return data_root()
