"""
Simple JSON-based store for:
- Historical overrides (admin can correct scraped data)
- Prediction log (for future learning)
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

DATA_DIR = Path(__file__).parent.parent / "data"
HISTORICAL_FILE = DATA_DIR / "historical_overrides.json"
PREDICTIONS_FILE = DATA_DIR / "predictions_log.json"


def _ensure_files():
    DATA_DIR.mkdir(exist_ok=True)
    if not HISTORICAL_FILE.exists():
        HISTORICAL_FILE.write_text("{}")
    if not PREDICTIONS_FILE.exists():
        PREDICTIONS_FILE.write_text("[]")


def get_override(matchup_key: str) -> Optional[List[float]]:
    """Return list of totals if admin has overridden this matchup."""
    _ensure_files()
    data = json.loads(HISTORICAL_FILE.read_text())
    entry = data.get(matchup_key)
    if entry is None:
        return None
    if isinstance(entry, dict):
        return entry.get("totals")
    return entry


def set_override(matchup_key: str, totals: List[float], note: str = "") -> None:
    _ensure_files()
    data = json.loads(HISTORICAL_FILE.read_text())
    data[matchup_key] = {
        "totals": totals,
        "note": note,
        "updated_at": datetime.utcnow().isoformat(),
    }
    HISTORICAL_FILE.write_text(json.dumps(data, indent=2))


def log_prediction(
    matchup: str,
    line: float,
    over_pct: float,
    under_pct: float,
    lean: str,
    n: int,
    avg_total: float,
) -> None:
    """Log a prediction so we can later compare to actual result and learn."""
    _ensure_files()
    log = json.loads(PREDICTIONS_FILE.read_text())
    log.append({
        "id": len(log) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "matchup": matchup,
        "line": line,
        "over_pct": over_pct,
        "under_pct": under_pct,
        "lean": lean,
        "n": n,
        "avg_total": avg_total,
        "actual_total": None,
        "correct": None,
    })
    PREDICTIONS_FILE.write_text(json.dumps(log, indent=2))


def get_prediction_log() -> List[Dict[str, Any]]:
    _ensure_files()
    return json.loads(PREDICTIONS_FILE.read_text())


def update_prediction_result(pred_id: int, actual_total: float) -> bool:
    """Mark the actual final total for a logged prediction and set correct flag."""
    _ensure_files()
    log = json.loads(PREDICTIONS_FILE.read_text())
    for entry in log:
        if entry.get("id") == pred_id:
            entry["actual_total"] = actual_total
            line = entry.get("line", 0)
            lean = entry.get("lean", "")
            if lean == "Over":
                entry["correct"] = actual_total > line
            elif lean == "Under":
                entry["correct"] = actual_total < line
            else:
                entry["correct"] = None
            PREDICTIONS_FILE.write_text(json.dumps(log, indent=2))
            return True
    return False
