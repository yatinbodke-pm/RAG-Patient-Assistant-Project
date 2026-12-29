"""make prepare: check the PDFs, cut them into chunks, turn each into numbers and store them."""

import hashlib
import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from assistant import config, store
from assistant.ai import AiUnavailable, NoKey, make_ai
from assistant.chunking import chunk_document
from assistant.documents import check, load_register
from assistant.reading import read_pdf
from assistant.schema import Chunk


class CheckFailed(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Summary:
    added: int
    removed: int
    unchanged: int


def heading(chunk: Chunk) -> str:
    return f"{chunk.title}: {chunk.chapter} > {chunk.section}"


def content_hash(model: str, chunk: Chunk) -> str:
    """Changes only when the numbers would: another model, size or embedded text."""
    what = [model, config.EMBED_DIMENSIONS, heading(chunk), chunk.text]
    return hashlib.sha256(json.dumps(what).encode()).hexdigest()


def prepare(folder: Path, register: Path | None = None, ai: Any = None) -> Summary:
    report = check(folder, register)
    if report.problems:
        raise CheckFailed(report.problems)
    documents, _, _ = load_register(register or folder / "register.toml")
    chunks = [c for d in documents for c in chunk_document(d, read_pdf(folder / f"{d.id}.pdf"))]
    ai = ai or make_ai(paced=True)

    client = store.open_client()
    store.repair(client)
    live = store.get(client, store.LIVE)
    before = store.hashes(live)
    new = store.create(client, ai.embed_model)
    known = {**store.vectors(live), **store.vectors(new)}

    after = []
    for chunk in chunks:
        key = content_hash(ai.embed_model, chunk)
        after.append(key)
        if key not in known:
            known[key] = ai.embed([(heading(chunk), chunk.text)], "document").value[0]
        # Saved one at a time, so a run that stops keeps what it has paid for.
        store.save(new, chunk, key, known[key])
    store.keep_only(new, {c.id for c in chunks})
    store.swap(client)
    # Counted chunk by chunk: two guides can share a sentence, and so a hash.
    old, now = Counter(before), Counter(after)
    return Summary(
        added=(now - old).total(),
        removed=(old - now).total(),
        unchanged=(now & old).total(),
    )


def main(args: list[str]) -> int:
    """make prepare: [folder] [register]."""
    folder = Path(args[0]) if args else config.DOCUMENTS
    try:
        summary = prepare(folder, Path(args[1]) if len(args) > 1 else None)
    except CheckFailed as failed:
        print("\n".join(failed.problems))
        return 1
    except NoKey as error:
        print(error)
        return 1
    except AiUnavailable as error:
        if error.reason == "daily_limit":
            print("Google's daily limit is used up.", end=" ")
        else:
            print(f"Google did not answer: {error}")
        print("The old index still works. Run make prepare again to continue.")
        return 1
    print(f"Added {summary.added}, removed {summary.removed}, unchanged {summary.unchanged}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
