"""Stage 3: self-verification + confidence-based cloud escalation.

Cheap, confident, low-severity findings pass through untouched. Anything that is
high-severity OR low-confidence gets a second opinion from a critic model. If a cloud
model is configured we escalate the hard cases to it (bigger model = better judgment);
otherwise we self-verify on the local model."""
from . import config, prompts
from .llm import chat_cloud, chat_local, parse_json


def _needs_review(anomaly: dict) -> bool:
    return (
        anomaly["error_severity"] in config.ESCALATE_SEVERITIES
        or anomaly["confidence"] < config.CONFIDENCE_THRESHOLD
    )


def _critic(anomaly: dict) -> tuple[dict | None, str]:
    """Run the critic. Returns (verdict_or_None, reviewer_label)."""
    payload = (
        f"FINDING:\n"
        f"service_name: {anomaly['service_name']}\n"
        f"error_severity: {anomaly['error_severity']}\n"
        f"evidence: {anomaly.get('evidence', '')}\n"
        f"suggested_remediation: {anomaly.get('suggested_remediation', '')}"
    )
    # Prefer cloud for the hard cases; fall back to local self-verification.
    raw = chat_cloud(prompts.VERIFY_PROMPT, payload)
    reviewer = "cloud"
    if raw is None:
        raw = chat_local(prompts.VERIFY_PROMPT, payload)
        reviewer = "local"
    return parse_json(raw), reviewer


def verify_anomalies(anomalies: list[dict]) -> list[dict]:
    """Filter and enrich anomalies through the verification stage."""
    verified: list[dict] = []
    for a in anomalies:
        if not _needs_review(a):
            a["review"] = "auto-approved"
            verified.append(a)
            continue

        verdict, reviewer = _critic(a)
        if verdict is None:
            # Couldn't get a verdict — keep it but flag as unreviewed.
            a["review"] = f"{reviewer}-inconclusive"
            verified.append(a)
            continue

        if verdict.get("verified") is False:
            print(f"    [{reviewer} rejected] {a['service_name']}: {verdict.get('reason', '')}")
            continue  # drop false positives

        # Apply the critic's corrections.
        if str(verdict.get("error_severity", "")).upper() in {"INFO", "WARNING", "ERROR", "CRITICAL"}:
            a["error_severity"] = verdict["error_severity"].upper()
        a["confidence"] = float(verdict.get("confidence", a["confidence"]))
        a["review"] = f"{reviewer}-verified"
        verified.append(a)
    return verified
