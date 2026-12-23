
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

files = [
    "cleaned_all_orders.csv",
    "cleaned_delivered_orders.csv"
]

print("=" * 55)
print("CLEANED DATASET VALIDATION")
print("=" * 55)

for filename in files:
    df = pd.read_csv(DATA / filename)

    print(f"\nFILE: {filename}")
    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("Duplicate order IDs:", df["order_id"].duplicated().sum())
    print("Missing values:")
    print(df.isnull().sum())

    if "status" in df.columns:
        print("\nStatus distribution:")
        print(df["status"].value_counts())

    print("\nCity distribution:")
    print(df["city"].value_counts())

print("\n" + "=" * 55)
print("OTHER DATASET FILES")
print("=" * 55)

for filename in [
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]:
    df = pd.read_csv(RAW / filename)

    print(f"\n{filename}")
    print("Shape:", df.shape)
    print("Columns:", list(df.columns))
    print(df.head(2).to_string(index=False))

print("\nVALIDATION COMPLETED")
