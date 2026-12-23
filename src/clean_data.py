
import pandas as pd
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PROCESSED.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

# 1. Load raw data
orders = pd.read_csv(RAW / "orders.csv")

print("Raw rows:", len(orders))

# 2. Remove exact duplicate rows
before_exact = len(orders)
orders = orders.drop_duplicates()
exact_removed = before_exact - len(orders)

# 3. Normalize city names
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

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_map)
)

# 4. Convert timestamps to IST
def convert_to_ist(row):
    timestamp = row["created_at"]

    if row["source_system"] == "legacy_pos":
        return (
            pd.to_datetime(timestamp, utc=True)
            .tz_convert("Asia/Kolkata")
            .tz_localize(None)
        )

    return pd.to_datetime(timestamp)

orders["created_at_ist"] = orders.apply(
    convert_to_ist, axis=1
)

# 5. Check timestamp consistency for repeated order IDs
timestamp_check = (
    orders.groupby("order_id")["created_at_ist"]
    .nunique()
)

timestamp_conflicts = int((timestamp_check > 1).sum())

print("Timestamp-conflicting duplicate IDs:", timestamp_conflicts)

if timestamp_conflicts > 0:
    raise ValueError(
        "Some duplicate IDs have different IST timestamps. "
        "Investigate before removing duplicates."
    )

# 6. Check all important business fields
check_columns = [
    "customer_id", "store_id", "rider_id", "city",
    "status", "gmv", "discount", "delivery_fee",
    "promised_minutes", "delivered_minutes", "is_test"
]

conflicts = {}

for col in check_columns:
    count = (
        orders.groupby("order_id")[col]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )
    conflicts[col] = int(count)

print("Business-field conflicts:", conflicts)

if any(conflicts.values()):
    raise ValueError(
        "Duplicate IDs contain conflicting business fields. "
        "Investigate before deduplication."
    )

# 7. Keep one record per order ID
before_id_dedup = len(orders)
orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
)
duplicate_ids_removed = before_id_dedup - len(orders)

# 8. Remove test orders
before_test = len(orders)
orders = orders[orders["is_test"] == False].copy()
test_removed = before_test - len(orders)

# 9. Keep delivered orders for the main analysis
delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

# 10. Save cleaned data
delivered.to_csv(
    PROCESSED / "cleaned_delivered_orders.csv",
    index=False
)

# Save all deduplicated, non-test records too.
# Refund records are retained here for later financial analysis.
orders.to_csv(
    PROCESSED / "cleaned_all_orders.csv",
    index=False
)

# 11. Save cleaning report
report = {
    "raw_rows": int(before_exact),
    "exact_duplicate_rows_removed": int(exact_removed),
    "duplicate_order_id_rows_removed": int(duplicate_ids_removed),
    "test_orders_removed": int(test_removed),
    "remaining_non_test_unique_orders": int(len(orders)),
    "delivered_orders": int(len(delivered)),
    "timestamp_conflicting_duplicate_ids": timestamp_conflicts,
    "business_field_conflicts": conflicts
}

with open(REPORTS / "cleaning_report.json", "w") as file:
    json.dump(report, file, indent=4)

print("\n" + "=" * 45)
print("DATA CLEANING COMPLETED")
print("=" * 45)

for key, value in report.items():
    print(f"{key}: {value}")

print("\nSaved cleaned datasets in data/processed/")
