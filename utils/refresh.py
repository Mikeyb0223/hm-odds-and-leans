from datetime import date, datetime, timezone
from typing import Dict, List, Optional

from utils.calculator import LeanResult, calculate_lean
from utils.data_store import (
    get_override,
    get_slate_results,
    log_prediction,
    save_slate_results,
    set_last_full_refresh,
)
from utils.scrapers import get_todays_mlb_slate


def _result_signature(games: List[Dict]) -> List[tuple]:
    signature = []
    for game in games:
        signature.append((
            game.get("away"),
            game.get("home"),
            float(game.get("line", 0)),
        ))
    return signature


def _serialize_lean_result(result: LeanResult) -> Dict:
    return {
        "matchup": result.matchup,
        "home_team": result.home_team,
        "away_team": result.away_team,
        "current_line": result.current_line,
        "n": result.n,
        "avg_total": result.avg_total,
        "raw_over_pct": result.raw_over_pct,
        "raw_under_pct": result.raw_under_pct,
        "adjusted_over_pct": result.adjusted_over_pct,
        "adjusted_under_pct": result.adjusted_under_pct,
        "push_count": result.push_count,
        "lean": result.lean,
        "confidence": result.confidence,
        "sample_note": result.sample_note,
        "games": result.games,
    }


def deserialize_lean_result(payload: Dict) -> LeanResult:
    return LeanResult(**payload)


def _calculate_game_result(game: Dict) -> LeanResult:
    away = game["away"]
    home = game["home"]
    line = float(game["line"])
    matchup_key = f"{away.strip()}@{home.strip()}".lower()
    totals = get_override(matchup_key) or []
    return calculate_lean(
        matchup=f"{away} @ {home}",
        home_team=home,
        away_team=away,
        current_line=line,
        historical_totals=totals,
    )


def refresh_daily_slate(
    force: bool = False,
    today: Optional[date] = None,
) -> List[Dict]:
    target_day = today or date.today()
    target_date = target_day.isoformat()
    cached_results = get_slate_results()
    cached_games = cached_results.get("games") or []

    slate = get_todays_mlb_slate(force_refresh=force, today=target_day)
    if not slate:
        if cached_results.get("date") == target_date:
            return cached_games
        return []

    if (
        not force
        and cached_results.get("date") == target_date
        and _result_signature(cached_games) == _result_signature(slate)
    ):
        return cached_games

    refreshed_at = datetime.now(timezone.utc)
    refreshed_games = []
    for game in slate:
        result = _calculate_game_result(game)
        refreshed_games.append({
            **game,
            "result": _serialize_lean_result(result),
        })
        log_prediction(
            matchup=result.matchup,
            line=result.current_line,
            over_pct=result.raw_over_pct,
            under_pct=result.raw_under_pct,
            lean=result.lean,
            n=result.n,
            avg_total=result.avg_total,
            prediction_date=target_date,
        )

    save_slate_results(
        refreshed_games,
        slate_date=target_date,
        updated_at=refreshed_at,
    )
    set_last_full_refresh(refreshed_at=refreshed_at)
    return refreshed_games
