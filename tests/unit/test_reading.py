import re
from datetime import date
from html.parser import HTMLParser

import pdfplumber
import pytest

from assistant import config
from assistant.reading import read_pdf

pytestmark = pytest.mark.step_2

DOCUMENTS = config.ROOT / "documents"
FIXTURES = config.ROOT / "tests/fixtures"
GUIDE = "blood-test-guide-v2"
PDFS = sorted(path.stem for path in DOCUMENTS.glob("*.pdf"))


@pytest.fixture(scope="module")
def guide():
    return read_pdf(DOCUMENTS / f"{GUIDE}.pdf")


@pytest.fixture(scope="module")
def small():
    return read_pdf(FIXTURES / "small.pdf")


def blocks(document, chapter, section):
    found = [s for s in document.sections if (s.chapter, s.section) == (chapter, section)]
    assert len(found) == 1, f"{chapter} > {section}: found {len(found)} times"
    return found[0].blocks


def rows(block):
    """Markdown table to lists of cells, without the |---| line."""
    lines = [line.strip("| ").split(" | ") for line in block.text.splitlines()]
    return [line for line in lines if set("".join(line)) - set("- |")]


def raw_page(number):
    with pdfplumber.open(DOCUMENTS / f"{GUIDE}.pdf") as pdf:
        return pdf.pages[number - 1].extract_text()


class Source(HTMLParser):
    """The words of each section, straight from the page the PDF was printed from."""

    def __init__(self):
        super().__init__()
        self.sections, self.chapter, self.inside = [], "", ""

    def handle_starttag(self, tag, attrs):
        if tag in ("h2", "h3"):
            self.inside, self.heading = tag, ""

    def handle_endtag(self, tag):
        if tag == "h2":
            self.chapter = " ".join(self.heading.split())
        if tag == "h3":
            self.sections.append((self.chapter, " ".join(self.heading.split()), []))
        if tag == self.inside:
            self.inside = ""

    def handle_data(self, data):
        if self.inside:
            self.heading += data
        elif self.sections:
            self.sections[-1][2].extend(data.split())


def words_read(section):
    words = []
    for block in section.blocks:
        if block.kind == "table":
            words += " ".join(cell for row in rows(block) for cell in row).split()
        elif block.kind == "list":
            for line in block.text.splitlines():
                words += re.sub(r"^\s*(-|\d+\.|[a-z]\.) ", "", line).split()
        else:
            words += block.text.split()
    return words


@pytest.mark.parametrize("name", PDFS)
def test_ac2_4_1_every_word_in_the_same_order_as_the_source(name):
    source = Source()
    source.feed((DOCUMENTS / f"source/{name}.html").read_text())
    read = read_pdf(DOCUMENTS / f"{name}.pdf").sections
    assert [(s.chapter, s.section) for s in read] == [(c, s) for c, s, _ in source.sections]
    for section, (chapter, heading, words) in zip(read, source.sections, strict=True):
        assert words, f"{chapter} > {heading} is empty in the source"
        assert words_read(section) == words, f"{chapter} > {heading}"


def test_ac2_4_2_no_header_footer_page_number_or_contents(guide):
    text = "\n".join(b.text for s in guide.sections for b in s.blocks)
    assert "Page 8 of 16" in raw_page(8) and "Contents" in raw_page(2)
    assert "Health Farm Diagnostics" not in text
    assert not re.search(r"Page \d+", text)
    assert "Contents" not in {s.chapter for s in guide.sections}
    assert guide.sections[0].chapter == "Fasting blood sugar test"
    assert min(b.page for s in guide.sections for b in s.blocks) == 3


def test_ac2_4_3_wrapped_cells_stay_whole(guide):
    # The trap is really there: this cell takes more than one line in the PDF.
    assert "machine then cannot read it well" in raw_page(13)
    assert "sample cloudy, and the machine then" not in raw_page(13)
    table = blocks(guide, "Liver function test", "How to prepare")[0]
    assert rows(table)[1] == [
        "Food",
        "Nothing for 6 hours before the test",
        "A recent meal can make the sample cloudy, and the machine then cannot read it well",
    ]


def test_ac2_4_4_table_over_two_pages_is_one_table(guide):
    # The trap is really there: the table starts on page 15 and goes on, heading first, on 16.
    assert "Your situation What to do Who to ask" in raw_page(15)
    assert "Your situation What to do Who to ask" in raw_page(16)
    found = [b for b in blocks(guide, "Kidney function test", "Common situations")]
    tables = [b for b in found if b.kind == "table"]
    assert len(tables) == 1
    table = rows(tables[0])
    assert table[0] == ["Your situation", "What to do", "Who to ask"]
    assert table.count(table[0]) == 1
    assert len(table) == 11 and all(len(row) == 3 for row in table)
    assert table[7] == [
        "You have had vomiting or loose motions in the last 2 days",
        "Call us before you travel. We can move your booking at no charge",
        "Your doctor",
    ]
    assert tables[0].page == 15


def test_ac2_4_5_boxed_note_is_a_paragraph(guide):
    with pdfplumber.open(DOCUMENTS / f"{GUIDE}.pdf") as pdf:
        drawn = pdf.pages[10].find_tables()
    assert [(len(t.rows), len(t.columns)) for t in drawn] == [(2, 1)]  # it looks like a table
    found = blocks(guide, "Thyroid test", "How to prepare")
    assert [b.kind for b in found] == ["paragraph"] * 4
    assert found[2].text == "Please note"
    assert found[3].text == (
        "Vitamin tablets that contain biotin can affect this test. "
        "Biotin is often sold for hair and nails. Tell us if you have taken any in the last "
        "2 days, and ask your doctor when to come."
    )


@pytest.mark.parametrize(
    "chapter, section, words, page",
    [
        ("Fasting blood sugar test", "Before the test", "Do not eat for 8 to 10 hours", 3),
        ("Fasting blood sugar test", "Before the test", "If you have diabetes", 4),
        ("Post-meal blood sugar test", "Step by step", "Finish the meal within 20", 5),
        ("HbA1c test", "On the day", "The sample is sent to our main laboratory", 7),
        ("Lipid profile test", "Do you need to fast", "* Children under 12", 9),
        ("Thyroid test", "How to prepare", "Vitamin tablets", 11),
        ("Liver function test", "How to prepare", "Nothing for 6 hours", 13),
        ("Kidney function test", "On the day", "Arrive 10 minutes before", 16),
    ],
)
def test_ac2_4_6_page_is_the_number_in_the_footer(guide, chapter, section, words, page):
    found = [b for b in blocks(guide, chapter, section) if words in b.text]
    assert [b.page for b in found] == [page]
    assert raw_page(page).splitlines()[-1] == f"Page {page} of 16"
    assert words.split()[0] in raw_page(page)


def test_ac2_4_7_sentence_cut_by_a_page_break_is_whole(guide):
    assert raw_page(7).splitlines()[-2].endswith("by a machine that checks each")
    assert raw_page(8).splitlines()[1].startswith("tube against the name")
    text = [b.text for b in blocks(guide, "HbA1c test", "On the day")]
    assert len(text) == 3
    assert "a machine that checks each tube against the name and number on your request" in text[2]


def test_ac2_4_8_small_print_follows_its_table(guide):
    found = blocks(guide, "Lipid profile test", "Do you need to fast")
    assert [b.kind for b in found] == ["paragraph", "table", "paragraph", "paragraph"]
    assert rows(found[1])[2][1] == "Nothing for 12 hours before the test*"
    assert found[2].text == "* Children under 12: ask the branch before you change any meal"


def test_ac2_4_9_steps_keep_their_numbers_and_sub_points(guide):
    (steps,) = blocks(guide, "Post-meal blood sugar test", "Step by step")
    assert steps.kind == "list"
    assert steps.text.splitlines() == [
        "1. Eat a normal meal.",
        "   a. Choose the food you usually eat at that time of day.",
        "   b. Finish the meal within 20 minutes.",
        "2. Note the time of your first bite.",
        "   a. Count 2 hours from the first bite, not from the end of the meal.",
        "   b. Write the time on your request form.",
        "3. Do not eat anything else until we have taken the sample.",
        "   a. Plain water is allowed.",
        "   b. Tea, coffee, sweets and fruit are not allowed.",
        "4. Come to the desk 15 minutes before the 2 hours are over.",
        "5. Give the sample at 2 hours. We can take it up to 10 minutes early or late.",
    ]


def test_ac2_4_10_rule_and_exception_on_two_pages_stay_in_one_topic(guide):
    found = blocks(guide, "Fasting blood sugar test", "Before the test")
    assert "If you have diabetes" not in raw_page(3)
    assert "Do not eat for 8 to 10 hours" not in raw_page(4)
    assert found[0].text.startswith("Do not eat for 8 to 10 hours before the test.")
    assert found[-1].text.startswith("If you have diabetes, are pregnant or have ever fainted")
    assert (found[0].page, found[-1].page) == (3, 4)
    # The sentence before the page break was complete, so nothing was glued to it.
    assert found[-2].text.endswith("We will book a new time for you at no charge.")


def test_cover_is_read_separately(guide, small):
    assert guide.cover.title == "Blood Test Preparation Guide"
    assert guide.cover.version == 2
    assert guide.cover.start_date == date(2026, 11, 1)
    assert guide.cover.end_date is None
    assert guide.cover.branch == "all"
    assert small.cover.title == "Small Test Guide With a Title So Long That It Wraps"
    assert small.cover.version == 3
    assert small.cover.branch == "Old Town"
    assert (small.cover.start_date, small.cover.end_date) == (date(2026, 1, 2), date(2027, 3, 31))


def test_cover_without_a_branch_says_none():
    assert read_pdf(FIXTURES / "blank.pdf").cover.branch is None


def test_wrapped_headings_paragraphs_and_lists(small):
    found = small.sections[0]
    assert found.chapter == "A chapter heading that is so long that it wraps onto two lines"
    assert found.section == (
        "A section heading that is also so long that it needs to wrap onto a second line"
    )
    assert [(b.kind, b.text) for b in found.blocks] == [
        ("paragraph", "First paragraph."),
        (
            "paragraph",
            "Second paragraph, whose words run on so that the line has to break just after "
            "hyphens in post-meal here.",
        ),
        ("list", "- One item without a full stop\n- Another item"),
        ("paragraph", "Text after the list."),
    ]


def test_only_real_page_breaks_are_joined(small):
    """Two tables on one page stay two; small print does not run into the next page."""
    found = small.sections[1]
    assert [(b.kind, b.page) for b in found.blocks] == [
        ("table", 3),
        ("table", 3),
        ("paragraph", 3),
        ("paragraph", 4),
    ]
    assert found.blocks[2].text == "* Closed on public holidays"
    assert found.blocks[3].text == "A new paragraph on the next page."
