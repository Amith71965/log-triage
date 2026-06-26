# log-triage

AI-powered log anomaly detector. Reads raw system logs, routes through local Gemma, outputs structured JSON per anomaly.

## Setup

```bash
# 1. Install Ollama and pull the model
ollama pull gemma2:2b

# 2. Install Python dependency
pip install ollama

# 3. Run on default log file
python main.py

# 4. Run on a custom log file
python main.py data/sample_500kb_organizer.log
```

## Output

Results are written to `output/results.json`:
```json
[
  {
    "service_name": "sshd",
    "timestamp": "Jun 14 15:16:02",
    "error_severity": "CRITICAL",
    "suggested_remediation": "Block IP 218.188.2.4, rotate root credentials"
  }
]
```

## Data

| File | Description |
|---|---|
| `data/Linux_2k.log` | Primary test input — 2000 real Linux syslog lines |
| `data/sample_500kb_organizer.log` | 500KB sample for organizer distribution to students |
