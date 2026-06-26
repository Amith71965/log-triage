"""Central configuration. Reads .env if present; everything has a safe default."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Paths ---
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"

LOG_FILE = DATA_DIR / "Linux_2k.log"
GROUND_TRUTH_CSV = DATA_DIR / "Linux_2k_structured.csv"

ANOMALIES_FILE = OUTPUT_DIR / "anomalies.json"   # Stage 1+3 raw events
INCIDENTS_FILE = OUTPUT_DIR / "incidents.json"   # Stage 2 correlated incidents

# --- Models ---
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "gemma2:2b")

# Cloud escalation (OpenAI-compatible Chat Completions endpoint).
# Defaults to Google AI Studio's OpenAI-compat endpoint with Gemma 4.
# If CLOUD_API_KEY is unset, escalation is skipped gracefully.
CLOUD_API_KEY = os.getenv("CLOUD_API_KEY", "")
CLOUD_BASE_URL = os.getenv("CLOUD_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
CLOUD_MODEL = os.getenv("CLOUD_MODEL", "gemma-4-31b-it")

# --- Pipeline tuning ---
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "50"))

# An anomaly is sent for verification/escalation if it is high-severity
# OR the extractor was not confident about it.
ESCALATE_SEVERITIES = {"CRITICAL", "ERROR"}
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))

CLOUD_ENABLED = bool(CLOUD_API_KEY)
