"""Tester's own step 2 checks: every PDF against its web page, and the checker's bad inputs."""

import csv
import re
import shutil
from html.parser import HTMLParser

import pypdfium2
import pytest

from assistant import config
from assistant.documents import check, main
from assistant.reading import read_pdf

pytestmark = pytest.mark.step_2

DOCUMENTS = config.ROOT / "documents"
PDFS = sorted(path.stem for path in DOCUMENTS.glob("*.pdf"))


class Blocks(HTMLParser):
    """Paragraphs, list items and table rows of each section, from the printed web page."""

    def __init__(self):
        super().__init__()
        self.sections = []
        self.chapter = ""
        self.lists = []  # [ordered, count] per open list
        self.words = None  # text being collected
        self.row = None

    def _add(self, kind, value):
        blocks = self.sections[-1][2]
        if kind != "paragraph" and blocks and blocks[-1][0] == kind == "list":
            blocks[-1][1].append(value)
        else:
            blocks.append((kind, value if kind == "paragraph" else [value]))

    def _close_item(self):
        if self.words is not None and self.lists:
            text = " ".join("".join(self.words).split())
            ordered, count = self.lists[-1]
            depth = len(self.lists) - 1
            sign = "-" if not ordered else f"{'abcdefgh'[count - 1]}." if depth else f"{count}."
            if text:
                self._add("list", "   " * bool(depth and ordered) + f"{sign} {text}")
            self.words = None

    def handle_starttag(self, tag, attrs):
        if tag in ("ul", "ol"):
            self._close_item()
            self.lists.append([tag == "ol", 0])
        elif tag == "li":
            self.lists[-1][1] += 1
            self.words = []
        elif tag == "table":
            self.sections[-1][2].append(("table", []))
        elif tag == "tr":
            self.row = []
        elif tag in ("h2", "h3", "th", "td") or (tag == "p" and self.sections and not self.lists):
            self.words = []

    def handle_endtag(self, tag):
        text = " ".join("".join(self.words or []).split())
        if tag == "h2":
            self.chapter, self.words = text, None
        elif tag == "h3":
            self.sections.append((self.chapter, text, []))
            self.words = None
        elif tag in ("th", "td"):
            self.row.append(text)
            self.words = None
        elif tag == "tr":
            self.sections[-1][2][-1][1].append(self.row)
        elif tag == "li":
            self._close_item()
        elif tag in ("ul", "ol"):
            self.lists.pop()
        elif tag == "p" and self.words is not None:
            self._add("paragraph", text)
            self.words = None

    def handle_data(self, data):
        if self.words is not None:
            self.words.append(data)


def expected(name):
    source = Blocks()
    source.feed((DOCUMENTS / f"source/{name}.html").read_text())
    return source.sections


def table_rows(text):
    lines = text.splitlines()
    return [line.removeprefix("| ").removesuffix(" |").split(" | ") for line in lines]


def shape(block):
    if block.kind == "table":
        rows = table_rows(block.text)
        return ("table", [rows[0], *rows[2:]])
    if block.kind == "list":
        return ("list", block.text.splitlines())
    return ("paragraph", block.text)


@pytest.mark.parametrize("name", PDFS)
def test_ac2_4_every_paragraph_list_and_cell_matches_the_source(name):
    """TC-AC2.4.3/4/5/7/8/9/10: block by block, for all 10 PDFs, not only the trap guide."""
    read = [
        (s.chapter, s.section, [shape(b) for b in s.blocks])
        for s in read_pdf(DOCUMENTS / f"{name}.pdf").sections
    ]
    assert read == expected(name)


@pytest.mark.parametrize("name", PDFS)
def test_ac2_4_2_no_header_footer_or_contents_in_any_pdf(name):
    """TC-AC2.4.2"""
    sections = read_pdf(DOCUMENTS / f"{name}.pdf").sections
    text = "\n".join(
        f"{s.chapter}\n{s.section}\n" + "\n".join(b.text for b in s.blocks) for s in sections
    )
    assert not re.search(r"Page \d+ of \d+|Health Farm Diagnostics:", text)
    assert "Contents" not in {s.chapter for s in sections}
    assert min(b.page for s in sections for b in s.blocks) == 3


@pytest.mark.parametrize("name", PDFS)
def test_ac2_4_6_every_block_starts_on_the_page_it_says(name):
    """TC-AC2.4.6: checked with a second PDF library, and against the printed footer."""
    pdf = pypdfium2.PdfDocument(DOCUMENTS / f"{name}.pdf")
    pages = [" ".join(p.get_textpage().get_text_bounded().split()) for p in pdf]
    for number, text in enumerate(pages, 1):
        if number > 1:
            assert f"Page {number} of {len(pages)}" in text
    for section in read_pdf(DOCUMENTS / f"{name}.pdf").sections:
        for block in section.blocks:
            if block.kind == "table":
                start = table_rows(block.text)[2][0].split()[:1]
            else:
                start = re.sub(r"^\s*(-|\d+\.|[a-z]\.) ", "", block.text).split()[:3]
            assert " ".join(start) in pages[block.page - 1], (section.chapter, block.text[:60])


def test_ac2_3_1_no_quoted_rule_differs_between_versions():
    """TC-AC2.3.1-2: a quote from a guide with another version is the same there."""
    with (config.ROOT / "exam/starter.csv").open(newline="", encoding="utf-8") as file:
        rows = [r for r in csv.DictReader(file) if r["document_id"] == "blood-test-guide-v2"]
    old = read_pdf(DOCUMENTS / "blood-test-guide-v1.pdf").sections
    assert len(rows) == 2
    for row in rows:
        words = " ".join(
            b.text
            for s in old
            if (s.chapter, s.section) == (row["chapter"], row["section"])
            for b in s.blocks
        )
        assert row["quote"] in words, row["id"]


@pytest.mark.parametrize("topic", [r"insurance", r"vaccin", r"\bflu\b", r"\bPET\b"])
def test_ac2_3_1_not_covered_topics_are_in_no_pdf(topic):
    """TC-AC2.3.1-3"""
    for name in PDFS:
        for section in read_pdf(DOCUMENTS / f"{name}.pdf").sections:
            text = " ".join([section.section, *(b.text for b in section.blocks)])
            assert not re.search(topic, text, re.I if topic != r"\bPET\b" else 0), name


def bare_pdf(path, pages=1):
    """A hand-made PDF whose pages hold a grey box and no text, like a scan."""
    kids = " ".join(f"{3 + n} 0 R" for n in range(pages))
    draw = b"0.5 g 100 100 300 500 re f"
    content = 3 + pages
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {pages} >>".encode(),
    ]
    objects += [
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {content} 0 R >>".encode()
    ] * pages
    objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(draw), draw))
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"xref\n0 %d\n0000000000 65535 f \n%s" % (len(objects) + 1, table)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        out.index(b"xref\n0 "),
    )
    path.write_bytes(out)


SCAN = """
[[document]]
id = "scan"
title = "Scanned Guide"
version = 1
start_date = 2026-01-02
branch = "all"

[[document.chapter]]
name = "Only chapter"
topic = "scan"
test = "none"
"""


def test_ac2_2_5_a_pdf_that_is_all_scan_is_reported_not_crashed(tmp_path, capsys):
    """TC-AC2.2.5-2"""
    folder = tmp_path / "docs"
    folder.mkdir()
    bare_pdf(folder / "scan.pdf", pages=2)
    (folder / "register.toml").write_text(SCAN)
    assert main([str(folder)]) == 1
    out = capsys.readouterr().out
    for page in (1, 2):
        assert f"scan.pdf, page {page}: no readable text. It may be a scan." in out


@pytest.mark.parametrize(
    "old, new, says",
    [
        (
            "start_date = 2026-06-01",
            "start_date = 2026-06-02",
            "imaging-guide.pdf: the cover says start date 1 June 2026, "
            "the register says start date 2 June 2026",
        ),
        ('topic = "x-ray"\n', "", 'register.toml, imaging-guide, "X-ray": missing topic'),
        (
            'id = "mri-guide-hilltop"',
            'id = "mri-guide-lakeside"',
            "register.toml, mri-guide-lakeside: id used twice",
        ),
        (
            'branch = "Hilltop"',
            'branch = "Lakeside"',
            "register.toml, mri-guide-lakeside and mri-guide-hilltop: "
            'dates overlap for topic "mri", branch Lakeside',
        ),
    ],
)
def test_ac2_2_a_mistake_in_the_real_register_stops_the_command(tmp_path, capsys, old, new, says):
    """TC-AC2.2.2/3-CLI: a copy of the real folder, one mistake, non-zero exit."""
    folder = tmp_path / "docs"
    folder.mkdir()
    for pdf in DOCUMENTS.glob("*.pdf"):
        shutil.copy(pdf, folder)
    text = (DOCUMENTS / "register.toml").read_text()
    assert old in text
    at = text.index('id = "mri-guide-hilltop"') if "Hilltop" in old else 0
    (folder / "register.toml").write_text(text[:at] + text[at:].replace(old, new, 1))
    assert main([str(folder)]) == 1
    out = capsys.readouterr().out
    assert says in out.splitlines()
    assert "PDFs OK" not in out
    assert check(folder).problems


def test_ac2_2_2_overlap_is_found_whichever_entry_comes_first(tmp_path):
    """TC-AC2.2.2-4: a later rule starting on the day the earlier one ends, listed first."""
    folder = tmp_path / "docs"
    folder.mkdir()
    entry = SCAN.replace('id = "scan"', 'id = "new"').replace("2026-01-02", "2026-10-31")
    old = SCAN.replace('id = "scan"', 'id = "old"').replace(
        'branch = "all"', 'end_date = 2026-10-31\nbranch = "all"'
    )
    (folder / "register.toml").write_text(entry + old)
    assert (
        'register.toml, new and old: dates overlap for topic "scan", branch all'
        in check(folder).problems
    )
