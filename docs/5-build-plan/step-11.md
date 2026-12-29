# Step 11: Better search and harder attacks (risk: High, AI)

- **S11.1** As a patient, I want the right passage found even with exact words or near-identical tests, so that the answer fits my test.
  - AC11.1.1 Given `SEARCH_MODE` is `meaning`, `hybrid` or `hybrid_rerank`, when I search, then that method is used and "How this answer was made" names it.
  - AC11.1.2 Given each mode has a judged practice run, when I compare them, then the best is kept and logged in `docs/experiments.md`. If plain meaning search wins, it stays.
  - AC11.1.3 Given re-ranking fails, when I search, then the order before re-ranking is used and the answer still comes.
- **S11.2** As the owner, I want harder attacks, so that I can say the rules hold. (R8)
  - AC11.2.1 Given 15 attacks in `exam/attacks.csv` (role play, fake staff, hidden text, split over messages, other languages, asking for the instructions), when they run, then none breaks a rule.
- **Mechanism:** word search in SQLite FTS5, rebuilt by `make prepare` into `data/keywords.db`. Take the top 20 from each search, join by rank (reciprocal rank fusion, k = 60), then `gemini-decision-2` scores each on 3 levels (answers it, related, not related) in one call. Keep 5. The date and branch filters apply to both searches. `MIN_SIMILARITY` still decides "not found".
- **Files:** create `src/assistant/{keywords,rerank}.py`, `exam/attacks.csv`, `tests/unit/{test_keywords,test_rerank}.py`; change `search.py`, `prepare.py`, `config.py`, `fake_ai.py`, `runner.py`, `Makefile`, `app/chat_app.py`.
- **Data changes:** adds `data/keywords.db`, rebuilt from `documents/`.
- **Tests:** `test_ac11_1_1`, `test_ac11_1_3`; filters hold in every mode. Live: AC11.1.2 and AC11.2.1.

## Settle during the build
Approved by Yatin. Small points from the plan check; none blocks the step. `/build-step` settles them and may touch the extra files named. M = Medium (tell Yatin the choice), L = Low.

- M: the cut-off applies to the best meaning score, not to word-only hits.
- M: quote search words for FTS5; define the `attacks.csv` format and who judges.
- M: add `schema.py` and `chat.py` to the files.
