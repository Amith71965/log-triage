"""Stage 1 (MAP): extract ALL anomalies from each batch of log lines."""
from . import config, prompts
from .llm import chat_local, parse_json

_VALID_SEVERITIES = {"INFO", "WARNING", "ERROR", "CRITICAL"}


def _clean(anomaly: dict, batch_num: int) -> dict | None:
    """Validate and normalize one anomaly object from the model."""
    if not isinstance(anomaly, dict) or "service_name" not in anomaly:
        return None
    sev = str(anomaly.get("error_severity", "")).upper()
    anomaly["error_severity"] = sev if sev in _VALID_SEVERITIES else "WARNING"
    try:
        anomaly["confidence"] = float(anomaly.get("confidence", 0.5))
    except (TypeError, ValueError):
        anomaly["confidence"] = 0.5
    anomaly["source_batch"] = batch_num
    return anomaly


def extract_batch(log_chunk: str, batch_num: int) -> list[dict]:
    """Return a list of anomaly dicts for one batch (possibly empty)."""
    raw = chat_local(prompts.EXTRACT_PROMPT, f"LOG LINES:\n{log_chunk}")
    parsed = parse_json(raw)

    if parsed is None:
        return []
    # The model should return a list; tolerate a single object too.
    if isinstance(parsed, dict):
        parsed = [parsed]
    if not isinstance(parsed, list):
        return []

    cleaned = [_clean(a, batch_num) for a in parsed]
    return [a for a in cleaned if a is not None]


def iter_batches(log_file=config.LOG_FILE, batch_size=config.BATCH_SIZE):
    """Yield (batch_num, total_batches, joined_lines) for the log file."""
    lines = log_file.read_text().splitlines()
    total = (len(lines) + batch_size - 1) // batch_size
    for i in range(0, len(lines), batch_size):
        yield (i // batch_size + 1, total, "\n".join(lines[i : i + batch_size]))
