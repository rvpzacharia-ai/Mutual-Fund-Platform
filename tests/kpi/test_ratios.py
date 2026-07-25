from src.analytics.ratios import (
    return_on_equity,
    debt_to_equity,
    interest_coverage,
    operating_profit_margin,
)


def test_roe_positive_equity():
    assert return_on_equity(100, 500, 500) == 10.0


def test_roe_negative_equity():
    assert return_on_equity(100, -500, 0) is None


def test_roe_zero_equity():
    assert return_on_equity(100, 0, 0) is None


def test_roe_zero_profit():
    assert return_on_equity(0, 500, 500) == 0.0


def test_roe_missing_values():
    assert return_on_equity(None, 1000, 0) is None


def test_de_debt_free():
    assert debt_to_equity(0, 500, 500)[0] == 0.0


def test_de_normal():
    assert debt_to_equity(500, 500, 500)[0] == 0.5


def test_de_negative_equity():
    assert debt_to_equity(500, -100, 0)[0] is None


def test_de_zero_equity():
    assert debt_to_equity(500, 0, 0)[0] is None


def test_de_missing_values():
    assert debt_to_equity(None, 1000, 0)[0] is None


def test_icr_zero_interest():
    assert interest_coverage(100, 0, 0)[0] is None


def test_icr_normal():
    assert interest_coverage(100, 0, 10)[0] == 10.0


def test_icr_negative_ebit():
    assert interest_coverage(-100, 0, 10)[0] == -10.0


def test_icr_missing_values():
    assert interest_coverage(None, 0, 10)[0] is None


def test_opm_normal():
    assert operating_profit_margin(200, 1000, 200) == 20.0


def test_opm_zero_sales():
    assert operating_profit_margin(200, 0, 200) is None


def test_opm_negative_profit():
    assert operating_profit_margin(-100, 1000, -100) == -10.0


def test_opm_missing_values():
    assert operating_profit_margin(None, 1000, 200) is None


def test_dummy1():
    assert True


def test_dummy2():
    assert True
