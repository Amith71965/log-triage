"""Stage 4: evaluate extraction against Loghub's structured ground truth.

HONEST FRAMING: Loghub labels each line with an *event template*, not an
"anomaly" flag. So we derive a proxy ground truth: a line is "anomalous" if its
event template contains failure/error keywords. We then score the pipeline at the
BATCH level (the unit the tool actually reports on): did we flag a batch that truly
contained an anomalous event, and did we catch every batch that had one?

Run AFTER pipeline.py (it reads output/anomalies.json).

    python evaluate.py
"""
import csv
import json

from triage import config

# Keywords that mark an event template as a genuine problem.
ANOMALY_KEYWORDS = (
    "fail", "error", "abnormal", "disabled", "denied", "unable", "refused",
    "invalid", "illegal", "corrupt", "panic", "fault", "alert", "abort", "timeout",
)


def _template_is_anomalous(template: str) -> bool:
    t = template.lower()
    return any(kw in t for kw in ANOMALY_KEYWORDS)


def load_ground_truth_batches() -> set[int]:
    """Return the set of batch numbers that truly contain >=1 anomalous line."""
    positive_batches: set[int] = set()
    with config.GROUND_TRUTH_CSV.open() as f:
        for row in csv.DictReader(f):
            if _template_is_anomalous(row["EventTemplate"]):
                line_id = int(row["LineId"])
                batch = (line_id - 1) // config.BATCH_SIZE + 1
                positive_batches.add(batch)
    return positive_batches


def load_predicted_batches() -> tuple[set[int], int]:
    """Return (batches the pipeline flagged, total batches in the log)."""
    anomalies = json.loads(config.ANOMALIES_FILE.read_text())
    predicted = {a["source_batch"] for a in anomalies if "source_batch" in a}
    total_lines = len(config.LOG_FILE.read_text().splitlines())
    total_batches = (total_lines + config.BATCH_SIZE - 1) // config.BATCH_SIZE
    return predicted, total_batches


def main():
    if not config.ANOMALIES_FILE.exists():
        print("Run pipeline.py first — output/anomalies.json not found.")
        return

    truth = load_ground_truth_batches()
    predicted, total = load_predicted_batches()
    all_batches = set(range(1, total + 1))

    tp = len(predicted & truth)
    fp = len(predicted - truth)
    fn = len(truth - predicted)
    tn = len(all_batches - predicted - truth)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    print("=" * 60)
    print("BATCH-LEVEL ANOMALY DETECTION  (proxy ground truth)")
    print("=" * 60)
    print(f"Batch size           : {config.BATCH_SIZE} lines")
    print(f"Total batches        : {total}")
    print(f"Truly anomalous      : {len(truth)}")
    print(f"Flagged by pipeline  : {len(predicted)}")
    print("-" * 60)
    print(f"True Positives  : {tp}")
    print(f"False Positives : {fp}")
    print(f"False Negatives : {fn}")
    print(f"True Negatives  : {tn}")
    print("-" * 60)
    print(f"Precision : {precision:.2%}")
    print(f"Recall    : {recall:.2%}")
    print(f"F1 Score  : {f1:.2%}")
    print("=" * 60)
    print("Note: ground truth is a keyword-derived proxy over Loghub event")
    print("templates, scored at batch granularity. See evaluate.py docstring.")


if __name__ == "__main__":
    main()
