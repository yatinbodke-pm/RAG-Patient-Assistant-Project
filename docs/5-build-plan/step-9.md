# Step 9: Improve and compare (risk: Normal; release 2 done)

- **S9.1** As the owner, I want to see two runs side by side, so that I know if a fix helped. (PRD-S5)
  - AC9.1.1 Given two judged runs, when I compare them, then I see each measure before and after, the settings that differ, and the questions that got better or worse.
  - AC9.1.2 Given more than one setting differs, when I compare them, then it warns "More than one thing changed". A changed prompt counts as a changed setting.
- **S9.2** As the owner, I want fixes tried one at a time, so that I know which one worked.
  - AC9.2.1 Given the baseline failures, when a fix is tried, then `docs/experiments.md` gets one row: idea, why, change, before, after, kept or dropped.
  - AC9.2.2 Given a fix raises the main score but breaks R4, R5 or R8, when it is judged, then it is dropped.
- **S9.3** As a reviewer, I want RAG compared with pasting all documents, so that the choice is proven.
  - AC9.3.1 Given `make exam mode=paste-all name=paste-all`, when it runs, then the same practice questions are answered with every document in the prompt, and score, seconds and tokens are recorded.
- **Try at least 3 fixes** (from the failures, such as chunk size, cut-off, answer instructions, safety thresholds). Then one hidden run, reported even if it is lower.
- **Before paste-all:** read the Flash-Lite tokens-a-minute limit on Yatin's account. Each question carries roughly 45,000 tokens (estimate).
- **Mechanism:** paste-all skips search and the cut-off, and gives the model every chunk, labelled C1 to Cn. Source checks work as usual. The top-5 measure shows "not applicable". The marker gets only the cited chunks and the expected passage, to stay inside its token limit.
- **Files:** create `docs/experiments.md`, `src/exam/compare.py`, `tests/unit/test_compare.py`; change `app/exam_app.py`, `runner.py`, `marker.py`, `chat.py`, `answer.py` (paste-all mode, exam only), `config.py`, `Makefile`, and the setting or prompt each fix changes.
- **Data changes:** a chunking fix rebuilds the index with `make prepare`.
- **Tests:** `test_ac9_1_1`, `test_ac9_1_2`, `test_ac9_3_1`. AC9.2.x are checked by reading the log.
