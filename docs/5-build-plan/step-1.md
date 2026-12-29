# Step 1: Set up the project and prove the models work (risk: Normal)

- **S1.1** As a patient, I want to see that this is a demo, so that I don't enter personal details.
  - AC1.1.1 Given the app is open, when the page loads, then M-NOTICE and M-GREETING show, with a box saying "Type your question here".
  - AC1.1.2 Given a 375-pixel-wide phone screen, when the page loads, then M-NOTICE is visible without scrolling and nothing scrolls sideways.
- **S1.2** As the owner, I want to know every chosen model works with my key, so that later steps don't fail on a model.
  - AC1.2.1 Given a valid key in `.env`, when I run `make models`, then one line per job shows "OK" or "FAIL" with the reason: answer (JSON reply), safety (a probability from 0 to 1), embeddings (768 numbers), marker (JSON reply through DeepEval's Gemini class). The safety line also shows its seconds.
  - AC1.2.2 Given Gemma fails the JSON check, when `make models` ends, then it also tests `gemini-3.1-flash-lite` and says "Use the backup marker". Record the result in ADR-002.
  - AC1.2.3 Given no key, when I run `make models`, then it says "No key found. Add GEMINI_API_KEY to .env" and calls nothing.
- **S1.3** As the owner, I want one command that checks everything, so that I can trust each step.
  - AC1.3.1 Given a fresh copy of the project, when I run `make install` then `make check`, then lint, types, tests and one browser test pass with no key.
  - AC1.3.2 Given an edit to `uv.lock` by Claude, when the hook runs, then the edit is blocked with the hook's message.
- **Settled in the build:** Figtree 400/600/700 in `app/static/` with static serving; a panel inside a panel works in Streamlit 1.69 (`st.expander` in `st.expander`); error details, Deploy button, developer menu and email prompt are off; `.env` loads only for `make dev` and `make models`; `.env.*` (except the sample) and `.deepeval/` are ignored; DeepEval cannot read `.env` or report usage; `make test` runs unit and integration tests only. ADR-002 is in the file list (AC1.2.2). The marker check reaches Google through DeepEval, outside `ai.py`. A daily limit is told from a minute limit by Google's quota name in the error (not yet seen live).
- **Key:** make it in AI Studio under "Project 2", the Google project whose free limits we read.
- **Files:** create `docs/tasks/step-1.md`, `app/static/*`, `.claude/launch.json`, `pyproject.toml`, `uv.lock`, `.python-version`, `Makefile`, `.gitignore` (`.env`, `data/`, caches), `.env.example`, `README.md`, `.streamlit/config.toml`, `.claude/settings.json`, `.claude/hooks/format.sh`, `.claude/hooks/block-lock.sh`, `app/chat_app.py`, `src/assistant/{__init__,config,messages,schema,ai,fake_ai}.py`, `scripts/check_models.py`, `tests/conftest.py`, `tests/unit/{test_config,test_messages,test_ai,test_check_models,test_hooks}.py`, `tests/integration/test_chat_screen.py`, `tests/e2e/test_journeys.py`. Start git; offer a private GitHub copy (Yatin's OK first).
- **Data changes:** none.
- **Tests:** `test_ac1_1_1`, `test_ac1_1_2` (browser), `test_ac1_2_2`, `test_ac1_2_3`, `test_ac1_3_2`; AI interface retries and `AiUnavailable`; every fixed message matches the table above. AC1.2.1 and AC1.3.1 are run by hand and the output kept in the report.
- **Yatin does:** create a key in AI Studio (Project 2) and paste it into `.env`.
