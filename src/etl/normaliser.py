import re
import numpy as np
import pandas as pd


def normalize_columns(df):

    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
        .str.replace("/", "_", regex=False)
    )

    return df


def normalize_missing(df):

    df = df.replace(
        [
            "",
            "-",
            "--",
            "NA",
            "N/A",
            "null",
            "None"
        ],
        np.nan
    )

    return df


def normalize_numeric(df):

    for col in df.columns:

        if df[col].dtype == object:

            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.replace("₹", "", regex=False)
                .str.strip()
            )

            try:
                df[col] = pd.to_numeric(df[col])
            except:
                pass

    return df


def normalize_dates(df):

    for col in df.columns:

        if "date" in col:

            df[col] = pd.to_datetime(
                df[col],
                errors="coerce"
            )

    return df


def normalize_year(val):

    if pd.isna(val):
        return None
        
    val_str = str(val).strip()
    if not val_str or val_str.lower() in ("nan", "none", "invalid", ""):
        return None
        
    # 2023/24 -> 2024
    m = re.search(r'\d{4}/(\d{2})$', val_str)
    if m:
        yy = int(m.group(1))
        return 2000 + yy if yy < 50 else 1900 + yy
        
    # FY24 -> 2024
    m = re.search(r'FY(\d{2})$', val_str, re.IGNORECASE)
    if m:
        yy = int(m.group(1))
        return 2000 + yy if yy < 50 else 1900 + yy
        
    # Mar-24, Dec-23, Mar 24, Mar 2024
    m = re.search(r'[A-Za-z]{3}[-\s](\d{2,4})$', val_str)
    if m:
        y = int(m.group(1))
        if y < 100:
            return 2000 + y if y < 50 else 1900 + y
        return y
        
    # 31-Mar-2024
    m = re.search(r'\d{1,2}-[A-Za-z]{3}-(\d{4})$', val_str)
    if m:
        return int(m.group(1))
        
    # 2024.0 or 2024 or 24
    try:
        f = float(val_str)
        if f.is_integer():
            return int(f)
    except ValueError:
        pass
        
    return None


def normalize_ticker(value):

    if pd.isna(value):
        return None

    ticker = str(value).upper().strip()

    ticker = ticker.replace("NSE:", "")
    ticker = ticker.replace("BSE:", "")
    ticker = ticker.replace(".NS", "")
    ticker = ticker.replace(".BO", "")

    return ticker.strip()


def normalize_dataframe(df):

    df = normalize_columns(df)

    df = normalize_missing(df)

    df = normalize_numeric(df)

    df = normalize_dates(df)

    return df