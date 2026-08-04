"""
Core H2H Over/Under calculation engine.
Exact same rules as the h2h-ou-lean skill.
"""

from typing import List, Dict, Optional
from dataclasses import dataclass
import statistics


@dataclass
class GameResult:
    date: str
    total: float
    home_score: Optional[int] = None
    away_score: Optional[int] = None


@dataclass
class LeanResult:
    matchup: str
    home_team: str
    away_team: str
    current_line: float
    n: int
    avg_total: float
    over_pct: float
    under_pct: float
    push_count: int
    lean: str
    sample_note: str
    games: List[GameResult]


def calculate_lean(
    matchup: str,
    home_team: str,
    away_team: str,
    current_line: float,
    historical_totals: List[float],
    games: Optional[List[GameResult]] = None,
    min_n_for_lean: int = 4,
    lean_threshold: float = 0.60,
) -> LeanResult:
    """
    Calculate Over/Under lean from a list of historical totals
    against the current line. Same home/away only.
    """
    n = len(historical_totals)
    if n == 0:
        return LeanResult(
            matchup=matchup,
            home_team=home_team,
            away_team=away_team,
            current_line=current_line,
            n=0,
            avg_total=0.0,
            over_pct=0.0,
            under_pct=0.0,
            push_count=0,
            lean="No data",
            sample_note="No historical same home/away games found",
            games=games or [],
        )

    overs = sum(1 for t in historical_totals if t > current_line)
    unders = sum(1 for t in historical_totals if t < current_line)
    pushes = sum(1 for t in historical_totals if t == current_line)

    over_pct = round((overs / n) * 100)
    under_pct = round((unders / n) * 100)
    avg_total = round(statistics.mean(historical_totals), 1)

    # Lean logic (same as skill)
    lean = "No clear lean"
    if n >= min_n_for_lean:
        if over_pct / 100 >= lean_threshold:
            lean = "Over"
        elif under_pct / 100 >= lean_threshold:
            lean = "Under"

    sample_note = "Strong sample" if n >= 10 else ("Small sample" if n < min_n_for_lean else "Moderate sample")

    return LeanResult(
        matchup=matchup,
        home_team=home_team,
        away_team=away_team,
        current_line=current_line,
        n=n,
        avg_total=avg_total,
        over_pct=over_pct,
        under_pct=under_pct,
        push_count=pushes,
        lean=lean,
        sample_note=sample_note,
        games=games or [],
    )
