from types import SimpleNamespace as NS

import check_models
import pytest

from assistant.ai import AiUnavailable

pytestmark = pytest.mark.step_1


class Stub:
    def decide(self, text, questions):
        return NS(value={"emergency": NS(noul=0.04)}, usage=NS(seconds=0.8))

    def embed(self, texts, kind):
        return NS(value=[[0.0] * 768])

    def generate(self, system, prompt, schema):
        return NS(value=schema(answer="ok"))


def test_ac1_2_2_failed_marker_tests_the_backup(capsys):
    tried = []

    def marker(model):
        tried.append(model)
        if model == "gemma-4-31b-it":
            raise AiUnavailable("other", "no JSON")

    check_models.run(Stub(), marker)
    out = capsys.readouterr().out
    assert tried == ["gemma-4-31b-it", "gemini-3.1-flash-lite"]
    assert "FAIL  marker" in out and "no JSON" in out
    assert "Use the backup marker" in out


def test_one_line_per_job_and_safety_shows_seconds(capsys):
    check_models.run(Stub(), lambda model: None)
    out = capsys.readouterr().out
    lines = out.strip().splitlines()
    assert [line.split()[:2] for line in lines] == [
        ["OK", "answer"],
        ["OK", "safety"],
        ["OK", "embeddings"],
        ["OK", "marker"],
    ]
    assert "0.8 s" in lines[1]


def test_ac1_2_3_no_key_calls_nothing(capsys, monkeypatch):
    def never(*args, **kwargs):
        raise AssertionError("must not call Google")

    monkeypatch.setattr(check_models, "GoogleAI", never)
    assert check_models.main() == 1
    assert "No key found. Add GEMINI_API_KEY to .env" in capsys.readouterr().out
