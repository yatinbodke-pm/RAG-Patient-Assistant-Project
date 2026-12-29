# Step 3: Prepare and search the documents (risk: High, data model)

- **S3.1** As the owner, I want documents split and stored with their labels, so that the right passage can be found.
  - AC3.1.1 Given a read PDF, when it is chunked, then chunks follow its sections and never mix two, hold at most 500 tokens (characters ÷ 4), overlap by 10 to 15% only inside a long section, and never split a table. A table may pass 500 tokens, up to 40 rows. A small-print note stays in the same chunk as its table. A rule and its exception on the next page (AC2.4.10) stay in the same chunk. The heading is embedded with the text.
  - AC3.1.2 Given any chunk, when I look at it, then it carries all labels from the register, its chapter, its section and its page.
  - AC3.1.3 Given an edited PDF, when I run `make prepare`, then its old chunks are gone, only changed text is sent to Google, and the summary says how many were added, removed and unchanged. A change only in a label or page is updated without calling Google.
  - AC3.1.4 Given Google fails halfway, when `make prepare` stops, then the previous index still works and running it again continues.
  - AC3.1.5 Given `make docs-check` would fail, when I run `make prepare`, then it shows the same problem, calls nothing, and the old index still works.
- **S3.2** As the owner, I want to see what a search finds, so that I can judge it before any AI answers.
  - AC3.2.1 Given a prepared index, when I run `make search q="fasting before sugar test"`, then I see 5 chunks, best first, with PDF title, chapter, section, page and similarity.
  - AC3.2.2 Given no index, when I search, then it says "The documents aren't ready yet. Run make prepare first."
  - AC3.2.3 Given the 8 covered starter questions, when I search, then the needed passage is in the top 5 for at least 7. A passage counts only if it comes from the right PDF (so the right version), chapter and section, because the old and new blood guides share many sentences. Set `MIN_SIMILARITY` from these scores and note why in `config.py`.
- **Files:** create `src/assistant/{chunking,store,prepare,search}.py`, `tests/unit/test_chunking.py`, `tests/integration/{test_prepare,test_search}.py`; change `ai.py`, `fake_ai.py`, `schema.py`, `config.py`, `Makefile`. `prepare` accepts another folder and register, as the checker does.
- **Data changes:** creates the `clinic_chunks` collection. New chunks are embedded first and swapped in only when all are ready. The index can always be rebuilt from `documents/`. About 300 to 350 chunks (estimate): a full rebuild takes about 4 minutes, and 2 a day fit the free limit of 1,000.
- **Tests:** `test_ac3_1_1` to `test_ac3_1_5`, `test_ac3_2_1`, `test_ac3_2_2`; AC3.2.3 is live.

## Settled in the build (29 Dec 2026)
- The 10 PDFs give 200 sections, none over 500 tokens, so one section is one chunk. A full rebuild takes under 2 minutes; the free limit of 1,000 a day allows about 5.
- The stand-in has its own cut-off (0.10), and the `prepared_index` fixture builds a temporary index.
- `content_hash` covers the model name the AI object reports (`fake` for the stand-in), the dimensions and the embedded text. An index made by another model counts as not ready.
- The swap: each vector is saved at once in `clinic_chunks_new`; then live is renamed to `clinic_chunks_old`, new to live, and old is deleted. The next run repairs a stop in between.
- `MIN_SIMILARITY` is 0.65, from real scores (see `config.py`).
- `make search-check` runs AC3.2.3. Step 6's live chat is `make chat-check`.
- A table over 40 rows is split with its headings repeated; a paragraph over 500 tokens is split between sentences.
- `ai.make_ai()` picks the real AI or the stand-in. Batch embedding is paced in `ai.py`.
- Extra files: `scripts/check_search.py`, `tests/unit/test_ai.py`, `tests/conftest.py`, `README.md`.
