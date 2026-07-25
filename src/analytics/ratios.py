"""
src/analytics/ratios.py
=======================
Sprint 2 — Day 08 & 09
Profitability, Leverage, and Efficiency KPI functions.

All functions accept plain Python floats/None and return a float or None.
They are pure functions with no DB dependency — easy to unit test.

Logging:
  OPM cross-check mismatches are logged via the standard `logging` module.
  Call logging.basicConfig() in your driver if you want file output.
"""

import logging
import math
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────


def _safe(value) -> Optional[float]:
    """Return float or None for NaN/None inputs."""
    if value is None:
        return None
    try:
        f = float(value)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


# ──────────────────────────────────────────────────────────────────────────────
# Profitability Ratios  (Day 08)
# ──────────────────────────────────────────────────────────────────────────────


def net_profit_margin(net_profit, sales) -> Optional[float]:
    """
    Net Profit Margin = net_profit / sales * 100
    Returns None if sales is 0 or missing.
    """
    np_ = _safe(net_profit)
    s = _safe(sales)
    if np_ is None or s is None or s == 0:
        return None
    return round(np_ / s * 100, 4)


def operating_profit_margin(
    operating_profit,
    sales,
    opm_percentage=None,
    company_id: str = "",
    year: str = "",
) -> Optional[float]:
    """
    Operating Profit Margin = operating_profit / sales * 100
    Cross-checks against opm_percentage field.
    Logs a WARNING if difference > 1 percentage point.
    Returns None if sales is 0 or missing.
    """
    op = _safe(operating_profit)
    s = _safe(sales)
    if op is None or s is None or s == 0:
        return None
    computed = round(op / s * 100, 4)

    # Cross-check
    src = _safe(opm_percentage)
    if src is not None and abs(computed - src) > 1.0:
        logger.warning(
            "OPM mismatch | company=%s year=%s | computed=%.4f source=%.4f diff=%.4f",
            company_id,
            year,
            computed,
            src,
            abs(computed - src),
        )

    return computed


def return_on_equity(net_profit, equity_capital, reserves) -> Optional[float]:
    """
    ROE = net_profit / (equity_capital + reserves) * 100
    Returns None if equity + reserves <= 0 or missing.
    """
    np_ = _safe(net_profit)
    eq = _safe(equity_capital)
    res = _safe(reserves)
    if np_ is None or eq is None or res is None:
        return None
    equity_total = eq + res
    if equity_total <= 0:
        return None
    return round(np_ / equity_total * 100, 4)


def return_on_capital_employed(
    operating_profit, other_income, equity_capital, reserves, borrowings
) -> Optional[float]:
    """
    ROCE = EBIT / (equity + reserves + borrowings) * 100
    EBIT  = operating_profit + other_income
    Returns None if capital_employed <= 0 or any input missing.
    """
    op = _safe(operating_profit)
    oi = _safe(other_income)
    eq = _safe(equity_capital)
    res = _safe(reserves)
    bor = _safe(borrowings)
    if any(v is None for v in [op, oi, eq, res, bor]):
        return None
    ebit = op + oi
    capital_employed = eq + res + bor
    if capital_employed <= 0:
        return None
    return round(ebit / capital_employed * 100, 4)


def return_on_assets(net_profit, total_assets) -> Optional[float]:
    """
    ROA = net_profit / total_assets * 100
    Returns None if total_assets is 0 or missing.
    """
    np_ = _safe(net_profit)
    ta = _safe(total_assets)
    if np_ is None or ta is None or ta == 0:
        return None
    return round(np_ / ta * 100, 4)


# ──────────────────────────────────────────────────────────────────────────────
# Leverage Ratios  (Day 09)
# ──────────────────────────────────────────────────────────────────────────────


def debt_to_equity(
    borrowings,
    equity_capital,
    reserves,
    broad_sector: str = "",
) -> Tuple[Optional[float], bool]:
    """
    D/E = borrowings / (equity_capital + reserves)
    Returns (ratio, high_leverage_flag).

    Rules:
    - Returns 0.0 (not None) if borrowings == 0 (debt-free).
    - Returns None if equity + reserves <= 0.
    - high_leverage_flag = True if D/E > 5 AND sector != 'Financials'.
    - For Financials sector, flag is always suppressed (False).
    """
    bor = _safe(borrowings)
    eq = _safe(equity_capital)
    res = _safe(reserves)
    if bor is None or eq is None or res is None:
        return None, False

    if bor == 0:
        return 0.0, False

    equity_total = eq + res
    if equity_total <= 0:
        return None, False

    ratio = round(bor / equity_total, 4)
    is_financial = broad_sector.strip().lower() == "financials"
    flag = (ratio > 5) and not is_financial
    return ratio, flag


def interest_coverage(
    operating_profit,
    other_income,
    interest,
) -> Tuple[Optional[float], Optional[str], bool]:
    """
    ICR = (operating_profit + other_income) / interest
    Returns (icr_value, icr_label, icr_warning_flag).

    Rules:
    - Returns (None, 'Debt Free', False) if interest == 0.
    - Returns (None, None, False) if interest is None/missing.
    - icr_warning_flag = True if ICR < 1.5 (risk of not covering payments).
    """
    op = _safe(operating_profit)
    oi = _safe(other_income)
    intr = _safe(interest)

    if intr is None:
        return None, None, False

    if intr == 0:
        return None, "Debt Free", False

    if op is None or oi is None:
        return None, None, False

    icr = round((op + oi) / intr, 4)
    warning = icr < 1.5
    return icr, None, warning


def net_debt(borrowings, investments) -> Optional[float]:
    """
    Net Debt = borrowings - investments
    (investments used as liquid asset proxy)
    """
    bor = _safe(borrowings)
    inv = _safe(investments)
    if bor is None or inv is None:
        return None
    return round(bor - inv, 4)


# ──────────────────────────────────────────────────────────────────────────────
# Efficiency Ratios  (Day 09)
# ──────────────────────────────────────────────────────────────────────────────


def asset_turnover(sales, total_assets) -> Optional[float]:
    """
    Asset Turnover = sales / total_assets
    Returns None if total_assets is 0 or missing.
    """
    s = _safe(sales)
    ta = _safe(total_assets)
    if s is None or ta is None or ta == 0:
        return None
    return round(s / ta, 4)
