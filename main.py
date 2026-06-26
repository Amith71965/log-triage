import json
import re
import sys
from pathlib import Path

import ollama

LOG_FILE = "data/Linux_2k.log"
OUTPUT_FILE = "output/results.json"
BATCH_SIZE = 50
MODEL = "gemma2:2b"

SYSTEM_PROMPT = """You are a log analysis engine. I will give you raw system log lines.
Your job: identify the single most critical anomaly or error in these lines.
Return ONLY a JSON object with exactly these 4 fields, nothing else, no explanation:
{
  "service_name": "<the service or process that caused the error>",
  "timestamp": "<exact timestamp from the log line>",
  "error_severity": "<one of: INFO, WARNING, ERROR, CRITICAL>",
  "suggested_remediation": "<one concrete action to fix this>"
}
If there is no anomaly, return: {"service_name": null, "timestamp": null, "error_severity": null, "suggested_remediation": null}"""


def query_gemma(log_chunk: str, retry: bool = False) -> dict | None:
    prompt_suffix = "\n\nCRITICAL: Output raw JSON only. No markdown. No explanation." if retry else ""
    response = ollama.chat(
        model=MODEL,
        messages=[{
            "role": "user",
            "content": f"{SYSTEM_PROMPT}{prompt_suffix}\n\nLOG LINES:\n{log_chunk}"
        }]
    )
    raw = response["message"]["content"].strip()

    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if not match:
        return query_gemma(log_chunk, retry=True) if not retry else None

    try:
        parsed = json.loads(match.group())
    except json.JSONDecodeError:
        return query_gemma(log_chunk, retry=True) if not retry else None

    if parsed.get("error_severity") is None:
        return None
    return parsed


def run_pipeline(log_file: str):
    lines = Path(log_file).read_text().splitlines()
    results = []
    skipped = 0
    total_batches = (len(lines) + BATCH_SIZE - 1) // BATCH_SIZE

    Path("output").mkdir(exist_ok=True)
    print(f"Processing {len(lines)} log lines in {total_batches} batches...\n")

    try:
        for i in range(0, len(lines), BATCH_SIZE):
            batch = lines[i:i + BATCH_SIZE]
            batch_num = i // BATCH_SIZE + 1
            print(f"[Batch {batch_num}/{total_batches}] Processing lines {i+1}–{i+len(batch)}...")

            result = query_gemma("\n".join(batch))
            if result:
                results.append(result)
                # Write incrementally — never lose progress on Ctrl+C
                Path(OUTPUT_FILE).write_text(json.dumps(results, indent=2))
                print(f"  → FOUND: [{result['error_severity']}] {result['service_name']} — {result['suggested_remediation']}")
            else:
                skipped += 1
                print(f"  → No anomaly detected, skipping.")
    except KeyboardInterrupt:
        print(f"\n\nStopped early. Progress saved.")

    print(f"\nDone. {len(results)} anomalies found, {skipped} batches skipped.")
    print(f"Output written to {OUTPUT_FILE}")


if __name__ == "__main__":
    log_path = sys.argv[1] if len(sys.argv) > 1 else LOG_FILE
    if not Path(log_path).exists():
        print(f"Error: Log file not found at '{log_path}'")
        sys.exit(1)
    run_pipeline(log_path)
