"""
src/analytics/cagr.py
=====================
Sprint 2 — Day 10
CAGR Engine with all 6 edge-case handlers.

Formula: CAGR = ((end / start) ^ (1/n) - 1) * 100

Edge cases handled:
  INSUFFICIENT    — fewer than n+1 data points available
  ZERO_BASE       — start value is 0
  DECLINE_TO_LOSS — start > 0, end < 0
  TURNAROUND      — start < 0, end > 0
  BOTH_NEGATIVE   — start < 0, end < 0
  (normal)        — start > 0, end > 0  →  compute CAGR

All public functions return (value: Optional[float], flag: Optional[str]).
"""

import math
from typing import Dict, List, Optional, Tuple

# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────

FLAG_INSUFFICIENT = "INSUFFICIENT"
FLAG_ZERO_BASE = "ZERO_BASE"
FLAG_DECLINE_TO_LOSS = "DECLINE_TO_LOSS"
FLAG_TURNAROUND = "TURNAROUND"
FLAG_BOTH_NEGATIVE = "BOTH_NEGATIVE"


# ──────────────────────────────────────────────────────────────────────────────
# Core CAGR computation
# ──────────────────────────────────────────────────────────────────────────────


def _compute_cagr(
    start: float, end: float, n: int
) -> Tuple[Optional[float], Optional[str]]:
    """
    Compute CAGR between start and end over n years.
    Returns (cagr_value, flag).
    """
    # Edge case: insufficient periods
    if n <= 0:
        return None, FLAG_INSUFFICIENT

    # Edge case: zero base
    if start == 0:
        return None, FLAG_ZERO_BASE

    # Edge case: both negative
    if start < 0 and end < 0:
        return None, FLAG_BOTH_NEGATIVE

    # Edge case: turnaround (loss → profit)
    if start < 0 and end > 0:
        return None, FLAG_TURNAROUND

    # Edge case: decline to loss (profit → loss)
    if start > 0 and end < 0:
        return None, FLAG_DECLINE_TO_LOSS

    # Normal case: start > 0, end > 0
    try:
        cagr = (math.pow(end / start, 1.0 / n) - 1) * 100
        return round(cagr, 4), None
    except (ZeroDivisionError, ValueError):
        return None, FLAG_ZERO_BASE


def compute_cagr_for_series(
    values: List[Optional[float]],
    years: List[int],
    n: int,
) -> Tuple[Optional[float], Optional[str]]:
    """
    Compute CAGR for a metric over the most recent n years.

    Parameters
    ----------
    values : List of metric values aligned with `years` (oldest first)
    years  : List of integer years aligned with `values`
    n      : Window size (3, 5, or 10 years)

    Returns
    -------
    (cagr_value, flag)
    """
    if not values or not years or len(values) != len(years):
        return None, FLAG_INSUFFICIENT

    # Zip and sort oldest → newest, drop NaN/None
    pairs = sorted(
        [(yr, v) for yr, v in zip(years, values) if v is not None],
        key=lambda x: x[0],
    )

    if len(pairs) < n + 1:
        return None, FLAG_INSUFFICIENT

    # Take oldest available and most recent that span >= n years
    # Strategy: take the last n+1 valid points
    end_yr, end_val = pairs[-1]
    start_yr, start_val = pairs[-(n + 1)]

    actual_n = end_yr - start_yr
    if actual_n <= 0:
        return None, FLAG_INSUFFICIENT

    return _compute_cagr(start_val, end_val, actual_n)


# ──────────────────────────────────────────────────────────────────────────────
# Public helpers per metric
# ──────────────────────────────────────────────────────────────────────────────


def revenue_cagr(
    values: List[Optional[float]],
    years: List[int],
    n: int,
) -> Tuple[Optional[float], Optional[str]]:
    """Revenue (Sales) CAGR for n-year window."""
    return compute_cagr_for_series(values, years, n)


def pat_cagr(
    values: List[Optional[float]],
    years: List[int],
    n: int,
) -> Tuple[Optional[float], Optional[str]]:
    """PAT (Net Profit) CAGR for n-year window."""
    return compute_cagr_for_series(values, years, n)


def eps_cagr(
    values: List[Optional[float]],
    years: List[int],
    n: int,
) -> Tuple[Optional[float], Optional[str]]:
    """EPS CAGR for n-year window."""
    return compute_cagr_for_series(values, years, n)


# ──────────────────────────────────────────────────────────────────────────────
# Batch helper: compute all CAGR windows for one company
# ──────────────────────────────────────────────────────────────────────────────


def compute_all_cagrs(
    sales_series: Dict[int, Optional[float]],
    pat_series: Dict[int, Optional[float]],
    eps_series: Dict[int, Optional[float]],
) -> Dict[str, object]:
    """
    Compute 3yr, 5yr, 10yr CAGR for Revenue, PAT, and EPS.

    Parameters
    ----------
    sales_series : {year_int: sales_value}
    pat_series   : {year_int: pat_value}
    eps_series   : {year_int: eps_value}

    Returns
    -------
    Dict with keys like 'revenue_cagr_5yr', 'revenue_cagr_5yr_flag', etc.
    """
    result = {}

    yrs_s = sorted(sales_series.keys())
    yrs_p = sorted(pat_series.keys())
    yrs_e = sorted(eps_series.keys())

    vals_s = [sales_series[y] for y in yrs_s]
    vals_p = [pat_series[y] for y in yrs_p]
    vals_e = [eps_series[y] for y in yrs_e]

    for n in (3, 5, 10):
        val, flag = revenue_cagr(vals_s, yrs_s, n)
        result[f"revenue_cagr_{n}yr"] = val
        result[f"revenue_cagr_{n}yr_flag"] = flag

        val, flag = pat_cagr(vals_p, yrs_p, n)
        result[f"pat_cagr_{n}yr"] = val
        result[f"pat_cagr_{n}yr_flag"] = flag

        val, flag = eps_cagr(vals_e, yrs_e, n)
        result[f"eps_cagr_{n}yr"] = val
        result[f"eps_cagr_{n}yr_flag"] = flag

    return result
