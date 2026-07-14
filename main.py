from src.etl.loader import load_all
from src.etl.validator import validate_table
from src.etl.audit import save_validation_report

print("=" * 60)
print("N100 Financial Intelligence Platform")
print("Sprint 1 ETL Validation")
print("=" * 60)

tables = load_all()

companies = tables["companies"]

all_errors = []

for name, df in tables.items():

    print(f"Validating {name}")

    errors = validate_table(
        name,
        df,
        companies
    )

    all_errors.extend(errors)

save_validation_report(all_errors)

print("Validation Complete")