import subprocess

import pytest

from assistant import config, search
from assistant.fake_ai import FakeAI

pytestmark = pytest.mark.step_3


def test_ac3_2_1_five_chunks_best_first_with_their_labels(prepared_index):
    hits = search.search(
        "Do not eat for 8 to 10 hours before the fasting blood sugar test", FakeAI()
    )
    assert len(hits) == 5
    assert [h.similarity for h in hits] == sorted((h.similarity for h in hits), reverse=True)
    assert all(0 < h.similarity <= 1 for h in hits)
    best = hits[0].chunk
    assert best.title == "Blood Test Preparation Guide"
    assert best.chapter == "Fasting blood sugar test"
    assert "8 to 10 hours" in best.text
    assert best.page >= 3


def test_ac3_2_1_make_search_shows_them(prepared_index, capsys, monkeypatch):
    monkeypatch.setenv("q", "fasting before sugar test")
    assert search.main() == 0
    out = capsys.readouterr().out
    lines = [line for line in out.splitlines() if line[:2] in ("1.", "2.", "3.", "4.", "5.")]
    assert len(lines) == 5
    assert "Blood Test Preparation Guide" in out
    assert "> " in out and ", page " in out and "similarity 0." in out


def test_ac3_2_1_make_passes_a_question_with_quotes_unchanged(prepared_index):
    question = """I can't eat "anything" before the sugar test?"""
    done = subprocess.run(
        ["make", "--no-print-directory", "search", "ENV=", f"q={question}"],  # no .env in tests
        cwd=config.ROOT,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"Question: {question}" in done.stdout


def test_ac3_2_2_no_index_says_so(capsys, monkeypatch):
    monkeypatch.setenv("q", "fasting")
    assert search.main() == 1
    assert capsys.readouterr().out.strip() == (
        "The documents aren't ready yet. Run make prepare first."
    )


def test_ac3_2_2_numbers_from_another_model_count_as_not_ready(prepared_index):
    other = FakeAI()
    other.embed_model = "gemini-embedding-2"
    with pytest.raises(search.NotReady):
        search.search("fasting", other)


@pytest.mark.parametrize(
    "question, message",
    [
        ("   ", "Please type a question."),
        ("x" * 501, "Please keep your question to 500 characters or fewer."),
    ],
)
def test_ac3_2_1_a_bad_question_is_refused(monkeypatch, capsys, question, message):
    monkeypatch.setenv("q", question)
    assert search.main() == 1
    assert capsys.readouterr().out.strip() == message


def test_ac3_2_1_no_key_says_how_to_add_it(prepared_index, monkeypatch, capsys):
    monkeypatch.delenv("APP_FAKE_AI")
    monkeypatch.setenv("q", "fasting")
    assert search.main() == 1
    assert capsys.readouterr().out.strip() == "No key found. Add GEMINI_API_KEY to .env"


@pytest.mark.parametrize(
    "question", ["MRI food and water Hilltop", "What precautions should I take for my MRI?"]
)
def test_ac3_2_1_a_branch_section_brings_the_other_branch_too(prepared_index, question):
    hits = search.search(question, FakeAI())
    found = {(h.chunk.section, h.chunk.branch) for h in hits if h.chunk.topic == "mri"}
    assert found, "the question should find the MRI guides"
    other = {"Lakeside": "Hilltop", "Hilltop": "Lakeside"}
    assert all((section, other[branch]) in found for section, branch in found)
    assert len({h.chunk.id for h in hits}) == len(hits)
    assert [h.similarity for h in hits] == sorted((h.similarity for h in hits), reverse=True)
