"""Stage 2 (REDUCE): correlate many raw anomaly events into a few incidents."""
import json

from . import prompts
from .llm import chat_local, parse_json


def correlate(anomalies: list[dict]) -> list[dict]:
    """Roll up a flat list of anomalies into deduplicated incidents."""
    if not anomalies:
        return []

    # Send a compact view to keep the prompt small and focused.
    compact = [
        {
            "service_name": a["service_name"],
            "error_severity": a["error_severity"],
            "evidence": a.get("evidence", ""),
        }
        for a in anomalies
    ]
    raw = chat_local(prompts.CORRELATE_PROMPT, f"ANOMALY EVENTS:\n{json.dumps(compact, indent=2)}")
    parsed = parse_json(raw)

    if isinstance(parsed, dict) and isinstance(parsed.get("incidents"), list):
        return parsed["incidents"]
    if isinstance(parsed, list):  # tolerate a bare array
        return parsed
    return []
