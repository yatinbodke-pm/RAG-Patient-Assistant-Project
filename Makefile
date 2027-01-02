ENV := $(if $(wildcard .env),--env-file .env,)

.PHONY: install dev models pdfs docs-check prepare search search-check starter chat-check lint typecheck test e2e check draft exam-screen exam exam-hidden

install:
	uv sync --locked
	uv run playwright install chromium

dev:
	uv run $(ENV) streamlit run app/chat_app.py --server.port 8501

draft:
	uv run $(ENV) python -m exam.draft

exam-screen:
	uv run $(ENV) streamlit run app/exam_app.py --server.port 8502

# name reaches the program exactly as typed, like q below.
override name := $(value name)
export name
override mode := $(value mode)
export mode
exam:
	@uv run $(ENV) python -m exam.runner

exam-hidden:
	@uv run $(ENV) python -m exam.runner hidden

models:
	uv run $(ENV) python scripts/check_models.py

pdfs:
	uv run python scripts/make_pdfs.py $(if $(doc),--doc $(doc))

docs-check:
	uv run python -m assistant.documents

prepare:
	uv run $(ENV) python -m assistant.prepare

# q reaches the program exactly as typed: make must not read "$" in a question as its own.
override q := $(value q)
export q
search:
	@uv run $(ENV) python -m assistant.search

chat-check:
	uv run $(ENV) python scripts/check_chat.py

starter:
	uv run $(ENV) python scripts/run_starter.py

search-check:
	uv run $(ENV) python scripts/check_search.py

lint:
	uv run ruff format --check .
	uv run ruff check .

typecheck:
	uv run mypy

test:
	uv run pytest tests/unit tests/integration -m "not live"

e2e:
	uv run pytest tests/e2e --browser chromium

check: lint typecheck test e2e

# DeepEval must not report usage or read .env by itself.
export DEEPEVAL_TELEMETRY_OPT_OUT := 1
export DEEPEVAL_DISABLE_DOTENV := 1
