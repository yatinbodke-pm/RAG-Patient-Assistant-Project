"""PDF to clean sections. The only file that uses pdfplumber.

It fits our own printed layout (see docs/6-decisions/ADR-004): one column, drawn table lines,
chapter headings at least 1.6 times the normal letter size, section headings 1.2 to 1.6.
"""

import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pdfplumber

from assistant.schema import Block, Cover, PdfText, Section

EDGE = 18 / 25.4 * 72  # 18 mm in points: where headers and footers are printed
CHAPTER_RATIO, SECTION_RATIO = 1.6, 1.2
# A new paragraph starts when lines are further apart than this many letter sizes.
# Lines of one paragraph are 1.5 apart, two paragraphs at least 2.2.
PARAGRAPH_GAP = 1.8
END_MARK = re.compile(r"[.!?:][\"')\]]*$")
LIST_MARKER = re.compile(r"(•|\d+\.|[a-z]\.)\s+(?=\S)")


@dataclass
class Line:
    text: str
    size: float
    left: float
    top: float
    page: int


@dataclass
class Table:
    rows: list[list[str]]
    top: float
    page: int


Item = Line | Table


def join(first: str, second: str) -> str:
    """Glue two lines. "post-" and "meal" were one word, broken at its own hyphen."""
    broken = re.search(r"[^\W\d_]-$", first) and re.match(r"[a-z]", second)
    return first + second if broken else f"{first} {second}"


def _cell(text: str | None) -> str:
    lines = (text or "").split("\n")
    whole = lines[0]
    for line in lines[1:]:
        whole = join(whole, line)
    return " ".join(whole.split())


def _page_items(page: Any) -> list[Item]:
    """Lines and tables, top to bottom."""
    # A box with one cell is a note, not a table: its words are read as normal text.
    found = [t for t in page.find_tables() if len(t.rows) >= 2 and len(t.columns) >= 2]
    items: list[Item] = [
        Table([[_cell(cell) for cell in row] for row in t.extract()], t.bbox[1], page.page_number)
        for t in found
    ]

    def in_table(word: dict[str, Any]) -> bool:
        middle = (word["top"] + word["bottom"]) / 2
        return any(t.bbox[1] <= middle <= t.bbox[3] for t in found)

    lines: list[list[dict[str, Any]]] = []
    words = [w for w in page.extract_words(extra_attrs=["size"]) if not in_table(w)]
    for word in sorted(words, key=lambda w: (w["bottom"], w["x0"])):
        # Letters of one line share a bottom edge, give or take a point.
        if lines and abs(word["bottom"] - lines[-1][0]["bottom"]) < 2:
            lines[-1].append(word)
        else:
            lines.append([word])
    for line in lines:
        line.sort(key=lambda w: w["x0"])
        text = " ".join(w["text"] for w in line)
        items.append(Line(text, line[0]["size"], line[0]["x0"], line[0]["top"], page.page_number))
    return sorted(items, key=lambda item: item.top)


def _without_edges(pages: list[list[Item]], height: float) -> list[list[Item]]:
    """Drops headers and footers: edge lines that repeat on half the pages, digits ignored."""

    def key(item: Item) -> str | None:
        if isinstance(item, Line) and (item.top < EDGE or item.top > height - EDGE):
            return re.sub(r"\d+", "#", item.text)
        return None

    seen = Counter(k for page in pages for k in {key(item) for item in page} if k)
    return [[i for i in page if not seen[key(i) or ""] * 2 >= len(pages)] for page in pages]


def _day(text: str) -> date:
    return datetime.strptime(text, "%d %B %Y").date()


def _cover(items: list[Item]) -> Cover:
    lines = [item for item in items if isinstance(item, Line)]
    biggest = max((line.size for line in lines), default=0)
    title = " ".join(line.text for line in lines if line.size > biggest - 0.5)
    text = "\n".join(line.text for line in lines)
    version = re.search(r"^Version (\d+)$", text, re.M)
    day = r"(\d{1,2} [A-Z][a-z]+ \d{4})"
    dates = re.search(rf"^In force from {day}(?: to {day})?$", text, re.M)
    branch = re.search(r"^Health Farm Diagnostics, (?:(all) branches|(.+) branch)$", text, re.M)
    return Cover(
        title,
        int(version[1]) if version else None,
        _day(dates[1]) if dates else None,
        _day(dates[2]) if dates and dates[2] else None,
        (branch[1] or branch[2]) if branch else None,
    )


def _markdown(rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([lines[0], "|" + " --- |" * len(rows[0]), *lines[1:]])


class _Builder:
    """Turns lines and tables, in reading order, into sections with blocks."""

    def __init__(self, normal: float):
        self.normal = normal
        self.sections: list[Section] = []
        self.chapter = ""
        self.last: Item | None = None  # what was read just before
        self.last_left = 0.0  # where that paragraph's or list item's words start
        self.heading = 0  # 2 while reading a chapter heading, 3 for a section heading

    def add(self, item: Item) -> None:
        if isinstance(item, Table):
            self._table(item)
            self.heading = 0
        else:
            ratio = item.size / self.normal
            level = 2 if ratio >= CHAPTER_RATIO else 3 if ratio >= SECTION_RATIO else 0
            if level:
                self._heading(item, level)
            elif self.chapter:
                self._text(item)
            self.heading = level
        self.last = item

    def _near(self, line: Line, gap: float) -> bool:
        last = self.last
        return (
            isinstance(last, Line)
            and last.page == line.page
            and abs(last.size - line.size) < 0.5
            and line.top - last.top < gap * line.size
        )

    def _heading(self, line: Line, level: int) -> None:
        wrapped = self.heading == level and self._near(line, PARAGRAPH_GAP)
        if level == 2:
            self.chapter = join(self.chapter, line.text) if wrapped else line.text
            return
        if wrapped:
            self.sections[-1].section = join(self.sections[-1].section, line.text)
        else:
            self.sections.append(Section(self.chapter, line.text))

    def _blocks(self) -> list[Block]:
        if not self.sections or self.sections[-1].chapter != self.chapter:
            self.sections.append(Section(self.chapter, ""))
        return self.sections[-1].blocks

    def _table(self, table: Table) -> None:
        if not self.chapter:
            return
        blocks, last = self._blocks(), self.last
        if (
            isinstance(last, Table)
            and last.page < table.page  # the first one ended its page
            and last.rows[0] == table.rows[0]
        ):
            blocks[-1].text += "\n" + "\n".join(_markdown(table.rows).splitlines()[2:])
        else:
            blocks.append(Block("table", _markdown(table.rows), table.page))

    def _text(self, line: Line) -> None:
        blocks, last = self._blocks(), self.last
        marker = LIST_MARKER.match(line.text)
        if marker:
            self._list_item(blocks, line, marker)
            return
        if blocks and isinstance(last, Line) and self.heading == 0:
            # A list item goes on only where its own words started, not at the page edge.
            same_place = blocks[-1].kind == "paragraph" or line.left >= self.last_left - 2
            same_size = abs(last.size - line.size) < 0.5
            cut_by_page = last.page < line.page and not END_MARK.search(last.text)
            if same_place and same_size and (cut_by_page or self._near(line, PARAGRAPH_GAP)):
                blocks[-1].text = join(blocks[-1].text, line.text)
                return
        blocks.append(Block("paragraph", line.text, line.page))
        self.last_left = line.left

    def _list_item(self, blocks: list[Block], line: Line, marker: re.Match[str]) -> None:
        sign = "-" if marker[1] == "•" else marker[1]
        text = f"{sign} {line.text[marker.end() :]}"
        if sign[0].isalpha():
            text = "   " + text
        goes_on = blocks and blocks[-1].kind == "list" and isinstance(self.last, Line)
        if goes_on and self.heading == 0:
            blocks[-1].text += "\n" + text
        else:
            blocks.append(Block("list", text, line.page))
        self.last_left = line.left + line.size  # the words sit right of the marker


def read_pdf(path: Path) -> PdfText:
    with pdfplumber.open(path) as pdf:
        height = float(pdf.pages[0].height)
        # Headers and footers don't count: in a short PDF their small print would look normal.
        sizes = Counter(
            round(c["size"], 1)
            for page in pdf.pages
            for c in page.chars
            if EDGE <= c["top"] <= height - EDGE
        )
        pages = [_page_items(page) for page in pdf.pages]
        pages = _without_edges(pages, height)
    # A file that is all scan has no letters at all; the size then doesn't matter.
    builder = _Builder(sizes.most_common(1)[0][0] if sizes else 0.0)
    for page in pages[1:]:  # page 1 is the cover
        for item in page:
            builder.add(item)
    sections = [s for s in builder.sections if s.chapter != "Contents"]
    blank = [number for number, page in enumerate(pages, 1) if not page]
    return PdfText(_cover(pages[0]), sections, len(pages), blank)
