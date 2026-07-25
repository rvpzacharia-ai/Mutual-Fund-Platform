import numpy as np
from src.etl.normaliser import normalize_year


def test_normalize_year_valid_int():
    assert normalize_year(2024) == 2024


def test_normalize_year_valid_string():
    assert normalize_year("2024") == 2024


def test_normalize_year_float():
    assert normalize_year(2024.0) == 2024


def test_normalize_year_string_float():
    assert normalize_year("2024.0") == 2024


def test_normalize_year_mar_dash_yy():
    assert normalize_year("Mar-24") == 2024


def test_normalize_year_dec_dash_yy():
    assert normalize_year("Dec-23") == 2023


def test_normalize_year_mar_space_yy():
    assert normalize_year("Mar 24") == 2024


def test_normalize_year_mar_space_yyyy():
    assert normalize_year("Mar 2024") == 2024


def test_normalize_year_90s():
    assert normalize_year("Mar-99") == 1999


def test_normalize_year_early_2000s():
    assert normalize_year("Mar-01") == 2001


def test_normalize_year_none():
    assert normalize_year(None) is None


def test_normalize_year_nan():
    assert normalize_year(np.nan) is None


def test_normalize_year_empty_string():
    assert normalize_year("") is None


def test_normalize_year_whitespace():
    assert normalize_year("   ") is None


def test_normalize_year_random_text():
    assert normalize_year("invalid") is None


def test_normalize_year_date_format():
    assert normalize_year("31-Mar-2024") == 2024


def test_normalize_year_slash_format():
    assert normalize_year("2023/24") == 2024


def test_normalize_year_float_string_with_spaces():
    assert normalize_year(" 2022.0 ") == 2022


def test_normalize_year_two_digit_string():
    assert normalize_year("24") == 24


def test_normalize_year_trailing_text():
    # If it ends with 24, e.g. FY24
    assert normalize_year("FY24") == 2024
