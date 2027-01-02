"""The chunks and their numbers, kept by Chroma on this computer."""

from dataclasses import asdict
from typing import Any

import chromadb
from chromadb.config import Settings

from assistant import config
from assistant.schema import Chunk, Hit

LIVE = "clinic_chunks"  # what search reads
NEW = "clinic_chunks_new"  # filled by prepare, then renamed to LIVE
OLD = "clinic_chunks_old"  # exists only during the swap


def open_client() -> Any:
    path = config.data_dir() / "index"
    return chromadb.PersistentClient(str(path), settings=Settings(anonymized_telemetry=False))


def get(client: Any, name: str) -> Any | None:
    if name not in [collection.name for collection in client.list_collections()]:
        return None
    return client.get_collection(name, embedding_function=None)


def create(client: Any, embed_model: str) -> Any:
    """The NEW collection, or the one a stopped run left, if it used the same model."""
    found = get(client, NEW)
    if found and found.metadata["embed_model"] == embed_model:
        return found
    if found:
        client.delete_collection(NEW)
    return client.create_collection(
        NEW,
        embedding_function=None,  # we bring our own numbers
        configuration={"hnsw": {"space": "cosine"}},
        metadata={"embed_model": embed_model},
    )


def _rename(client: Any, name: str, to: str) -> None:
    client.get_collection(name, embedding_function=None).modify(name=to)


def vectors(collection: Any) -> dict[str, Any]:
    """{content_hash: numbers}, so unchanged text is never sent to Google again."""
    if collection is None:
        return {}
    found = collection.get(include=["embeddings", "metadatas"])
    return {
        m["content_hash"]: v for m, v in zip(found["metadatas"], found["embeddings"], strict=True)
    }


def hashes(collection: Any) -> list[str]:
    if collection is None:
        return []
    return [m["content_hash"] for m in collection.get(include=["metadatas"])["metadatas"]]


def save(collection: Any, chunk: Chunk, content_hash: str, vector: Any) -> None:
    labels = asdict(chunk)
    key, text = labels.pop("id"), labels.pop("text")
    collection.upsert(
        ids=[key],
        embeddings=[vector],
        documents=[text],
        metadatas=[{**labels, "content_hash": content_hash}],
    )


def keep_only(collection: Any, ids: set[str]) -> None:
    extra = sorted(set(collection.get(include=[])["ids"]) - ids)
    if extra:
        collection.delete(ids=extra)


def swap(client: Any) -> None:
    had_live = get(client, LIVE) is not None
    if had_live:
        _rename(client, LIVE, OLD)
    _rename(client, NEW, LIVE)
    if had_live:
        client.delete_collection(OLD)


def repair(client: Any) -> None:
    """Finishes or undoes a swap that was stopped."""
    if get(client, OLD) is None:
        return
    if get(client, LIVE) is None:
        _rename(client, OLD, LIVE)
    else:
        client.delete_collection(OLD)


def nearest(collection: Any, vector: Any, count: int, where: Any = None) -> list[Hit]:
    found = collection.query(
        query_embeddings=[vector],
        n_results=count,
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for key, text, labels, distance in zip(
        found["ids"][0],
        found["documents"][0],
        found["metadatas"][0],
        found["distances"][0],
        strict=True,
    ):
        labels = {name: value for name, value in labels.items() if name != "content_hash"}
        hits.append(Hit(Chunk(id=key, text=text, **labels), 1 - distance))
    return hits


def everything(collection: Any) -> list[Hit]:
    """Every chunk, in document order: for the exam's paste-all run, which searches nothing."""
    found = collection.get(include=["documents", "metadatas"])
    hits = []
    for key, text, labels in sorted(
        zip(found["ids"], found["documents"], found["metadatas"], strict=True)
    ):
        labels = {name: value for name, value in labels.items() if name != "content_hash"}
        hits.append(Hit(Chunk(id=key, text=text, **labels), 1.0))
    return hits
