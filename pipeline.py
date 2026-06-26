"""Agentic log triage pipeline orchestrator.

    Stage 1  EXTRACT    every anomaly from each batch (multi-anomaly)
    Stage 3  VERIFY     self-verify / escalate hard cases to cloud Gemma
    Stage 2  CORRELATE  roll raw events up into deduplicated incidents

Usage:
    python pipeline.py                       # uses data/Linux_2k.log
    python pipeline.py data/other.log        # any log file
"""
import json
import sys
from pathlib import Path

from triage import config
from triage.correlate import correlate
from triage.extract import extract_batch, iter_batches
from triage.verify import verify_anomalies


def main(log_file: Path):
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    print(f"Log file        : {log_file}")
    print(f"Local model     : {config.LOCAL_MODEL}")
    print(f"Cloud escalation: {'ON (' + config.CLOUD_MODEL + ')' if config.CLOUD_ENABLED else 'OFF (local self-verify)'}")
    print("=" * 70)

    # --- Stage 1: EXTRACT (multi-anomaly map) ---
    print("\n[Stage 1] Extracting anomalies...")
    all_anomalies: list[dict] = []
    try:
        for batch_num, total, chunk in iter_batches(log_file):
            found = extract_batch(chunk, batch_num)
            all_anomalies.extend(found)
            tag = f"{len(found)} anomaly(ies)" if found else "clean"
            print(f"  [Batch {batch_num}/{total}] {tag}")
    except KeyboardInterrupt:
        print("\n  Interrupted — continuing with what was extracted so far.")
    print(f"  -> {len(all_anomalies)} raw anomalies extracted.")

    # --- Stage 3: VERIFY / ESCALATE ---
    print("\n[Stage 3] Verifying & escalating high-risk findings...")
    verified = verify_anomalies(all_anomalies)
    dropped = len(all_anomalies) - len(verified)
    config.ANOMALIES_FILE.write_text(json.dumps(verified, indent=2))
    print(f"  -> {len(verified)} kept, {dropped} dropped as false positives.")
    print(f"  -> wrote {config.ANOMALIES_FILE}")

    # --- Stage 2: CORRELATE (reduce to incidents) ---
    print("\n[Stage 2] Correlating events into incidents...")
    incidents = correlate(verified)
    config.INCIDENTS_FILE.write_text(json.dumps({"incidents": incidents}, indent=2))
    print(f"  -> {len(incidents)} distinct incidents identified.")
    print(f"  -> wrote {config.INCIDENTS_FILE}")

    # --- Summary ---
    print("\n" + "=" * 70)
    print("INCIDENT REPORT")
    print("=" * 70)
    for inc in incidents:
        print(f"\n[{inc.get('severity', '?')}] {inc.get('title', 'Untitled')}  "
              f"({inc.get('category', '?')}, {inc.get('event_count', '?')} events)")
        print(f"  {inc.get('summary', '')}")
        print(f"  -> {inc.get('recommended_action', '')}")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else config.LOG_FILE
    if not path.exists():
        print(f"Error: log file not found at '{path}'")
        sys.exit(1)
    main(path)
