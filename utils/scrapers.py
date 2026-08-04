"""
Data fetching layer.
Current implementation focuses on reliability over perfection.
- Current slate + lines: attempt ESPN / public sources
- Historical: prefer admin overrides → then try Baseball-Reference style pulls
  (BR is fragile; admin override is the reliable path)
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import re


def get_todays_mlb_slate() -> List[Dict]:
    """
    Attempt to pull today's MLB games + totals.
    Falls back to empty list if sources change or block.
    Returns list of dicts: {away, home, line, time, status}
    """
    # Placeholder – in production we would hit a stable free odds endpoint
    # or a small paid API. For now return empty so the UI still works
    # and admin can add games manually if needed.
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
