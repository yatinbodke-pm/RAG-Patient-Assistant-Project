"""The clinic documents: the register of labels, and the checker that compares it with the PDFs."""

import sys
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from assistant import config
from assistant.reading import read_pdf
from assistant.schema import Chapter, Cover, Document, PdfText


def as_markdown(document: PdfText) -> str:
    cover = document.cover
    lines = [f"# {cover.title}", f"Version {cover.version}, in force from {cover.start_date}"]
    if cover.end_date:
        lines[-1] += f" to {cover.end_date}"
    lines[-1] += f", branch: {cover.branch}"
    chapter, page = "", 0
    for section in document.sections:
        if section.blocks and section.blocks[0].page != page:
            page = section.blocks[0].page  # before the heading, as on the page itself
            lines.append(f"*[page {page}]*")
        if section.chapter != chapter:
            chapter = section.chapter
            lines.append(f"## {chapter}")
        if section.section:
            lines.append(f"### {section.section}")
        for block in section.blocks:
            if block.page != page:
                page = block.page
                lines.append(f"*[page {page}]*")
            lines.append(block.text)
    return "\n\n".join(lines) + "\n"


def save_read_text(folder: Path) -> list[Path]:
    """Writes data/read/<id>.md for every PDF in the folder."""
    target = config.data_dir() / "read"
    target.mkdir(parents=True, exist_ok=True)
    saved = []
    for pdf in sorted(folder.glob("*.pdf")):
        path = target / f"{pdf.stem}.md"
        path.write_text(as_markdown(read_pdf(pdf)), encoding="utf-8")
        saved.append(path)
    return saved


@dataclass
class Report:
    problems: list[str]
    documents: int
    chapters: int
    pages: int


DOCUMENT_LABELS = {"id", "title", "version", "start_date", "end_date", "branch", "chapter"}
CHAPTER_LABELS = {"name", "topic", "test", "branch"}


def _tables(value: Any) -> bool:
    """True for [[double brackets]]: a list of tables."""
    return isinstance(value, list) and all(isinstance(item, dict) for item in value)


def _unknown_labels(entry: dict[str, Any], known: set[str], where: str) -> list[str]:
    return [f'{where}: unknown label "{label}"' for label in entry if label not in known]


def _missing(entry: dict[str, Any], labels: list[str], where: str) -> list[str]:
    return [f"{where}: missing {label}" for label in labels if entry.get(label) in (None, "")]


def _unknown_branch(branch: Any, where: str) -> list[str]:
    if branch in ("all", *config.BRANCHES):
        return []
    return [f'{where}: unknown branch "{branch}"']


def _entry_problems(entry: dict[str, Any], where: str) -> list[str]:
    problems = _missing(entry, ["id", "title", "version", "start_date", "branch"], where)
    if problems:
        return problems
    problems += _unknown_labels(entry, DOCUMENT_LABELS, where)
    start, end = entry["start_date"], entry.get("end_date")
    if type(entry["version"]) is not int or entry["version"] < 1:
        problems.append(f"{where}: version must be a whole number from 1")
    problems += _unknown_branch(entry["branch"], where)
    if type(start) is not date:
        problems.append(f"{where}: start_date must be a date")
    elif end is not None and type(end) is not date:
        problems.append(f"{where}: end_date must be a date")
    elif end is not None and end <= start:
        problems.append(f"{where}: end date is not after the start date")
    chapters = entry.get("chapter", [])
    if not _tables(chapters):
        return [*problems, f"{where}: write each chapter as [[document.chapter]]"]
    names = [str(c.get("name")) for c in chapters]
    problems += [
        f'{where}: chapter "{name}" is listed twice'
        for name in dict.fromkeys(names)
        if names.count(name) > 1
    ]
    for chapter in chapters:
        inside = f'{where}, "{chapter.get("name", "?")}"'
        problems += _unknown_labels(chapter, CHAPTER_LABELS, inside)
        problems += _missing(chapter, ["name", "topic", "test"], inside)
        if "branch" in chapter:
            problems += _unknown_branch(chapter["branch"], inside)
    return problems


def _overlaps(documents: list[Document]) -> list[str]:
    """Two rules for one topic and branch must never be in force on the same day."""
    problems = []
    rules = [(d, c) for d in documents for c in d.chapters]
    for index, (first, a) in enumerate(rules):
        for second, b in rules[index + 1 :]:
            if (
                (a.topic, a.branch) == (b.topic, b.branch)
                and first.start_date <= (second.end_date or date.max)
                and second.start_date <= (first.end_date or date.max)
            ):
                problems.append(
                    f"register.toml, {first.id} and {second.id}: "
                    f'dates overlap for topic "{a.topic}", branch {a.branch}'
                )
    return problems


def load_register(path: Path) -> tuple[list[Document], set[str], list[str]]:
    """The good entries, every id that is listed (good or not), and the problems."""
    try:
        entries = tomllib.loads(path.read_text(encoding="utf-8")).get("document", [])
    except (OSError, tomllib.TOMLDecodeError) as error:
        return [], set(), [f"register.toml: cannot be read: {error}"]
    if not _tables(entries):
        return [], set(), ["register.toml: write each entry as [[document]]"]
    if not entries:
        return [], set(), ["register.toml: no documents listed"]
    documents: list[Document] = []
    listed: set[str] = set()
    problems: list[str] = []
    for number, entry in enumerate(entries, 1):
        name = entry.get("id") or f"document {number}"
        where = f"register.toml, {name}"
        if name in listed:
            problems.append(f"{where}: id used twice")
            continue
        listed.add(name)
        found = _entry_problems(entry, where)
        problems += found
        if found:
            continue
        chapters = [
            Chapter(c["name"], c["topic"], c["test"], c.get("branch", entry["branch"]))
            for c in entry.get("chapter", [])
        ]
        documents.append(
            Document(
                entry["id"],
                entry["title"],
                entry["version"],
                entry["start_date"],
                entry.get("end_date"),
                entry["branch"],
                chapters,
            )
        )
    return documents, listed, problems + _overlaps(documents)


def _shown(label: str, value: object) -> str:
    if value is None:
        return "no end date" if label == "end date" else f"no {label}"
    if isinstance(value, date):
        return f"{label} {value.day} {value:%B %Y}"
    return f'{label} "{value}"' if label == "title" else f"{label} {value}"


def _cover_problems(file: str, cover: Cover, entry: Document) -> list[str]:
    pairs = [
        ("title", cover.title, entry.title),
        ("version", cover.version, entry.version),
        ("start date", cover.start_date, entry.start_date),
        ("end date", cover.end_date, entry.end_date),
        ("branch", cover.branch, entry.branch),
    ]
    return [
        f"{file}: the cover says {_shown(label, x)}, the register says {_shown(label, y)}"
        for label, x, y in pairs
        if x != y
    ]


def _pdf_problems(file: str, pdf: PdfText, entry: Document) -> list[str]:
    problems = [
        f"{file}, page {page}: no readable text. It may be a scan." for page in pdf.blank_pages
    ]
    problems += _cover_problems(file, pdf.cover, entry)
    found = list(dict.fromkeys(s.chapter for s in pdf.sections))
    listed = [c.name for c in entry.chapters]
    problems += [
        f'{file}: chapter "{name}" is in the PDF but not in the register'
        for name in found
        if name not in listed
    ]
    problems += [
        f'{file}: chapter "{name}" is in the register but not in the PDF'
        for name in listed
        if name not in found
    ]
    problems += [
        f'{file}: chapter "{s.chapter}" has text before its first section heading'
        for s in pdf.sections
        if not s.section
    ]
    return problems


def check(folder: Path, register: Path | None = None) -> Report:
    documents, listed, problems = load_register(register or folder / "register.toml")
    entries = {d.id: d for d in documents}
    pdfs = {path.stem: path for path in sorted(folder.glob("*.pdf"))}
    pages = 0
    if listed:  # an unreadable register would otherwise report every PDF
        problems += [f"{name}.pdf: not in the register" for name in pdfs if name not in listed]
        problems += [
            f"{name}.pdf: in the register but the file is missing"
            for name in sorted(listed - set(pdfs))
        ]
    for name, path in pdfs.items():
        if name in entries:
            pdf = read_pdf(path)
            pages += pdf.page_count
            problems += _pdf_problems(path.name, pdf, entries[name])
    return Report(problems, len(entries), sum(len(d.chapters) for d in documents), pages)


def main(args: list[str]) -> int:
    """make docs-check: [folder] [register]."""
    folder = Path(args[0]) if args else config.DOCUMENTS
    for path in save_read_text(folder):
        print(f"Read {path.stem}: {path}")
    report = check(folder, Path(args[1]) if len(args) > 1 else None)
    if report.problems:
        print("\n".join(report.problems))
        return 1
    print(f"{report.documents} PDFs OK: {report.chapters} chapters, {report.pages} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
