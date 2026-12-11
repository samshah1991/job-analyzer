#!/bin/bash
cd "$(dirname "$0")"
if [ ! -x .venv/bin/streamlit ]; then echo "Run: bash setup.command"; exit 1; fi
# caffeinate stops the Mac idle-sleeping in the middle of a long analysis.
exec caffeinate -i .venv/bin/streamlit run app.py --server.address localhost --browser.gatherUsageStats false
