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


def normalize_year(value):

    if pd.isna(value):
        return None

    text = str(value).strip()

    # 2024
    if re.fullmatch(r"\d{4}", text):
        return int(text)

    # 2024.0
    try:
        return int(float(text))
    except:
        pass

    # Mar-24
    match = re.search(r"(\d{2})$", text)

    if match:

        yy = int(match.group(1))

        if yy < 50:
            return 2000 + yy
        else:
            return 1900 + yy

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