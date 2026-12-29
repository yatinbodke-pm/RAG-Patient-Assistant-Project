#!/usr/bin/env bash
# Before a file edit: the lock file is changed only by make install.
file=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["tool_input"].get("file_path", ""))')
if [ "$(basename "$file")" = "uv.lock" ]; then
  echo "Lock file: change versions in pyproject.toml, then run make install." >&2
  exit 2
fi
