import shutil

import pytest
from make_pdfs import print_pdfs

from assistant import config, prepare, store
from assistant.ai import AiUnavailable
from assistant.fake_ai import FakeAI

pytestmark = pytest.mark.step_3

STYLE = (config.DOCUMENTS / "source/style.css").as_uri()
PAGE = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Little Guide</title>
<link rel="stylesheet" href="{STYLE}"></head><body>
<div class="cover"><h1>Little Guide</h1><p>Version 1</p><p>In force from 2 January 2026</p>
<p>Health Farm Diagnostics, all branches</p></div>
<h2>Contents</h2><nav></nav>
<h2>Blood</h2>
<h3>Food</h3><p>Do not eat for 8 hours.</p>
<h3>Water</h3><p>Plain water is allowed.</p>
<h3>Report</h3><p>The report is ready by 6 pm.</p>
</body></html>
"""
EDITS = {
    "first": PAGE,
    "changed": PAGE.replace("8 hours", "10 hours"),
    "removed": PAGE.replace("<h3>Report</h3><p>The report is ready by 6 pm.</p>", ""),
    "renamed": PAGE.replace("<h3>Report</h3>", "<h3>Results</h3>"),
    "short": PAGE.replace("<h3>Water</h3><p>Plain water is allowed.</p>", "").replace(
        "<h3>Report</h3><p>The report is ready by 6 pm.</p>", ""
    ),
    "moved": PAGE.replace("<h3>Report</h3>", '<h3 class="next-page">Report</h3>'),
}
REGISTER = """
[[document]]
id = "little"
title = "Little Guide"
version = 1
start_date = 2026-01-02
branch = "all"

[[document.chapter]]
name = "Blood"
topic = "blood"
test = "Sugar"
"""


@pytest.fixture(scope="module")
def printed(tmp_path_factory):
    """One PDF for each version of the little guide."""
    made = {}
    for name, page in EDITS.items():
        folder = tmp_path_factory.mktemp(name)
        (folder / "little.html").write_text(page)
        made[name] = print_pdfs(folder)[0]
    return made


@pytest.fixture
def docs(tmp_path, printed):
    folder = tmp_path / "docs"
    folder.mkdir()
    shutil.copy(printed["first"], folder / "little.pdf")
    (folder / "register.toml").write_text(REGISTER)
    return folder


class Counting(FakeAI):
    """The stand-in, noting what was sent, and able to stop after some calls."""

    def __init__(self, stop_after=None):
        self.sent, self.stop_after = [], stop_after

    def embed(self, texts, kind):
        if len(self.sent) == self.stop_after:
            raise AiUnavailable("daily_limit", "used up")
        self.sent += [text for _, text in texts]
        return super().embed(texts, kind)


def stored():
    collection = store.get(store.open_client(), store.LIVE)
    found = collection.get(include=["documents", "metadatas"])
    return {
        key: (text, meta["page"], meta["test"])
        for key, text, meta in zip(
            found["ids"], found["documents"], found["metadatas"], strict=True
        )
    }


FIRST = {
    "little#1.1.1": ("Do not eat for 8 hours.", 3, "Sugar"),
    "little#1.2.1": ("Plain water is allowed.", 3, "Sugar"),
    "little#1.3.1": ("The report is ready by 6 pm.", 3, "Sugar"),
}


def test_ac3_1_3_the_first_run_adds_everything_with_its_heading(docs):
    ai = Counting()
    summary = prepare.prepare(docs, ai=ai)
    assert (summary.added, summary.removed, summary.unchanged) == (3, 0, 0)
    assert stored() == FIRST
    assert len(ai.sent) == 3
    collection = store.get(store.open_client(), store.LIVE)
    found = collection.get(ids=["little#1.1.1"], include=["metadatas"])["metadatas"][0]
    assert (found["chapter"], found["section"], found["topic"]) == ("Blood", "Food", "blood")
    assert (found["start_date"], found["end_date"]) == (20260102, 99991231)


def test_ac3_1_3_only_changed_text_is_sent_again(docs, printed):
    prepare.prepare(docs, ai=Counting())
    shutil.copy(printed["changed"], docs / "little.pdf")
    ai = Counting()
    summary = prepare.prepare(docs, ai=ai)
    assert (summary.added, summary.removed, summary.unchanged) == (1, 1, 2)
    assert ai.sent == ["Do not eat for 10 hours."]
    assert stored()["little#1.1.1"][0] == "Do not eat for 10 hours."


def test_ac3_1_3_old_chunks_are_gone(docs, printed):
    prepare.prepare(docs, ai=Counting())
    shutil.copy(printed["removed"], docs / "little.pdf")
    summary = prepare.prepare(docs, ai=Counting())
    assert (summary.added, summary.removed, summary.unchanged) == (0, 1, 2)
    assert sorted(stored()) == ["little#1.1.1", "little#1.2.1"]


def test_ac3_1_3_a_renamed_heading_is_sent_again(docs, printed):
    prepare.prepare(docs, ai=Counting())
    shutil.copy(printed["renamed"], docs / "little.pdf")
    ai = Counting()
    prepare.prepare(docs, ai=ai)
    assert ai.sent == ["The report is ready by 6 pm."], "the heading is part of what is embedded"


def test_ac3_1_3_nothing_is_left_from_a_stopped_run(docs, printed):
    with pytest.raises(AiUnavailable):
        prepare.prepare(docs, ai=Counting(stop_after=2))
    shutil.copy(printed["short"], docs / "little.pdf")
    prepare.prepare(docs, ai=Counting())
    assert sorted(stored()) == ["little#1.1.1"]


@pytest.mark.parametrize("what", ["label", "page"])
def test_ac3_1_3_a_label_or_page_change_calls_nothing(docs, printed, what):
    prepare.prepare(docs, ai=Counting())
    if what == "label":
        (docs / "register.toml").write_text(REGISTER.replace('"Sugar"', '"Glucose"'))
        expected = ("The report is ready by 6 pm.", 3, "Glucose")
    else:
        shutil.copy(printed["moved"], docs / "little.pdf")
        expected = ("The report is ready by 6 pm.", 4, "Sugar")
    ai = Counting()
    summary = prepare.prepare(docs, ai=ai)
    assert ai.sent == []
    assert (summary.added, summary.removed, summary.unchanged) == (0, 0, 3)
    assert stored()["little#1.3.1"] == expected


def test_ac3_1_4_a_failure_halfway_keeps_the_old_index_and_continues(docs):
    prepare.prepare(docs, ai=Counting())
    # A new title changes all three embedded texts, but needs a matching cover: use another model.
    newer = Counting(stop_after=2)
    newer.embed_model = "newer"
    with pytest.raises(AiUnavailable):
        prepare.prepare(docs, ai=newer)
    assert stored() == FIRST
    assert store.get(store.open_client(), store.LIVE).metadata["embed_model"] == "fake"
    again = Counting()
    again.embed_model = "newer"
    summary = prepare.prepare(docs, ai=again)
    assert len(again.sent) == 1, "two were already saved"
    assert summary.added == 3
    assert store.get(store.open_client(), store.LIVE).metadata["embed_model"] == "newer"


def test_ac3_1_4_a_stop_in_the_middle_of_the_swap_is_repaired(docs):
    prepare.prepare(docs, ai=Counting())
    store.get(store.open_client(), store.LIVE).modify(name=store.OLD)
    store.repair(store.open_client())
    assert stored() == FIRST


def test_ac3_1_5_a_failed_check_calls_nothing_and_keeps_the_index(docs):
    prepare.prepare(docs, ai=Counting())
    (docs / "register.toml").write_text(REGISTER.replace("version = 1", "version = 2"))
    ai = Counting()
    with pytest.raises(prepare.CheckFailed) as error:
        prepare.prepare(docs, ai=ai)
    assert error.value.problems == [
        "little.pdf: the cover says version 1, the register says version 2"
    ]
    assert ai.sent == []
    assert stored() == FIRST


def test_ac3_1_5_the_command_shows_the_same_problem(docs, capsys):
    (docs / "register.toml").write_text(REGISTER.replace("version = 1", "version = 2"))
    assert prepare.main([str(docs)]) == 1
    assert "the cover says version 1, the register says version 2" in capsys.readouterr().out


def test_ac3_1_3_the_command_prints_the_summary(docs, capsys):
    assert prepare.main([str(docs)]) == 0
    assert "Added 3, removed 0, unchanged 0." in capsys.readouterr().out


def test_ac3_1_4_the_command_says_when_the_daily_limit_is_used_up(docs, capsys, monkeypatch):
    monkeypatch.setattr(prepare, "make_ai", lambda paced: Counting(stop_after=1))
    assert prepare.main([str(docs)]) == 1
    out = capsys.readouterr().out
    assert "Google's daily limit is used up" in out and "Run make prepare again" in out


def test_ac3_1_5_no_key_says_how_to_add_it_and_keeps_the_index(docs, monkeypatch, capsys):
    prepare.prepare(docs, ai=Counting())
    monkeypatch.delenv("APP_FAKE_AI")
    assert prepare.main([str(docs)]) == 1
    assert capsys.readouterr().out.strip() == "No key found. Add GEMINI_API_KEY to .env"
    assert stored() == FIRST
