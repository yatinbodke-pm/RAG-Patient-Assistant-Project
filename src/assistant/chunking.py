"""Cuts the sections of one PDF into labelled chunks."""

import re
from dataclasses import dataclass
from datetime import date

from assistant import config
from assistant.schema import Block, Chunk, Document, PdfText

NO_END = 99991231
# The longest piece that still leaves room for the overlap before it.
PIECE_CHARS = config.CHUNK_CHARS - config.OVERLAP_CHARS - 2


@dataclass
class Unit:
    """Text that is never cut."""

    text: str
    page: int
    table: bool = False
    glue: str = "\n\n"  # what separates it from the unit before


def _number(day: date) -> int:
    return day.year * 10000 + day.month * 100 + day.day


def _tables(block: Block) -> list[Unit]:
    lines = block.text.split("\n")
    head, rows = lines[:2], lines[2:]
    groups = range(0, max(len(rows), 1), config.TABLE_ROWS)
    return [
        Unit("\n".join(head + rows[i : i + config.TABLE_ROWS]), block.page, table=True)
        for i in groups
    ]


def _pieces(block: Block) -> list[Unit]:
    """A block whole, or if too long: list lines or sentences, and at worst words."""
    if len(block.text) <= PIECE_CHARS:
        return [Unit(block.text, block.page)]
    is_list = block.kind == "list"
    units = []
    for part in block.text.split("\n") if is_list else re.split(r"(?<=[.!?]) ", block.text):
        glue = "\n" if is_list else " "
        while len(part) > PIECE_CHARS:
            cut = part.rfind(" ", 0, PIECE_CHARS)
            cut = cut if cut > 0 else PIECE_CHARS
            units.append(Unit(part[:cut], block.page, glue=glue))
            part, glue = part[cut:].lstrip(), " "
        units.append(Unit(part, block.page, glue=glue))
    units[0].glue = "\n\n"
    return units


def _units(blocks: list[Block]) -> list[Unit]:
    """Keeps a table with its note, and a rule with what follows it over a page break."""
    units: list[Unit] = []
    before: Block | None = None
    for block in blocks:
        new = _tables(block) if block.kind == "table" else _pieces(block)
        if before and block.kind != "table":
            last, first = units[-1], new[0]
            joined = f"{last.text}{first.glue}{first.text}"
            note = (
                before.kind == "table"
                and block.kind == "paragraph"
                and len(block.text) <= config.NOTE_CHARS
            )
            over_the_page = block.page != before.page and len(joined) <= config.CHUNK_CHARS
            if note or over_the_page:
                units[-1] = Unit(joined, last.page, last.table, last.glue)
                new = new[1:]
        units += new
        before = block
    return units


def _join(units: list[Unit]) -> str:
    return "".join(u.text if i == 0 else u.glue + u.text for i, u in enumerate(units))


def _overlap(units: list[Unit]) -> Unit | None:
    """The last words of a chunk, to repeat at the start of the next. Never part of a table."""
    after_table = max((i + 1 for i, u in enumerate(units) if u.table), default=0)
    text = _join(units[after_table:])
    if len(text) <= config.OVERLAP_CHARS:
        return None
    tail = text[-config.OVERLAP_CHARS :].split(" ", 1)[-1]
    return Unit(tail, units[-1].page)


def _split(blocks: list[Block]) -> list[tuple[str, int]]:
    """(text, page) for each chunk of one section."""
    parts: list[tuple[str, int]] = []
    current: list[Unit] = []
    for unit in _units(blocks):
        if current and len(_join([*current, unit])) > config.CHUNK_CHARS:
            parts.append((_join(current), current[0].page))
            repeated = _overlap(current)
            fits = repeated and len(_join([repeated, unit])) <= config.CHUNK_CHARS
            current = [repeated] if fits and repeated else []
        current.append(unit)
    if current:
        parts.append((_join(current), current[0].page))
    return parts


def chunk_document(document: Document, pdf: PdfText) -> list[Chunk]:
    chapters = {chapter.name: chapter for chapter in document.chapters}
    numbers: dict[str, int] = {}
    sections: dict[str, int] = {}
    chunks = []
    for section in pdf.sections:
        chapter = chapters[section.chapter]
        number = numbers.setdefault(chapter.name, len(numbers) + 1)
        sections[chapter.name] = sections.get(chapter.name, 0) + 1
        for part, (text, page) in enumerate(_split(section.blocks), 1):
            chunks.append(
                Chunk(
                    id=f"{document.id}#{number}.{sections[chapter.name]}.{part}",
                    text=text,
                    document_id=document.id,
                    title=document.title,
                    chapter=section.chapter,
                    section=section.section,
                    page=page,
                    topic=chapter.topic,
                    test=chapter.test,
                    branch=chapter.branch,
                    version=document.version,
                    start_date=_number(document.start_date),
                    end_date=_number(document.end_date) if document.end_date else NO_END,
                )
            )
    return chunks
