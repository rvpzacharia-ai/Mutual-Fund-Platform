

def check_duplicate(df, columns, table):
    """Check duplicate keys."""

    missing = [c for c in columns if c not in df.columns]

    if missing:
        return [
            {
                "severity": "ERROR",
                "table": table,
                "rule": "Missing Columns",
                "details": f"Missing columns: {missing}",
            }
        ]

    dup = df[df.duplicated(columns, keep=False)]

    errors = []

    for _, row in dup.iterrows():

        errors.append(
            {
                "severity": "CRITICAL",
                "table": table,
                "rule": "Duplicate Key",
                "details": row.to_dict(),
            }
        )

    return errors


def check_positive_sales(df):

    if "sales" not in df.columns:
        return []

    errors = []

    bad = df[df["sales"] <= 0]

    for _, row in bad.iterrows():

        errors.append(
            {
                "severity": "WARNING",
                "table": "profitandloss",
                "rule": "Sales <= 0",
                "details": row.to_dict(),
            }
        )

    return errors


def validate_table(name, df, companies):

    errors = []

    # DQ-01
    if name == "companies":

        errors.extend(check_duplicate(df, ["id"], name))

    # DQ-02
    elif "company_id" in df.columns and "year" in df.columns:

        errors.extend(check_duplicate(df, ["company_id", "year"], name))

    # DQ-03
    errors.extend(check_foreign_key(df, companies))

    # DQ-06
    errors.extend(check_positive_sales(df))

    # DQ-14 & DQ-15
    errors.extend(check_year_coverage(df, name))

    return errors


def check_year_coverage(df, table):

    if "company_id" not in df.columns:
        return []

    if "year" not in df.columns:
        return []

    errors = []

    coverage = df.groupby("company_id")["year"].nunique()

    for company_id, years in coverage.items():

        if years < 5:

            errors.append(
                {
                    "severity": "WARNING",
                    "table": table,
                    "rule": "Less than 5 years",
                    "details": f"company_id={company_id}, years={years}",
                }
            )

    return errors


def check_foreign_key(df, companies):

    if "company_id" not in df.columns:
        return []

    valid = set(companies["id"])

    errors = []

    for _, row in df.iterrows():

        if row["company_id"] not in valid:

            errors.append(
                {
                    "severity": "CRITICAL",
                    "table": "FK",
                    "rule": "DQ-03",
                    "details": f"company_id={row['company_id']}",
                }
            )

    return errors
