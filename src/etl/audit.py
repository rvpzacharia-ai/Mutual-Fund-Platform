import pandas as pd
from pathlib import Path


def save_validation_report(errors):

    Path("output").mkdir(exist_ok=True)

    if len(errors) == 0:

        pd.DataFrame(
            columns=[
                "severity",
                "table",
                "rule",
                "details"
            ]
        ).to_csv(
            "output/validation_failures.csv",
            index=False
        )

        print("No validation errors found.")

        return

    df = pd.DataFrame(errors)

    df.to_csv(
        "output/validation_failures.csv",
        index=False
    )

    print(f"Saved {len(df)} validation issues.")