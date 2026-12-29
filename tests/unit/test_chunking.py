import re
from datetime import date

import pytest

from assistant import config
from assistant.chunking import chunk_document
from assistant.documents import load_register
from assistant.reading import read_pdf
from assistant.schema import Block, Chapter, Cover, Document, PdfText, Section

pytestmark = pytest.mark.step_3


def document(end_date=date(2027, 3, 31)):
    chapters = [
        Chapter("First", "first", "Test A", "all"),
        Chapter("Second", "second", "none", "Hilltop"),
    ]
    return Document("guide", "A Guide", 2, date(2026, 11, 1), end_date, "all", chapters)


def chunks_of(*sections, end_date=date(2027, 3, 31)):
    cover = Cover("A Guide", 2, date(2026, 11, 1), end_date, "all")
    return chunk_document(document(end_date), PdfText(cover, list(sections), 9, []))


def sentences(word, count):
    """Each sentence is exactly 50 characters."""
    return " ".join(f"{word} {n:03d} {'x' * (43 - len(word))}." for n in range(count))


def para(text, page=2):
    return Block("paragraph", text, page)


def table(rows, width=1):
    lines = ["| What | Rule |", "| --- | --- |"]
    lines += [f"| row {n} | {'y' * width} |" for n in range(rows)]
    return "\n".join(lines)


def test_ac3_1_1_chunks_follow_sections_and_never_mix_two():
    chunks = chunks_of(
        Section("First", "One", [para("Alpha."), para("Beta.")]),
        Section("First", "Two", [para("Gamma.")]),
    )
    assert [(c.id, c.section, c.text) for c in chunks] == [
        ("guide#1.1.1", "One", "Alpha.\n\nBeta."),
        ("guide#1.2.1", "Two", "Gamma."),
    ]


def test_ac3_1_1_a_long_section_is_split_with_a_small_overlap():
    blocks = [para(sentences("aaaa", 24)), para(sentences("bbbb", 24)), para(sentences("cccc", 24))]
    chunks = chunks_of(Section("First", "Long", blocks))
    assert [c.id for c in chunks] == ["guide#1.1.1", "guide#1.1.2", "guide#1.1.3"]
    assert all(len(c.text) <= 2000 for c in chunks)
    for before, after in zip(chunks, chunks[1:], strict=False):
        repeated = after.text.split("\n\n")[0]
        assert before.text.endswith(repeated)
        assert 200 <= len(repeated) <= 300, "10 to 15% of 500 tokens"


def test_ac3_1_1_one_huge_paragraph_is_split_between_sentences():
    chunks = chunks_of(Section("First", "Long", [para(sentences("aaaa", 90))]))
    assert len(chunks) == 3
    assert all(len(c.text) <= 2000 and c.text.endswith("x.") for c in chunks)
    found = set(re.findall(r"aaaa (\d{3})", " ".join(c.text for c in chunks)))
    assert found == {f"{n:03d}" for n in range(90)}


def test_ac3_1_1_a_table_is_never_split_even_past_500_tokens():
    big = table(40, width=80)
    chunks = chunks_of(Section("First", "One", [para("Intro."), Block("table", big, 2)]))
    assert [c.text for c in chunks] == ["Intro.", big]


def test_ac3_1_1_a_table_over_40_rows_is_split_with_its_headings():
    chunks = chunks_of(Section("First", "One", [Block("table", table(41), 2)]))
    text = "\n\n".join(c.text for c in chunks)
    assert text.count("| What | Rule |\n| --- | --- |") == 2
    assert "| row 39 | y |\n\n| What | Rule |\n| --- | --- |\n| row 40 | y |" in text


def test_ac3_1_1_a_note_stays_with_its_table():
    # The intro and table just fit in one chunk; the note would not.
    blocks = [
        para(sentences("aaaa", 35)),
        Block("table", table(5, width=30), 2),
        para("* Children under 12: ask the branch."),
    ]
    chunks = chunks_of(Section("First", "One", blocks))
    note = [c for c in chunks if "Children under 12" in c.text]
    assert len(note) == 1
    assert "| row 0 |" in note[0].text and "| row 4 |" in note[0].text


def test_ac3_1_1_a_rule_stays_with_its_exception_on_the_next_page():
    # The text and rule just fit in one chunk; the exception would not. The rule is longer than
    # the overlap, so only keeping them together can put both in one chunk.
    rule = "Do not eat for 8 hours. " + sentences("rule", 6)
    blocks = [
        para(sentences("aaaa", 33), 3),
        para(rule, 3),
        para("If you have diabetes, call first.", 4),
    ]
    chunks = chunks_of(Section("First", "One", blocks))
    assert any(rule in c.text and "If you have diabetes" in c.text for c in chunks)


def test_ac3_1_2_every_chunk_carries_all_its_labels():
    chunks = chunks_of(
        Section("First", "One", [para("Alpha.", 3)]),
        Section("Second", "Hours", [para("Beta.", 5)]),
    )
    c = chunks[1]
    assert (c.id, c.document_id, c.title) == ("guide#2.1.1", "guide", "A Guide")
    assert (c.chapter, c.section, c.page) == ("Second", "Hours", 5)
    assert (c.topic, c.test, c.branch, c.version) == ("second", "none", "Hilltop", 2)
    assert (c.start_date, c.end_date) == (20261101, 20270331)
    assert chunks[0].branch == "all"


def test_ac3_1_2_no_end_date_is_stored_as_the_far_future():
    (chunk,) = chunks_of(Section("First", "One", [para("Alpha.")]), end_date=None)
    assert chunk.end_date == 99991231


def test_ac3_1_1_and_2_hold_for_the_real_documents():
    documents, _, _ = load_register(config.DOCUMENTS / "register.toml")
    chunks = [
        chunk
        for d in documents
        for chunk in chunk_document(d, read_pdf(config.DOCUMENTS / f"{d.id}.pdf"))
    ]
    assert len(chunks) == len({c.id for c in chunks})
    assert all(len(c.text) <= 2000 or "| --- |" in c.text for c in chunks)
    assert all(c.title and c.chapter and c.section and c.page >= 2 for c in chunks)
    blood = [c for c in chunks if c.document_id == "blood-test-guide-v2"]
    fasting = [c for c in blood if c.section == "Before the test" and c.chapter.startswith("Fast")]
    assert any("8 to 10 hours" in c.text and "If you have diabetes" in c.text for c in fasting)
    assert any("Lipid profile |" in c.text and "* Children under 12" in c.text for c in blood)
