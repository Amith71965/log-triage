# Log Triage Pipeline — Hackathon Execution Plan
**Track 2: Raw Log Triage Pipeline (Log-to-JSON)**
**Duration: 5 Hours Strict**

---

## Goal
Build a Python script that reads raw system logs, sends them through a local Gemma model via Ollama, and outputs a strictly validated JSON object per anomaly:
```json
{
  "service_name": "sshd",
  "timestamp": "Jun 14 15:16:02",
  "error_severity": "CRITICAL",
  "suggested_remediation": "Block IP 218.188.2.4, rotate root credentials"
}
```

---

## Timeline

### Hour 0:00 – 0:30 | Setup & Validation
- [ ] Verify Ollama is running: `ollama run gemma2:2b`
- [ ] Confirm `data/Linux_2k.log` is present
- [ ] Run `head -50 data/Linux_2k.log` to eyeball the format
- [ ] Send one manual test prompt to Gemma in terminal — confirm JSON response

### Hour 0:30 – 2:00 | Prompt Engineering (CRITICAL — do not rush this)
- [ ] Write system prompt: instructs Gemma to return ONLY JSON, no filler text
- [ ] Test on 5–10 manually selected log lines (mix of noisy and error lines)
- [ ] Iterate prompt until JSON output is consistent across all test cases
- [ ] Lock the final prompt — do not change it after this phase

### Hour 2:00 – 4:00 | Script Construction
- [ ] Read `Linux_2k.log` in batches (e.g., 20 lines at a time)
- [ ] Pass each batch to Gemma via `ollama` Python library or subprocess
- [ ] Run `json.loads()` on each response to validate
- [ ] Write valid results to `output/results.json`
- [ ] Print live output to terminal during execution

### Hour 4:00 – 5:00 | Edge Case Hardening
- [ ] Test on `sample_500kb_organizer.log` (unseen data simulation)
- [ ] Handle: Gemma adds filler → strip with regex before `json.loads()`
- [ ] Handle: invalid JSON → retry once with stricter prompt
- [ ] Handle: no anomaly in batch → skip gracefully, log skipped count
- [ ] Final repo cleanup, push, done

---

## Files
| File | Purpose |
|---|---|
| `main.py` | Core pipeline script |
| `prompt.txt` | System prompt for Gemma (tuned in Phase 2) |
| `data/Linux_2k.log` | Primary test input (2000 lines, ~216KB) |
| `data/sample_500kb_organizer.log` | Organizer share file (500KB, for student distribution) |
| `output/results.json` | Final structured output |
| `requirements.txt` | Python dependencies |

---

## The One Rule
**Do not write the script until the prompt is stable.** Everything depends on Gemma's output format. A bad prompt means broken JSON at every step.
