"""Shared data types."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import uuid4


@dataclass
class Usage:
    model: str
    seconds: float
    input_tokens: int | None = None  # None when Google doesn't report it
    output_tokens: int | None = None


@dataclass
class Result:
    value: Any
    usage: Usage


@dataclass
class Block:
    kind: str  # paragraph, list or table (tables are Markdown)
    text: str
    page: int  # position in the PDF where it starts; the cover is 1


@dataclass
class Section:
    chapter: str
    section: str  # empty for text before the chapter's first section heading
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Cover:
    title: str
    version: int | None  # None when the cover doesn't say
    start_date: date | None
    end_date: date | None  # None when it is still current
    branch: str | None  # "all", a branch name, or None when the cover doesn't say


@dataclass
class PdfText:
    cover: Cover
    sections: list[Section]
    page_count: int
    blank_pages: list[int]  # pages with nothing to read, header and footer aside


@dataclass
class Chapter:
    name: str  # exactly the chapter heading in the PDF
    topic: str  # the same word across versions and branches
    test: str  # "none" for a policy
    branch: str  # the chapter's own, or else the document's


@dataclass
class Document:
    id: str  # the PDF's file name
    title: str
    version: int
    start_date: date
    end_date: date | None  # None when it is still current
    branch: str  # "all" or a branch name
    chapters: list[Chapter]


@dataclass
class Chunk:
    id: str  # {document id}#{chapter number}.{section number}.{part}
    text: str
    document_id: str
    title: str
    chapter: str
    section: str
    page: int  # where the chunk starts
    topic: str
    test: str
    branch: str  # the chapter's branch, which wins over the document's
    version: int
    start_date: int  # 20270115
    end_date: int  # 99991231 when it is still current


@dataclass
class Hit:
    chunk: Chunk
    similarity: float  # 1 is the same meaning, 0 is unrelated


@dataclass
class Source:
    document_id: str
    title: str
    chapter: str
    section: str
    page: int
    text: str  # the chunk, in the clinic's own words


@dataclass
class Reply:
    # answer, partial, not_found, ask_test, advice, emergency, error or invalid
    outcome: str
    text: str
    notes: list[str] = field(default_factory=list)  # each shown in its own bubble
    sources: list[Source] = field(default_factory=list)
    trace: dict[str, Any] = field(
        default_factory=dict
    )  # what was checked, searched and found, and each call


@dataclass
class Chat:
    chat_id: str = field(default_factory=lambda: uuid4().hex)
    turns: list[tuple[str, list[Reply]]] = field(default_factory=list)
    question_count: int = 0  # valid questions only
    branch: str = ""  # used from step 10
