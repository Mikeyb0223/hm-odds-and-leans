"""
Core H2H Over/Under calculation engine.
Exact same home/away only + risk-adjusted percentages.
"""

from typing import List, Dict, Optional
from dataclasses import dataclass, field
import statistics


@dataclass
class GameResult:
    date: str
    total: float
    historical_line: Optional[float] = None   # Vegas O/U at the time (if known)
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    anomaly: Optional[str] = None             # e.g. "weather", "extra innings", etc.


@dataclass
class LeanResult:
    matchup: str
    home_team: str
    away_team: str
    current_line: float
    n: int
    avg_total: float
    raw_over_pct: float
    raw_under_pct: float
    adjusted_over_pct: float
    adjusted_under_pct: float
    push_count: int
    lean: str
    confidence: str               # Low / Medium / High
    sample_note: str
    games: List[GameResult] = field(default_factory=list)


def _shrink_toward_50(raw_pct: float, n: int, k: float = 10.0) -> float:
    """
    Shrink a percentage toward 50% based on sample size.
    Larger k = more shrinkage for small samples.
    Formula: 50 + (raw - 50) * (n / (n + k))
    """
    if n <= 0:
        return 50.0
    weight = n / (n + k)
    return 50.0 + (raw_pct - 50.0) * weight


def _confidence_level(n: int) -> str:
    if n >= 15:
        return "High"
    if n >= 7:
        return "Medium"
    return "Low"


def calculate_lean(
    matchup: str,
    home_team: str,
    away_team: str,
    current_line: float,
    historical_totals: List[float],
    games: Optional[List[GameResult]] = None,
    min_n_for_lean: int = 4,
    lean_threshold: float = 0.58,   # slightly lower after adjustment
    shrinkage_k: float = 10.0,
) -> LeanResult:
    """
    Calculate Over/Under lean from historical totals against the current line.
    Applies sample-size shrinkage toward 50%.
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
            raw_over_pct=0.0,
            raw_under_pct=0.0,
            adjusted_over_pct=50.0,
            adjusted_under_pct=50.0,
            push_count=0,
            lean="No data",
            confidence="None",
            sample_note="No historical same home/away games found",
            games=games or [],
        )

    overs = sum(1 for t in historical_totals if t > current_line)
    unders = sum(1 for t in historical_totals if t < current_line)
    pushes = sum(1 for t in historical_totals if t == current_line)

    raw_over = (overs / n) * 100
    raw_under = (unders / n) * 100
    avg_total = round(statistics.mean(historical_totals), 1)

    # Risk adjustment – pull toward 50% when sample is small
    adj_over = round(_shrink_toward_50(raw_over, n, k=shrinkage_k), 1)
    adj_under = round(_shrink_toward_50(raw_under, n, k=shrinkage_k), 1)

    # Normalize so they roughly sum to 100 (pushes ignored in lean)
    total_adj = adj_over + adj_under
    if total_adj > 0:
        adj_over = round(adj_over / total_adj * 100, 1)
        adj_under = round(adj_under / total_adj * 100, 1)

    confidence = _confidence_level(n)

    # Lean uses the *adjusted* percentages
    lean = "No clear lean"
    if n >= min_n_for_lean:
        if adj_over >= lean_threshold * 100:
            lean = "Over"
        elif adj_under >= lean_threshold * 100:
            lean = "Under"

    if n >= 15:
        sample_note = "Strong sample"
    elif n >= 7:
        sample_note = "Moderate sample"
    else:
        sample_note = "Small sample – percentages pulled toward 50%"

    return LeanResult(
        matchup=matchup,
        home_team=home_team,
        away_team=away_team,
        current_line=current_line,
        n=n,
        avg_total=avg_total,
        raw_over_pct=round(raw_over, 1),
        raw_under_pct=round(raw_under, 1),
        adjusted_over_pct=adj_over,
        adjusted_under_pct=adj_under,
        push_count=pushes,
        lean=lean,
        confidence=confidence,
        sample_note=sample_note,
        games=games or [],
    )
