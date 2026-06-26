"""Stage 2 (REDUCE): correlate raw anomaly events into a few incidents.

Two steps, for reliability on a small local model:
  1. Deterministically GROUP events in Python (by service). This guarantees a
     non-empty incident list even if the LLM misbehaves, and shrinks 300+ raw
     events down to a handful of groups.
  2. Ask Gemma to write a human narrative over the SMALL grouped summary. The
     full event list overflows a 2B context window (that is why correlation
     returned 0 incidents), so we never send it.
"""
import json
import re
from collections import defaultdict

from . import prompts
from .llm import chat_local, parse_json

_SEV_RANK = {"INFO": 0, "WARNING": 1, "ERROR": 2, "CRITICAL": 3}
_IP_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_USER_RE = re.compile(r"user[=\s]+(\w+)", re.IGNORECASE)
_SECURITY_SERVICES = {"sshd", "ftpd", "klogind", "sshd(pam_unix)"}


def _indicators(evidences: list[str]) -> list[str]:
    found: set[str] = set()
    for e in evidences:
        found.update(_IP_RE.findall(e))
        found.update(_USER_RE.findall(e))
    return sorted(found)[:8]


def _group(anomalies: list[dict]) -> list[dict]:
    """Collapse raw events into per-service groups, ranked by severity."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for a in anomalies:
        groups[a.get("service_name", "unknown")].append(a)

    summary = []
    for service, items in groups.items():
        top_sev = max(
            (i.get("error_severity", "WARNING") for i in items),
            key=lambda s: _SEV_RANK.get(s, 1),
        )
        evidences = [i.get("evidence", "") for i in items if i.get("evidence")]
        summary.append({
            "service_name": service,
            "severity": top_sev,
            "event_count": len(items),
            "indicators": _indicators(evidences),
            "sample_evidence": evidences[:3],
            "suggested_remediation": next(
                (i.get("suggested_remediation") for i in items if i.get("suggested_remediation")), ""
            ),
        })
    summary.sort(key=lambda g: (_SEV_RANK.get(g["severity"], 1), g["event_count"]), reverse=True)
    return summary


def _deterministic_incidents(summary: list[dict]) -> list[dict]:
    """A guaranteed, non-empty incident report built without the LLM."""
    incidents = []
    for g in summary:
        category = "security" if g["service_name"] in _SECURITY_SERVICES else "service"
        incidents.append({
            "title": f"{g['service_name']} — {g['event_count']} anomalous events",
            "category": category,
            "severity": g["severity"],
            "event_count": g["event_count"],
            "affected_services": [g["service_name"]],
            "indicators": g["indicators"],
            "summary": f"{g['event_count']} {g['severity']}-level events from {g['service_name']}.",
            "recommended_action": g["suggested_remediation"] or "Investigate the affected service logs.",
        })
    return incidents


def correlate(anomalies: list[dict]) -> list[dict]:
    """Roll up a flat list of anomalies into deduplicated incidents."""
    if not anomalies:
        return []

    summary = _group(anomalies)                 # small, safe payload
    fallback = _deterministic_incidents(summary)  # always non-empty

    # Try to upgrade to LLM-written narratives over the SMALL grouped summary.
    raw = chat_local(prompts.CORRELATE_PROMPT, f"ANOMALY GROUPS:\n{json.dumps(summary, indent=2)}")
    parsed = parse_json(raw)
    if isinstance(parsed, dict) and isinstance(parsed.get("incidents"), list) and parsed["incidents"]:
        return parsed["incidents"]
    if isinstance(parsed, list) and parsed:
        return parsed
    return fallback  # LLM produced nothing usable -> guaranteed deterministic report
