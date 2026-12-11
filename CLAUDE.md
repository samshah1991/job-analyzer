# Context for Claude Code
Owner: job seeker in India, very basic Python. Explain in plain language and make the changes yourself.
Goal: personal, open source, free tool to decide whether to apply for a job.
Machine: MacBook Pro M3 Pro, 18 GB. Model: gemma4:12b via Ollama.

Layout: app.py (Streamlit), analyzer/ (inputs, matching, research, verify, store, llm), tests/.
Tests: `.venv/bin/python -m unittest discover tests`

Rules:
- No paid services. Resume text never leaves the laptop.
- Code computes scores and verdicts; the model never does.
- Facts and salary figures need a quote found in a fetched source.
- Do not scrape LinkedIn.

Status (3 Dec 2026): run end to end with Ollama, Streamlit, ddgs and trafilatura on a made-up
resume. Python comes from uv (no Apple developer tools on this Mac).
Known quirks: Ollama's forced-JSON `format` sometimes truncates answers (llm.py falls back to
plain JSON); ddgs randomly returns "no results" (research.py retries); salary research can
still come back empty. Not yet tried with a real job link or the Adzuna keys.

Ideas next: cache company research, skip repeat jobs, compare history, tune prompts on 10 real jobs.
