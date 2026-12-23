import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

orders = pd.read_csv(ROOT / "data/raw/orders.csv")

# Find all records with repeated order IDs
duplicates = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Normalize city names for comparison
city_map = {
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "blr": "Bengaluru",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

duplicates["city_clean"] = (
    duplicates["city"].str.strip().str.lower().map(city_map)
)

# Compare each duplicate pair
compare_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

different_counts = {}

for col in compare_columns:
    count = (
        duplicates.groupby("order_id")[col]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )
    different_counts[col] = count

print("=" * 55)
print("DEEP DUPLICATE CHECK")
print("=" * 55)

print("\nDifferences after city normalization:")

for col, count in different_counts.items():
    print(f"{col}: {count} order IDs")

# Show sample duplicate pairs with timestamps and source systems
sample_ids = duplicates["order_id"].drop_duplicates().head(10)

sample = duplicates[
    duplicates["order_id"].isin(sample_ids)
].sort_values("order_id")

print("\nFIRST 20 DUPLICATE RECORDS:")
print(
    sample[
        [
            "order_id",
            "source_system",
            "created_at",
            "city",
            "status",
            "gmv",
            "discount",
            "delivery_fee",
            "is_test"
        ]
    ].to_string(index=False)
)

# Save full duplicate records for manual review
output = ROOT / "reports" / "duplicate_deep_check.csv"
duplicates.to_csv(output, index=False)

print(f"\nSaved detailed duplicate records: {output}")