"""Host registration must still run when the DCC bridge is reused."""

import importlib.util
import json
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("install_houdini", ROOT / "scripts/install_houdini.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


def test_registration_preserves_other_settings_and_shared_data(tmp_path):
    original = (
        'model = "existing-model"\n[mcp_servers.other]\ncommand = "other"\n'
        '[mcp_servers.omnidcc-nuke.env]\nOMNIDCC_DATA_ROOT = '
        + json.dumps(str(tmp_path)) + '\n'
    )
    updated = installer.houdini_config(original, ROOT, 18186)
    parsed = tomllib.loads(updated)
    assert parsed["model"] == "existing-model"
    assert parsed["mcp_servers"]["other"] == {"command": "other"}
    host = parsed["mcp_servers"]["omnidcc-houdini"]
    assert host["args"] == ["-m", "omnidcc"]
    assert Path(host["env"]["OMNIDCC_DATA_ROOT"]) == tmp_path
    assert installer.houdini_config(updated, ROOT, 18186) == updated


@pytest.mark.skipif(sys.platform != "win32", reason="Windows installer")
def test_reused_plugin_registers_host_without_touching_bridge(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    pref = tmp_path / "houdini22.0"
    package = pref / "packages/omnidcc.json"
    package.parent.mkdir(parents=True)
    package.write_bytes(b'{"env": [{"CUSTOM": "preserved"}]}')
    before = package.read_bytes()
    monkeypatch.setattr(sys, "executable", str(ROOT / ".venv/Scripts/python.exe"))
    monkeypatch.setattr(sys, "argv", ["install_houdini.py", "--houdini-pref", str(pref)])
    monkeypatch.setattr(installer, "prepare_runtime", lambda *args: pytest.fail("Bridge overwritten"))
    installer.main()
    config = tmp_path / ".codex/config.toml"
    assert not config.exists()
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--apply"])
    installer.main()
    assert "omnidcc-houdini" in tomllib.loads(config.read_text())["mcp_servers"]
    assert package.read_bytes() == before
    assert list((tmp_path / ".omnidcc-install-backups").glob("*/manifest.json"))
