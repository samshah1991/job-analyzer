#!/bin/bash
# One-time setup on macOS.
set -e
cd "$(dirname "$0")"
if ! command -v ollama >/dev/null; then
  echo "Install Ollama first from https://ollama.com/download, open it, then run this again."
  exit 1
fi
# Prefer uv: it brings its own Python. A fresh Mac's python3 is only a placeholder.
UV="$(command -v uv || true)"
if [ -z "$UV" ] && [ -x "$HOME/.local/bin/uv" ]; then UV="$HOME/.local/bin/uv"; fi
if [ -n "$UV" ]; then
  [ -x .venv/bin/python ] || "$UV" venv --python 3.12 --seed .venv
  "$UV" pip install --python .venv/bin/python -r requirements.txt
else
  if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    echo "Install Python 3.10 or newer from https://www.python.org/downloads/ and run this again."
    exit 1
  fi
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi
.venv/bin/playwright install chromium
ollama pull gemma4:12b
echo "Setup finished. Now run: bash run.command"
