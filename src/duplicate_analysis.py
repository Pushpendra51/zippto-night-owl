
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

orders = pd.read_csv(ROOT / "data/raw/orders.csv")

# Find all rows whose order_id appears more than once
duplicates = orders[
    orders.duplicated("order_id", keep=False)
].copy()

duplicates = duplicates.sort_values("order_id")

print("=" * 60)
print("DUPLICATE ORDER INVESTIGATION")
print("=" * 60)

print("\n1. Total rows involved in repeated IDs:")
print(len(duplicates))

print("\n2. Number of repeated order IDs:")
print(duplicates["order_id"].nunique())

print("\n3. Repeated ID frequency:")
print(duplicates["order_id"].value_counts().value_counts())

print("\n4. Source system combinations:")
print(
    duplicates.groupby("order_id")["source_system"]
    .agg(lambda x: ", ".join(sorted(set(x))))
    .value_counts()
)

print("\n5. City variations in duplicate records:")
print(
    duplicates.groupby("order_id")["city"]
    .nunique()
    .value_counts()
)

print("\n6. All differing columns within repeated IDs:")

for column in orders.columns:
    different = (
        duplicates.groupby("order_id")[column]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )

    if different > 0:
        print(f"{column}: {different} order IDs differ")

# Save a sample for inspection
duplicates.head(100).to_csv(
    ROOT / "reports" / "duplicate_sample.csv",
    index=False
)

print("\nSaved reports/duplicate_sample.csv")
print("\nINVESTIGATION COMPLETED")
