from pathlib import Path
import pandas as pd

from src.etl.normaliser import normalize_dataframe

# Files whose headers start on the second row
CORE_FILES = {
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "companies.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx",
}


def load_excel(path: Path) -> pd.DataFrame:
    """
    Load a single Excel file.
    """

    header = 1 if path.name.lower() in CORE_FILES else 0

    df = pd.read_excel(
        path,
        header=header,
        engine="openpyxl"
    )

    # Clean column names
    df.columns = (
        df.columns.astype(str)
        .str.strip()
    )

    # Normalize dataframe
    df = normalize_dataframe(df)

    return df


def load_all():
    """
    Load every Excel file inside data/raw
    """

    data_folder = Path("data/raw")

    tables = {}

    for file in sorted(data_folder.glob("*.xlsx")):

        print(f"Loading {file.name}")

        tables[file.stem] = load_excel(file)

    return tables