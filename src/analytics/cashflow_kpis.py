"""
src/analytics/cashflow_kpis.py
===============================
Sprint 2 — Day 11
Cash Flow KPIs and Capital Allocation classifier.

Functions
---------
free_cash_flow          — CFO + CFI  (can be negative)
cfo_quality_score       — 5-year avg CFO/PAT ratio with classification
capex_intensity         — abs(CFI) / Sales * 100 with classification
fcf_conversion_rate     — FCF / Operating Profit * 100
classify_capital_allocation — 8-pattern classifier on sign of (CFO, CFI, CFF)
"""

import math
from typing import Dict, List, Optional, Tuple


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _safe(value) -> Optional[float]:
    if value is None:
        return None
    try:
        f = float(value)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _sign(value: float) -> str:
    """Return '+' or '-' string for a numeric value."""
    return "+" if value >= 0 else "-"


# ──────────────────────────────────────────────────────────────────────────────
# Free Cash Flow
# ──────────────────────────────────────────────────────────────────────────────

def free_cash_flow(operating_activity, investing_activity) -> Optional[float]:
    """
    Free Cash Flow = CFO + CFI
    Negative values are allowed and meaningful.
    Returns None only if either input is missing.
    """
    cfo = _safe(operating_activity)
    cfi = _safe(investing_activity)
    if cfo is None or cfi is None:
        return None
    return round(cfo + cfi, 4)


# ──────────────────────────────────────────────────────────────────────────────
# CFO Quality Score
# ──────────────────────────────────────────────────────────────────────────────

CFO_QUALITY_HIGH = "High Quality"
CFO_QUALITY_MODERATE = "Moderate"
CFO_QUALITY_ACCRUAL = "Accrual Risk"


def cfo_quality_score(
    cfo_series: List[Optional[float]],
    pat_series: List[Optional[float]],
) -> Tuple[Optional[float], Optional[str]]:
    """
    CFO Quality Score = average of (CFO / PAT) over up to 5 years.

    Classification:
      > 1.0  → High Quality
      0.5–1.0 → Moderate
      < 0.5  → Accrual Risk

    Returns (score, classification).
    Returns (None, None) if PAT is 0 in any year or no valid pairs.
    """
    # Take last 5 years of data
    pairs = list(zip(cfo_series[-5:], pat_series[-5:]))
    ratios = []

    for cfo, pat in pairs:
        c = _safe(cfo)
        p = _safe(pat)
        if c is None or p is None:
            continue
        if p == 0:
            return None, None  # Cannot compute — PAT is zero
        ratios.append(c / p)

    if not ratios:
        return None, None

    avg = round(sum(ratios) / len(ratios), 4)

    if avg > 1.0:
        classification = CFO_QUALITY_HIGH
    elif avg >= 0.5:
        classification = CFO_QUALITY_MODERATE
    else:
        classification = CFO_QUALITY_ACCRUAL

    return avg, classification


# ──────────────────────────────────────────────────────────────────────────────
# CapEx Intensity
# ──────────────────────────────────────────────────────────────────────────────

CAPEX_ASSET_LIGHT = "Asset Light"
CAPEX_MODERATE = "Moderate"
CAPEX_INTENSIVE = "Capital Intensive"


def capex_intensity(
    investing_activity, sales
) -> Tuple[Optional[float], Optional[str]]:
    """
    CapEx Intensity = abs(investing_activity) / sales * 100

    Classification:
      < 3%  → Asset Light
      3–8%  → Moderate
      > 8%  → Capital Intensive

    Returns (intensity_pct, classification).
    Returns (None, None) if sales is 0 or missing.
    """
    cfi = _safe(investing_activity)
    s = _safe(sales)
    if cfi is None or s is None or s == 0:
        return None, None

    intensity = round(abs(cfi) / s * 100, 4)

    if intensity < 3:
        category = CAPEX_ASSET_LIGHT
    elif intensity <= 8:
        category = CAPEX_MODERATE
    else:
        category = CAPEX_INTENSIVE

    return intensity, category


# ──────────────────────────────────────────────────────────────────────────────
# FCF Conversion Rate
# ──────────────────────────────────────────────────────────────────────────────

def fcf_conversion_rate(fcf, operating_profit) -> Optional[float]:
    """
    FCF Conversion Rate = FCF / operating_profit * 100
    Returns None if operating_profit is 0 or missing.
    """
    f = _safe(fcf)
    op = _safe(operating_profit)
    if f is None or op is None or op == 0:
        return None
    return round(f / op * 100, 4)


# ──────────────────────────────────────────────────────────────────────────────
# Capital Allocation 8-Pattern Classifier
# ──────────────────────────────────────────────────────────────────────────────

def classify_capital_allocation(
    operating_activity,
    investing_activity,
    financing_activity,
    cfo_pat_ratio: Optional[float] = None,
) -> Tuple[str, str, str, str]:
    """
    Classify capital allocation into 8 patterns based on sign of
    (CFO, CFI, CFF).

    Reinvestor vs Shareholder Returns are differentiated by CFO/PAT ratio:
      If CFO/PAT > 1.0 and pattern is (+,-,-) → 'Shareholder Returns'
      Otherwise (+,-,-) → 'Reinvestor'

    Parameters
    ----------
    operating_activity  : CFO value
    investing_activity  : CFI value
    financing_activity  : CFF value
    cfo_pat_ratio       : Optional pre-computed CFO/PAT ratio for disambiguation

    Returns
    -------
    (cfo_sign, cfi_sign, cff_sign, pattern_label)
    """
    cfo = _safe(operating_activity)
    cfi = _safe(investing_activity)
    cff = _safe(financing_activity)

    # Use 0 as non-negative if any is None
    cfo = cfo if cfo is not None else 0.0
    cfi = cfi if cfi is not None else 0.0
    cff = cff if cff is not None else 0.0

    cs = _sign(cfo)
    ci = _sign(cfi)
    cf = _sign(cff)

    pattern_map = {
        ("+", "+", "+"): "Cash Accumulator",
        ("+", "+", "-"): "Liquidating Assets",
        ("+", "-", "+"): "Mixed",
        ("+", "-", "-"): "Reinvestor",   # may become Shareholder Returns
        ("-", "+", "+"): "Distress Signal",
        ("-", "+", "-"): "Distress Signal",
        ("-", "-", "+"): "Growth Funded by Debt",
        ("-", "-", "-"): "Pre-Revenue",
    }

    label = pattern_map.get((cs, ci, cf), "Mixed")

    # Disambiguate Reinvestor vs Shareholder Returns
    if label == "Reinvestor" and cfo_pat_ratio is not None and cfo_pat_ratio > 1.0:
        label = "Shareholder Returns"

    return cs, ci, cf, label


# ──────────────────────────────────────────────────────────────────────────────
# Batch helper: compute all cash flow KPIs for a single row
# ──────────────────────────────────────────────────────────────────────────────

def compute_cashflow_kpis(
    row: Dict,
    cfo_series: List[Optional[float]] = None,
    pat_series: List[Optional[float]] = None,
) -> Dict:
    """
    Compute all cash flow KPIs for a single company-year row.

    Parameters
    ----------
    row        : dict with keys: operating_activity, investing_activity,
                 financing_activity, sales, operating_profit
    cfo_series : list of CFO values (last 5 years, oldest first) for CFO quality
    pat_series : list of PAT values (last 5 years, oldest first) for CFO quality

    Returns
    -------
    Dict with computed KPI values.
    """
    cfo_val = row.get("operating_activity")
    cfi_val = row.get("investing_activity")
    cff_val = row.get("financing_activity")
    sales_val = row.get("sales")
    op_val = row.get("operating_profit")

    fcf = free_cash_flow(cfo_val, cfi_val)
    capex_pct, capex_cat = capex_intensity(cfi_val, sales_val)
    fcf_conv = fcf_conversion_rate(fcf, op_val)

    # CFO/PAT for disambiguation
    cfo_pat = None
    cfo_quality = None
    cfo_quality_label = None

    if cfo_series is not None and pat_series is not None:
        cfo_quality, cfo_quality_label = cfo_quality_score(cfo_series, pat_series)
        # Use the most recent CFO/PAT for pattern disambiguation
        last_cfo = _safe(cfo_series[-1]) if cfo_series else None
        last_pat = _safe(pat_series[-1]) if pat_series else None
        if last_cfo is not None and last_pat and last_pat != 0:
            cfo_pat = round(last_cfo / last_pat, 4)

    cfo_sign, cfi_sign, cff_sign, pattern = classify_capital_allocation(
        cfo_val, cfi_val, cff_val, cfo_pat_ratio=cfo_pat
    )

    return {
        "free_cash_flow_cr": fcf,
        "capex_intensity_pct": capex_pct,
        "capex_category": capex_cat,
        "fcf_conversion_rate_pct": fcf_conv,
        "cfo_pat_ratio": cfo_pat,
        "cfo_quality_score": cfo_quality,
        "cfo_quality_label": cfo_quality_label,
        "cfo_sign": cfo_sign,
        "cfi_sign": cfi_sign,
        "cff_sign": cff_sign,
        "pattern_label": pattern,
    }
