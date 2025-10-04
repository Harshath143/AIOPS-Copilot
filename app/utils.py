# app/utils.py
import json
import logging
import statistics
from typing import Dict, Any, List
from app.config import LOGS_PATH

logger = logging.getLogger(__name__)

def load_json(path: str):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load JSON from %s: %s", path, e)
        return []

def compute_error_rate_zscore(logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute z-score of ERROR log counts per minute.
    Returns dict with z, mean, stdev, latest_min, latest_count, counts, minutes.
    """
    counts_by_min = {}
    for entry in logs:
        ts = entry.get("timestamp")
        level = entry.get("level", "").upper()
        if not ts:
            continue
        minute = ts[:16]  # YYYY-MM-DDTHH:MM
        if level == "ERROR":
            counts_by_min[minute] = counts_by_min.get(minute, 0) + 1
        else:
            counts_by_min.setdefault(minute, counts_by_min.get(minute, 0))

    minutes = sorted(counts_by_min.keys())
    if not minutes:
        return {"z": 0.0, "latest_min": None, "counts": []}

    counts = [counts_by_min[m] for m in minutes]
    mean = statistics.mean(counts)
    stdev = statistics.stdev(counts) if len(counts) > 1 else 0.0
    latest_count = counts[-1]
    z = (latest_count - mean) / stdev if stdev > 0 else 0.0

    return {
        "z": z,
        "mean": mean,
        "stdev": stdev,
        "latest_min": minutes[-1],
        "latest_count": latest_count,
        "counts": counts,
        "minutes": minutes,
    }
