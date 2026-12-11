# Context for Claude Code

Goal: a personal, open source, free tool that helps a job seeker decide whether to apply for a job.
The user may be new to Python. Explain changes in plain language and make the changes yourself.

Layout: app.py (Streamlit), analyzer/ (inputs, matching, research, verify, store, llm), tests/.
Tests: `.venv/bin/python -m unittest discover tests`
Model: a local model served by Ollama. The default name is set in analyzer/llm.py (env var JOB_MODEL overrides it).

Rules:
- No paid services. Resume text never leaves the user's machine.
- Code computes scores and verdicts; the model never does.
- Facts and salary figures need a quote found in a fetched source.
- Do not scrape LinkedIn.

Known quirks:
- Ollama's forced-JSON `format` sometimes truncates answers (llm.py falls back to plain JSON).
- ddgs sometimes returns "no results" (research.py retries).
- Salary research can come back empty.

Ideas next: cache company research, skip repeat jobs, compare history, tune prompts on real job postings.
