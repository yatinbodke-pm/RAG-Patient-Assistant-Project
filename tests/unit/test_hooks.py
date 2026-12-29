import json
import subprocess

import pytest

from assistant import config

pytestmark = pytest.mark.step_1


def run_hook(path):
    return subprocess.run(
        ["bash", str(config.ROOT / ".claude/hooks/block-lock.sh")],
        input=json.dumps({"tool_input": {"file_path": path}}),
        capture_output=True,
        text=True,
    )


def test_ac1_3_2_editing_the_lock_file_is_blocked():
    result = run_hook("/somewhere/uv.lock")
    assert result.returncode == 2
    assert "Lock file: change versions in pyproject.toml, then run make install." in result.stderr


def test_other_files_are_not_blocked():
    assert run_hook("/somewhere/pyproject.toml").returncode == 0


def test_ac1_3_2_hook_is_registered_before_file_edits():
    settings = json.loads((config.ROOT / ".claude/settings.json").read_text())
    [entry] = settings["hooks"]["PreToolUse"]
    assert {"Edit", "Write"} <= set(entry["matcher"].split("|"))
    assert "block-lock.sh" in entry["hooks"][0]["command"]
