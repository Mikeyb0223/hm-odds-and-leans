"""
Data fetching layer.
Current implementation prefers a live daily slate and only falls back to a
same-day cached slate that was previously fetched successfully.
"""

from datetime import date, datetime, timezone
import re
from typing import Callable, Dict, List, Optional

import requests

from utils.data_store import get_current_slate, save_current_slate, set_last_slate_update

DEFAULT_TOTAL_LINE = 8.5
ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/scoreboard"


def _format_event_time(raw_date: str) -> str:
    try:
        game_time = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
    except ValueError:
        return raw_date
    return game_time.strftime("%I:%M %p UTC").lstrip("0")


def _parse_total_line(competition: Dict) -> float:
    odds = competition.get("odds") or []
    if odds:
        over_under = odds[0].get("overUnder")
        if over_under is not None:
            try:
                return float(over_under)
            except (TypeError, ValueError):
                pass

        details = odds[0].get("details") or ""
        match = re.search(r"(\d+(?:\.\d+)?)", details)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass

    return DEFAULT_TOTAL_LINE


def _extract_game(event: Dict) -> Optional[Dict]:
    competition = (event.get("competitions") or [{}])[0]
    competitors = competition.get("competitors") or []

    home = next((team for team in competitors if team.get("homeAway") == "home"), None)
    away = next((team for team in competitors if team.get("homeAway") == "away"), None)
    if not home or not away:
        return None

    home_name = home.get("team", {}).get("displayName")
    away_name = away.get("team", {}).get("displayName")
    if not home_name or not away_name:
        return None

    status = event.get("status", {}).get("type", {}).get("shortDetail") or "Scheduled"
    return {
        "away": away_name,
        "home": home_name,
        "line": _parse_total_line(competition),
        "time": _format_event_time(event.get("date", "")),
        "status": status,
    }


def fetch_mlb_slate(
    target_date: Optional[date] = None,
    request_get: Callable = requests.get,
) -> List[Dict]:
    """
    Fetch the current MLB slate from ESPN's public scoreboard API.
    Returns [] when the source is unavailable so callers can decide whether to
    use a same-day cache.
    """
    target_date = target_date or date.today()
    response = request_get(
        ESPN_SCOREBOARD_URL,
        params={"dates": target_date.strftime("%Y%m%d")},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=15,
    )
    response.raise_for_status()

    payload = response.json()
    games = []
    for event in payload.get("events") or []:
        game = _extract_game(event)
        if game:
            games.append(game)
    return games


def get_todays_mlb_slate(
    force_refresh: bool = False,
    today: Optional[date] = None,
    request_get: Callable = requests.get,
) -> List[Dict]:
    """
    Return today's MLB games + totals.
    Uses a live daily fetch when possible and only serves a cached slate when it
    was fetched for the same calendar day.
    """
    target_date = today or date.today()
    target_date_str = target_date.isoformat()
    cached = get_current_slate()

    if (
        not force_refresh
        and cached.get("date") == target_date_str
        and cached.get("games")
    ):
        return cached["games"]

    try:
        live_games = fetch_mlb_slate(target_date=target_date, request_get=request_get)
    except Exception:
        live_games = []

    if live_games:
        timestamp = datetime.now(timezone.utc)
        save_current_slate(
            live_games,
            slate_date=target_date_str,
            source="espn-scoreboard",
            updated_at=timestamp,
        )
        set_last_slate_update(refreshed_at=timestamp)
        return live_games

    if cached.get("date") == target_date_str and cached.get("games"):
        return cached["games"]

    return []


def get_historical_totals_br(
    home_team_abbr: str,
    away_team_abbr: str,
    years: List[int] = None,
) -> List[float]:
    """
    Attempt to scrape Baseball-Reference for same home/away totals.
    This is best-effort only. Prefer admin overrides for reliability.
    """
    if years is None:
        current_year = datetime.now().year
        years = list(range(current_year - 5, current_year + 1))

    # Real implementation would loop over schedule pages and filter
    # home games vs the away team. Left as stub because BR anti-bot
    # and page structure changes frequently.
    return []


# Team abbreviation helpers (expand later for NFL/NBA)
MLB_ABBR = {
    "Yankees": "NYY", "Red Sox": "BOS", "Blue Jays": "TOR", "Rays": "TBR", "Orioles": "BAL",
    "White Sox": "CHW", "Guardians": "CLE", "Tigers": "DET", "Royals": "KCR", "Twins": "MIN",
    "Astros": "HOU", "Angels": "LAA", "Athletics": "OAK", "Mariners": "SEA", "Rangers": "TEX",
    "Braves": "ATL", "Marlins": "MIA", "Mets": "NYM", "Phillies": "PHI", "Nationals": "WSN",
    "Cubs": "CHC", "Reds": "CIN", "Brewers": "MIL", "Pirates": "PIT", "Cardinals": "STL",
    "Diamondbacks": "ARI", "Rockies": "COL", "Dodgers": "LAD", "Padres": "SDP", "Giants": "SFG",
}
