"""AC3.2.3 (make search-check): is the needed passage in the top 5? Calls Google."""

import csv
import sys
from typing import Any

from assistant import config, search
from assistant.ai import AiUnavailable, NoKey, make_ai
from assistant.schema import Hit

NEEDED = 7  # of the 8 covered starter questions


def rank(hits: list[Hit], row: dict[str, str]) -> int | None:
    """Where the right PDF, chapter and section first shows up, counting from 1."""
    wanted = (row["document_id"], row["chapter"], row["section"])
    for number, hit in enumerate(hits, 1):
        chunk = hit.chunk
        if (chunk.document_id, chunk.chapter, chunk.section) == wanted:
            return number
    return None


def run(ai: Any) -> bool:
    with (config.ROOT / "exam/starter.csv").open(newline="", encoding="utf-8") as file:
        rows = [r for r in csv.DictReader(file) if r["type"] in ("covered", "not_covered")]
    right: list[float] = []  # the score of each right passage that was found
    wrong: list[float] = []  # the best score of each not-covered question
    for row in rows:
        hits = search.search(row["question"], ai)
        if row["type"] == "covered":
            place = rank(hits, row)
            if place:
                right.append(hits[place - 1].similarity)
            where = (
                f"found at {place}, its score {right[-1]:.3f}"
                if place
                else f"NOT in top {config.TOP_K}"
            )
            print(f"{row['id']} covered     {where}, best {hits[0].similarity:.3f}")
        else:
            wrong.append(hits[0].similarity)
            print(f"{row['id']} not covered best score {hits[0].similarity:.3f}")
    covered = sum(r["type"] == "covered" for r in rows)
    print(f"\nRight passage in the top {config.TOP_K}: {len(right)} of {covered}")
    if right:
        print(f"Lowest score of a right passage: {min(right):.3f}")
    print(f"Highest score on a not-covered question: {max(wrong):.3f}")
    print(f"Cut-off now: {ai.min_similarity}")
    return len(right) >= NEEDED


def main() -> int:
    try:
        return 0 if run(make_ai(paced=True)) else 1
    except search.NotReady:
        print(search.NOT_READY)
    except NoKey as error:
        print(error)
    except AiUnavailable as error:
        print(f"Google did not answer: {error}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
