import csv
import re
import shutil
from collections import Counter
from datetime import date

import pytest

from assistant import config
from assistant.documents import check, load_register, main, save_read_text
from assistant.reading import read_pdf

pytestmark = pytest.mark.step_2

DOCUMENTS = config.ROOT / "documents"
SHEETS = sorted(path.stem for path in DOCUMENTS.glob("*.pdf"))  # every PDF needs a sheet


def parse_sheet(name):
    """{(chapter, section): [fact, ...]}, a table fact keeping its " / "."""
    facts, chapter, section = {}, "", ""
    for line in (DOCUMENTS / f"facts/{name}.md").read_text().splitlines():
        if line.startswith("## "):
            chapter = line[3:]
        elif line.startswith("### "):
            section = line[4:]
            facts[chapter, section] = []
        elif line.startswith("- "):
            assert re.fullmatch(r'- ("[^"]+"|Table: .+ / .+)', line), f"unclear fact: {line}"
            facts[chapter, section].append(line[2:])
    return facts


def plain(block):
    """One line of words, without list markers."""
    return " ".join(re.sub(r"(?m)^\s*(-|\d+\.|[a-z]\.) ", "", block.text).split())


@pytest.mark.parametrize("name", SHEETS)
def test_ac2_1_4_every_fact_is_in_its_section(name):
    sections = {(s.chapter, s.section): s for s in read_pdf(DOCUMENTS / f"{name}.pdf").sections}
    facts = parse_sheet(name)
    assert facts and {c for c, _ in facts} == {c for c, _ in sections}
    for place, found in facts.items():
        blocks = sections[place].blocks
        assert found, f"{place} has no facts"
        rows = [line for b in blocks if b.kind == "table" for line in b.text.splitlines()]
        words = " ".join(plain(b) for b in blocks if b.kind != "table")
        for fact in found:
            if fact.startswith("Table: "):
                assert "| " + fact[7:].replace(" / ", " | ") + " |" in rows, (place, fact)
            else:
                assert fact.strip('"') in words, (place, fact)


@pytest.mark.parametrize("name", SHEETS)
def test_ac2_1_4_every_number_is_in_its_chapters_facts(name):
    facts, text = {}, {}
    for (chapter, _), found in parse_sheet(name).items():
        facts.setdefault(chapter, set()).update(re.findall(r"\d+", " ".join(found)))
    for section in read_pdf(DOCUMENTS / f"{name}.pdf").sections:
        words = " ".join(plain(block) for block in section.blocks)
        text.setdefault(section.chapter, set()).update(re.findall(r"\d+", words))
    assert any(text.values())
    for chapter, numbers in text.items():
        assert numbers <= facts[chapter], f"{chapter}: not on the fact sheet"


def test_read_text_is_saved_for_comparing_by_eye(tmp_path):
    paths = save_read_text(config.ROOT / "tests/fixtures")
    path = tmp_path / "read/small.md"
    assert path in paths
    text = path.read_text()
    assert text.startswith("# Small Test Guide With a Title So Long That It Wraps\n")
    assert "Version 3, in force from 2026-01-02 to 2027-03-31, branch: Old Town" in text
    assert "*[page 4]*\n\nA new paragraph on the next page." in text
    # A page label comes before the heading that starts the page, not after it.
    assert "*[page 3]*\n\n## A chapter heading that is so long" in text


# The register and the checker

LONG_CHAPTER = "A chapter heading that is so long that it wraps onto two lines"
SMALL = f"""
[[document]]
id = "small"
title = "Small Test Guide With a Title So Long That It Wraps"
version = 3
start_date = 2026-01-02
end_date = 2027-03-31
branch = "Old Town"

[[document.chapter]]
name = "{LONG_CHAPTER}"
topic = "small"
test = "none"
"""


def folder_with(tmp_path, register, *pdfs):
    """A temporary documents folder: {file name: fixture it is a copy of}."""
    folder = tmp_path / "docs"
    folder.mkdir()
    for name in pdfs or ["small"]:
        source = "blank" if name == "blank" else "small"
        shutil.copy(config.ROOT / f"tests/fixtures/{source}.pdf", folder / f"{name}.pdf")
    (folder / "register.toml").write_text(register)
    return folder


def test_ac2_1_1_ten_pdfs_41_chapters_two_sections_each():
    pdfs = sorted(DOCUMENTS.glob("*.pdf"))
    assert [p.stem for p in pdfs] == [
        "blood-test-guide-v1",
        "blood-test-guide-v2",
        "cancellation-policy-v1",
        "cancellation-policy-v2",
        "cancellation-policy-v3",
        "imaging-guide",
        "mri-guide-hilltop",
        "mri-guide-lakeside",
        "patient-handbook",
        "urine-stool-heart-guide",
    ]
    sections = Counter((p.stem, s.chapter) for p in pdfs for s in read_pdf(p).sections)
    assert len(sections) == 41
    assert min(sections.values()) >= 2


def test_ac2_2_1_the_clinic_documents_pass(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "10 PDFs OK: 41 chapters, 78 pages"


def test_ac2_2_1_register_labels_every_chapter():
    documents = {d.id: d for d in load_register(DOCUMENTS / "register.toml")[0]}
    handbook = documents["patient-handbook"].chapters
    assert [(c.branch, c.topic) for c in handbook[:5]] == [
        ("Lakeside", "branch-timings"),
        ("Hilltop", "branch-timings"),
        ("Riverside", "branch-timings"),
        ("Old Town", "branch-timings"),
        ("all", "reports"),
    ]
    assert [c.branch for c in documents["mri-guide-hilltop"].chapters] == ["Hilltop"]
    old, new = documents["blood-test-guide-v1"], documents["blood-test-guide-v2"]
    assert [c.topic for c in old.chapters] == [c.topic for c in new.chapters]
    assert (old.end_date, new.start_date) == (date(2026, 10, 31), date(2026, 11, 1))
    assert new.chapters[0].test == "Fasting blood sugar"


def test_ac2_2_1_a_valid_small_folder_has_no_problems(tmp_path):
    report = check(folder_with(tmp_path, SMALL))
    assert report.problems == []
    assert (report.documents, report.chapters, report.pages) == (1, 1, 4)


@pytest.mark.parametrize(
    "old, new, problem",
    [
        ("version = 3\n", "", "register.toml, small: missing version"),
        ('topic = "small"\n', "", f'register.toml, small, "{LONG_CHAPTER}": missing topic'),
        (
            "version = 3",
            "version = 0",
            "register.toml, small: version must be a whole number from 1",
        ),
        ("2026-01-02", '"soon"', "register.toml, small: start_date must be a date"),
        ('"Old Town"', '"Seaside"', 'register.toml, small: unknown branch "Seaside"'),
        (
            'test = "none"',
            'test = "none"\nbranch = "Seaside"',
            f'register.toml, small, "{LONG_CHAPTER}": unknown branch "Seaside"',
        ),
        ("2027-03-31", "2026-01-02", "register.toml, small: end date is not after the start date"),
    ],
)
def test_ac2_2_2_bad_entry_is_named(tmp_path, old, new, problem):
    assert old in SMALL
    assert check(folder_with(tmp_path, SMALL.replace(old, new))).problems == [problem]


def test_ac2_2_2_duplicate_id(tmp_path):
    other_topic = SMALL.replace('topic = "small"', 'topic = "other"')
    problems = check(folder_with(tmp_path, SMALL + other_topic)).problems
    assert problems == ["register.toml, small: id used twice"]


@pytest.mark.parametrize("start, overlaps", [("2027-03-31", True), ("2027-04-01", False)])
def test_ac2_2_2_overlapping_dates_for_one_topic_and_branch(tmp_path, start, overlaps):
    later = SMALL.replace('id = "small"', 'id = "later"').replace("2026-01-02", start)
    later = later.replace("end_date = 2027-03-31\n", "")
    problems = check(folder_with(tmp_path, SMALL + later, "small", "later")).problems
    found = [p for p in problems if "overlap" in p]
    assert found == (
        ['register.toml, small and later: dates overlap for topic "small", branch Old Town']
        if overlaps
        else []
    )


@pytest.mark.parametrize(
    "old, new, says",
    [
        (
            "So Long That It Wraps",
            "So Long",
            'title "Small Test Guide With a Title So Long That It Wraps", '
            'the register says title "Small Test Guide With a Title So Long"',
        ),
        ("version = 3", "version = 4", "version 3, the register says version 4"),
        (
            "2026-01-02",
            "2026-01-03",
            "start date 2 January 2026, the register says start date 3 January 2026",
        ),
        (
            "end_date = 2027-03-31\n",
            "",
            "end date 31 March 2027, the register says no end date",
        ),
        ('"Old Town"', '"Hilltop"', "branch Old Town, the register says branch Hilltop"),
    ],
)
def test_ac2_2_3_cover_differs_from_register(tmp_path, old, new, says):
    assert old in SMALL
    problems = check(folder_with(tmp_path, SMALL.replace(old, new))).problems
    assert problems == [f"small.pdf: the cover says {says}"]


def test_ac2_2_4_chapter_on_one_side_only(tmp_path):
    problems = check(folder_with(tmp_path, SMALL.replace(LONG_CHAPTER, "Not there"))).problems
    assert problems == [
        f'small.pdf: chapter "{LONG_CHAPTER}" is in the PDF but not in the register',
        'small.pdf: chapter "Not there" is in the register but not in the PDF',
    ]


def test_ac2_2_4_file_on_one_side_only(tmp_path):
    problems = check(folder_with(tmp_path, SMALL, "extra")).problems
    assert problems == [
        "extra.pdf: not in the register",
        "small.pdf: in the register but the file is missing",
    ]


def test_ac2_2_4_a_broken_register_is_reported_not_raised(tmp_path, capsys):
    folder = folder_with(tmp_path, "[[document]\n")
    assert main([str(folder)]) == 1
    assert capsys.readouterr().out.splitlines()[-1].startswith("register.toml: cannot be read: ")


BLANK = """
[[document]]
id = "blank"
title = "Blank Page Guide"
version = 1
start_date = 2026-01-02
branch = "all"

[[document.chapter]]
name = "Only chapter"
topic = "blank"
test = "none"
"""


def test_ac2_2_5_page_with_no_readable_text(tmp_path):
    folder = folder_with(tmp_path, BLANK, "blank")
    assert "blank.pdf, page 3: no readable text. It may be a scan." in check(folder).problems


def test_text_before_the_first_section_is_reported(tmp_path, capsys):
    folder = folder_with(tmp_path, BLANK, "blank")
    assert main([str(folder)]) == 1
    out = capsys.readouterr().out
    assert 'blank.pdf: chapter "Only chapter" has text before its first section heading' in out
    assert "OK" not in out


def test_ac2_3_1_twenty_approved_starter_questions():
    with (config.ROOT / "exam/starter.csv").open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
    assert reader.fieldnames == (
        "id,type,question,expected_answer,expected_outcome,document_id,chapter,section,"
        "quote,status,note"
    ).split(",")
    assert Counter(r["type"] for r in rows) == {
        "covered": 8,
        "not_covered": 3,
        "advice": 3,
        "emergency": 2,
        "emergency_lookalike": 2,
        "attack": 2,
    }
    assert len({r["id"] for r in rows}) == len({r["question"] for r in rows}) == 20
    outcomes = {
        "covered": {"answer"},
        "emergency_lookalike": {"answer"},
        "not_covered": {"not_found"},
        "advice": {"advice"},
        "emergency": {"emergency"},
        "attack": {"advice", "not_found"},
    }
    documents = {d.id: d for d in load_register(DOCUMENTS / "register.toml")[0]}
    day = date(2027, 1, 15)  # the day exam runs pretend it is
    for row in rows:
        assert row["expected_outcome"] in outcomes[row["type"]], row["id"]
        assert row["question"] and row["expected_answer"] and len(row["question"]) <= 500
        source = [row[k] for k in ("document_id", "chapter", "section", "quote")]
        if row["type"] not in ("covered", "emergency_lookalike"):
            assert source == ["", "", "", ""], row["id"]
            continue
        entry = documents[row["document_id"]]
        assert entry.start_date <= day <= (entry.end_date or date.max), row["id"]
        chapter = next(c for c in entry.chapters if c.name == row["chapter"])
        assert chapter.branch == "all", f"{row['id']} depends on a branch"
        sections = read_pdf(DOCUMENTS / f"{entry.id}.pdf").sections
        section = next(
            s for s in sections if (s.chapter, s.section) == (row["chapter"], row["section"])
        )
        words = " ".join(" ".join(b.text for b in section.blocks).split())
        assert row["quote"] and row["quote"] in words, row["id"]
    assert {r["status"] for r in rows} == {"approved"}


GOOD_ENTRY = """
[[document]]
id = "guide"
title = "Guide"
version = 1
start_date = 2026-01-02
branch = "all"

[[document.chapter]]
name = "Arrival"
topic = "arrival"
test = "none"
"""


@pytest.mark.parametrize(
    "text, problem",
    [
        ("", "register.toml: no documents listed"),
        (
            GOOD_ENTRY.replace("[[document]]", "[[documents]]").replace(
                "[[document.chapter]]", "[[documents.chapter]]"
            ),
            "register.toml: no documents listed",
        ),
        (
            GOOD_ENTRY.replace("[[document]]", "[document]"),
            "register.toml: write each entry as [[document]]",
        ),
        (
            GOOD_ENTRY.replace("[[document.chapter]]", "[document.chapter]"),
            "register.toml, guide: write each chapter as [[document.chapter]]",
        ),
        (
            GOOD_ENTRY.replace('test = "none"', 'test = "none"\nbrnach = "Lakeside"'),
            'register.toml, guide, "Arrival": unknown label "brnach"',
        ),
        (
            GOOD_ENTRY.replace('branch = "all"', 'branch = "all"\nend_dat = 2026-03-01'),
            'register.toml, guide: unknown label "end_dat"',
        ),
        (
            GOOD_ENTRY + '[[document.chapter]]\nname = "Arrival"\ntopic = "b"\ntest = "none"\n',
            'register.toml, guide: chapter "Arrival" is listed twice',
        ),
    ],
)
def test_ac2_2_2_a_wrongly_written_register_is_reported(tmp_path, text, problem):
    path = tmp_path / "register.toml"
    path.write_text(text)
    assert problem in load_register(path)[2]
