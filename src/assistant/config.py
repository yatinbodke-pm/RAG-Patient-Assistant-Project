"""Every setting: models, limits, cut-offs, paths, today()."""

import os
from datetime import date
from pathlib import Path

ANSWER_MODEL = "gemini-3.5-flash-lite"
SAFETY_MODEL = "gemini-decision-2"
EMBED_MODEL = "gemini-embedding-2"
MARKER_MODEL = "gemma-4-31b-it"
BACKUP_MARKER_MODEL = "gemini-3.1-flash-lite"
# The exam uses the backup: Gemma was too often "in high demand" (Yatin, 31 Dec 2026).
EXAM_MARKER_MODEL = BACKUP_MARKER_MODEL
EMBED_DIMENSIONS = 768

TOP_K = 5
# Set from real scores (step 3, 29 Dec 2026). The 8 covered starter questions scored 0.80 to 0.86,
# but casual wordings of covered questions ("can i drink water") went down to 0.70. Questions the
# documents don't cover scored 0.59 to 0.73, so no line separates them. It is set low: it drops only
# clearly unrelated text, and the answer model must say "not covered" for the near misses.
MIN_SIMILARITY = 0.65
FAKE_MIN_SIMILARITY = 0.10  # the stand-in counts shared words, so its scores run low
EMERGENCY_AT = 0.30
ADVICE_AT = 0.50
NEEDS_TEST_AT = 0.50
ALSO_ASKS_AT = 0.50  # after an emergency, is there a second thing to answer?
HISTORY_MESSAGES = 10
MAX_ANSWER_WORDS = 120
MAX_MISSING_CHARS = 150  # of the "missing part" note
# Temperature is left at Google's default, as Google advises for Gemini 3 models.
MAX_CHARS = 500
MAX_QUESTIONS = 30

# Chunking, in characters: a token is about 4 of them.
CHUNK_CHARS = 500 * 4  # most a chunk holds, a whole table aside
OVERLAP_CHARS = 250  # 12.5%, repeated only when one section is split
NOTE_CHARS = 400  # a paragraph this short, right after a table, is its note
TABLE_ROWS = 40  # a longer table is split, repeating its headings

# Google's free limits, used to pace batch commands.
EMBED_PER_MINUTE = 100
EMBED_TOKENS_PER_MINUTE = 30_000
GENERATE_PER_MINUTE = 15
# 250,000 on Yatin's account (31 Dec 2026); paced below it. Matters only for paste all.
GENERATE_TOKENS_PER_MINUTE = 200_000
MARKER_PER_MINUTE = 15
MARKER_TOKENS_PER_MINUTE = 16_000
MARKER_TIMEOUT = 60

# Marking the exam (step 8).
PASS_MARK = 0.7
ROW_TRIES = 3  # a row that still ends in an error after this many runs no longer holds a run open

DECIDE_TIMEOUT = 5
CALL_TIMEOUT = 20

ROOT = Path(__file__).resolve().parents[2]
DOCUMENTS = ROOT / "documents"
BRANCHES = ("Lakeside", "Hilltop", "Riverside", "Old Town")


def data_dir() -> Path:
    return Path(os.environ.get("APP_DATA_DIR") or ROOT / "data")


def fake_ai() -> bool:
    return os.environ.get("APP_FAKE_AI") == "1"


def today() -> date:
    pretend = os.environ.get("APP_TODAY")
    return date.fromisoformat(pretend) if pretend else date.today()
