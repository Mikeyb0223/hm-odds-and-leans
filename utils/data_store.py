"""
Simple JSON-based store for:
- Historical overrides (admin can correct scraped data)
- Prediction log (for future learning)
- Daily update metadata

Made resilient for Streamlit Cloud (write failures are caught gracefully).
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, date, timezone

# Prefer a writable location. On Streamlit Cloud the repo is mostly read-only,
# so we fall back gracefully.
DATA_DIR = Path(__file__).parent.parent / "data"
HISTORICAL_FILE = DATA_DIR / "historical_overrides.json"
PREDICTIONS_FILE = DATA_DIR / "predictions_log.json"
META_FILE = DATA_DIR / "app_meta.json"
SLATE_FILE = DATA_DIR / "current_slate.json"
SLATE_RESULTS_FILE = DATA_DIR / "current_slate_results.json"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_files():
    try:
        DATA_DIR.mkdir(exist_ok=True)
        if not HISTORICAL_FILE.exists():
            HISTORICAL_FILE.write_text("{}")
        if not PREDICTIONS_FILE.exists():
            PREDICTIONS_FILE.write_text("[]")
        if not META_FILE.exists():
            META_FILE.write_text(json.dumps({
                "last_slate_update": None,
                "last_full_refresh": None
            }, indent=2))
        if not SLATE_FILE.exists():
            SLATE_FILE.write_text(json.dumps({
                "date": None,
                "updated_at": None,
                "source": None,
                "games": []
            }, indent=2))
        if not SLATE_RESULTS_FILE.exists():
            SLATE_RESULTS_FILE.write_text(json.dumps({
                "date": None,
                "updated_at": None,
                "games": []
            }, indent=2))
    except Exception:
        # On Streamlit Cloud or restricted environments we just continue
        pass


def _safe_read_json(path: Path, default):
    try:
        if path.exists():
            return json.loads(path.read_text())
    except Exception:
        pass
    return default


def _safe_write_json(path: Path, data) -> bool:
    try:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data, indent=2))
        return True
    except Exception:
        return False


def get_override(matchup_key: str) -> Optional[List[float]]:
    """Return list of totals if admin has overridden this matchup."""
    _ensure_files()
    data = _safe_read_json(HISTORICAL_FILE, {})
    entry = data.get(matchup_key)
    if entry is None:
        return None
    if isinstance(entry, dict):
        return entry.get("totals")
    return entry


def set_override(matchup_key: str, totals: List[float], note: str = "") -> bool:
    _ensure_files()
    data = _safe_read_json(HISTORICAL_FILE, {})
    data[matchup_key] = {
        "totals": totals,
        "note": note,
        "updated_at": _utc_now().isoformat(),
    }
    return _safe_write_json(HISTORICAL_FILE, data)


def log_prediction(
    matchup: str,
    line: float,
    over_pct: float,
    under_pct: float,
    lean: str,
    n: int,
    avg_total: float,
    prediction_date: Optional[str] = None,
) -> None:
    """Log a prediction so we can later compare to actual result and learn."""
    _ensure_files()
    log = _safe_read_json(PREDICTIONS_FILE, [])
    now = _utc_now()
    prediction_date = prediction_date or now.strftime("%Y-%m-%d")
    existing = next(
        (
            entry for entry in log
            if entry.get("date") == prediction_date
            and entry.get("matchup") == matchup
            and entry.get("line") == line
        ),
        None,
    )
    payload = {
        "timestamp": now.isoformat(),
        "date": prediction_date,
        "matchup": matchup,
        "line": line,
        "over_pct": over_pct,
        "under_pct": under_pct,
        "lean": lean,
        "n": n,
        "avg_total": avg_total,
    }
    if existing:
        existing.update(payload)
    else:
        log.append({
            "id": len(log) + 1,
            **payload,
            "actual_total": None,
            "correct": None,
        })
    _safe_write_json(PREDICTIONS_FILE, log)


def get_prediction_log(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> List[Dict[str, Any]]:
    """Return prediction log, optionally filtered by date range."""
    _ensure_files()
    log = _safe_read_json(PREDICTIONS_FILE, [])
    if start_date is None and end_date is None:
        return log

    filtered = []
    for entry in log:
        try:
            entry_date = datetime.fromisoformat(entry["timestamp"]).date()
            if start_date and entry_date < start_date:
                continue
            if end_date and entry_date > end_date:
                continue
            filtered.append(entry)
        except Exception:
            filtered.append(entry)
    return filtered


def update_prediction_result(pred_id: int, actual_total: float) -> bool:
    """Mark the actual final total for a logged prediction and set correct flag."""
    _ensure_files()
    log = _safe_read_json(PREDICTIONS_FILE, [])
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
            return _safe_write_json(PREDICTIONS_FILE, log)
    return False


def get_meta() -> Dict[str, Any]:
    _ensure_files()
    return _safe_read_json(META_FILE, {
        "last_slate_update": None,
        "last_full_refresh": None
    })


def set_last_slate_update(refreshed_at: Optional[datetime] = None) -> None:
    _ensure_files()
    meta = get_meta()
    meta["last_slate_update"] = (refreshed_at or _utc_now()).isoformat()
    _safe_write_json(META_FILE, meta)


def set_last_full_refresh(refreshed_at: Optional[datetime] = None) -> None:
    _ensure_files()
    meta = get_meta()
    meta["last_full_refresh"] = (refreshed_at or _utc_now()).isoformat()
    _safe_write_json(META_FILE, meta)


def get_current_slate() -> Dict[str, Any]:
    _ensure_files()
    return _safe_read_json(SLATE_FILE, {
        "date": None,
        "updated_at": None,
        "source": None,
        "games": []
    })


def save_current_slate(
    games: List[Dict[str, Any]],
    slate_date: Optional[str] = None,
    source: str = "live",
    updated_at: Optional[datetime] = None,
) -> bool:
    _ensure_files()
    timestamp = updated_at or _utc_now()
    return _safe_write_json(SLATE_FILE, {
        "date": slate_date or timestamp.strftime("%Y-%m-%d"),
        "updated_at": timestamp.isoformat(),
        "source": source,
        "games": games,
    })


def get_slate_results() -> Dict[str, Any]:
    _ensure_files()
    return _safe_read_json(SLATE_RESULTS_FILE, {
        "date": None,
        "updated_at": None,
        "games": []
    })


def save_slate_results(
    games: List[Dict[str, Any]],
    slate_date: Optional[str] = None,
    updated_at: Optional[datetime] = None,
) -> bool:
    _ensure_files()
    timestamp = updated_at or _utc_now()
    return _safe_write_json(SLATE_RESULTS_FILE, {
        "date": slate_date or timestamp.strftime("%Y-%m-%d"),
        "updated_at": timestamp.isoformat(),
        "games": games,
    })
