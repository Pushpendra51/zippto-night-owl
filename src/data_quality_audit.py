
from pathlib import Path
import pandas as pd
import json

# Find the main project directory
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load original orders
orders = pd.read_csv(DATA_DIR / "orders.csv")

print("=" * 60)
print("ZIPPTO NIGHT OWL - DATA QUALITY AUDIT")
print("=" * 60)

# 1. Initial counts
raw_rows = len(orders)
exact_duplicates = int(orders.duplicated().sum())
duplicate_id_rows = int(orders.duplicated("order_id").sum())

# 2. Count UTC records
utc_rows = int(orders["source_system"].eq("legacy_pos").sum())

# 3. Normalize timestamps
orders["created_at_ist"] = pd.NaT

app_mask = orders["source_system"].eq("app")
utc_mask = orders["source_system"].eq("legacy_pos")

# App timestamps are already IST
orders.loc[app_mask, "created_at_ist"] = (
    pd.to_datetime(orders.loc[app_mask, "created_at"])
)

# Legacy POS timestamps are UTC
orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# 4. Standardize city names
city_mapping = {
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

orders["city_clean"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

# 5. Investigate repeated order IDs
duplicate_review = orders[
    orders.duplicated("order_id", keep=False)
].copy()

duplicate_review = duplicate_review.sort_values("order_id")

# Compare important fields across repeated IDs
comparison_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
    "created_at_ist"
]

duplicate_groups = duplicate_review.groupby("order_id")

conflicting_groups = (
    duplicate_groups[comparison_columns]
    .nunique(dropna=False)
    .gt(1)
    .any(axis=1)
)

# Save records for manual investigation
duplicate_review.to_csv(
    REPORT_DIR / "duplicate_order_review.csv",
    index=False
)

# 6. Status and test-order counts
status_counts = orders["status"].value_counts().to_dict()

test_orders = int(orders["is_test"].sum())

# 7. City spelling counts
city_counts = orders["city"].value_counts().to_dict()

# 8. Create audit summary
audit = {
    "raw_order_rows": raw_rows,
    "exact_duplicate_rows": exact_duplicates,
    "repeated_order_id_rows": duplicate_id_rows,
    "unique_order_ids": int(orders["order_id"].nunique()),
    "utc_timestamp_rows": utc_rows,
    "test_orders": test_orders,
    "status_counts": status_counts,
    "unmapped_city_rows": int(orders["city_clean"].isna().sum()),
    "duplicate_id_groups": int(duplicate_groups.ngroups),
    "conflicting_duplicate_groups": int(conflicting_groups.sum())
}

# Save report
with open(REPORT_DIR / "data_quality_audit.json", "w") as file:
    json.dump(audit, file, indent=4)

# 9. Print results
print("\nDATA QUALITY SUMMARY")

for key, value in audit.items():
    print(f"{key}: {value}")

print("\nSaved:")
print("reports/data_quality_audit.json")
print("reports/duplicate_order_review.csv")

print("\nAUDIT COMPLETED")
