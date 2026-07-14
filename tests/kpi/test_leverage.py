"""
tests/kpi/test_leverage.py
===========================
Sprint 2 -- Day 09
8 unit tests for leverage and efficiency KPI formula functions.
Uses Python built-in unittest (no external dependencies).

Tests
-----
1.  D/E -- debt-free (borrowings=0) returns 0.0 (not None)
2.  D/E -- negative equity returns None
3.  D/E -- high D/E flag set when D/E > 5 and not Financial sector
4.  D/E -- high D/E flag suppressed for Financials sector
5.  ICR -- interest=0 returns (None, 'Debt Free', False)
6.  ICR -- normal interest coverage
7.  ICR -- warning flag when ICR < 1.5
8.  Asset Turnover -- zero total_assets returns None
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.analytics.ratios import (
    asset_turnover,
    debt_to_equity,
    interest_coverage,
    net_debt,
)


class TestDebtToEquity(unittest.TestCase):

    def test_de_debt_free_returns_zero(self):
        """borrowings == 0 -> D/E must be 0.0 (not None)."""
        ratio, flag = debt_to_equity(borrowings=0, equity_capital=500, reserves=1500)
        self.assertEqual(ratio, 0.0)
        self.assertFalse(flag)

    def test_de_negative_equity_returns_none(self):
        """equity + reserves <= 0 -> D/E must be None."""
        ratio, flag = debt_to_equity(
            borrowings=500, equity_capital=100, reserves=-600
        )
        self.assertIsNone(ratio)
        self.assertFalse(flag)

    def test_de_high_leverage_flag_non_financial(self):
        """D/E > 5 in non-Financial sector -> high_leverage_flag = True."""
        # borrowings=6000, equity+reserves=1000 -> D/E=6.0
        ratio, flag = debt_to_equity(
            borrowings=6000, equity_capital=500, reserves=500,
            broad_sector="Industrials"
        )
        self.assertAlmostEqual(ratio, 6.0, places=3)
        self.assertTrue(flag)

    def test_de_high_leverage_flag_suppressed_financials(self):
        """D/E > 5 in Financials sector -> high_leverage_flag = False (suppressed)."""
        ratio, flag = debt_to_equity(
            borrowings=6000, equity_capital=500, reserves=500,
            broad_sector="Financials"
        )
        self.assertAlmostEqual(ratio, 6.0, places=3)
        self.assertFalse(flag)


class TestInterestCoverage(unittest.TestCase):

    def test_icr_zero_interest_debt_free(self):
        """interest == 0 -> ICR = None, label = 'Debt Free', warning = False."""
        icr_val, icr_label, warn = interest_coverage(
            operating_profit=500, other_income=50, interest=0
        )
        self.assertIsNone(icr_val)
        self.assertEqual(icr_label, "Debt Free")
        self.assertFalse(warn)

    def test_icr_normal(self):
        """ICR = (operating_profit + other_income) / interest."""
        # (500 + 50) / 100 = 5.5
        icr_val, icr_label, warn = interest_coverage(
            operating_profit=500, other_income=50, interest=100
        )
        self.assertAlmostEqual(icr_val, 5.5, places=3)
        self.assertIsNone(icr_label)
        self.assertFalse(warn)

    def test_icr_warning_flag_below_threshold(self):
        """ICR < 1.5 -> icr_warning_flag = True."""
        # (100 + 0) / 100 = 1.0 -> warning
        icr_val, icr_label, warn = interest_coverage(
            operating_profit=100, other_income=0, interest=100
        )
        self.assertAlmostEqual(icr_val, 1.0, places=3)
        self.assertTrue(warn)


class TestAssetTurnover(unittest.TestCase):

    def test_asset_turnover_zero_assets_returns_none(self):
        """total_assets == 0 -> asset_turnover must return None."""
        self.assertIsNone(asset_turnover(sales=1000, total_assets=0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
