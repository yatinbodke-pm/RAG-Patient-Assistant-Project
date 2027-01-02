"""data/app.log: one JSON line per question. Never question or answer text."""

import json
import logging
from datetime import UTC, datetime

from assistant import config
from assistant.schema import Reply


def write(chat_id: str, replies: list[Reply], seconds: float) -> None:
    """One line per question: two replies are written as emergency+answer."""
    calls = [call for reply in replies for call in reply.trace.get("calls", [])]
    line = {
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "chat_id": chat_id,
        "outcome": "+".join(reply.outcome for reply in replies),
        "seconds": round(seconds, 2),
        "tokens": sum((c.input_tokens or 0) + (c.output_tokens or 0) for c in calls),
    }
    for reply in replies:
        if "error" in reply.trace:
            line["error"] = reply.trace["error"]
    try:
        config.data_dir().mkdir(parents=True, exist_ok=True)
        with (config.data_dir() / "app.log").open("a", encoding="utf-8") as file:
            file.write(json.dumps(line) + "\n")
    except OSError:
        logging.getLogger(__name__).warning("Could not write app.log")
