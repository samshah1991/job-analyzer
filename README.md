# Job Analyzer

Personal tool: job description + your resume gives a match score, an Apply / Maybe / Skip
verdict, company notes and salary figures with sources. Runs on your Mac with a free local model.

## First time
1. Install Ollama (https://ollama.com/download) and open it.
2. Open Terminal, type `cd ` (with a space), drag this folder in, press Enter.
3. Run `bash setup.command` (downloads about 8 GB for the model, plus libraries).

## Every time
Run `bash run.command` in the same folder. Your browser opens the tool. Ctrl+C stops it.

## Privacy
The resume is read by the model on your laptop. Web searches contain the company name, role
and location. History (including short quotes from your resume) is in `data/history.db`.
Delete that file to clear it. Do not commit it.

## Optional: Adzuna salary chart
Get free keys at https://developer.adzuna.com, then before running:

    export ADZUNA_APP_ID=your_id
    export ADZUNA_APP_KEY=your_key

## If something goes wrong
- "Cannot reach Ollama": open the Ollama app.
- Model error or very slow: close heavy apps, or `ollama pull gemma4:e4b` and run
  `JOB_MODEL=gemma4:e4b bash run.command`.
- Link cannot be read: paste the job text.
- Empty company research: free search may be rate-limited. Try again later.

## Score
Must-haves 60, experience 20, nice-to-haves 10, domain fit 10. Verdict rules are in
`analyzer/matching.py`. It is a fit estimate, not a chance of being selected.
