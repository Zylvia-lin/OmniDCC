"""Regression tests for security, task gate, Nuke auth, and stability audit fixes."""

import json
import time
from types import SimpleNamespace

import pytest

from omnidcc import embeddings, vfx_catalog
from omnidcc.dream import DreamAction, dream
from omnidcc.memory import Experience, MemoryStore
from omnidcc.nuke_sessions import get_session_token, list_sessions
from omnidcc.store import Store
from omnidcc.task_tools import is_scene_write


def test_houdini_extra_write_tools_require_task_gate():
    for name in (
        "omnidcc_houdini_create_camera",
        "omnidcc_houdini_configure_karma",
        "omnidcc_houdini_build_materialx_pbr",
        "omnidcc_houdini_flipbook",
    ):
        assert is_scene_write(name) is True


def test_vfx_preview_download_defaults_to_data_tmp_and_blocks_escape(tmp_path, monkeypatch):
    monkeypatch.setenv("OMNIDCC_DATA_ROOT", str(tmp_path))
    expected_dir = (tmp_path / "tmp").resolve()
    assert vfx_catalog._default_preview_dir() == expected_dir
    assert vfx_catalog._resolve_safe_preview_dir("") == expected_dir
    assert vfx_catalog._resolve_safe_preview_file("clip.mov", "abcd1234") == expected_dir / "clip.mov"

    with pytest.raises(ValueError, match="受控临时目录"):
        vfx_catalog._resolve_safe_preview_dir(str(tmp_path / "outside"))
    with pytest.raises(ValueError, match="受控临时目录"):
        vfx_catalog._resolve_safe_preview_file("../escape.mov", "abcd1234")
    with pytest.raises(ValueError, match=r"\.mov"):
        vfx_catalog._resolve_safe_preview_file("clip.txt", "abcd1234")


def test_nuke_session_listing_strips_token_and_lookup_reads_it(tmp_path):
    sessions_dir = tmp_path / "nuke_sessions"
    sessions_dir.mkdir(parents=True)
    record = {
        "pid": 4321,
        "port": 8187,
        "session_id": "sess-1",
        "script": "shot01.nk",
        "nuke_version": "15.0v1",
        "updated_at": time.time(),
        "token": "a" * 64,
    }
    (sessions_dir / "4321.json").write_text(json.dumps(record), encoding="utf-8")

    listed = list_sessions(tmp_path)
    assert len(listed) == 1
    assert "token" not in listed[0]
    assert get_session_token(tmp_path, port=8187, pid=4321, session_id="sess-1") == "a" * 64


def test_nuke_bridge_auth_enforced(monkeypatch):
    import sys

    import omnidcc_nuke

    fake_addon = SimpleNamespace(
        _get_nuke=lambda: SimpleNamespace(GUI=False),
        _handshake_data=omnidcc_nuke._session_handshake,
        _omnidcc_original_handshake=lambda: {"pid": 1, "nuke_version": "15.0v1"},
        _omnidcc_server=SimpleNamespace(_omnidcc_session_id="s1", _omnidcc_auth_token="secret-token-value"),
    )
    monkeypatch.setitem(sys.modules, "omnidcc_nuke_addon", fake_addon)

    server = SimpleNamespace(
        _omnidcc_auth_token="secret-token-value",
        _omnidcc_original_dispatch=lambda cb, *a: cb(*a),
        _running=True,
    )
    omnidcc_nuke._CLIENT_AUTH.authenticated = False

    # Handshake must pass before authentication so clients can inspect session identity.
    hs = omnidcc_nuke._dispatch_with_result(server, omnidcc_nuke._session_handshake)
    assert hs["session_id"] == "s1"
    assert hs["auth_required"] is True

    denied = omnidcc_nuke._dispatch_with_result(server, lambda params: {"status": "ok"}, {})
    assert denied["status"] == "error"
    assert "Authentication required" in denied["error"]

    bad = omnidcc_nuke._dispatch_with_result(
        server, omnidcc_nuke._authenticate_client, {"token": "wrong"}
    )
    assert bad["status"] == "error"

    ok = omnidcc_nuke._dispatch_with_result(
        server, omnidcc_nuke._authenticate_client, {"token": "secret-token-value"}
    )
    assert ok["status"] == "ok"
    assert omnidcc_nuke._CLIENT_AUTH.authenticated is True


def test_nuke_get_session_token_ignores_stale_and_picks_newest(tmp_path):
    sessions_dir = tmp_path / "nuke_sessions"
    sessions_dir.mkdir(parents=True)
    now = time.time()
    (sessions_dir / "100.json").write_text(
        json.dumps({"pid": 100, "port": 8187, "session_id": "old", "updated_at": now - 120, "token": "stale"}),
        encoding="utf-8",
    )
    (sessions_dir / "101.json").write_text(
        json.dumps({"pid": 101, "port": 8187, "session_id": "mid", "updated_at": now - 5, "token": "older-live"}),
        encoding="utf-8",
    )
    (sessions_dir / "102.json").write_text(
        json.dumps({"pid": 102, "port": 8187, "session_id": "new", "updated_at": now - 1, "token": "newest-live"}),
        encoding="utf-8",
    )
    assert get_session_token(tmp_path, port=8187) == "newest-live"


async def test_production_guard_handles_explicit_none_dicts():
    from omnidcc.production import guard_command

    async def fake_read(*_a):
        return {}

    result = await guard_command(
        "graph.build_network",
        {"nodes": [{"type": "null", "parms": None, "expressions": None, "exprs": None}]},
        fake_read,
    )
    assert isinstance(result, dict)


def test_store_verified_paths_key_bounded_across_writes(tmp_path):
    store = Store(tmp_path)
    before = len(Store._verified_paths)
    with store.connection() as db:
        db.execute("CREATE TABLE IF NOT EXISTS _probe (id INTEGER)")
        db.execute("INSERT INTO _probe VALUES (1)")
    Store(tmp_path)
    assert len(Store._verified_paths) <= before + 1


def test_dream_enforces_text_only_hygiene(tmp_path):
    ms = MemoryStore(tmp_path)
    exp = ms.submit(
        **Experience(
            project_id="__knowledge__",
            software="houdini",
            modules=["sop"],
            kind="workflow",
            title="Clean SOP workflow",
            method="Use clean procedural attributes.",
            reason="Keeps geometry stable.",
            applies_when="When building SOP setups.",
            source_ref="unit-test",
            project_dependent=False,
        ).model_dump()
    )
    with ms.connection() as db:
        db.execute("UPDATE memories SET status='active' WHERE memory_id=?", (exp["memory_id"],))
    review = dream(ms, "preview", "", None, 0, 20, "", "")
    action = DreamAction(
        operation="refine",
        source_ids=[exp["memory_id"]],
        title="Leaky path title",
        method="Load D:\\secret\\shot01.hip directly",
        reason="Should be rejected by text-only hygiene.",
        applies_when="Always",
        rationale="Test hygiene enforcement",
    )
    with pytest.raises(ValueError, match="local or UNC absolute paths"):
        dream(
            ms,
            "apply",
            review["snapshot"],
            [action.model_dump(exclude_none=True)],
            0,
            20,
            "",
            "",
        )


def test_embeddings_rejects_non_http_url(monkeypatch):
    monkeypatch.setenv("OMNIDCC_EMBEDDING_URL", "file:///etc/passwd")
    assert embeddings.embed_texts(["hello"]) is None
