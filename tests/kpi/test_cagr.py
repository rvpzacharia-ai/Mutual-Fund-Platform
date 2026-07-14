"""
tests/kpi/test_cagr.py
=======================
Sprint 2 -- Day 10
10 unit tests for the CAGR engine with all 6 edge-case handlers.
Uses Python built-in unittest (no external dependencies).

Tests
-----
1.  Normal CAGR -- positive start & end
2.  Turnaround -- start < 0, end > 0 -> None + TURNAROUND flag
3.  Decline to loss -- start > 0, end < 0 -> None + DECLINE_TO_LOSS flag
4.  Both negative -- start < 0, end < 0 -> None + BOTH_NEGATIVE flag
5.  Zero base -- start == 0 -> None + ZERO_BASE flag
6.  Insufficient data -- fewer than n+1 points -> None + INSUFFICIENT flag
7.  Correct 3-year window selection
8.  Correct 5-year window selection
9.  Revenue CAGR function wrapper
10. PAT CAGR with None values filtered out correctly
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.analytics.cagr import (
    FLAG_BOTH_NEGATIVE,
    FLAG_DECLINE_TO_LOSS,
    FLAG_INSUFFICIENT,
    FLAG_TURNAROUND,
    FLAG_ZERO_BASE,
    _compute_cagr,
    compute_cagr_for_series,
    pat_cagr,
    revenue_cagr,
)


class TestComputeCagr(unittest.TestCase):
    """Tests for the core _compute_cagr() function."""

    def test_cagr_normal(self):
        """CAGR from 1000 to 1331 over 3 years = 10%."""
        # 1.1^3 = 1.331
        val, flag = _compute_cagr(start=1000, end=1331, n=3)
        self.assertIsNone(flag)
        self.assertAlmostEqual(val, 10.0, delta=0.01)

    def test_cagr_turnaround(self):
        """start < 0, end > 0 -> TURNAROUND flag, value None."""
        val, flag = _compute_cagr(start=-100, end=200, n=5)
        self.assertIsNone(val)
        self.assertEqual(flag, FLAG_TURNAROUND)

    def test_cagr_decline_to_loss(self):
        """start > 0, end < 0 -> DECLINE_TO_LOSS flag, value None."""
        val, flag = _compute_cagr(start=500, end=-100, n=5)
        self.assertIsNone(val)
        self.assertEqual(flag, FLAG_DECLINE_TO_LOSS)

    def test_cagr_both_negative(self):
        """start < 0, end < 0 -> BOTH_NEGATIVE flag, value None."""
        val, flag = _compute_cagr(start=-200, end=-50, n=5)
        self.assertIsNone(val)
        self.assertEqual(flag, FLAG_BOTH_NEGATIVE)

    def test_cagr_zero_base(self):
        """start == 0 -> ZERO_BASE flag, value None."""
        val, flag = _compute_cagr(start=0, end=500, n=5)
        self.assertIsNone(val)
        self.assertEqual(flag, FLAG_ZERO_BASE)


class TestComputeCagrForSeries(unittest.TestCase):
    """Tests for compute_cagr_for_series() with real data windows."""

    def test_insufficient_data(self):
        """Fewer than n+1 valid data points -> INSUFFICIENT flag."""
        # Only 3 years of data, requesting 5-year CAGR
        values = [1000, 1100, 1210]
        years  = [2020, 2021, 2022]
        val, flag = compute_cagr_for_series(values, years, n=5)
        self.assertIsNone(val)
        self.assertEqual(flag, FLAG_INSUFFICIENT)

    def test_cagr_3yr_window(self):
        """3-year window uses 4 data points spanning 3 years."""
        # Sales: 2019->1000, 2020->1100, 2021->1210, 2022->1331
        # 3-yr CAGR from 2019->2022: (1331/1000)^(1/3) - 1 = 10%
        values = [1000, 1100, 1210, 1331]
        years  = [2019, 2020, 2021, 2022]
        val, flag = compute_cagr_for_series(values, years, n=3)
        self.assertIsNone(flag)
        self.assertAlmostEqual(val, 10.0, delta=0.01)

    def test_cagr_5yr_window(self):
        """5-year window uses 6 data points spanning 5 years."""
        start = 1000.0
        end = round(start * math.pow(1.10, 5), 2)  # ~1610.51
        values = [start, 1100, 1210, 1331, 1464.1, end]
        years  = [2017, 2018, 2019, 2020, 2021, 2022]
        val, flag = compute_cagr_for_series(values, years, n=5)
        self.assertIsNone(flag)
        self.assertAlmostEqual(val, 10.0, delta=0.1)


class TestCagrWrappers(unittest.TestCase):
    """Tests for public revenue_cagr(), pat_cagr() wrappers."""

    def test_revenue_cagr_wrapper(self):
        """revenue_cagr() delegates correctly to compute_cagr_for_series."""
        values = [1000, 1100, 1210, 1331]
        years  = [2019, 2020, 2021, 2022]
        val, flag = revenue_cagr(values, years, n=3)
        self.assertIsNone(flag)
        self.assertAlmostEqual(val, 10.0, delta=0.01)

    def test_pat_cagr_filters_none_values(self):
        """
        None entries in the series must be skipped; remaining data used correctly.
        values=[1000, None, 1210, 1331, 1464], years=[2018..2022], n=3
        Valid pairs: (2018,1000), (2020,1210), (2021,1331), (2022,1464)
        start=(2018,1000), end=(2022,1464), actual_n=4
        CAGR = (1464/1000)^(1/4) - 1
        """
        values = [1000, None, 1210, 1331, 1464]
        years  = [2018, 2019, 2020, 2021, 2022]
        val, flag = pat_cagr(values, years, n=3)
        expected = (math.pow(1464 / 1000, 1 / 4) - 1) * 100
        self.assertIsNone(flag)
        self.assertAlmostEqual(val, expected, delta=0.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)
