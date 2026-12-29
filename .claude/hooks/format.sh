#!/usr/bin/env bash
# After a file edit: format and check the one changed Python file. Silent when clean.
file=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["tool_input"].get("file_path", ""))')
case "$file" in *.py) ;; *) exit 0 ;; esac
cd "$CLAUDE_PROJECT_DIR" || exit 0
uv run --quiet ruff format --quiet "$file" >&2
uv run --quiet ruff check --quiet "$file" >&2 || exit 2
