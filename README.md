# log-triage

AI-powered log triage. Reads raw system logs, routes them through a local Gemma model,
and produces a structured **incident report** — not just a flat list of errors.

Two implementations, on purpose:

| Script | What it is | Use |
|---|---|---|
| `main.py` | **Baseline** — one Gemma call per batch, single anomaly each | the simple version |
| `pipeline.py` | **Agentic pipeline** — multi-anomaly extract → verify/escalate → correlate | the real project |

## The agentic pipeline

```
Stage 1  EXTRACT     each batch → a LIST of every anomaly (not just one)
Stage 3  VERIFY      high-severity / low-confidence findings get a second
                     opinion — escalated to cloud Gemma if configured,
                     otherwise self-verified locally. False positives dropped.
Stage 2  CORRELATE   all surviving events → a few deduplicated INCIDENTS
                     ("247 failed logins from 5 IPs = one brute-force attack")
Stage 4  EVALUATE    score detection against Loghub ground-truth (evaluate.py)
```

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
ollama pull gemma2:2b          # local model must be running

cp .env.example .env           # optional: add a cloud key for Stage 3 escalation
```

## Run

```bash
# Full agentic pipeline (writes output/anomalies.json + output/incidents.json)
python pipeline.py

# On any other log file
python pipeline.py data/sample_500kb_organizer.log

# Score it against ground truth
python evaluate.py

# Baseline, for comparison
python main.py
```

## Cloud escalation (Stage 3)

Optional. Set `CLOUD_API_KEY` in `.env` (any OpenAI-compatible endpoint — OpenRouter,
Google AI Studio's OpenAI-compat URL, etc.). When enabled, only the hard cases
(CRITICAL / low-confidence) are escalated to the larger cloud Gemma; the local 2B
handles the easy majority. With no key set, the pipeline self-verifies locally.

## Data

| File | Description |
|---|---|
| `data/Linux_2k.log` | Primary input — 2000 real Linux syslog lines |
| `data/sample_500kb_organizer.log` | 500KB sample for organizer distribution |
| `data/Linux_2k_structured.csv` | Loghub ground truth (event templates) for `evaluate.py` |
