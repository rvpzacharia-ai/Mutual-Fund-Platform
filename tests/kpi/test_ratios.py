"""
tests/kpi/test_ratios.py
========================
Sprint 2 -- Day 08
8 unit tests for profitability KPI formula functions.
Uses Python built-in unittest (no external dependencies).

Tests
-----
1. net_profit_margin -- normal case
2. net_profit_margin -- zero sales returns None
3. operating_profit_margin -- normal case
4. operating_profit_margin -- zero sales returns None
5. return_on_equity -- normal case
6. return_on_equity -- negative equity returns None
7. return_on_equity -- zero equity returns None
8. operating_profit_margin -- OPM cross-check mismatch triggers warning log
"""

import logging
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    return_on_equity,
    return_on_capital_employed,
    return_on_assets,
)


class TestNetProfitMargin(unittest.TestCase):

    def test_npm_normal(self):
        """NPM = net_profit / sales * 100 (normal positive values)."""
        result = net_profit_margin(net_profit=150, sales=1000)
        self.assertAlmostEqual(result, 15.0, places=3)

    def test_npm_zero_sales_returns_none(self):
        """Zero sales denominator must return None, not divide-by-zero."""
        self.assertIsNone(net_profit_margin(net_profit=100, sales=0))


class TestOperatingProfitMargin(unittest.TestCase):

    def test_opm_normal(self):
        """OPM = operating_profit / sales * 100."""
        result = operating_profit_margin(operating_profit=200, sales=1000)
        self.assertAlmostEqual(result, 20.0, places=3)

    def test_opm_zero_sales_returns_none(self):
        """Zero sales must return None."""
        self.assertIsNone(
            operating_profit_margin(operating_profit=50, sales=0)
        )

    def test_opm_crosscheck_mismatch_logs_warning(self):
        """
        When computed OPM differs from opm_percentage by > 1 ppt,
        a WARNING must be emitted via the logger.
        computed=20%, source=15%, diff=5 ppt -> should warn.
        """
        with self.assertLogs("src.analytics.ratios", level="WARNING") as cm:
            result = operating_profit_margin(
                operating_profit=200,
                sales=1000,
                opm_percentage=15.0,
                company_id="TESTCO",
                year="Mar 2024",
            )
        self.assertAlmostEqual(result, 20.0, places=3)
        self.assertTrue(
            any("OPM mismatch" in msg for msg in cm.output),
            "Expected 'OPM mismatch' warning in log output",
        )


class TestReturnOnEquity(unittest.TestCase):

    def test_roe_normal(self):
        """ROE = net_profit / (equity + reserves) * 100."""
        # 200 / 2000 * 100 = 10%
        result = return_on_equity(net_profit=200, equity_capital=500, reserves=1500)
        self.assertAlmostEqual(result, 10.0, places=3)

    def test_roe_negative_equity_returns_none(self):
        """If equity + reserves <= 0, ROE must return None."""
        # equity=100, reserves=-500 -> total=-400 -> None
        self.assertIsNone(
            return_on_equity(net_profit=50, equity_capital=100, reserves=-500)
        )

    def test_roe_zero_equity_returns_none(self):
        """If equity + reserves == 0, ROE must return None."""
        self.assertIsNone(
            return_on_equity(net_profit=50, equity_capital=0, reserves=0)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
