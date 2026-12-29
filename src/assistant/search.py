"""Finds the chunks closest in meaning to a question. make search q="..." shows them."""

import os
import sys
from typing import Any

from assistant import config, messages, store
from assistant.ai import AiUnavailable, NoKey, make_ai
from assistant.schema import Hit

NOT_READY = "The documents aren't ready yet. Run make prepare first."


class NotReady(Exception):
    pass


def search(question: str, ai: Any) -> list[Hit]:
    """The TOP_K closest chunks, best first. The caller applies ai.min_similarity."""
    client = store.open_client()
    collection = store.get(client, store.LIVE)
    # Numbers from two models can't be compared, so such an index counts as not ready.
    if collection is None or collection.metadata["embed_model"] != ai.embed_model:
        raise NotReady
    vector = ai.embed([question], "question").value[0]
    return store.nearest(collection, vector, config.TOP_K)


def main() -> int:
    """make search q="..." : make passes q to us as an environment variable."""
    question = os.environ.get("q", "").strip()
    if not question:
        print(messages.M_EMPTY)
        return 1
    if len(question) > config.MAX_CHARS:
        print(messages.M_TOOLONG)
        return 1
    try:
        ai = make_ai()
        hits = search(question, ai)
    except NotReady:
        print(NOT_READY)
        return 1
    except NoKey as error:
        print(error)
        return 1
    except AiUnavailable as error:
        print(f"Google did not answer: {error}")
        return 1
    print(f"Question: {question}")
    for number, hit in enumerate(hits, 1):
        chunk = hit.chunk
        note = "" if hit.similarity >= ai.min_similarity else " (below the cut-off)"
        print(f"{number}. similarity {hit.similarity:.2f}{note}")
        print(f"   {chunk.title}, version {chunk.version}")
        print(f"   {chunk.chapter} > {chunk.section}, page {chunk.page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
