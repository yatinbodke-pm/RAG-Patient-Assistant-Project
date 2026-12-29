"""Tester's own step 3 checks: the real documents, failures, the commands and the search check."""

import csv
import importlib.util
import subprocess
from datetime import date
from types import SimpleNamespace as NS

import pdfplumber
import pytest

from assistant import config, prepare, search, store
from assistant.ai import GoogleAI
from assistant.chunking import chunk_document
from assistant.documents import load_register
from assistant.fake_ai import FakeAI
from assistant.reading import read_pdf
from assistant.schema import Block, Chapter, Chunk, Cover, Document, Hit, PdfText, Section

pytestmark = pytest.mark.step_3

NOT_READY = "The documents aren't ready yet. Run make prepare first."


def live():
    found = store.get(store.open_client(), store.LIVE).get(include=["documents", "metadatas"])
    return {
        key: {"text": text, **meta}
        for key, text, meta in zip(
            found["ids"], found["documents"], found["metadatas"], strict=True
        )
    }


def make(*args):
    """A make command as typed, never loading .env. The test environment is offline."""
    return subprocess.run(
        ["make", "--no-print-directory", *args, "ENV="],
        cwd=config.ROOT,
        capture_output=True,
        text=True,
    )


def flat(text):
    return "".join(c for c in text if c.isalnum())


def number(day):
    return int(day.strftime("%Y%m%d")) if day else 99991231


# --- the real documents ---


def test_ac3_1_2_every_stored_chunk_matches_the_register_and_its_page(prepared_index):
    """TC-AC3.1.2-3: labels checked against the register, page against the PDF itself."""
    documents, _, _ = load_register(config.DOCUMENTS / "register.toml")
    stored = live()
    assert {m["document_id"] for m in stored.values()} == {d.id for d in documents}
    pages = {}
    for d in documents:
        with pdfplumber.open(config.DOCUMENTS / f"{d.id}.pdf") as pdf:
            pages[d.id] = [flat(page.extract_text()) for page in pdf.pages]
    chapters = {(d.id, c.name): (d, c) for d in documents for c in d.chapters}
    for key, m in stored.items():
        d, c = chapters[m["document_id"], m["chapter"]]
        assert key.startswith(f"{d.id}#")
        assert (m["title"], m["version"]) == (d.title, d.version), key
        assert (m["topic"], m["test"], m["branch"]) == (c.topic, c.test, c.branch), key
        assert (m["start_date"], m["end_date"]) == (number(d.start_date), number(d.end_date)), key
        assert m["section"], key
        # The first words of a chunk are on the page it names (a table is read cell by cell).
        first = m["text"].split("\n")[0]
        if not first.startswith("|"):
            assert flat(first)[:20] in pages[d.id][m["page"] - 1], key


def test_ac3_1_1_no_real_chunk_mixes_two_sections(prepared_index):
    """TC-AC3.1.1-10: each section's text is exactly what its own chunks hold."""
    documents, _, _ = load_register(config.DOCUMENTS / "register.toml")
    stored = live()
    total = 0
    for d in documents:
        for section in read_pdf(config.DOCUMENTS / f"{d.id}.pdf").sections:
            mine = [
                m["text"]
                for m in stored.values()
                if (m["document_id"], m["chapter"], m["section"])
                == (d.id, section.chapter, section.section)
            ]
            assert len(mine) == 1, "no real section passes 500 tokens"
            assert flat(mine[0]) == flat("".join(b.text for b in section.blocks))
            total += 1
    assert total == len(stored) == 200


def test_ac3_2_3_every_starter_passage_is_stored_where_the_question_says(prepared_index):
    """TC-AC3.2.3-1: 8 covered and 3 not-covered questions, and each quote is in the index."""
    with (config.ROOT / "exam/starter.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    covered = [r for r in rows if r["type"] == "covered"]
    assert (len(covered), sum(r["type"] == "not_covered" for r in rows)) == (8, 3)
    stored = live().values()
    for row in covered:
        where = (row["document_id"], row["chapter"], row["section"])
        texts = [
            m["text"] for m in stored if (m["document_id"], m["chapter"], m["section"]) == where
        ]
        assert any(flat(row["quote"]) in flat(t) for t in texts), row["id"]


# --- the search check's own logic (live run not repeated) ---


def check_search():
    path = config.ROOT / "scripts/check_search.py"
    spec = importlib.util.spec_from_file_location("check_search", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hit(document_id, chapter, section, similarity=0.8):
    chunk = Chunk("x", "t", document_id, "T", chapter, section, 3, "t", "t", "all", 1, 0, 0)
    return Hit(chunk, similarity)


@pytest.mark.parametrize("found, passed", [(8, True), (7, True), (6, False)])
def test_ac3_2_3_needs_7_of_8(monkeypatch, found, passed):
    """TC-AC3.2.3-2"""
    module = check_search()
    with (config.ROOT / "exam/starter.csv").open(newline="", encoding="utf-8") as file:
        covered = [r for r in csv.DictReader(file) if r["type"] == "covered"]
    right = {r["question"]: (r["document_id"], r["chapter"], r["section"]) for r in covered[:found]}
    monkeypatch.setattr(
        module.search,
        "search",
        lambda q, ai: [hit("other", "c", "s", 0.9), hit(*right.get(q, ("other", "c", "s")))],
    )
    assert module.run(FakeAI()) is passed


def test_ac3_2_3_the_old_version_of_a_guide_does_not_count():
    """TC-AC3.2.3-3"""
    module = check_search()
    row = {"document_id": "blood-test-guide-v2", "chapter": "HbA1c test", "section": "How"}
    wrong = [
        hit("blood-test-guide-v1", "HbA1c test", "How"),
        hit("blood-test-guide-v2", "Thyroid test", "How"),
        hit("blood-test-guide-v2", "HbA1c test", "Report"),
    ]
    assert module.rank(wrong, row) is None
    assert module.rank([*wrong, hit("blood-test-guide-v2", "HbA1c test", "How")], row) == 4


# --- the real Google class against a pretend Google ---


class Limit(Exception):
    status_code = 429

    def __str__(self):
        return "quota GenerateRequestsPerDayPerProjectPerModel exceeded"


def google(fail_after=None):
    sent, now = [], [0.0]

    def embed_content(**kwargs):
        if len(sent) == fail_after:
            raise Limit
        sent.append(now[0])
        text = kwargs["contents"]
        return NS(embeddings=[NS(values=FakeAI().embed([text], "question").value[0])])

    def sleep(seconds):
        now[0] += seconds

    client = NS(models=NS(embed_content=embed_content))
    return GoogleAI(client=client, sleep=sleep, clock=lambda: now[0], paced=True), sent


def test_ac3_1_4_a_daily_limit_on_the_first_build_then_continues(monkeypatch, capsys):
    """TC-AC3.1.4-5: stop at 120 of the real chunks, say so, then send only the rest."""
    first, sent = google(fail_after=120)
    monkeypatch.setattr(prepare, "make_ai", lambda paced: first)
    assert prepare.main([]) == 1
    assert "Google's daily limit is used up." in capsys.readouterr().out
    with pytest.raises(search.NotReady):
        search.search("fasting", first)
    again, sent_again = google()
    monkeypatch.setattr(prepare, "make_ai", lambda paced: again)
    assert prepare.main([]) == 0
    assert len(live()) == 200
    assert len(sent) + len(sent_again) == 156, "200 chunks, 156 different texts"
    for times in (sent, sent_again):
        assert all(sum(t - 60 < other <= t for other in times) <= 100 for t in times)


@pytest.mark.parametrize("stop_at", [1, 2])
def test_ac3_1_4_a_kill_during_the_swap_is_repaired_by_the_next_run(monkeypatch, stop_at):
    """TC-AC3.1.4-6: the process dies at the first or second rename."""
    prepare.prepare(config.DOCUMENTS)
    before = live()
    real, calls = store._rename, []

    def dies(client, name, to):
        calls.append(name)
        if len(calls) == stop_at:
            raise KeyboardInterrupt
        real(client, name, to)

    monkeypatch.setattr(store, "_rename", dies)
    with pytest.raises(KeyboardInterrupt):
        prepare.prepare(config.DOCUMENTS)
    monkeypatch.setattr(store, "_rename", real)
    prepare.prepare(config.DOCUMENTS)
    assert live() == before
    names = [c.name for c in store.open_client().list_collections()]
    assert names == [store.LIVE]


def test_ac3_2_2_a_first_build_that_stopped_is_not_an_index(monkeypatch, capsys):
    """TC-AC3.2.2-3"""
    first, _ = google(fail_after=10)
    monkeypatch.setattr(prepare, "make_ai", lambda paced: first)
    prepare.main([])
    capsys.readouterr()
    monkeypatch.setenv("q", "fasting")
    assert search.main() == 1
    assert capsys.readouterr().out.strip() == NOT_READY


# --- the commands as typed ---


def test_ac3_2_1_commands_prepare_then_search():
    """TC-AC3.2.1-5"""
    assert make("search", "q=fasting").stdout.strip().startswith(NOT_READY)
    first, second = make("prepare"), make("prepare")
    assert "Added 200, removed 0, unchanged 0." in first.stdout, first.stderr
    assert "Added 0, removed 0, unchanged 200." in second.stdout, second.stderr
    out = make("search", "q=fasting before sugar test").stdout
    assert out.count("similarity") == 5
    assert out.count(", page ") == 5


@pytest.mark.parametrize("length, ok", [(500, True), (501, False)])
def test_ac3_2_1_question_length_boundary(prepared_index, monkeypatch, capsys, length, ok):
    """TC-AC3.2.1-6"""
    monkeypatch.setenv("q", "é" * length)
    assert (search.main() == 0) is ok


def test_ac3_2_1_a_dollar_sign_reaches_the_search_unchanged(prepared_index):
    """TC-AC3.2.1-7 (BUG-007): make must not expand what the person typed."""
    question = "is the $50 fee for $(HOME) visits"
    assert f"Question: {question}\n" in make("search", f"q={question}").stdout


# --- the summary and chunking edges ---


def two_guides(monkeypatch):
    """Two versions of a guide sharing one section word for word, as our blood guides do."""
    documents = [
        Document(
            f"g{v}", "Guide", v, date(2025, 1, 1), None, "all", [Chapter("C", "c", "T", "all")]
        )
        for v in (1, 2)
    ]
    texts = {"g1": "Same words.", "g2": "Same words."}

    def read(path):
        cover = Cover("Guide", 1, date(2025, 1, 1), None, "all")
        section = Section("C", "S", [Block("paragraph", texts[path.stem], 3)])
        return PdfText(cover, [section], 3, [])

    monkeypatch.setattr(prepare, "check", lambda folder, register: NS(problems=[]))
    monkeypatch.setattr(prepare, "load_register", lambda path: (documents, set(), []))
    monkeypatch.setattr(prepare, "read_pdf", read)
    return documents, texts


def test_ac3_1_3_summary_counts_an_edited_chunk_that_has_a_twin(monkeypatch):
    """TC-AC3.1.3-9 (BUG-008): one old chunk is replaced, so one is removed."""
    _, texts = two_guides(monkeypatch)
    prepare.prepare(config.DOCUMENTS)
    texts["g2"] = "New words."
    summary = prepare.prepare(config.DOCUMENTS)
    assert live()["g2#1.1.1"]["text"] == "New words."
    assert (summary.added, summary.removed, summary.unchanged) == (1, 1, 1)


def test_ac3_1_3_summary_counts_a_removed_document(monkeypatch):
    """TC-AC3.1.3-10 (BUG-008)"""
    documents, _ = two_guides(monkeypatch)
    prepare.prepare(config.DOCUMENTS)
    del documents[0]
    summary = prepare.prepare(config.DOCUMENTS)
    assert list(live()) == ["g2#1.1.1"]
    assert (summary.added, summary.removed, summary.unchanged) == (0, 1, 1)


def test_ac3_1_1_a_long_rule_stays_with_its_exception_over_the_page():
    """TC-AC3.1.1-11 (BUG-009): rule and exception fit 500 tokens together, after other text."""
    rule = "Do not eat for 8 hours. " + "Rule words here. " * 85
    exception = "If you have diabetes, call us first. " + "More words here. " * 20
    assert len(rule) + len(exception) < 2000
    blocks = [
        Block("paragraph", "Intro words. " * 40, 3),
        Block("paragraph", rule.strip(), 3),
        Block("paragraph", exception.strip(), 4),
    ]
    document = Document("g", "G", 1, date(2025, 1, 1), None, "all", [Chapter("C", "c", "T", "all")])
    pdf = PdfText(Cover("G", 1, date(2025, 1, 1), None, "all"), [Section("C", "S", blocks)], 4, [])
    chunks = chunk_document(document, pdf)
    assert any("Do not eat" in c.text and "If you have diabetes" in c.text for c in chunks)
